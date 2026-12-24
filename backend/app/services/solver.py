from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .lumber_catalog import (
    LumberSize,
    STANDARD_LENGTHS_FT,
    get_lumber_size,
    normalize_thickness,
    sizes_for_thickness,
)

EPS = 1e-6


@dataclass(frozen=True)
class PartSpec:
    part_id: int | None
    name: str
    group_name: str
    nominal_thickness: str
    material: str
    width_in: float
    length_in: float
    qty: int = 1
    can_glue_up: bool = False


@dataclass(frozen=True)
class BoardSpec:
    nominal_size: str
    length_ft: float
    material: str = "General"
    qty: int = 1


@dataclass
class _PieceUnit:
    part_id: int | None
    part_name: str
    group_name: str
    nominal_thickness: str
    material: str
    piece_index: int
    piece_total: int
    width_in: float
    length_in: float
    can_glue_up: bool


@dataclass
class _PlacedCut:
    part_id: int | None
    part_name: str
    group_name: str
    piece_index: int
    piece_total: int
    x_in: float
    y_in: float
    length_in: float
    width_in: float
    is_ripped: bool
    is_glue_up_strip: bool
    strip_index: int | None = None
    strip_total: int | None = None


@dataclass
class _RipLane:
    y_in: float
    lane_width_in: float
    used_length_in: float = 0.0
    cuts: list[_PlacedCut] = field(default_factory=list)


@dataclass
class _BoardState:
    board_number: int
    lumber: LumberSize
    length_ft: float
    material: str
    min_end_waste_in: float
    kerf_in: float
    lanes: list[_RipLane] = field(default_factory=list)

    @property
    def length_in(self) -> float:
        return self.length_ft * 12.0

    @property
    def usable_length_in(self) -> float:
        return max(0.0, self.length_in - self.min_end_waste_in)

    @property
    def used_width_in(self) -> float:
        if not self.lanes:
            return 0.0
        return sum(l.lane_width_in for l in self.lanes) + (len(self.lanes) - 1) * self.kerf_in

    @property
    def remaining_width_for_new_lane(self) -> float:
        if not self.lanes:
            return self.lumber.actual_width_in
        rem = self.lumber.actual_width_in - self.used_width_in - self.kerf_in
        return max(0.0, rem)

    @property
    def next_lane_y(self) -> float:
        if not self.lanes:
            return 0.0
        return self.used_width_in + self.kerf_in

    @property
    def used_length_in(self) -> float:
        if not self.lanes:
            return 0.0
        return max(l.used_length_in for l in self.lanes)

    @property
    def all_cuts(self) -> list[_PlacedCut]:
        result: list[_PlacedCut] = []
        for lane in self.lanes:
            result.extend(lane.cuts)
        return result

    @property
    def unused(self) -> bool:
        return len(self.lanes) == 0

    def needed_length_in_lane(self, lane: _RipLane, cut_length_in: float) -> float:
        return cut_length_in if not lane.cuts else self.kerf_in + cut_length_in

    def can_fit_in_lane(self, lane: _RipLane, cut_length_in: float, cut_width_in: float) -> bool:
        if cut_width_in > lane.lane_width_in + EPS:
            return False
        needed = self.needed_length_in_lane(lane, cut_length_in)
        return lane.used_length_in + needed <= self.usable_length_in + EPS

    def place_in_lane(self, lane: _RipLane, piece: _PieceUnit, cut_width_in: float, is_glue_up_strip: bool) -> _PlacedCut:
        x_in = 0.0 if not lane.cuts else lane.used_length_in + self.kerf_in
        is_ripped = cut_width_in < self.lumber.actual_width_in - EPS
        cut = _PlacedCut(
            part_id=piece.part_id,
            part_name=piece.part_name,
            group_name=piece.group_name,
            piece_index=piece.piece_index,
            piece_total=piece.piece_total,
            x_in=round(x_in, 4),
            y_in=round(lane.y_in, 4),
            length_in=round(piece.length_in, 4),
            width_in=round(cut_width_in, 4),
            is_ripped=is_ripped,
            is_glue_up_strip=is_glue_up_strip,
        )
        lane.cuts.append(cut)
        lane.used_length_in = x_in + piece.length_in
        return cut

    def open_lane_and_place(
        self,
        piece: _PieceUnit,
        lane_width_in: float,
        cut_width_in: float,
        is_glue_up_strip: bool,
    ) -> _PlacedCut:
        lane = _RipLane(y_in=self.next_lane_y, lane_width_in=lane_width_in)
        self.lanes.append(lane)
        return self.place_in_lane(lane, piece, cut_width_in, is_glue_up_strip)


