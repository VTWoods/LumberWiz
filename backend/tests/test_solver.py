from __future__ import annotations

import pytest

from app.services.lumber_catalog import get_lumber_size, normalize_nominal_size, normalize_thickness
from app.services.solver import BoardSpec, PartSpec, suggest_boards, verify_cart
from app.services.svg_sanitize import sanitize_svg


def test_dimensional_catalog_lookup():
    assert normalize_nominal_size("1X6") == "1x6"
    assert get_lumber_size("1x6").actual_width_in == 5.5
    assert get_lumber_size("1x8").actual_width_in == 7.25
    assert get_lumber_size("1x10").actual_width_in == 9.25
    assert get_lumber_size("1x12").actual_width_in == 11.25
    assert get_lumber_size("2x4").actual_thickness_in == 1.5
    assert get_lumber_size("2x4").actual_width_in == 3.5
    assert normalize_thickness("3/4") == "1x"
    assert normalize_thickness("2x") == "2x"

    with pytest.raises(ValueError):
        normalize_nominal_size("3x5")


def test_min_end_waste_rule_strictly_enforced():
    # A 10 ft board is 120". With 2" min end waste, max usable length is 118".
    parts_ok = [PartSpec(1, "Rail", "Frame", "1x", "Pine", width_in=5.5, length_in=118.0, qty=1)]
    res_ok = verify_cart(parts_ok, [BoardSpec("1x6", 10, "Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_ok["sufficient"] is True
    assert res_ok["all_boards_meet_end_waste"] is True
    assert res_ok["boards"][0]["end_waste_in"] == 2.0

    # 118.25" leaves only 1.75" end waste -> MUST fail!
    parts_too_long = [PartSpec(1, "Rail", "Frame", "1x", "Pine", width_in=5.5, length_in=118.25, qty=1)]
    res_fail = verify_cart(parts_too_long, [BoardSpec("1x6", 10, "Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_fail["sufficient"] is False
    assert len(res_fail["unplaced_parts"]) == 1
    assert "usable board length" in res_fail["unplaced_parts"][0]["reason"]


def test_kerf_between_crosscuts():
    # 3 cuts of 39.25" + 2 kerfs of 0.125" = 118.0" -> fits on 10' (120") with 2.0" end waste
    parts_fit = [PartSpec(1, "Stile", "Frame", "1x", "General", width_in=3.5, length_in=39.25, qty=3)]
    res_fit = verify_cart(parts_fit, [BoardSpec("1x4", 10, "General", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_fit["sufficient"] is True
    assert res_fit["boards"][0]["end_waste_in"] == pytest.approx(2.0, abs=1e-3)

    # 3 cuts of 39.3" + 2 kerfs of 0.125" = 118.15" > 118.0" -> 3rd piece cannot fit
    parts_over = [PartSpec(1, "Stile", "Frame", "1x", "General", width_in=3.5, length_in=39.3, qty=3)]
    res_over = verify_cart(parts_over, [BoardSpec("1x4", 10, "General", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_over["sufficient"] is False
    assert len(res_over["unplaced_parts"]) == 1


def test_ripping_wide_board_into_parallel_lanes():
    # One 1x12 (11.25" wide) can be ripped into two 5.5" lanes: 5.5 + 0.125 + 5.5 = 11.125 <= 11.25
    parts = [PartSpec(1, "Shelf", "Body", "1x", "Pine", width_in=5.5, length_in=96.0, qty=2)]
    res = verify_cart(parts, [BoardSpec("1x12", 10, "Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res["sufficient"] is True
    assert res["used_boards"] == 1
    cuts = res["boards"][0]["cuts"]
    assert len(cuts) == 2
    assert cuts[0]["y_in"] == 0.0
    assert cuts[1]["y_in"] == pytest.approx(5.625, abs=1e-3)
    assert all(c["is_ripped"] for c in cuts)

    # Two 5.6" parts need 5.6 + 0.125 + 5.6 = 11.325 > 11.25 -> cannot fit in parallel lanes on one 10' 1x12
    parts_wider = [PartSpec(1, "Shelf", "Body", "1x", "Pine", width_in=5.6, length_in=96.0, qty=2)]
    res2 = verify_cart(parts_wider, [BoardSpec("1x12", 10, "Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res2["sufficient"] is False


def test_edge_glued_wide_panel_and_lumberyard_swap():
    # 18" wide x 38" long lid (can_glue_up=True)
    parts = [
        PartSpec(1, "Lid", "Top", "1x", "Select Pine", width_in=18.0, length_in=38.0, qty=1, can_glue_up=True),
    ]
    # On 1x6 @ 14' (168" long, 166" usable): 4 strips of 38" = 152.375" <= 166" (5.5 + 5.5 + 5.5 + 1.5 = 18")
    res_1x6 = verify_cart(parts, [BoardSpec("1x6", 14, "Select Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_1x6["sufficient"] is True
    cuts = res_1x6["boards"][0]["cuts"]
    assert len(cuts) == 4
    assert sum(c["width_in"] for c in cuts) == pytest.approx(18.0, abs=1e-3)
    assert all(c["is_glue_up_strip"] for c in cuts)
    assert [c["strip_index"] for c in cuts] == [1, 2, 3, 4]
    assert all(c["strip_total"] == 4 for c in cuts)
    assert res_1x6["boards"][0]["end_waste_in"] >= 2.0

    # If user swaps to one 1x6 @ 10' (120", usable 118"): only 3 strips of 38" fit (114.25"), short 1.5" width!
    res_short = verify_cart(parts, [BoardSpec("1x6", 10, "Select Pine", 1)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res_short["sufficient"] is False
    assert len(res_short["unplaced_parts"]) == 1
    assert res_short["unplaced_parts"][0]["width_in"] == pytest.approx(1.5, abs=1e-2)


def test_material_species_separation():
    parts = [
        PartSpec(1, "Cedar Slat", "Sides", "1x", "Cedar", width_in=5.5, length_in=36.0, qty=2),
        PartSpec(2, "Pine Base", "Base", "1x", "Pine", width_in=5.5, length_in=36.0, qty=2),
    ]
    # Only Pine boards in cart -> Cedar parts must fail!
    res = verify_cart(parts, [BoardSpec("1x6", 12, "Pine", 2)], min_end_waste_in=2.0, kerf_in=0.125)
    assert res["sufficient"] is False
    assert all(u["material"] == "Cedar" for u in res["unplaced_parts"])


def test_suggest_boards_within_10_to_14_ft():
    # Blanket chest style project: glued panels + lid + 2x4 cleats
    parts = [
        PartSpec(1, "Front & Back Panels", "Carcass", "1x", "Pine", width_in=16.0, length_in=36.0, qty=2, can_glue_up=True),
        PartSpec(2, "Side Panels", "Carcass", "1x", "Pine", width_in=16.0, length_in=18.0, qty=2, can_glue_up=True),
        PartSpec(3, "Lid", "Top", "1x", "Pine", width_in=18.0, length_in=38.0, qty=1, can_glue_up=True),
        PartSpec(4, "Corner Cleats", "Frame", "2x", "Pine", width_in=2.5, length_in=15.0, qty=4, can_glue_up=False),
    ]
    suggested = suggest_boards(
        parts,
        min_board_length_ft=10,
        max_board_length_ft=14,
        min_end_waste_in=2.0,
        kerf_in=0.125,
    )
    assert len(suggested) > 0
    for b in suggested:
        assert 10 <= b.length_ft <= 14

    verification = verify_cart(parts, suggested, min_end_waste_in=2.0, kerf_in=0.125)
    assert verification["sufficient"] is True
    assert verification["all_boards_meet_end_waste"] is True
    assert verification["unused_boards"] == 0


def test_svg_sanitizer():
    dirty = '<svg viewBox="0 0 100 100" onload="alert(1)"><script>alert(2)</script><rect x="0" y="0" width="50" height="50" onclick="evil()"/></svg>'
    cleaned = sanitize_svg(dirty)
    assert cleaned is not None
    assert "<script" not in cleaned
    assert "onload" not in cleaned
    assert "onclick" not in cleaned
    assert "<rect" in cleaned

    with pytest.raises(ValueError):
        sanitize_svg("<div>Not SVG</div>")

    with pytest.raises(ValueError):
        sanitize_svg("<!DOCTYPE svg><svg></svg>")
