import {
  ClipboardList,
  Hammer,
  Plus,
  Ruler,
  Settings as SettingsIcon,
  Trash2,
  Trees,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { LumberTab } from "./components/LumberTab";
import { PlanTab } from "./components/PlanTab";
import { SettingsModal } from "./components/SettingsModal";
import type {
  BoardItemInput,
  LumberSizeOption,
  PartInput,
  PlanDetail,
  PlanSummary,
  Settings,
  Step,
} from "./types";

type TabId = "plan" | "lumber";

const DEMO_PLAN_PAYLOAD = {
  title: "Pine Blanket Chest (Sample)",
  description:
    "A classic 36\" wide pine blanket chest built from dimensional 1x boards with edge-glued carcass panels, a hinged lid, and 2x2 corner cleats.",
  source_notes: "Built-in sample plan — replace or add your own plans anytime via Antigravity MCP.",
  parts: [
    {
      name: "Front & Back Panels",
      group_name: "Carcass",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 16.0,
      length_in: 36.0,
      qty: 2,
      can_glue_up: true,
      notes: "Edge-glue strips flush and sand smooth",
    },
    {
      name: "End Panels",
      group_name: "Carcass",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 16.0,
      length_in: 16.5,
      qty: 2,
      can_glue_up: true,
      notes: "Pocket-screw inside front & back panels",
    },
    {
      name: "Bottom Panel",
      group_name: "Carcass",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 16.5,
      length_in: 34.5,
      qty: 1,
      can_glue_up: true,
      notes: "Rests on bottom interior cleats",
    },
    {
      name: "Hinged Lid",
      group_name: "Lid",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 19.0,
      length_in: 38.0,
      qty: 1,
      can_glue_up: true,
      notes: "1\" overhang on front and sides",
    },
    {
      name: "Base Trim Front & Back",
      group_name: "Base Trim",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 3.5,
      length_in: 37.5,
      qty: 2,
      can_glue_up: false,
      notes: "Mitered 45° corners",
    },
    {
      name: "Base Trim Sides",
      group_name: "Base Trim",
      nominal_thickness: "1x",
      material: "Pine",
      width_in: 3.5,
      length_in: 19.5,
      qty: 2,
      can_glue_up: false,
      notes: "Mitered 45° corners",
    },
    {
      name: "Interior Corner Cleats",
      group_name: "Frame",
      nominal_thickness: "2x",
      material: "Pine",
      width_in: 1.5,
      length_in: 15.0,
      qty: 4,
      can_glue_up: false,
      notes: "Rip from 2x4 or use 2x2 stock",
    },
  ],
  steps: [
    {
      step_number: 1,
      title: "Glue Up Wide Panels & Lid",
      summary_md:
        "Arrange strips with alternating growth rings for the front, back, sides, bottom, and lid.\nApply wood glue, clamp flat with cauls for 60 minutes, then crosscut panels to final length.",
      diagram_svg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 210">
  <rect width="520" height="210" rx="12" fill="#fafaf9"/>
  <text x="20" y="26" font-size="13" font-weight="700" fill="#44403c">Panel Glue-Up Layout (Front/Back 16" × 36")</text>
  <rect x="40" y="46" width="320" height="36" fill="#fef3c7" stroke="#92400e" stroke-width="2"/>
  <rect x="40" y="84" width="320" height="36" fill="#fde68a" stroke="#92400e" stroke-width="2"/>
  <rect x="40" y="122" width="320" height="30" fill="#fef3c7" stroke="#92400e" stroke-width="2"/>
  <text x="200" y="69" text-anchor="middle" font-size="11" font-weight="600" fill="#78350f">Strip 1 (full board width)</text>
  <text x="200" y="107" text-anchor="middle" font-size="11" font-weight="600" fill="#78350f">Strip 2 (full board width)</text>
  <text x="200" y="141" text-anchor="middle" font-size="11" font-weight="600" fill="#78350f">Strip 3 (ripped to final 16" width)</text>
  <line x1="40" y1="170" x2="360" y2="170" stroke="#57534e" stroke-width="1.5"/>
  <text x="200" y="187" text-anchor="middle" font-size="11" font-weight="700" fill="#44403c">36" along grain</text>
  <line x1="380" y1="46" x2="380" y2="152" stroke="#57534e" stroke-width="1.5"/>
  <text x="392" y="103" font-size="11" font-weight="700" fill="#44403c">16" wide</text>
  <path d="M445 64 v80" stroke="#0369a1" stroke-width="4" stroke-linecap="round"/>
  <path d="M435 64 h20 M435 144 h20" stroke="#0369a1" stroke-width="4" stroke-linecap="round"/>
  <text x="445" y="166" text-anchor="middle" font-size="10" font-weight="600" fill="#0369a1">Clamp Flat</text>
</svg>`,
    },
    {
      step_number: 2,
      title: "Assemble Carcass Box & Cleats",
      summary_md:
        "Glue and screw the 4 corner cleats flush to the inside ends of the side panels.\nAttach the front and back panels to the cleats, check diagonals for square, and drop in the bottom panel.",
      diagram_svg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 220">
  <rect width="520" height="220" rx="12" fill="#fafaf9"/>
  <text x="20" y="26" font-size="13" font-weight="700" fill="#44403c">Carcass Top-Down Joinery</text>
  <rect x="70" y="55" width="380" height="16" fill="#fde68a" stroke="#92400e" stroke-width="2"/>
  <rect x="70" y="155" width="380" height="16" fill="#fde68a" stroke="#92400e" stroke-width="2"/>
  <rect x="70" y="71" width="16" height="84" fill="#fcd34d" stroke="#92400e" stroke-width="2"/>
  <rect x="434" y="71" width="16" height="84" fill="#fcd34d" stroke="#92400e" stroke-width="2"/>
  <rect x="86" y="71" width="18" height="18" fill="#d97706" stroke="#78350f" stroke-width="1.5"/>
  <rect x="416" y="71" width="18" height="18" fill="#d97706" stroke="#78350f" stroke-width="1.5"/>
  <rect x="86" y="137" width="18" height="18" fill="#d97706" stroke="#78350f" stroke-width="1.5"/>
  <rect x="416" y="137" width="18" height="18" fill="#d97706" stroke="#78350f" stroke-width="1.5"/>
  <text x="260" y="48" text-anchor="middle" font-size="11" font-weight="700" fill="#78350f">Back Panel (36")</text>
  <text x="260" y="190" text-anchor="middle" font-size="11" font-weight="700" fill="#78350f">Front Panel (36")</text>
  <text x="260" y="118" text-anchor="middle" font-size="11" font-weight="600" fill="#57534e">Interior Corner Cleats (1.5" × 1.5" × 15")</text>
</svg>`,
    },
    {
      step_number: 3,
      title: "Wrap Base Trim & Mount Hinged Lid",
      summary_md:
        "Miter the 3.5\" base trim pieces around the bottom perimeter and brad-nail flush.\nCenter the 19\" × 38\" lid with 1\" overhang on front and sides, and install soft-close lid hinges.",
      diagram_svg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 210">
  <rect width="520" height="210" rx="12" fill="#fafaf9"/>
  <text x="20" y="26" font-size="13" font-weight="700" fill="#44403c">Front Elevation — Lid Overhang &amp; Base Trim</text>
  <rect x="65" y="48" width="390" height="16" rx="2" fill="#f59e0b" stroke="#78350f" stroke-width="2"/>
  <rect x="85" y="64" width="350" height="96" fill="#fef3c7" stroke="#92400e" stroke-width="2"/>
  <rect x="75" y="140" width="370" height="28" fill="#fde68a" stroke="#78350f" stroke-width="2"/>
  <text x="260" y="60" text-anchor="middle" font-size="10" font-weight="700" fill="#451a03">Lid (38" wide — 1" overhang each side)</text>
  <text x="260" y="110" text-anchor="middle" font-size="12" font-weight="600" fill="#78350f">Front Panel (16" × 36")</text>
  <text x="260" y="158" text-anchor="middle" font-size="10" font-weight="700" fill="#78350f">3.5" Mitered Base Trim</text>
</svg>`,
    },
  ],
};

export default function App() {
  const [plans, setPlans] = useState<PlanSummary[]>([]);
  const [activePlanId, setActivePlanId] = useState<number | null>(null);
  const [activePlan, setActivePlan] = useState<PlanDetail | null>(null);
  const [catalog, setCatalog] = useState<LumberSizeOption[]>([]);
  const [settings, setSettings] = useState<Settings>({
    default_min_board_ft: 10,
    default_max_board_ft: 14,
    default_min_end_waste_in: 2.0,
    default_kerf_in: 0.125,
  });
  const [tab, setTab] = useState<TabId>("plan");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);

  const loadPlanDetail = useCallback(async (id: number) => {
    const detail = await api.getPlan(id);
    setActivePlan(detail);
    setActivePlanId(id);
    const url = new URL(window.location.href);
    url.searchParams.set("plan", String(id));
    window.history.replaceState({}, "", url.toString());
  }, []);

  const refreshPlansList = useCallback(async () => {
    const list = await api.listPlans();
    setPlans(list);
    return list;
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [cat, cfg, list] = await Promise.all([
          api.getCatalog(),
          api.getSettings(),
          api.listPlans(),
        ]);
        setCatalog(cat);
        setSettings(cfg);
        setPlans(list);

        const urlPlan = new URLSearchParams(window.location.search).get("plan");
        const requestedId = urlPlan ? parseInt(urlPlan, 10) : NaN;
        const target =
          list.find((p) => p.id === requestedId)?.id ?? (list.length > 0 ? list[0].id : null);
        if (target !== null) {
          await loadPlanDetail(target);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load LumberWiz.");
      } finally {
        setLoading(false);
      }
    })();
  }, [loadPlanDetail]);

  const runAction = async (fn: () => Promise<PlanDetail | void>) => {
    setBusy(true);
    setError(null);
    try {
      const updated = await fn();
      if (updated) {
        setActivePlan(updated);
        setActivePlanId(updated.id);
      }
      await refreshPlansList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleSelectPlan = async (id: number) => {
    setBusy(true);
    setError(null);
    try {
      await loadPlanDetail(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load plan.");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateSamplePlan = async () => {
    await runAction(async () => {
      const created = await api.createPlan(DEMO_PLAN_PAYLOAD);
      const url = new URL(window.location.href);
      url.searchParams.set("plan", String(created.id));
      window.history.replaceState({}, "", url.toString());
      return created;
    });
  };

  const handleDeleteCurrentPlan = async () => {
    if (!activePlan) return;
    if (!window.confirm(`Delete plan "${activePlan.title}"? This cannot be undone.`)) return;
    setBusy(true);
    setError(null);
    try {
      await api.deletePlan(activePlan.id);
      const remaining = await refreshPlansList();
      if (remaining.length > 0) {
        await loadPlanDetail(remaining[0].id);
      } else {
        setActivePlan(null);
        setActivePlanId(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete plan.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-stone-50 text-stone-900">
      {/* Top App Bar */}
      <header className="sticky top-0 z-30 border-b border-stone-200 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-2 px-3 py-2.5 sm:px-5">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-amber-900 text-amber-200 shadow-xs">
              <Trees className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="text-sm font-extrabold tracking-tight text-stone-900 leading-none">
                LumberWiz
              </div>
              <div className="mt-0.5 text-[11px] font-medium text-stone-500 leading-none">
                Plans &amp; Lumberyard Verifier
              </div>
            </div>
          </div>

          {/* Multi-Plan Switcher + Controls */}
          <div className="flex min-w-0 items-center gap-1.5">
            {plans.length > 0 && (
              <select
                value={activePlanId ?? ""}
                disabled={busy}
                onChange={(e) => handleSelectPlan(parseInt(e.target.value, 10))}
                aria-label="Switch woodworking plan"
                className="max-w-[175px] truncate rounded-xl border border-stone-300 bg-stone-50 px-2.5 py-2 text-xs font-bold text-stone-800 focus:border-amber-600 focus:outline-none sm:max-w-[260px] sm:text-sm"
              >
                {plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.cart_sufficient ? "✓ " : "! "}
                    {p.title}
                  </option>
                ))}
              </select>
            )}

            <button
              type="button"
              onClick={() => setShowSettings(true)}
              className="rounded-xl border border-stone-200 bg-white p-2 text-stone-600 hover:bg-stone-100"
              title="Cutting & Board Rules"
              aria-label="Settings"
            >
              <SettingsIcon className="h-4 w-4" />
            </button>

            {activePlan && (
              <button
                type="button"
                disabled={busy}
                onClick={handleDeleteCurrentPlan}
                className="rounded-xl border border-stone-200 bg-white p-2 text-stone-400 hover:border-red-200 hover:bg-red-50 hover:text-red-600"
                title="Delete current plan"
                aria-label="Delete plan"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>

        {/* Plan / Lumber Tab Navigation */}
        {activePlan && (
          <div className="mx-auto flex max-w-4xl gap-1 px-3 pb-2 sm:px-5">
            <button
              type="button"
              onClick={() => setTab("plan")}
              className={`flex flex-1 items-center justify-center gap-2 rounded-xl py-2 text-sm font-bold transition-colors ${
                tab === "plan"
                  ? "bg-amber-900 text-amber-50 shadow-xs"
                  : "bg-stone-100 text-stone-600 hover:bg-stone-200/70"
              }`}
            >
              <ClipboardList className="h-4 w-4" />
              Plan
              <span
                className={`rounded-full px-1.5 py-0.5 text-[11px] tabular-nums ${
                  tab === "plan" ? "bg-amber-800 text-amber-100" : "bg-stone-200 text-stone-700"
                }`}
              >
                {activePlan.parts.length}
              </span>
            </button>

            <button
              type="button"
              onClick={() => setTab("lumber")}
              className={`flex flex-1 items-center justify-center gap-2 rounded-xl py-2 text-sm font-bold transition-colors ${
                tab === "lumber"
                  ? "bg-amber-900 text-amber-50 shadow-xs"
                  : "bg-stone-100 text-stone-600 hover:bg-stone-200/70"
              }`}
            >
              <Ruler className="h-4 w-4" />
              Lumber
              <span
                className={`rounded-full px-1.5 py-0.5 text-[11px] font-bold ${
                  activePlan.verification.sufficient
                    ? "bg-emerald-500 text-white"
                    : "bg-red-500 text-white"
                }`}
              >
                {activePlan.verification.sufficient ? "PASS" : "SHORT"}
              </span>
            </button>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-4xl px-3 pt-4 sm:px-5">
        {error && (
          <div className="mb-4 flex items-center justify-between rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            <span>{error}</span>
            <button type="button" onClick={() => setError(null)} className="text-xs font-bold underline">
              Dismiss
            </button>
          </div>
        )}

        {loading ? (
          <div className="py-20 text-center text-sm font-medium text-stone-500">Loading LumberWiz…</div>
        ) : !activePlan ? (
          <div className="mx-auto mt-8 max-w-lg rounded-3xl border border-stone-200 bg-white p-7 text-center shadow-xs">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-100 text-amber-900">
              <Hammer className="h-7 w-7" />
            </div>
            <h1 className="mt-4 text-xl font-extrabold text-stone-900">No Woodworking Plans Yet</h1>
            <p className="mt-2 text-sm leading-relaxed text-stone-600">
              Send any woodworking plan (PDF, photo, URL, or rough idea) to Antigravity and ask it to add it to{" "}
              <strong>LumberWiz</strong>. It will break down the parts, generate SVG assembly diagrams, and suggest
              optimal 10&apos;–14&apos; boards with ≥ 2&quot; end waste.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-2.5">
              <button
                type="button"
                disabled={busy}
                onClick={handleCreateSamplePlan}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-800 px-4 py-2.5 text-sm font-bold text-white shadow-xs hover:bg-amber-900 disabled:opacity-50"
              >
                <Plus className="h-4 w-4" />
                Load Sample Blanket Chest Plan
              </button>
            </div>
          </div>
        ) : tab === "plan" ? (
          <PlanTab
            plan={activePlan}
            busy={busy}
            onAddPart={(payload: PartInput) => runAction(() => api.addPart(activePlan.id, payload))}
            onUpdatePart={(partId, payload) =>
              runAction(() => api.updatePart(activePlan.id, partId, payload))
            }
            onDeletePart={(partId) => runAction(() => api.deletePart(activePlan.id, partId))}
            onToggleStep={(step: Step) =>
              runAction(() => api.updateStep(activePlan.id, step.id, { is_done: !step.is_done }))
            }
            onUploadStepImage={(stepId, file) =>
              runAction(() => api.uploadStepImage(activePlan.id, stepId, file))
            }
            onDeleteStepImage={(stepId) =>
              runAction(() => api.deleteStepImage(activePlan.id, stepId))
            }
          />
        ) : (
          <LumberTab
            plan={activePlan}
            catalog={catalog}
            busy={busy}
            onSaveCart={(boards: BoardItemInput[]) =>
              runAction(() => api.replaceCart(activePlan.id, boards))
            }
            onResetCart={() => runAction(() => api.resetCart(activePlan.id))}
            onRegenerateSuggested={() =>
              runAction(() => api.regenerateSuggested(activePlan.id, true))
            }
          />
        )}
      </main>

      {showSettings && (
        <SettingsModal
          settings={settings}
          activePlan={activePlan}
          busy={busy}
          onSaveGlobal={async (payload) => {
            const updated = await api.updateSettings(payload);
            setSettings(updated);
          }}
          onSavePlanRules={async (planId, payload) => {
            await runAction(() => api.updatePlanRules(planId, payload));
          }}
          onClose={() => setShowSettings(false)}
        />
      )}
    </div>
  );
}