@dataclass
class UnplacedItem:
    part_id: int | None
    part_name: str
    nominal_thickness: str
    material: str
    piece_index: int
    width_in: float
    length_in: float
    can_glue_up: bool
    reason: str


@dataclass
class GroupPackResult:
    nominal_thickness: str
    material: str
    boards: list[_BoardState]
    unplaced: list[UnplacedItem]
    total_pieces_required: int
    total_pieces_placed: int

    @property
    def sufficient(self) -> bool:
        return len(self.unplaced) == 0

    @property
    def used_board_count(self) -> int:
        return sum(1 for b in self.boards if not b.unused)

    @property
    def total_board_area_sq_in(self) -> float:
        return sum(b.length_in * b.lumber.actual_width_in for b in self.boards)

    @property
    def total_used_area_sq_in(self) -> float:
        return sum(c.length_in * c.width_in for b in self.boards for c in b.all_cuts)


def _expand_pieces(parts: list[PartSpec]) -> list[_PieceUnit]:
    units: list[_PieceUnit] = []
    for p in parts:
        norm_t = normalize_thickness(p.nominal_thickness)
        mat = (p.material or "General").strip() or "General"
        for idx in range(1, p.qty + 1):
            units.append(
                _PieceUnit(
                    part_id=p.part_id,
                    part_name=p.name,
                    group_name=p.group_name,
                    nominal_thickness=norm_t,
                    material=mat,
                    piece_index=idx,
                    piece_total=p.qty,
                    width_in=float(p.width_in),
                    length_in=float(p.length_in),
                    can_glue_up=bool(p.can_glue_up),
                )
            )
    return units


def _expand_boards(
    boards: list[BoardSpec],
    min_end_waste_in: float,
    kerf_in: float,
) -> list[_BoardState]:
    states: list[_BoardState] = []
    idx = 1
    for b in boards:
        lumber = get_lumber_size(b.nominal_size)
        mat = (b.material or "General").strip() or "General"
        for _ in range(b.qty):
            states.append(
                _BoardState(
                    board_number=idx,
                    lumber=lumber,
                    length_ft=float(b.length_ft),
                    material=mat,
                    min_end_waste_in=min_end_waste_in,
                    kerf_in=kerf_in,
                )
            )
            idx += 1
    return states


