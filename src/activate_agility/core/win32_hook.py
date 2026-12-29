"""Windows WndProc hook for live 16:9 WM_SIZING lock and modal auto-pause."""

from __future__ import annotations

import ctypes
import sys
from collections.abc import Callable
from ctypes import wintypes

from activate_agility.core.config import ASPECT_RATIO, MIN_WINDOW_SIZE

GWLP_WNDPROC = -4
WM_NCLBUTTONDOWN = 0x00A1
WM_NCRBUTTONDOWN = 0x00A4
WM_SIZING = 0x0214
WM_ENTERSIZEMOVE = 0x0231

HTCAPTION = 2
HTSYSMENU = 3
HT_RESIZE_MIN = 10  # HTLEFT
HT_RESIZE_MAX = 17  # HTBOTTOMRIGHT

WMSZ_LEFT = 1
WMSZ_RIGHT = 2
WMSZ_TOP = 3
WMSZ_TOPLEFT = 4
WMSZ_TOPRIGHT = 5
WMSZ_BOTTOM = 6
WMSZ_BOTTOMLEFT = 7
WMSZ_BOTTOMRIGHT = 8

HWND_TOP = 0
SWP_SHOWWINDOW = 0x0040
SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020

NONCLIENT_PAUSE_HITTESTS = frozenset(
    {HTCAPTION, HTSYSMENU, *range(HT_RESIZE_MIN, HT_RESIZE_MAX + 1)}
)

_WIDTH_DRAG_EDGES = frozenset({WMSZ_LEFT, WMSZ_RIGHT})
_HEIGHT_DRAG_EDGES = frozenset({WMSZ_TOP, WMSZ_BOTTOM})
_LEFT_ANCHORED_EDGES = frozenset({WMSZ_LEFT, WMSZ_TOPLEFT, WMSZ_BOTTOMLEFT})
_TOP_ANCHORED_EDGES = frozenset({WMSZ_TOP, WMSZ_TOPLEFT, WMSZ_TOPRIGHT})


def should_trigger_pause(msg: int, wparam: int) -> bool:
    """Return True if the Win32 message enters a title-bar or border modal interaction."""
    if msg == WM_ENTERSIZEMOVE:
        return True
    if msg in (WM_NCLBUTTONDOWN, WM_NCRBUTTONDOWN):
        return wparam in NONCLIENT_PAUSE_HITTESTS
    return False


def enforce_aspect_rect(
    left: int,
    top: int,
    right: int,
    bottom: int,
    *,
    edge: int,
    chrome_w: int = 0,
    chrome_h: int = 0,
    min_client_w: int = MIN_WINDOW_SIZE[0],
    min_client_h: int = MIN_WINDOW_SIZE[1],
    aspect_ratio: float = ASPECT_RATIO,
) -> tuple[int, int, int, int]:
    """Adjust a Win32 ``RECT`` during ``WM_SIZING`` so the client area stays at ``aspect_ratio``."""
    client_w = (right - left) - chrome_w
    client_h = (bottom - top) - chrome_h

    if edge in _WIDTH_DRAG_EDGES:
        client_w = max(min_client_w, client_w)
        client_h = max(min_client_h, int(round(client_w / aspect_ratio)))
        client_w = max(min_client_w, int(round(client_h * aspect_ratio)))
    elif edge in _HEIGHT_DRAG_EDGES:
        client_h = max(min_client_h, client_h)
        client_w = max(min_client_w, int(round(client_h * aspect_ratio)))
        client_h = max(min_client_h, int(round(client_w / aspect_ratio)))
    else:
        # Corner drag: follow whichever axis moved furthest past the target ratio.
        client_w = max(min_client_w, client_w)
        client_h = max(min_client_h, client_h)
        if client_w / max(1, client_h) >= aspect_ratio:
            client_h = max(min_client_h, int(round(client_w / aspect_ratio)))
            client_w = max(min_client_w, int(round(client_h * aspect_ratio)))
        else:
            client_w = max(min_client_w, int(round(client_h * aspect_ratio)))
            client_h = max(min_client_h, int(round(client_w / aspect_ratio)))

    target_w = client_w + chrome_w
    target_h = client_h + chrome_h

    if edge in _LEFT_ANCHORED_EDGES:
        left = right - target_w
    else:
        right = left + target_w

    if edge in _TOP_ANCHORED_EDGES:
        top = bottom - target_h
    else:
        bottom = top + target_h

    return (left, top, right, bottom)


