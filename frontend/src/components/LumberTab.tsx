import {
  AlertTriangle,
  CheckCircle2,
  Circle,
  Minus,
  Plus,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { BoardItemInput, LumberSizeOption, PlanDetail } from "../types";
import { BoardCutDiagram } from "./BoardCutDiagram";

interface Props {
  plan: PlanDetail;
  catalog: LumberSizeOption[];
  busy: boolean;
  onSaveCart: (boards: BoardItemInput[]) => Promise<void>;
  onResetCart: () => Promise<void>;
  onRegenerateSuggested: () => Promise<void>;
}

const LENGTH_OPTIONS = [8, 10, 12, 14, 16];

export function LumberTab({
  plan,
  catalog,
  busy,
  onSaveCart,
  onResetCart,
  onRegenerateSuggested,
}: Props) {
  const [draft, setDraft] = useState<BoardItemInput[]>([]);
  const [dirty, setDirty] = useState(false);
  const [activeGroupFilter, setActiveGroupFilter] = useState<string>("ALL");

  useEffect(() => {
    setDraft(
      plan.cart_boards.map((b) => ({
        nominal_size: b.nominal_size,
        length_ft: b.length_ft,
        material: b.material,
        qty: b.qty,
        in_cart: b.in_cart,
      }))
    );
    setDirty(false);
  }, [plan.id, plan.cart_boards]);

  const knownMaterials = useMemo(() => {
    const set = new Set<string>(["General"]);
    plan.parts.forEach((p) => set.add(p.material));
    plan.cart_boards.forEach((b) => set.add(b.material));
    draft.forEach((b) => {
      if (b.material.trim()) set.add(b.material.trim());
    });
    return Array.from(set);
  }, [plan.parts, plan.cart_boards, draft]);

  const catalogByThickness = useMemo(() => {
    const groups = new Map<string, LumberSizeOption[]>();
    for (const item of catalog) {
      const list = groups.get(item.nominal_thickness) ?? [];
      list.push(item);
      groups.set(item.nominal_thickness, list);
    }
    return Array.from(groups.entries());
  }, [catalog]);

  const updateRow = (index: number, patch: Partial<BoardItemInput>) => {
    setDraft((prev) => prev.map((row, idx) => (idx === index ? { ...row, ...patch } : row)));
    setDirty(true);
  };

  const removeRow = (index: number) => {
    setDraft((prev) => prev.filter((_, idx) => idx !== index));
    setDirty(true);
  };

  const addRow = () => {
    const fallbackMaterial = plan.parts[0]?.material || "General";
    const fallbackThickness = plan.parts[0]?.nominal_thickness || "1x";
    const fallbackSize = fallbackThickness === "2x" ? "2x4" : "1x6";
    setDraft((prev) => [
      ...prev,
      {
        nominal_size: fallbackSize,
        length_ft: Math.max(plan.min_board_length_ft, 10),
        material: fallbackMaterial,
        qty: 1,
        in_cart: false,
      },
    ]);
    setDirty(true);
  };

  const handleRecalculate = async () => {
    await onSaveCart(draft);
    setDirty(false);
  };

  const ver = plan.verification;
  const filteredBoards =
    activeGroupFilter === "ALL"
      ? ver.boards
      : ver.boards.filter((b) => `${b.nominal_thickness}::${b.material}` === activeGroupFilter);

  const inCartCount = draft.reduce((sum, b) => sum + (b.in_cart ? b.qty : 0), 0);
  const totalDraftCount = draft.reduce((sum, b) => sum + b.qty, 0);

  return (
    <div className="space-y-5 pb-12">
      {/* Unmistakable PASS / FAIL Coverage Verdict */}
      <section
        className={`rounded-2xl border p-4 shadow-xs sm:p-5 ${
          ver.sufficient
            ? "border-emerald-300 bg-emerald-50/90 text-emerald-950"
            : "border-red-300 bg-red-50/90 text-red-950"
        }`}
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            {ver.sufficient ? (
              <CheckCircle2 className="mt-0.5 h-7 w-7 shrink-0 text-emerald-600" />
            ) : (
              <AlertTriangle className="mt-0.5 h-7 w-7 shrink-0 text-red-600" />
            )}
            <div>
              <h2 className="text-lg font-extrabold tracking-tight">
                {ver.sufficient ? "Enough Lumber — Good to Buy!" : "Not Enough Lumber Yet"}
              </h2>
              <p className="mt-0.5 text-xs font-medium opacity-90 sm:text-sm">
                {ver.sufficient
                  ? `All ${ver.total_parts_required} part pieces covered across ${ver.used_boards} board${
                      ver.used_boards === 1 ? "" : "s"
                    }${ver.unused_boards > 0 ? ` (${ver.unused_boards} extra unused)` : ""}, with ≥ ${
                      ver.min_end_waste_in
                    }" end waste on every board.`
                  : `${ver.total_parts_placed} of ${ver.total_parts_required} part pieces placed. Adjust board sizes, lengths, or quantities below and tap Recalculate.`}
              </p>
            </div>
          </div>

          {dirty && (
            <button
              type="button"
              disabled={busy}
              onClick={handleRecalculate}
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-700 px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-amber-800"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />
              Recalculate Now
            </button>
          )}
        </div>

        {/* Summary KPI Strip */}
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
          <div className="rounded-xl bg-white/80 p-2.5">
            <div className="text-[11px] font-semibold uppercase opacity-70">Boards</div>
            <div className="mt-0.5 text-base font-bold tabular-nums">
              {ver.total_boards} <span className="text-xs font-normal opacity-75">({ver.used_boards} used)</span>
            </div>
          </div>
          <div className="rounded-xl bg-white/80 p-2.5">
            <div className="text-[11px] font-semibold uppercase opacity-70">Total Length</div>
            <div className="mt-0.5 text-base font-bold tabular-nums">{ver.total_linear_ft} ft</div>
          </div>
          <div className="rounded-xl bg-white/80 p-2.5">
            <div className="text-[11px] font-semibold uppercase opacity-70">Overall Waste</div>
            <div className="mt-0.5 text-base font-bold tabular-nums">{ver.overall_area_waste_pct}%</div>
          </div>
          <div className="rounded-xl bg-white/80 p-2.5">
            <div className="text-[11px] font-semibold uppercase opacity-70">Min End Margin</div>
            <div className="mt-0.5 text-base font-bold tabular-nums">
              ≥ {ver.min_end_waste_in}&quot; {ver.all_boards_meet_end_waste ? "✓" : "!"}
            </div>
          </div>
        </div>

        {/* Missing / Unplaced Parts List */}
        {ver.unplaced_parts.length > 0 && (
          <div className="mt-3 rounded-xl border border-red-200 bg-white p-3">
            <div className="mb-1.5 text-xs font-bold uppercase tracking-wide text-red-700">
              Uncovered Parts / Missing Strips ({ver.unplaced_parts.length})
            </div>
            <ul className="space-y-1.5 text-xs text-stone-800">
              {ver.unplaced_parts.map((u, idx) => (
                <li key={`${u.part_name}-${u.piece_index}-${idx}`} className="flex flex-wrap items-baseline gap-1.5">
                  <span className="font-bold text-red-800">
                    {u.part_name}
                    {u.can_glue_up ? " (panel strip)" : ""}
                  </span>
                  <span className="rounded bg-stone-100 px-1.5 py-0.5 font-semibold tabular-nums">
                    {u.nominal_thickness} {u.material} · {u.width_in}&quot; × {u.length_in}&quot;
                  </span>
                  <span className="text-stone-600">— {u.reason}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      {/* Lumberyard Cart Editor */}
      <section className="rounded-2xl border border-stone-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-stone-900">Your Lumberyard Cart</h3>
            <p className="text-xs text-stone-500">
              Swap board widths, lengths, or quantities to match what&apos;s on the rack, then tap{" "}
              <span className="font-semibold text-stone-700">Recalculate</span>.{" "}
              {totalDraftCount > 0 && (
                <span className="tabular-nums font-medium text-amber-800">
                  ({inCartCount}/{totalDraftCount} grabbed)
                </span>
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              disabled={busy}
              onClick={addRow}
              className="inline-flex items-center gap-1 rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Board
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={handleRecalculate}
              className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold text-white shadow-xs transition-colors disabled:opacity-50 ${
                dirty ? "bg-amber-700 hover:bg-amber-800 ring-2 ring-amber-300" : "bg-stone-900 hover:bg-stone-800"
              }`}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />
              {dirty ? "Recalculate & Verify*" : "Recalculate"}
            </button>
          </div>
        </div>

        <datalist id="lumberwiz-materials">
          {knownMaterials.map((m) => (
            <option key={m} value={m} />
          ))}
        </datalist>

        <div className="mt-4 space-y-2.5">
          {draft.length === 0 ? (
            <div className="rounded-xl border border-dashed border-stone-300 p-5 text-center text-sm text-stone-500">
              No boards in your cart. Tap <strong>Add Board</strong> or <strong>Re-suggest Optimal</strong>.
            </div>
          ) : (
            draft.map((row, idx) => (
              <div
                key={idx}
                className={`flex flex-wrap items-center gap-2 rounded-xl border p-2.5 transition-colors sm:flex-nowrap ${
                  row.in_cart ? "border-emerald-200 bg-emerald-50/40" : "border-stone-200 bg-stone-50/60"
                }`}
              >
                {/* In-cart check toggle */}
                <button
                  type="button"
                  onClick={() => updateRow(idx, { in_cart: !row.in_cart })}
                  className="shrink-0 p-1 text-stone-400 hover:text-emerald-600"
                  title="Mark boards loaded onto cart"
                  aria-label="Toggle board in cart"
                >
                  {row.in_cart ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  ) : (
                    <Circle className="h-5 w-5" />
                  )}
                </button>

                {/* Nominal Size Picker */}
                <select
                  value={row.nominal_size}
                  onChange={(e) => updateRow(idx, { nominal_size: e.target.value })}
                  className="min-w-[106px] rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-sm font-semibold text-stone-900 focus:border-amber-600 focus:outline-none"
                  aria-label="Board nominal size"
                >
                  {catalogByThickness.map(([thickness, items]) => (
                    <optgroup key={thickness} label={`${thickness} boards`}>
                      {items.map((opt) => (
                        <option key={opt.nominal_size} value={opt.nominal_size}>
                          {opt.nominal_size} ({opt.actual_width_in}&quot;)
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>

                {/* Board Length Picker */}
                <select
                  value={row.length_ft}
                  onChange={(e) => updateRow(idx, { length_ft: parseFloat(e.target.value) })}
                  className="min-w-[74px] rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-sm font-semibold text-stone-900 tabular-nums focus:border-amber-600 focus:outline-none"
                  aria-label="Board length in feet"
                >
                  {Array.from(new Set([...LENGTH_OPTIONS, row.length_ft]))
                    .sort((a, b) => a - b)
                    .map((ft) => (
                      <option key={ft} value={ft}>
                        {ft}&apos; ({ft * 12}&quot;)
                      </option>
                    ))}
                </select>

                {/* Material input */}
                <input
                  list="lumberwiz-materials"
                  value={row.material}
                  onChange={(e) => updateRow(idx, { material: e.target.value })}
                  placeholder="Material"
                  className="min-w-[96px] flex-1 rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-sm text-stone-800 focus:border-amber-600 focus:outline-none"
                  aria-label="Material or wood species"
                />

                {/* Touch-friendly Qty Stepper */}
                <div className="flex items-center rounded-lg border border-stone-300 bg-white">
                  <button
                    type="button"
                    onClick={() => updateRow(idx, { qty: Math.max(1, row.qty - 1) })}
                    className="px-2.5 py-2 text-stone-600 hover:bg-stone-100"
                    aria-label="Decrease quantity"
                  >
                    <Minus className="h-3.5 w-3.5" />
                  </button>
                  <span className="min-w-8 text-center text-sm font-bold tabular-nums text-stone-900">
                    {row.qty}
                  </span>
                  <button
                    type="button"
                    onClick={() => updateRow(idx, { qty: Math.min(200, row.qty + 1) })}
                    className="px-2.5 py-2 text-stone-600 hover:bg-stone-100"
                    aria-label="Increase quantity"
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => removeRow(idx)}
                  className="rounded-lg p-2 text-stone-400 hover:bg-red-50 hover:text-red-600"
                  aria-label="Remove board row"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))
          )}
        </div>

        {/* Footer Helpers: Suggested Reference + Reset / Re-suggest */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-stone-100 pt-3">
          <div className="text-xs text-stone-500">
            <span className="font-semibold text-stone-700">Suggested ({plan.min_board_length_ft}&apos;–{plan.max_board_length_ft}&apos;): </span>
            {plan.suggested_boards.length > 0
              ? plan.suggested_boards
                  .map((b) => `${b.qty}× ${b.nominal_size} @ ${b.length_ft}' (${b.material})`)
                  .join(" · ")
              : "None"}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={onResetCart}
              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 px-2.5 py-1.5 text-xs font-semibold text-stone-600 hover:bg-stone-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset to Suggested
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={onRegenerateSuggested}
              className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
              title="Recompute lowest-waste 10'–14' suggested boards from the current parts list"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Auto-Suggest ({plan.min_board_length_ft}&apos;–{plan.max_board_length_ft}&apos;)
            </button>
          </div>
        </div>
      </section>

      {/* Per-Board Cut Diagrams & Waste Breakdown */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-stone-900">Board Cut Diagrams &amp; Waste</h3>
            <p className="text-xs text-stone-500">
              Exact rip/crosscut layout for each board in your cart (hatched = offcut/waste, green dashed line = ≥{" "}
              {ver.min_end_waste_in}&quot; end margin).
            </p>
          </div>

          {ver.groups.length > 1 && (
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => setActiveGroupFilter("ALL")}
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  activeGroupFilter === "ALL"
                    ? "bg-stone-900 text-white"
                    : "bg-stone-200/70 text-stone-700 hover:bg-stone-200"
                }`}
              >
                All ({ver.boards.length})
              </button>
              {ver.groups.map((g) => {
                const key = `${g.nominal_thickness}::${g.material}`;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setActiveGroupFilter(key)}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      activeGroupFilter === key
                        ? "bg-amber-800 text-white"
                        : "bg-stone-200/70 text-stone-700 hover:bg-stone-200"
                    }`}
                  >
                    {g.nominal_thickness} {g.material} ({g.boards_total})
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {filteredBoards.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-6 text-center text-sm text-stone-500">
            Add boards to your cart and tap <strong>Recalculate</strong> to view cut diagrams.
          </div>
        ) : (
          <div className="space-y-3">
            {filteredBoards.map((board) => (
              <BoardCutDiagram
                key={board.board_number}
                board={board}
                minEndWasteIn={ver.min_end_waste_in}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