def _place_solid_piece(
    piece: _PieceUnit,
    boards: list[_BoardState],
    strategy: str,
) -> bool:
    """Place a single non-glue-up piece onto the best fitting board slot."""
    best_choice: tuple[tuple, _BoardState, _RipLane | None] | None = None

    for board in boards:
        # 1) Try existing rip lanes on this board
        for lane in board.lanes:
            if board.can_fit_in_lane(lane, piece.length_in, piece.width_in):
                width_slack = lane.lane_width_in - piece.width_in
                needed = board.needed_length_in_lane(lane, piece.length_in)
                rem_len = board.usable_length_in - (lane.used_length_in + needed)
                if strategy == "length_first":
                    score = (0, round(rem_len, 4), round(width_slack, 4), board.board_number)
                else:
                    score = (0, round(width_slack, 4), round(rem_len, 4), board.board_number)
                if best_choice is None or score < best_choice[0]:
                    best_choice = (score, board, lane)

        # 2) Try opening a new rip lane on this board (existing or fresh)
        rem_w = board.remaining_width_for_new_lane
        if rem_w + EPS >= piece.width_in and board.usable_length_in + EPS >= piece.length_in:
            width_slack = rem_w - piece.width_in
            rem_len = board.usable_length_in - piece.length_in
            is_fresh = 1 if board.unused else 0
            if strategy == "reuse_first":
                # Prefer reusing an already-started board before opening a fresh board
                score = (1 + is_fresh, round(width_slack, 4), round(rem_len, 4), board.board_number)
            elif strategy == "length_first":
                score = (1, is_fresh, round(rem_len, 4), round(width_slack, 4), board.board_number)
            else:
                # best_fit_width: prefer tightest width fit, then reuse board, then tightest length
                score = (1, round(width_slack, 4), is_fresh, round(rem_len, 4), board.board_number)
            if best_choice is None or score < best_choice[0]:
                best_choice = (score, board, None)

    if best_choice is None:
        return False

    _, board, lane = best_choice
    if lane is not None:
        board.place_in_lane(lane, piece, piece.width_in, is_glue_up_strip=False)
    else:
        # If this piece is within a tiny kerf margin of full remaining width, claim full remaining width
        rem_w = board.remaining_width_for_new_lane
        lane_w = rem_w if (rem_w - piece.width_in) <= board.kerf_in + 0.25 else piece.width_in
        board.open_lane_and_place(piece, lane_width_in=lane_w, cut_width_in=piece.width_in, is_glue_up_strip=False)
    return True


def _place_glue_up_piece(
    piece: _PieceUnit,
    boards: list[_BoardState],
    strategy: str,
) -> tuple[bool, float]:
    """Place a glue-up panel as 1 or more longitudinal strips summing to piece.width_in.

    Returns (placed_completely, remaining_uncovered_width_in).
    """
    remaining_w = piece.width_in
    placed_cuts: list[_PlacedCut] = []

    while remaining_w > EPS:
        best_slot: tuple[tuple, _BoardState, _RipLane | None, float] | None = None

        for board in boards:
            # 1) Existing lanes that fit piece.length_in
            for lane in board.lanes:
                if lane.lane_width_in <= EPS:
                    continue
                needed = board.needed_length_in_lane(lane, piece.length_in)
                if lane.used_length_in + needed <= board.usable_length_in + EPS:
                    avail_w = lane.lane_width_in
                    strip_w = min(remaining_w, avail_w)
                    covers_all = avail_w + EPS >= remaining_w
                    rem_len = board.usable_length_in - (lane.used_length_in + needed)
                    if covers_all:
                        width_slack = avail_w - remaining_w
                        score = (0, 0, round(width_slack, 4), round(rem_len, 4), board.board_number)
                    else:
                        # Prefer widest strip (fewer glue joints), then reusing existing lane
                        score = (1, -round(strip_w, 4), 0, round(rem_len, 4), board.board_number)
                    if best_slot is None or score < best_slot[0]:
                        best_slot = (score, board, lane, strip_w)

            # 2) New lane on board (either remaining rip width or fresh board)
            rem_w = board.remaining_width_for_new_lane
            if rem_w > 0.25 and board.usable_length_in + EPS >= piece.length_in:
                strip_w = min(remaining_w, rem_w)
                covers_all = rem_w + EPS >= remaining_w
                rem_len = board.usable_length_in - piece.length_in
                is_fresh = 1 if board.unused else 0
                if covers_all:
                    width_slack = rem_w - remaining_w
                    if strategy == "reuse_first":
                        score = (0, 1 + is_fresh, round(width_slack, 4), round(rem_len, 4), board.board_number)
                    else:
                        score = (0, 1, round(width_slack, 4), is_fresh, round(rem_len, 4), board.board_number)
                else:
                    if strategy == "reuse_first":
                        score = (1, is_fresh, -round(strip_w, 4), round(rem_len, 4), board.board_number)
                    else:
                        score = (1, -round(strip_w, 4), is_fresh, round(rem_len, 4), board.board_number)
                if best_slot is None or score < best_slot[0]:
                    best_slot = (score, board, None, strip_w)

        if best_slot is None:
            break

        _, board, lane, strip_w = best_slot
        is_multi_strip = (len(placed_cuts) > 0) or (remaining_w - strip_w > EPS)
        if lane is not None:
            cut = board.place_in_lane(lane, piece, strip_w, is_glue_up_strip=is_multi_strip)
        else:
            rem_w = board.remaining_width_for_new_lane
            lane_w = rem_w if (rem_w - strip_w) <= board.kerf_in + 0.25 else strip_w
            cut = board.open_lane_and_place(
                piece,
                lane_width_in=lane_w,
                cut_width_in=strip_w,
                is_glue_up_strip=is_multi_strip,
            )
        placed_cuts.append(cut)
        remaining_w = max(0.0, remaining_w - strip_w)

    if len(placed_cuts) > 1:
        total_strips = len(placed_cuts)
        for i, cut in enumerate(placed_cuts, start=1):
            cut.is_glue_up_strip = True
            cut.strip_index = i
            cut.strip_total = total_strips
    elif len(placed_cuts) == 1 and remaining_w > EPS:
        placed_cuts[0].is_glue_up_strip = True
        placed_cuts[0].strip_index = 1
        placed_cuts[0].strip_total = None

    return (remaining_w <= EPS), round(remaining_w, 3)


