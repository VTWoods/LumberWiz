import { CheckCircle2, AlertTriangle, Scissors } from "lucide-react";
import type { BoardLayout, PlacedCut } from "../types";

const GROUP_PALETTE = [
  { fill: "#fef3c7", stroke: "#b45309", text: "#78350f" }, // amber
  { fill: "#dbeafe", stroke: "#1d4ed8", text: "#1e3a8a" }, // blue
  { fill: "#dcfce7", stroke: "#15803d", text: "#14532d" }, // emerald
  { fill: "#fce7f3", stroke: "#be185d", text: "#831843" }, // pink
  { fill: "#ede9fe", stroke: "#6d28d9", text: "#4c1d95" }, // violet
  { fill: "#ffedd5", stroke: "#c2410c", text: "#7c2d12" }, // orange
];

function colorForGroup(group: string) {
  let hash = 0;
  for (let i = 0; i < group.length; i++) {
    hash = (hash * 31 + group.charCodeAt(i)) | 0;
  }
  return GROUP_PALETTE[Math.abs(hash) % GROUP_PALETTE.length];
}

function fmtIn(n: number): string {
  const rounded = Math.round(n * 100) / 100;
  return `${rounded}"`;
}

function cutLabel(cut: PlacedCut): string {
  const base = cut.piece_total > 1 ? `${cut.part_name} #${cut.piece_index}` : cut.part_name;
  if (cut.is_glue_up_strip && cut.strip_index) {
    return `${base} (${cut.strip_index}/${cut.strip_total ?? "?"})`;
  }
  return base;
}

interface Props {
  board: BoardLayout;
  minEndWasteIn: number;
}

