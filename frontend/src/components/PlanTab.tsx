import {
  CheckCircle2,
  Circle,
  Edit3,
  ImagePlus,
  Layers,
  Maximize2,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { useMemo, useRef, useState } from "react";
import type { Part, PartInput, PlanDetail, Step } from "../types";
import { DiagramLightbox } from "./DiagramLightbox";

interface Props {
  plan: PlanDetail;
  busy: boolean;
  onAddPart: (payload: PartInput) => Promise<void>;
  onUpdatePart: (partId: number, payload: Partial<PartInput> & { is_cut?: boolean }) => Promise<void>;
  onDeletePart: (partId: number) => Promise<void>;
  onToggleStep: (step: Step) => Promise<void>;
  onUploadStepImage: (stepId: number, file: File) => Promise<void>;
  onDeleteStepImage: (stepId: number) => Promise<void>;
}

const EMPTY_PART: PartInput = {
  name: "",
  group_name: "Carcass",
  nominal_thickness: "1x",
  material: "General",
  width_in: 5.5,
  length_in: 24,
  qty: 1,
  can_glue_up: false,
  notes: "",
};

function fmtIn(n: number): string {
  return `${Math.round(n * 100) / 100}"`;
}

export function PlanTab({
  plan,
  busy,
  onAddPart,
  onUpdatePart,
  onDeletePart,
  onToggleStep,
  onUploadStepImage,
  onDeleteStepImage,
}: Props) {
  const [editingPart, setEditingPart] = useState<{ id: number | null; form: PartInput } | null>(null);
  const [lightbox, setLightbox] = useState<{ title: string; svg?: string | null; imageUrl?: string | null } | null>(
    null
  );
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [uploadStepId, setUploadStepId] = useState<number | null>(null);

  const groupedParts = useMemo(() => {
    const map = new Map<string, Part[]>();
    for (const p of plan.parts) {
      const key = p.group_name || "General";
      const list = map.get(key) ?? [];
      list.push(p);
      map.set(key, list);
    }
    return Array.from(map.entries());
  }, [plan.parts]);

  const totalPartsQty = plan.parts.reduce((acc, p) => acc + p.qty, 0);
  const cutPartsQty = plan.parts.reduce((acc, p) => acc + (p.is_cut ? p.qty : 0), 0);
  const stepsDone = plan.steps.filter((s) => s.is_done).length;

  const openAddPart = () => {
    const defaultMaterial = plan.parts[0]?.material || "General";
    const defaultGroup = plan.parts[0]?.group_name || "General";
    setEditingPart({
      id: null,
      form: { ...EMPTY_PART, material: defaultMaterial, group_name: defaultGroup },
    });
  };

  const openEditPart = (part: Part) => {
    setEditingPart({
      id: part.id,
      form: {
        name: part.name,
        group_name: part.group_name,
        nominal_thickness: part.nominal_thickness,
        material: part.material,
        width_in: part.width_in,
        length_in: part.length_in,
        qty: part.qty,
        can_glue_up: part.can_glue_up,
        notes: part.notes,
      },
    });
  };

  const submitPartForm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingPart) return;
    if (editingPart.id === null) {
      await onAddPart(editingPart.form);
    } else {
      await onUpdatePart(editingPart.id, editingPart.form);
    }
    setEditingPart(null);
  };

  const triggerUploadForStep = (stepId: number) => {
    setUploadStepId(stepId);
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || uploadStepId === null) return;
    await onUploadStepImage(uploadStepId, file);
    setUploadStepId(null);
  };

  return (
    <div className="space-y-6 pb-10">
      <input
        ref={fileInputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp,image/gif"
        className="hidden"
        onChange={handleFileChange}
      />

      {/* Plan Overview & Progress */}
      <section className="rounded-2xl border border-stone-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <h2 className="text-xl font-bold tracking-tight text-stone-900">{plan.title}</h2>
            {plan.description && (
              <p className="mt-1 text-sm leading-relaxed text-stone-600">{plan.description}</p>
            )}
            {plan.source_notes && (
              <p className="mt-2 rounded-lg bg-stone-50 px-3 py-1.5 text-xs text-stone-500">
                <span className="font-semibold text-stone-600">Source notes:</span> {plan.source_notes}
              </p>
            )}
          </div>
          <div className="flex flex-wrap gap-2 text-xs font-medium text-stone-600 tabular-nums">
            <span className="rounded-full bg-amber-50 px-2.5 py-1 text-amber-900">
              Boards: {plan.min_board_length_ft}&apos;–{plan.max_board_length_ft}&apos;
            </span>
            <span className="rounded-full bg-stone-100 px-2.5 py-1">
              Min end waste: {fmtIn(plan.min_end_waste_in)}
            </span>
            <span className="rounded-full bg-stone-100 px-2.5 py-1">
              Kerf: {fmtIn(plan.kerf_in)}
            </span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-stone-50 p-3">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600">
              <span>Parts Cut</span>
              <span className="tabular-nums text-stone-900">
                {cutPartsQty} / {totalPartsQty}
              </span>
            </div>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-stone-200">
              <div
                className="h-full rounded-full bg-amber-600 transition-all"
                style={{ width: `${totalPartsQty > 0 ? Math.round((cutPartsQty / totalPartsQty) * 100) : 0}%` }}
              />
            </div>
          </div>

          <div className="rounded-xl bg-stone-50 p-3">
            <div className="flex items-center justify-between text-xs font-semibold text-stone-600">
              <span>Steps Done</span>
              <span className="tabular-nums text-stone-900">
                {stepsDone} / {plan.steps.length}
              </span>
            </div>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-stone-200">
              <div
                className="h-full rounded-full bg-emerald-600 transition-all"
                style={{
                  width: `${plan.steps.length > 0 ? Math.round((stepsDone / plan.steps.length) * 100) : 0}%`,
                }}
              />
            </div>
          </div>
        </div>
      </section>

      {/* Parts List */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-stone-900">Parts List</h3>
            <p className="text-xs text-stone-500">
              Dimensions shown as Width (across grain) × Length (along grain).
            </p>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={openAddPart}
            className="inline-flex items-center gap-1.5 rounded-xl bg-amber-800 px-3 py-2 text-xs font-semibold text-white shadow-xs hover:bg-amber-900 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Part
          </button>
        </div>

        {plan.parts.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-6 text-center text-sm text-stone-500">
            No parts in this plan yet. Add a part or update the plan from Antigravity.
          </div>
        ) : (
          <div className="space-y-3">
            {groupedParts.map(([groupName, parts]) => (
              <div key={groupName} className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-xs">
                <div className="border-b border-stone-100 bg-stone-50/80 px-4 py-2 text-xs font-bold tracking-wide text-stone-600 uppercase">
                  {groupName}
                </div>
                <ul className="divide-y divide-stone-100">
                  {parts.map((part) => (
                    <li
                      key={part.id}
                      className={`flex items-start gap-3 px-3.5 py-3 transition-colors sm:px-4 ${
                        part.is_cut ? "bg-stone-50/60" : ""
                      }`}
                    >
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => onUpdatePart(part.id, { is_cut: !part.is_cut })}
                        className="mt-0.5 shrink-0 text-stone-400 hover:text-amber-700"
                        aria-label={part.is_cut ? `Mark ${part.name} not cut` : `Mark ${part.name} cut`}
                      >
                        {part.is_cut ? (
                          <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                        ) : (
                          <Circle className="h-5 w-5" />
                        )}
                      </button>

                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`text-sm font-semibold ${
                              part.is_cut ? "text-stone-400 line-through" : "text-stone-900"
                            }`}
                          >
                            {part.name}
                          </span>
                          <span className="rounded-md bg-amber-100 px-1.5 py-0.5 text-xs font-bold text-amber-900 tabular-nums">
                            ×{part.qty}
                          </span>
                          <span className="rounded-md bg-stone-100 px-1.5 py-0.5 text-xs font-semibold text-stone-700">
                            {part.nominal_thickness} · {part.material}
                          </span>
                          {part.can_glue_up && (
                            <span className="inline-flex items-center gap-0.5 rounded-md bg-sky-50 px-1.5 py-0.5 text-xs font-semibold text-sky-800">
                              <Layers className="h-3 w-3" />
                              Glue-up
                            </span>
                          )}
                        </div>
                        <div className="mt-1 text-xs font-medium text-stone-600 tabular-nums">
                          {fmtIn(part.width_in)} wide × {fmtIn(part.length_in)} long
                          {part.notes ? <span className="ml-2 text-stone-500">— {part.notes}</span> : null}
                        </div>
                      </div>

                      <div className="flex shrink-0 items-center gap-1">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => openEditPart(part)}
                          className="rounded-lg p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
                          aria-label={`Edit ${part.name}`}
                        >
                          <Edit3 className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => onDeletePart(part.id)}
                          className="rounded-lg p-1.5 text-stone-400 hover:bg-red-50 hover:text-red-600"
                          aria-label={`Delete ${part.name}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Assembly Steps & Diagrams */}
      <section className="space-y-3">
        <div>
          <h3 className="text-base font-bold text-stone-900">Assembly Steps &amp; Diagrams</h3>
          <p className="text-xs text-stone-500">Tap any assembly diagram to zoom full-screen in the shop.</p>
        </div>

        {plan.steps.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-6 text-center text-sm text-stone-500">
            No assembly steps yet.
          </div>
        ) : (
          <div className="space-y-3">
            {plan.steps.map((step) => (
              <article
                key={step.id}
                className={`rounded-2xl border bg-white p-4 shadow-xs transition-colors ${
                  step.is_done ? "border-emerald-200 bg-emerald-50/20" : "border-stone-200"
                }`}
              >
                <div className="flex items-start gap-3">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => onToggleStep(step)}
                    className="mt-0.5 shrink-0 text-stone-400 hover:text-emerald-600"
                    aria-label={step.is_done ? `Mark step ${step.step_number} incomplete` : `Complete step ${step.step_number}`}
                  >
                    {step.is_done ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                    ) : (
                      <Circle className="h-5 w-5" />
                    )}
                  </button>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4
                        className={`text-sm font-bold sm:text-base ${
                          step.is_done ? "text-stone-500 line-through" : "text-stone-900"
                        }`}
                      >
                        <span className="mr-1.5 inline-flex h-5 min-w-5 items-center justify-center rounded-md bg-stone-900 px-1.5 text-xs font-bold text-white tabular-nums">
                          {step.step_number}
                        </span>
                        {step.title}
                      </h4>

                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => triggerUploadForStep(step.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-stone-200 bg-stone-50 px-2 py-1 text-xs font-medium text-stone-600 hover:bg-stone-100"
                          title="Attach reference photo"
                        >
                          <ImagePlus className="h-3.5 w-3.5" />
                          <span className="hidden sm:inline">{step.image_url ? "Replace Photo" : "Add Photo"}</span>
                        </button>
                        {step.image_url && (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => onDeleteStepImage(step.id)}
                            className="rounded-lg p-1 text-stone-400 hover:bg-red-50 hover:text-red-600"
                            title="Remove attached photo"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    </div>

                    {step.summary_md && (
                      <div className="mt-2 whitespace-pre-line text-sm leading-relaxed text-stone-700">
                        {step.summary_md}
                      </div>
                    )}

                    {/* Inline SVG assembly diagram */}
                    {step.diagram_svg && (
                      <div className="mt-3">
                        <button
                          type="button"
                          onClick={() =>
                            setLightbox({
                              title: `Step ${step.step_number}: ${step.title}`,
                              svg: step.diagram_svg,
                            })
                          }
                          className="group relative block w-full overflow-hidden rounded-xl border border-stone-200 bg-stone-50 p-2.5 text-left hover:border-amber-400"
                        >
                          <div
                            className="svg-diagram-container"
                            dangerouslySetInnerHTML={{ __html: step.diagram_svg }}
                          />
                          <span className="absolute right-2.5 bottom-2.5 inline-flex items-center gap-1 rounded-lg bg-stone-900/75 px-2 py-1 text-[11px] font-semibold text-white backdrop-blur-xs group-hover:bg-amber-800">
                            <Maximize2 className="h-3 w-3" />
                            Zoom
                          </span>
                        </button>
                      </div>
                    )}

                    {/* Optional uploaded reference image */}
                    {step.image_url && (
                      <div className="mt-3">
                        <button
                          type="button"
                          onClick={() =>
                            setLightbox({
                              title: `Step ${step.step_number} Photo: ${step.title}`,
                              imageUrl: step.image_url,
                            })
                          }
                          className="group relative block overflow-hidden rounded-xl border border-stone-200 bg-stone-50"
                        >
                          <img
                            src={step.image_url}
                            alt={`Step ${step.step_number}: ${step.title}`}
                            className="max-h-72 w-auto object-contain"
                          />
                          <span className="absolute right-2 bottom-2 inline-flex items-center gap-1 rounded-lg bg-stone-900/75 px-2 py-1 text-[11px] font-semibold text-white">
                            <Maximize2 className="h-3 w-3" />
                            Zoom
                          </span>
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Add / Edit Part Modal */}
      {editingPart && (
        <div
          className="fixed inset-0 z-40 flex items-end justify-center bg-stone-950/50 p-3 backdrop-blur-xs sm:items-center"
          onClick={() => setEditingPart(null)}
        >
          <form
            onSubmit={submitPartForm}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md rounded-2xl bg-white p-5 shadow-xl"
          >
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-stone-900">
                {editingPart.id === null ? "Add Part" : "Edit Part"}
              </h3>
              <button
                type="button"
                onClick={() => setEditingPart(null)}
                className="rounded-lg p-1 text-stone-400 hover:bg-stone-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 text-sm">
              <div>
                <label className="mb-1 block text-xs font-semibold text-stone-600">Part Name</label>
                <input
                  required
                  value={editingPart.form.name}
                  onChange={(e) =>
                    setEditingPart({ ...editingPart, form: { ...editingPart.form, name: e.target.value } })
                  }
                  placeholder="e.g., Lid Panel, Front Rail"
                  className="w-full rounded-xl border border-stone-300 px-3 py-2 focus:border-amber-600 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Sub-Assembly Group</label>
                  <input
                    value={editingPart.form.group_name}
                    onChange={(e) =>
                      setEditingPart({ ...editingPart, form: { ...editingPart.form, group_name: e.target.value } })
                    }
                    placeholder="Carcass, Lid..."
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 focus:border-amber-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Material / Species</label>
                  <input
                    value={editingPart.form.material}
                    onChange={(e) =>
                      setEditingPart({ ...editingPart, form: { ...editingPart.form, material: e.target.value } })
                    }
                    placeholder="Pine, Cedar, General"
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 focus:border-amber-600 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Thickness</label>
                  <select
                    value={editingPart.form.nominal_thickness}
                    onChange={(e) =>
                      setEditingPart({
                        ...editingPart,
                        form: { ...editingPart.form, nominal_thickness: e.target.value },
                      })
                    }
                    className="w-full rounded-xl border border-stone-300 bg-white px-2.5 py-2 focus:border-amber-600 focus:outline-none"
                  >
                    <option value="1x">1x (3/4&quot;)</option>
                    <option value="2x">2x (1-1/2&quot;)</option>
                    <option value="4x">4x (3-1/2&quot;)</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Width (in)</label>
                  <input
                    type="number"
                    step="0.125"
                    min="0.25"
                    required
                    value={editingPart.form.width_in}
                    onChange={(e) =>
                      setEditingPart({
                        ...editingPart,
                        form: { ...editingPart.form, width_in: parseFloat(e.target.value) || 0 },
                      })
                    }
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Length (in)</label>
                  <input
                    type="number"
                    step="0.125"
                    min="0.5"
                    required
                    value={editingPart.form.length_in}
                    onChange={(e) =>
                      setEditingPart({
                        ...editingPart,
                        form: { ...editingPart.form, length_in: parseFloat(e.target.value) || 0 },
                      })
                    }
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 items-center gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-stone-600">Quantity</label>
                  <input
                    type="number"
                    min="1"
                    max="200"
                    required
                    value={editingPart.form.qty}
                    onChange={(e) =>
                      setEditingPart({
                        ...editingPart,
                        form: { ...editingPart.form, qty: Math.max(1, parseInt(e.target.value, 10) || 1) },
                      })
                    }
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
                  />
                </div>
                <label className="mt-4 flex cursor-pointer items-center gap-2 rounded-xl border border-stone-200 bg-stone-50 px-3 py-2.5">
                  <input
                    type="checkbox"
                    checked={editingPart.form.can_glue_up}
                    onChange={(e) =>
                      setEditingPart({
                        ...editingPart,
                        form: { ...editingPart.form, can_glue_up: e.target.checked },
                      })
                    }
                    className="h-4 w-4 rounded accent-amber-700"
                  />
                  <span className="text-xs font-semibold text-stone-800">Edge-glued panel</span>
                </label>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-stone-600">Notes (optional)</label>
                <input
                  value={editingPart.form.notes}
                  onChange={(e) =>
                    setEditingPart({ ...editingPart, form: { ...editingPart.form, notes: e.target.value } })
                  }
                  placeholder="Bevel, pocket holes, rabbet..."
                  className="w-full rounded-xl border border-stone-300 px-3 py-2 focus:border-amber-600 focus:outline-none"
                />
              </div>
            </div>

            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setEditingPart(null)}
                className="rounded-xl border border-stone-200 px-4 py-2 text-xs font-semibold text-stone-600 hover:bg-stone-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={busy}
                className="rounded-xl bg-amber-800 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-900 disabled:opacity-50"
              >
                {editingPart.id === null ? "Add Part" : "Save Part"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Fullscreen Diagram / Photo Lightbox */}
      {lightbox && (
        <DiagramLightbox
          title={lightbox.title}
          svg={lightbox.svg}
          imageUrl={lightbox.imageUrl}
          onClose={() => setLightbox(null)}
        />
      )}
    </div>
  );
}