def is_window_maximized(hwnd: int | None) -> bool:
    """Return True if the Win32 window is currently maximized (``IsZoomed``)."""
    if sys.platform != "win32" or not hwnd:
        return False
    return bool(ctypes.windll.user32.IsZoomed(hwnd))


def position_borderless_window(
    hwnd: int | None,
    width: int,
    height: int,
    x: int = 0,
    y: int = 0,
) -> None:
    """Position a borderless (``NOFRAME``) window cleanly at ``(x, y)`` on Windows."""
    if sys.platform != "win32" or not hwnd:
        return
    user32 = ctypes.windll.user32
    user32.SetWindowPos(
        hwnd,
        HWND_TOP,
        x,
        y,
        width,
        height,
        SWP_SHOWWINDOW | SWP_FRAMECHANGED | SWP_NOZORDER,
    )


class Win32WindowHook:
    """Subclasses a Win32 HWND for live 16:9 ``WM_SIZING`` snapping and modal pause."""

    def __init__(self) -> None:
        self._hwnd: int | None = None
        self._orig_wndproc: int | None = None
        self._callback: object | None = None
        self._in_callback = False

    def install(
        self,
        hwnd: int | None,
        on_modal_enter: Callable[[], None],
        *,
        is_fullscreen: Callable[[], bool] | None = None,
    ) -> bool:
        """Install the WndProc hook on ``hwnd`` (Windows only). Returns True if installed."""
        if sys.platform != "win32" or not hwnd:
            return False
        if self._hwnd == hwnd and self._orig_wndproc is not None:
            return True

        self.uninstall()

        user32 = ctypes.windll.user32
        lresult_t = ctypes.c_ssize_t
        wparam_t = ctypes.c_size_t
        lparam_t = ctypes.c_ssize_t
        wndproc_type = ctypes.WINFUNCTYPE(
            lresult_t, wintypes.HWND, wintypes.UINT, wparam_t, lparam_t
        )

        user32.CallWindowProcW.argtypes = [
            ctypes.c_void_p,
            wintypes.HWND,
            wintypes.UINT,
            wparam_t,
            lparam_t,
        ]
        user32.CallWindowProcW.restype = lresult_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        user32.SetWindowLongPtrW.restype = ctypes.c_void_p
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect.restype = wintypes.BOOL
        user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetClientRect.restype = wintypes.BOOL

        def _get_chrome(target_hwnd: int) -> tuple[int, int]:
            win_rect = wintypes.RECT()
            cli_rect = wintypes.RECT()
            if not user32.GetWindowRect(target_hwnd, ctypes.byref(win_rect)):
                return (0, 0)
            if not user32.GetClientRect(target_hwnd, ctypes.byref(cli_rect)):
                return (0, 0)
            chrome_w = max(0, (win_rect.right - win_rect.left) - (cli_rect.right - cli_rect.left))
            chrome_h = max(0, (win_rect.bottom - win_rect.top) - (cli_rect.bottom - cli_rect.top))
            return (chrome_w, chrome_h)

        def _wnd_proc(hwnd_arg: int, msg: int, wparam: int, lparam: int) -> int:
            if not self._in_callback and should_trigger_pause(msg, wparam):
                self._in_callback = True
                try:
                    on_modal_enter()
                finally:
                    self._in_callback = False

            if msg == WM_SIZING and lparam and (is_fullscreen is None or not is_fullscreen()):
                rect_ptr = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT))
                rect = rect_ptr.contents
                chrome_w, chrome_h = _get_chrome(hwnd_arg)
                left, top, right, bottom = enforce_aspect_rect(
                    rect.left,
                    rect.top,
                    rect.right,
                    rect.bottom,
                    edge=int(wparam),
                    chrome_w=chrome_w,
                    chrome_h=chrome_h,
                )
                rect.left = left
                rect.top = top
                rect.right = right
                rect.bottom = bottom
                return 1

            return user32.CallWindowProcW(self._orig_wndproc, hwnd_arg, msg, wparam, lparam)

        self._callback = wndproc_type(_wnd_proc)
        new_ptr = ctypes.cast(self._callback, ctypes.c_void_p)
        orig_ptr = user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, new_ptr)
        if not orig_ptr:
            self._callback = None
            return False

        self._hwnd = hwnd
        self._orig_wndproc = orig_ptr
        return True

    def uninstall(self) -> None:
        """Restore the original WndProc if currently installed."""
        if sys.platform == "win32" and self._hwnd is not None and self._orig_wndproc is not None:
            ctypes.windll.user32.SetWindowLongPtrW(self._hwnd, GWLP_WNDPROC, self._orig_wndproc)
        self._hwnd = None
        self._orig_wndproc = None
        self._callback = None
