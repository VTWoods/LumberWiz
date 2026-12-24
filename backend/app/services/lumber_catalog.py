from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class LumberSize:
    nominal_size: str
    nominal_thickness: str
    actual_thickness_in: float
    actual_width_in: float


DIMENSIONAL_LUMBER: tuple[LumberSize, ...] = (
    # 1x boards (actual thickness 0.75")
    LumberSize("1x2", "1x", 0.75, 1.5),
    LumberSize("1x3", "1x", 0.75, 2.5),
    LumberSize("1x4", "1x", 0.75, 3.5),
    LumberSize("1x6", "1x", 0.75, 5.5),
    LumberSize("1x8", "1x", 0.75, 7.25),
    LumberSize("1x10", "1x", 0.75, 9.25),
    LumberSize("1x12", "1x", 0.75, 11.25),
    # 2x boards (actual thickness 1.5")
    LumberSize("2x2", "2x", 1.5, 1.5),
    LumberSize("2x3", "2x", 1.5, 2.5),
    LumberSize("2x4", "2x", 1.5, 3.5),
    LumberSize("2x6", "2x", 1.5, 5.5),
    LumberSize("2x8", "2x", 1.5, 7.25),
    LumberSize("2x10", "2x", 1.5, 9.25),
    LumberSize("2x12", "2x", 1.5, 11.25),
    # 4x posts/beams (actual thickness 3.5")
    LumberSize("4x4", "4x", 3.5, 3.5),
    LumberSize("4x6", "4x", 3.5, 5.5),
)

LUMBER_BY_NOMINAL: dict[str, LumberSize] = {item.nominal_size: item for item in DIMENSIONAL_LUMBER}

STANDARD_LENGTHS_FT: tuple[int, ...] = (8, 10, 12, 14, 16)

_NOMINAL_RE = re.compile(r"^\s*(\d+)\s*[xX×]\s*(\d+)\s*$")
_THICKNESS_RE = re.compile(r"^\s*(\d+)\s*[xX×]?\s*$")


def normalize_nominal_size(raw: str) -> str:
    match = _NOMINAL_RE.match(raw or "")
    if not match:
        raise ValueError(f"Unsupported nominal lumber size: '{raw}'. Use formats like '1x6', '1x8', '2x4'.")
    normalized = f"{int(match.group(1))}x{int(match.group(2))}"
    if normalized not in LUMBER_BY_NOMINAL:
        supported = ", ".join(LUMBER_BY_NOMINAL.keys())
        raise ValueError(f"Unknown dimensional lumber size '{normalized}'. Supported: {supported}.")
    return normalized


def get_lumber_size(nominal_size: str) -> LumberSize:
    return LUMBER_BY_NOMINAL[normalize_nominal_size(nominal_size)]


def normalize_thickness(raw: str) -> str:
    cleaned = (raw or "").strip().lower()
    if cleaned in ("1x", "1", "3/4", "0.75", '0.75"', "4/4"):
        return "1x"
    if cleaned in ("2x", "2", "1.5", '1.5"', "1-1/2", "8/4"):
        return "2x"
    if cleaned in ("4x", "4", "3.5", '3.5"'):
        return "4x"
    match = _THICKNESS_RE.match(cleaned)
    if match:
        candidate = f"{int(match.group(1))}x"
        if any(s.nominal_thickness == candidate for s in DIMENSIONAL_LUMBER):
            return candidate
    raise ValueError(f"Unsupported nominal thickness '{raw}'. Use '1x', '2x', or '4x'.")


def sizes_for_thickness(nominal_thickness: str) -> list[LumberSize]:
    norm = normalize_thickness(nominal_thickness)
    return [s for s in DIMENSIONAL_LUMBER if s.nominal_thickness == norm]


def list_catalog() -> list[LumberSize]:
    return list(DIMENSIONAL_LUMBER)
