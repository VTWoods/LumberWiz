export interface Settings {
  default_min_board_ft: number;
  default_max_board_ft: number;
  default_min_end_waste_in: number;
  default_kerf_in: number;
}

export interface LumberSizeOption {
  nominal_size: string;
  nominal_thickness: string;
  actual_thickness_in: number;
  actual_width_in: number;
}

export interface Part {
  id: number;
  plan_id: number;
  name: string;
  group_name: string;
  nominal_thickness: string;
  material: string;
  width_in: number;
  length_in: number;
  qty: number;
  can_glue_up: boolean;
  notes: string;
  is_cut: boolean;
  sort_order: number;
}

export interface PartInput {
  name: string;
  group_name: string;
  nominal_thickness: string;
  material: string;
  width_in: number;
  length_in: number;
  qty: number;
  can_glue_up: boolean;
  notes: string;
  is_cut?: boolean;
}

export interface Step {
  id: number;
  plan_id: number;
  step_number: number;
  title: string;
  summary_md: string;
  diagram_svg: string | null;
  image_url: string | null;
  is_done: boolean;
}

export interface BoardItem {
  id: number;
  plan_id: number;
  list_kind: "suggested" | "cart";
  nominal_size: string;
  nominal_thickness: string;
  actual_width_in: number;
  actual_thickness_in: number;
  length_ft: number;
  material: string;
  qty: number;
  in_cart: boolean;
  sort_order: number;
}

export interface BoardItemInput {
  nominal_size: string;
  length_ft: number;
  material: string;
  qty: number;
  in_cart: boolean;
}

export interface PlacedCut {
  part_id: number | null;
  part_name: string;
  group_name: string;
  piece_index: number;
  piece_total: number;
  strip_index: number | null;
  strip_total: number | null;
  x_in: number;
  y_in: number;
  length_in: number;
  width_in: number;
  is_ripped: boolean;
  is_glue_up_strip: boolean;
}

export interface BoardLayout {
  board_number: number;
  nominal_size: string;
  nominal_thickness: string;
  material: string;
  length_ft: number;
  length_in: number;
  actual_width_in: number;
  usable_length_in: number;
  used_length_in: number;
  end_waste_in: number;
  end_waste_pct: number;
  area_waste_pct: number;
  meets_end_waste_rule: boolean;
  unused: boolean;
  cuts: PlacedCut[];
}

export interface UnplacedPart {
  part_id: number | null;
  part_name: string;
  nominal_thickness: string;
  material: string;
  piece_index: number;
  width_in: number;
  length_in: number;
  can_glue_up: boolean;
  reason: string;
}

export interface GroupSummary {
  nominal_thickness: string;
  material: string;
  boards_total: number;
  boards_used: number;
  boards_unused: number;
  total_linear_ft: number;
  total_board_area_sq_in: number;
  total_used_area_sq_in: number;
  area_waste_pct: number;
  sufficient: boolean;
}

export interface VerificationResult {
  sufficient: boolean;
  total_parts_required: number;
  total_parts_placed: number;
  total_boards: number;
  used_boards: number;
  unused_boards: number;
  total_linear_ft: number;
  overall_area_waste_pct: number;
  min_end_waste_in: number;
  kerf_in: number;
  all_boards_meet_end_waste: boolean;
  boards: BoardLayout[];
  unplaced_parts: UnplacedPart[];
  groups: GroupSummary[];
}

export interface PlanSummary {
  id: number;
  title: string;
  description: string;
  part_count: number;
  parts_cut_count: number;
  step_count: number;
  steps_done_count: number;
  cart_board_count: number;
  cart_sufficient: boolean;
  updated_at: string;
}

export interface PlanDetail {
  id: number;
  title: string;
  description: string;
  source_notes: string;
  min_board_length_ft: number;
  max_board_length_ft: number;
  min_end_waste_in: number;
  kerf_in: number;
  created_at: string;
  updated_at: string;
  parts: Part[];
  steps: Step[];
  suggested_boards: BoardItem[];
  cart_boards: BoardItem[];
  verification: VerificationResult;
}