def _explain_failure(piece: _PieceUnit, boards: list[_BoardState], remaining_w: float | None = None) -> str:
    if not boards:
        return f"No {piece.nominal_thickness} {piece.material} boards in cart."
    max_usable_len = max(b.usable_length_in for b in boards)
    if piece.length_in > max_usable_len + EPS:
        return (
            f'Length {piece.length_in:g}" exceeds max usable board length '
            f'{max_usable_len:g}" (after {boards[0].min_end_waste_in:g}" end waste).'
        )
    max_width = max(b.lumber.actual_width_in for b in boards)
    if not piece.can_glue_up and piece.width_in > max_width + EPS:
        return (
            f'Width {piece.width_in:g}" exceeds widest {piece.nominal_thickness} '
            f'{piece.material} board in cart ({max_width:g}").'
        )
    if remaining_w is not None and remaining_w < piece.width_in - EPS:
        return f'Short {remaining_w:g}" of panel width at {piece.length_in:g}" length.'
    return (
        f'Not enough remaining {piece.nominal_thickness} {piece.material} '
        f'board capacity for {piece.width_in:g}" × {piece.length_in:g}".'
    )


def _pack_group_once(
    nominal_thickness: str,
    material: str,
    pieces: list[_PieceUnit],
    board_specs: list[BoardSpec],
    min_end_waste_in: float,
    kerf_in: float,
    strategy: str,
    board_start_number: int = 1,
) -> GroupPackResult:
    boards = _expand_boards(board_specs, min_end_waste_in=min_end_waste_in, kerf_in=kerf_in)
    for offset, b in enumerate(boards):
        b.board_number = board_start_number + offset

    solid_pieces = [p for p in pieces if not p.can_glue_up]
    glue_pieces = [p for p in pieces if p.can_glue_up]

    if strategy == "length_first":
        solid_pieces.sort(key=lambda p: (-p.length_in, -p.width_in, p.part_name, p.piece_index))
        glue_pieces.sort(key=lambda p: (-p.length_in, -p.width_in, p.part_name, p.piece_index))
    else:
        solid_pieces.sort(key=lambda p: (-p.width_in, -p.length_in, p.part_name, p.piece_index))
        glue_pieces.sort(key=lambda p: (-p.length_in, -p.width_in, p.part_name, p.piece_index))

    unplaced: list[UnplacedItem] = []
    placed_count = 0

    for piece in solid_pieces:
        ok = _place_solid_piece(piece, boards, strategy=strategy)
        if ok:
            placed_count += 1
        else:
            unplaced.append(
                UnplacedItem(
                    part_id=piece.part_id,
                    part_name=piece.part_name,
                    nominal_thickness=nominal_thickness,
                    material=material,
                    piece_index=piece.piece_index,
                    width_in=round(piece.width_in, 3),
                    length_in=round(piece.length_in, 3),
                    can_glue_up=False,
                    reason=_explain_failure(piece, boards),
                )
            )

    for piece in glue_pieces:
        ok, rem_w = _place_glue_up_piece(piece, boards, strategy=strategy)
        if ok:
            placed_count += 1
        else:
            unplaced.append(
                UnplacedItem(
                    part_id=piece.part_id,
                    part_name=piece.part_name,
                    nominal_thickness=nominal_thickness,
                    material=material,
                    piece_index=piece.piece_index,
                    width_in=round(rem_w, 3),
                    length_in=round(piece.length_in, 3),
                    can_glue_up=True,
                    reason=_explain_failure(piece, boards, remaining_w=rem_w),
                )
            )

    return GroupPackResult(
        nominal_thickness=nominal_thickness,
        material=material,
        boards=boards,
        unplaced=unplaced,
        total_pieces_required=len(pieces),
        total_pieces_placed=placed_count,
    )