export function BoardCutDiagram({ board, minEndWasteIn }: Props) {
  const svgW = 800;
  const padX = 16;
  const padTop = 20;
  const padBottom = 28;
  const drawW = svgW - padX * 2;
  // Proportional height clamped cleanly so narrow 1x4 and wide 1x12 both read well
  const drawH = Math.max(66, Math.min(136, Math.round(board.actual_width_in * 11.5)));
  const svgH = padTop + drawH + padBottom;

  const scaleX = drawW / Math.max(board.length_in, 1);
  const scaleY = drawH / Math.max(board.actual_width_in, 1);

  const usableX = padX + board.usable_length_in * scaleX;
  const usedX = padX + board.used_length_in * scaleX;
  const boardEndX = padX + drawW;

  const hatchId = `waste-hatch-${board.board_number}`;

  return (
    <div
      className={`rounded-2xl border bg-white p-3.5 shadow-xs ${
        board.unused ? "border-dashed border-stone-300 opacity-85" : "border-stone-200"
      }`}
    >
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-md bg-amber-900 px-1.5 text-xs font-bold text-amber-50 tabular-nums">
            #{board.board_number}
          </span>
          <span className="text-sm font-bold text-stone-900">
            {board.nominal_size} × {board.length_ft}&apos;
          </span>
          <span className="rounded-full bg-stone-100 px-2 py-0.5 text-xs font-medium text-stone-600">
            {board.material}
          </span>
          <span className="text-xs text-stone-500 tabular-nums">
            ({fmtIn(board.actual_width_in)} × {fmtIn(board.length_in)})
          </span>
          {board.unused && (
            <span className="rounded-full bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800">
              Extra / Unused
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs tabular-nums">
          {!board.unused && (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-semibold ${
                board.meets_end_waste_rule
                  ? "bg-emerald-50 text-emerald-800"
                  : "bg-red-50 text-red-700"
              }`}
            >
              {board.meets_end_waste_rule ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : (
                <AlertTriangle className="h-3.5 w-3.5" />
              )}
              End waste: {fmtIn(board.end_waste_in)}
            </span>
          )}
          <span className="rounded-full bg-stone-100 px-2 py-0.5 font-semibold text-stone-700">
            Total waste: {board.area_waste_pct}%
          </span>
        </div>
      </div>

      {/* 2D Scale Board Diagram */}
      <div className="overflow-x-auto rounded-xl border border-stone-200 bg-stone-50/70 p-1.5">
        <svg
          viewBox={`0 0 ${svgW} ${svgH}`}
          className="h-auto w-full min-w-[520px]"
          role="img"
          aria-label={`Cut diagram for board ${board.board_number}: ${board.nominal_size} by ${board.length_ft} feet`}
        >
          <defs>
            <pattern id={hatchId} width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="8" height="8" fill="#f5f5f4" />
              <line x1="0" y1="0" x2="0" y2="8" stroke="#d6d3d1" strokeWidth="2.5" />
            </pattern>
          </defs>

          {/* Board outer outline filled with hatched waste/offcut pattern */}
          <rect
            x={padX}
            y={padTop}
            width={drawW}
            height={drawH}
            rx={3}
            fill={`url(#${hatchId})`}
            stroke="#78716c"
            strokeWidth={1.5}
          />

          {/* Placed cuts */}
          {board.cuts.map((cut, idx) => {
            const x = padX + cut.x_in * scaleX;
            const y = padTop + cut.y_in * scaleY;
            const w = Math.max(2, cut.length_in * scaleX);
            const h = Math.max(8, cut.width_in * scaleY);
            const colors = colorForGroup(cut.group_name);
            const label = cutLabel(cut);
            const dims = `${fmtIn(cut.length_in)} × ${fmtIn(cut.width_in)}`;
            const showFullText = w >= 66 && h >= 28;
            const showShortText = !showFullText && w >= 34 && h >= 18;

            return (
              <g key={`${cut.part_name}-${cut.piece_index}-${idx}`}>
                <rect
                  x={x}
                  y={y}
                  width={w}
                  height={h}
                  rx={2}
                  fill={colors.fill}
                  stroke={colors.stroke}
                  strokeWidth={1.5}
                />
                {showFullText && (
                  <>
                    <text
                      x={x + w / 2}
                      y={y + h / 2 - 4}
                      textAnchor="middle"
                      fontSize="11"
                      fontWeight="700"
                      fill={colors.text}
                    >
                      {label.length > Math.floor(w / 6.5) ? `${label.slice(0, Math.max(4, Math.floor(w / 6.5) - 1))}…` : label}
                    </text>
                    <text
                      x={x + w / 2}
                      y={y + h / 2 + 10}
                      textAnchor="middle"
                      fontSize="10"
                      fontWeight="500"
                      fill={colors.text}
                    >
                      {dims}
                    </text>
                  </>
                )}
                {showShortText && (
                  <text
                    x={x + w / 2}
                    y={y + h / 2 + 4}
                    textAnchor="middle"
                    fontSize="9.5"
                    fontWeight="700"
                    fill={colors.text}
                  >
                    {fmtIn(cut.length_in)}
                  </text>
                )}
              </g>
            );
          })}

          {/* Highlighted mandatory end-waste zone marker */}
          {!board.unused && (
            <>
              <line
                x1={usableX}
                y1={padTop - 4}
                x2={usableX}
                y2={padTop + drawH + 4}
                stroke="#059669"
                strokeWidth={1.5}
                strokeDasharray="4 3"
              />
              {boardEndX - usedX >= 20 && (
                <text
                  x={(usedX + boardEndX) / 2}
                  y={padTop - 6}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="700"
                  fill="#57534e"
                >
                  {fmtIn(board.end_waste_in)} waste
                </text>
              )}
            </>
          )}

          {/* Ruler ticks every 2 feet */}
          {Array.from({ length: Math.floor(board.length_ft / 2) + 1 }, (_, i) => i * 2).map((ft) => {
            const tx = padX + ft * 12 * scaleX;
            return (
              <g key={ft}>
                <line
                  x1={tx}
                  y1={padTop + drawH}
                  x2={tx}
                  y2={padTop + drawH + 5}
                  stroke="#a8a29e"
                  strokeWidth={1}
                />
                <text
                  x={tx}
                  y={padTop + drawH + 17}
                  textAnchor={ft === 0 ? "start" : ft * 12 >= board.length_in - 1 ? "end" : "middle"}
                  fontSize="10"
                  fill="#78716c"
                >
                  {ft}&apos;
                </text>
              </g>
            );
          })}

          {/* Min end-waste label at bottom right */}
          <text
            x={boardEndX}
            y={padTop - 6}
            textAnchor="end"
            fontSize="9.5"
            fill="#047857"
          >
            {board.unused ? "Unused board" : `Min end margin: ${fmtIn(minEndWasteIn)}`}
          </text>
        </svg>
      </div>

      {/* Compact cut table under diagram for quick shop reading */}
      {board.cuts.length > 0 && (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {board.cuts.map((cut, idx) => (
            <span
              key={`${cut.part_name}-${cut.piece_index}-${idx}`}
              className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-stone-50 px-2 py-1 text-xs text-stone-700 tabular-nums"
            >
              <span className="font-semibold text-stone-900">{cutLabel(cut)}</span>
              <span>
                {fmtIn(cut.length_in)} × {fmtIn(cut.width_in)}
              </span>
              {cut.is_ripped && (
                <span
                  className="inline-flex items-center gap-0.5 rounded bg-amber-100 px-1 py-0.2 text-[10px] font-semibold text-amber-900"
                  title="Requires lengthwise rip cut"
                >
                  <Scissors className="h-2.5 w-2.5" />
                  rip
                </span>
              )}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
