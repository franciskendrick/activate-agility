"""Tests for pure Win32 hook pause detection and WM_SIZING aspect-ratio math."""

import pytest

from activate_agility.core.win32_hook import (
    HTCAPTION,
    HTSYSMENU,
    WM_ENTERSIZEMOVE,
    WM_NCLBUTTONDOWN,
    WM_NCRBUTTONDOWN,
    WMSZ_BOTTOM,
    WMSZ_BOTTOMLEFT,
    WMSZ_BOTTOMRIGHT,
    WMSZ_LEFT,
    WMSZ_RIGHT,
    WMSZ_TOP,
    WMSZ_TOPLEFT,
    WMSZ_TOPRIGHT,
    enforce_aspect_rect,
    should_trigger_pause,
)


def test_should_trigger_pause() -> None:
    assert should_trigger_pause(WM_ENTERSIZEMOVE, 0) is True
    assert should_trigger_pause(WM_NCLBUTTONDOWN, HTCAPTION) is True
    assert should_trigger_pause(WM_NCRBUTTONDOWN, HTSYSMENU) is True
    assert should_trigger_pause(WM_NCLBUTTONDOWN, 10) is True  # HTLEFT
    assert should_trigger_pause(WM_NCLBUTTONDOWN, 17) is True  # HTBOTTOMRIGHT
    assert should_trigger_pause(WM_NCLBUTTONDOWN, 1) is False  # HTCLIENT
    assert should_trigger_pause(0x0200, 0) is False  # WM_MOUSEMOVE


@pytest.mark.parametrize(
    "edge",
    [
        WMSZ_LEFT,
        WMSZ_RIGHT,
        WMSZ_TOP,
        WMSZ_BOTTOM,
        WMSZ_TOPLEFT,
        WMSZ_TOPRIGHT,
        WMSZ_BOTTOMLEFT,
        WMSZ_BOTTOMRIGHT,
    ],
)
def test_enforce_aspect_rect_locks_client_area_to_16_9(edge: int) -> None:
    chrome_w, chrome_h = 16, 39
    left, top, right, bottom = enforce_aspect_rect(
        100,
        100,
        100 + 1100 + chrome_w,
        100 + 500 + chrome_h,
        edge=edge,
        chrome_w=chrome_w,
        chrome_h=chrome_h,
    )
    client_w = (right - left) - chrome_w
    client_h = (bottom - top) - chrome_h
    assert client_w >= 640
    assert client_h >= 360
    assert client_w / client_h == pytest.approx(16 / 9, abs=0.01)


def test_enforce_aspect_rect_anchors_opposite_edges() -> None:
    # Dragging left keeps right fixed
    left, _, right, _ = enforce_aspect_rect(100, 100, 900, 600, edge=WMSZ_LEFT)
    assert right == 900
    assert left < right

    # Dragging top keeps bottom fixed
    _, top, _, bottom = enforce_aspect_rect(100, 100, 900, 600, edge=WMSZ_TOP)
    assert bottom == 600
    assert top < bottom


def test_enforce_aspect_rect_clamps_to_minimum_client_size() -> None:
    left, top, right, bottom = enforce_aspect_rect(
        100, 100, 300, 250, edge=WMSZ_BOTTOMRIGHT, chrome_w=16, chrome_h=39
    )
    assert (right - left) - 16 == 640
    assert (bottom - top) - 39 == 360