def _pack_group_best(
    nominal_thickness: str,
    material: str,
    pieces: list[_PieceUnit],
    board_specs: list[BoardSpec],
    min_end_waste_in: float,
    kerf_in: float,
    board_start_number: int = 1,
) -> GroupPackResult:
    best: GroupPackResult | None = None
    best_rank: tuple | None = None

    for strategy in ("best_fit_width", "reuse_first", "length_first"):
        candidate = _pack_group_once(
            nominal_thickness=nominal_thickness,
            material=material,
            pieces=pieces,
            board_specs=board_specs,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
            strategy=strategy,
            board_start_number=board_start_number,
        )
        missing_area = sum(u.width_in * u.length_in for u in candidate.unplaced)
        used_area = sum(
            b.length_in * b.lumber.actual_width_in for b in candidate.boards if not b.unused
        )
        rank = (
            0 if candidate.sufficient else 1,
            len(candidate.unplaced),
            round(missing_area, 3),
            candidate.used_board_count,
            round(used_area, 3),
        )
        if best is None or rank < best_rank:  # type: ignore[operator]
            best = candidate
            best_rank = rank

    assert best is not None
    return best


def verify_cart(
    parts: list[PartSpec],
    cart_boards: list[BoardSpec],
    min_end_waste_in: float = 2.0,
    kerf_in: float = 0.125,
) -> dict:
    """Deterministically pack all parts onto the exact cart boards and report coverage & waste."""
    pieces = _expand_pieces(parts)

    pieces_by_group: dict[tuple[str, str], list[_PieceUnit]] = defaultdict(list)
    for p in pieces:
        pieces_by_group[(p.nominal_thickness, p.material)].append(p)

    boards_by_group: dict[tuple[str, str], list[BoardSpec]] = defaultdict(list)
    for b in cart_boards:
        lumber = get_lumber_size(b.nominal_size)
        mat = (b.material or "General").strip() or "General"
        boards_by_group[(lumber.nominal_thickness, mat)].append(
            BoardSpec(
                nominal_size=lumber.nominal_size,
                length_ft=float(b.length_ft),
                material=mat,
                qty=int(b.qty),
            )
        )

    all_keys = sorted(set(pieces_by_group.keys()) | set(boards_by_group.keys()))

    all_board_layouts: list[dict] = []
    all_unplaced: list[dict] = []
    group_summaries: list[dict] = []
    next_board_num = 1
    total_parts_required = 0
    total_parts_placed = 0
    total_board_area = 0.0
    total_used_area = 0.0
    total_linear_ft = 0.0

    for thickness, material in all_keys:
        g_pieces = pieces_by_group.get((thickness, material), [])
        g_boards = boards_by_group.get((thickness, material), [])
        result = _pack_group_best(
            nominal_thickness=thickness,
            material=material,
            pieces=g_pieces,
            board_specs=g_boards,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
            board_start_number=next_board_num,
        )
        next_board_num += len(result.boards)
        total_parts_required += result.total_pieces_required
        total_parts_placed += result.total_pieces_placed

        g_board_area = 0.0
        g_used_area = 0.0
        g_linear_ft = 0.0

        for b in result.boards:
            used_len = b.used_length_in
            end_waste_in = round(max(0.0, b.length_in - used_len), 3)
            end_waste_pct = round((end_waste_in / b.length_in * 100.0) if b.length_in > 0 else 0.0, 1)
            b_area = b.length_in * b.lumber.actual_width_in
            cuts_area = sum(c.length_in * c.width_in for c in b.all_cuts)
            area_waste_pct = round(
                max(0.0, (1.0 - (cuts_area / b_area)) * 100.0) if b_area > 0 else 0.0, 1
            )
            meets_end = True if b.unused else (end_waste_in + EPS >= min_end_waste_in)

            g_board_area += b_area
            g_used_area += cuts_area
            g_linear_ft += b.length_ft

            all_board_layouts.append(
                {
                    "board_number": b.board_number,
                    "nominal_size": b.lumber.nominal_size,
                    "nominal_thickness": b.lumber.nominal_thickness,
                    "material": b.material,
                    "length_ft": b.length_ft,
                    "length_in": round(b.length_in, 3),
                    "actual_width_in": b.lumber.actual_width_in,
                    "usable_length_in": round(b.usable_length_in, 3),
                    "used_length_in": round(used_len, 3),
                    "end_waste_in": end_waste_in,
                    "end_waste_pct": end_waste_pct,
                    "area_waste_pct": area_waste_pct,
                    "meets_end_waste_rule": meets_end,
                    "unused": b.unused,
                    "cuts": [
                        {
                            "part_id": c.part_id,
                            "part_name": c.part_name,
                            "group_name": c.group_name,
                            "piece_index": c.piece_index,
                            "piece_total": c.piece_total,
                            "strip_index": c.strip_index,
                            "strip_total": c.strip_total,
                            "x_in": round(c.x_in, 3),
                            "y_in": round(c.y_in, 3),
                            "length_in": round(c.length_in, 3),
                            "width_in": round(c.width_in, 3),
                            "is_ripped": c.is_ripped,
                            "is_glue_up_strip": c.is_glue_up_strip,
                        }
                        for c in b.all_cuts
                    ],
                }
            )

        for u in result.unplaced:
            all_unplaced.append(
                {
                    "part_id": u.part_id,
                    "part_name": u.part_name,
                    "nominal_thickness": u.nominal_thickness,
                    "material": u.material,
                    "piece_index": u.piece_index,
                    "width_in": u.width_in,
                    "length_in": u.length_in,
                    "can_glue_up": u.can_glue_up,
                    "reason": u.reason,
                }
            )

        total_board_area += g_board_area
        total_used_area += g_used_area
        total_linear_ft += g_linear_ft

        g_waste_pct = (
            round(max(0.0, (1.0 - g_used_area / g_board_area) * 100.0), 1)
            if g_board_area > 0
            else 0.0
        )
        group_summaries.append(
            {
                "nominal_thickness": thickness,
                "material": material,
                "boards_total": len(result.boards),
                "boards_used": result.used_board_count,
                "boards_unused": len(result.boards) - result.used_board_count,
                "total_linear_ft": round(g_linear_ft, 2),
                "total_board_area_sq_in": round(g_board_area, 1),
                "total_used_area_sq_in": round(g_used_area, 1),
                "area_waste_pct": g_waste_pct,
                "sufficient": result.sufficient,
            }
        )

    used_boards = sum(1 for b in all_board_layouts if not b["unused"])
    overall_waste = (
        round(max(0.0, (1.0 - total_used_area / total_board_area) * 100.0), 1)
        if total_board_area > 0
        else 0.0
    )
    all_meet_end = all(b["meets_end_waste_rule"] for b in all_board_layouts)

    return {
        "sufficient": len(all_unplaced) == 0,
        "total_parts_required": total_parts_required,
        "total_parts_placed": total_parts_placed,
        "total_boards": len(all_board_layouts),
        "used_boards": used_boards,
        "unused_boards": len(all_board_layouts) - used_boards,
        "total_linear_ft": round(total_linear_ft, 2),
        "overall_area_waste_pct": overall_waste,
        "min_end_waste_in": min_end_waste_in,
        "kerf_in": kerf_in,
        "all_boards_meet_end_waste": all_meet_end,
        "boards": all_board_layouts,
        "unplaced_parts": all_unplaced,
        "groups": group_summaries,
    }


