"""Tests for 16:9 viewport scaling, snapping, and coordinate mapping."""

import pytest

from activate_agility.core.scene import (
    WindowMetrics,
    compute_viewport,
    fit_aspect_size,
    resolve_initial_windowed_size,
)


def test_fit_aspect_size_enforces_minimum_and_16_9() -> None:
    assert fit_aspect_size(320, 200) == (640, 360)
    assert fit_aspect_size(1280, 720) == (1280, 720)
    # Width-dominant non-16:9 snaps up to matching 16:9
    w, h = fit_aspect_size(1600, 720)
    assert w / h == pytest.approx(16 / 9, abs=0.01)
    # Height-dominant non-16:9 snaps up to matching 16:9
    w2, h2 = fit_aspect_size(1000, 900)
    assert w2 / h2 == pytest.approx(16 / 9, abs=0.01)


def test_compute_viewport_centers_inside_non_16_9_windows() -> None:
    exact = compute_viewport((1280, 720))
    assert (exact.x, exact.y, exact.width, exact.height) == (0, 0, 1280, 720)

    ultrawide = compute_viewport((2560, 1080))
    assert ultrawide.height == 1080
    assert ultrawide.width == 1920
    assert ultrawide.x == 320
    assert ultrawide.y == 0

    taller = compute_viewport((1920, 1200))
    assert taller.width == 1920
    assert taller.height == 1080
    assert taller.x == 0
    assert taller.y == 60


def test_screen_to_virtual_accounts_for_viewport_offset() -> None:
    metrics = WindowMetrics(
        monitor_size=(1920, 1200),
        fullscreen=True,
        last_windowed_size=(1280, 720),
    )
    assert metrics.viewport_rect.topleft == (0, 60)
    assert metrics.screen_to_virtual((0, 60)) == pytest.approx((0.0, 0.0))
    assert metrics.screen_to_virtual((960, 600)) == pytest.approx((320.0, 180.0))
    assert metrics.screen_to_virtual((1920, 1140)) == pytest.approx((640.0, 360.0))


def test_resolve_initial_windowed_size() -> None:
    assert resolve_initial_windowed_size((1920, 1080)) == (1280, 720)
    assert resolve_initial_windowed_size((1920, 1080), (960, 540)) == (960, 540)
    assert resolve_initial_windowed_size((1024, 600)) == (1024, 576)


def test_set_window_size_maximized_preserves_last_windowed_size() -> None:
    metrics = WindowMetrics(
        monitor_size=(1920, 1080),
        fullscreen=False,
        last_windowed_size=(1280, 720),
        window_size=(1280, 720),
    )
    metrics.set_window_size(1920, 1009, fullscreen=False, maximized=True)
    assert metrics.window_size == (1920, 1009)
    assert metrics.last_windowed_size == (1280, 720)
    assert metrics.viewport_rect.height == 1009
    assert metrics.viewport_rect.width == round(1009 * 16 / 9)
