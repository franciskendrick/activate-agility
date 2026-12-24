"""Frame-rate independence timing helpers."""


def frame_multiplier(delta_time: float, base: int) -> int:
    """Compute a positive integer frame-step divisor scaled to ``delta_time``.

    Matches the repository's original 30 FPS baseline formula while preventing
    division by zero or non-positive multipliers.
    """
    dt = round(delta_time)
    dt_multiplier = round(base / dt) if dt > 0 else 0
    return dt_multiplier if dt_multiplier > 0 else base