def _candidate_lengths(min_len_ft: int, max_len_ft: int) -> list[int]:
    std = [l for l in STANDARD_LENGTHS_FT if min_len_ft <= l <= max_len_ft]
    if std:
        return std
    if min_len_ft <= max_len_ft:
        return list(range(min_len_ft, max_len_ft + 1))
    return [min_len_ft]


def _coalesce_boards(boards: list[BoardSpec]) -> list[BoardSpec]:
    counts: dict[tuple[str, float, str], int] = defaultdict(int)
    for b in boards:
        counts[(b.nominal_size, float(b.length_ft), b.material)] += b.qty
    result = [
        BoardSpec(nominal_size=ns, length_ft=lf, material=mat, qty=qty)
        for (ns, lf, mat), qty in counts.items()
        if qty > 0
    ]
    result.sort(
        key=lambda b: (
            b.material,
            get_lumber_size(b.nominal_size).nominal_thickness,
            -get_lumber_size(b.nominal_size).actual_width_in,
            -b.length_ft,
        )
    )
    return result


def _greedy_build_group_cart(
    nominal_thickness: str,
    material: str,
    pieces: list[_PieceUnit],
    allowed_sizes: list[LumberSize],
    lengths_ft: list[int],
    min_end_waste_in: float,
    kerf_in: float,
) -> list[BoardSpec] | None:
    """Iteratively add best-utilization boards from allowed_sizes × lengths_ft until all pieces fit."""
    if not pieces or not allowed_sizes:
        return []

    chosen: list[BoardSpec] = []
    max_iterations = 80

    for _ in range(max_iterations):
        current = _pack_group_best(
            nominal_thickness=nominal_thickness,
            material=material,
            pieces=pieces,
            board_specs=chosen,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
        )
        if current.sufficient:
            # Prune any unused boards
            used_specs = [
                BoardSpec(b.lumber.nominal_size, b.length_ft, material, 1)
                for b in current.boards
                if not b.unused
            ]
            return _coalesce_boards(used_specs)

        # Convert current unplaced items into temporary _PieceUnit targets
        rem_pieces = [
            _PieceUnit(
                part_id=u.part_id,
                part_name=u.part_name,
                group_name="Remaining",
                nominal_thickness=nominal_thickness,
                material=material,
                piece_index=u.piece_index,
                piece_total=1,
                width_in=u.width_in,
                length_in=u.length_in,
                can_glue_up=u.can_glue_up,
            )
            for u in current.unplaced
        ]

        best_candidate: tuple[tuple, BoardSpec] | None = None
        existing_sizes = {b.nominal_size for b in chosen}

        for size in allowed_sizes:
            for length_ft in lengths_ft:
                cand = BoardSpec(size.nominal_size, float(length_ft), material, 1)
                # Test what this single board absorbs from rem_pieces
                single_pack = _pack_group_best(
                    nominal_thickness=nominal_thickness,
                    material=material,
                    pieces=rem_pieces,
                    board_specs=[cand],
                    min_end_waste_in=min_end_waste_in,
                    kerf_in=kerf_in,
                )
                absorbed_area = single_pack.total_used_area_sq_in
                if absorbed_area <= EPS:
                    continue

                board_area = size.actual_width_in * length_ft * 12.0
                utilization = absorbed_area / board_area
                finishes_all = single_pack.sufficient
                # If this board finishes everything remaining, pick the smallest board area that finishes!
                # Otherwise prefer highest utilization, with slight preference for reusing existing widths.
                sku_penalty = 0.0 if size.nominal_size in existing_sizes else 0.03
                if finishes_all:
                    score = (0, round(board_area, 2), -round(utilization, 4), sku_penalty)
                else:
                    score = (1, -round(utilization - sku_penalty, 4), -round(absorbed_area, 2), board_area)

                if best_candidate is None or score < best_candidate[0]:
                    best_candidate = (score, cand)

        if best_candidate is None:
            return None

        chosen.append(best_candidate[1])

    return None


def suggest_boards(
    parts: list[PartSpec],
    min_board_length_ft: int = 10,
    max_board_length_ft: int = 14,
    min_end_waste_in: float = 2.0,
    kerf_in: float = 0.125,
) -> list[BoardSpec]:
    """Suggest an optimal low-waste dimensional board shopping list within [min_len_ft, max_len_ft]."""
    pieces = _expand_pieces(parts)
    if not pieces:
        return []

    lengths_ft = _candidate_lengths(min_board_length_ft, max_board_length_ft)

    pieces_by_group: dict[tuple[str, str], list[_PieceUnit]] = defaultdict(list)
    for p in pieces:
        pieces_by_group[(p.nominal_thickness, p.material)].append(p)

    final_boards: list[BoardSpec] = []

    for (thickness, material), g_pieces in sorted(pieces_by_group.items()):
        catalog_sizes = sizes_for_thickness(thickness)
        solid_pieces = [p for p in g_pieces if not p.can_glue_up]
        max_solid_w = max((p.width_in for p in solid_pieces), default=0.0)

        candidate_size_sets: list[list[LumberSize]] = []

        # 1) Single-width strategies (cleanest lumberyard lists, e.g., all 1x6 or all 1x8)
        for s in catalog_sizes:
            if s.actual_width_in + EPS >= max_solid_w:
                candidate_size_sets.append([s])

        # 2) Tight-fit solid widths + a panel width choice (or all common widths 4"..12")
        solid_tight_sizes: list[LumberSize] = []
        for sp in solid_pieces:
            match = next((s for s in catalog_sizes if s.actual_width_in + EPS >= sp.width_in), None)
            if match and match not in solid_tight_sizes:
                solid_tight_sizes.append(match)

        panel_candidates = [s for s in catalog_sizes if s.actual_width_in >= 5.5]
        if any(p.can_glue_up for p in g_pieces):
            for ps in panel_candidates:
                combo = list(dict.fromkeys([*solid_tight_sizes, ps]))
                if combo not in candidate_size_sets:
                    candidate_size_sets.append(combo)
        elif solid_tight_sizes and solid_tight_sizes not in candidate_size_sets:
            candidate_size_sets.append(solid_tight_sizes)

        # 3) Full catalog fallback for this thickness
        if catalog_sizes not in candidate_size_sets:
            candidate_size_sets.append(catalog_sizes)

        best_group_boards: list[BoardSpec] | None = None
        best_group_score: tuple | None = None

        for size_set in candidate_size_sets:
            cart = _greedy_build_group_cart(
                nominal_thickness=thickness,
                material=material,
                pieces=g_pieces,
                allowed_sizes=size_set,
                lengths_ft=lengths_ft,
                min_end_waste_in=min_end_waste_in,
                kerf_in=kerf_in,
            )
            if cart is None:
                continue

            check = _pack_group_best(
                nominal_thickness=thickness,
                material=material,
                pieces=g_pieces,
                board_specs=cart,
                min_end_waste_in=min_end_waste_in,
                kerf_in=kerf_in,
            )
            if not check.sufficient:
                continue

            # Strip any unused boards after final global pack
            pruned = _coalesce_boards(
                [
                    BoardSpec(b.lumber.nominal_size, b.length_ft, material, 1)
                    for b in check.boards
                    if not b.unused
                ]
            )
            total_area = sum(
                get_lumber_size(b.nominal_size).actual_width_in * b.length_ft * 12.0 * b.qty
                for b in pruned
            )
            distinct_skus = len({(b.nominal_size, b.length_ft) for b in pruned})
            total_board_count = sum(b.qty for b in pruned)
            # Minimize total purchased wood area, with a small 1.5% nudge toward simpler shopping lists
            effective_cost = total_area * (1.0 + 0.015 * max(0, distinct_skus - 1))
            score = (round(effective_cost, 2), total_board_count, distinct_skus)

            if best_group_boards is None or score < best_group_score:  # type: ignore[operator]
                best_group_boards = pruned
                best_group_score = score

        if best_group_boards:
            final_boards.extend(best_group_boards)

    return _coalesce_boards(final_boards)
