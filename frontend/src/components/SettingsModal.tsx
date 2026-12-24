import { X } from "lucide-react";
import { useState } from "react";
import type { PlanDetail, Settings } from "../types";

interface Props {
  settings: Settings;
  activePlan: PlanDetail | null;
  busy: boolean;
  onSaveGlobal: (payload: Partial<Settings>) => Promise<void>;
  onSavePlanRules: (
    planId: number,
    payload: {
      min_board_length_ft: number;
      max_board_length_ft: number;
      min_end_waste_in: number;
      kerf_in: number;
    }
  ) => Promise<void>;
  onClose: () => void;
}

export function SettingsModal({
  settings,
  activePlan,
  busy,
  onSaveGlobal,
  onSavePlanRules,
  onClose,
}: Props) {
  const [minFt, setMinFt] = useState(activePlan ? activePlan.min_board_length_ft : settings.default_min_board_ft);
  const [maxFt, setMaxFt] = useState(activePlan ? activePlan.max_board_length_ft : settings.default_max_board_ft);
  const [endWaste, setEndWaste] = useState(
    activePlan ? activePlan.min_end_waste_in : settings.default_min_end_waste_in
  );
  const [kerf, setKerf] = useState(activePlan ? activePlan.kerf_in : settings.default_kerf_in);
  const [applyGlobal, setApplyGlobal] = useState(true);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (activePlan) {
      await onSavePlanRules(activePlan.id, {
        min_board_length_ft: minFt,
        max_board_length_ft: maxFt,
        min_end_waste_in: endWaste,
        kerf_in: kerf,
      });
    }
    if (applyGlobal || !activePlan) {
      await onSaveGlobal({
        default_min_board_ft: minFt,
        default_max_board_ft: maxFt,
        default_min_end_waste_in: endWaste,
        default_kerf_in: kerf,
      });
    }
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-stone-950/50 p-3 backdrop-blur-xs sm:items-center"
      onClick={onClose}
    >
      <form
        onSubmit={handleSubmit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-2xl bg-white p-5 shadow-xl"
      >
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-stone-900">Cutting &amp; Board Rules</h3>
            <p className="text-xs text-stone-500">
              {activePlan ? `Editing rules for "${activePlan.title}"` : "Global defaults for new plans"}
            </p>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1 text-stone-400 hover:bg-stone-100">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-3.5 text-sm">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-stone-600">Min Board Length (ft)</label>
              <input
                type="number"
                min={6}
                max={20}
                value={minFt}
                onChange={(e) => setMinFt(parseInt(e.target.value, 10) || 10)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-stone-600">Max Board Length (ft)</label>
              <input
                type="number"
                min={6}
                max={24}
                value={maxFt}
                onChange={(e) => setMaxFt(parseInt(e.target.value, 10) || 14)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-stone-600">
                Min End Waste / Board (in)
              </label>
              <input
                type="number"
                step="0.25"
                min={0}
                max={24}
                value={endWaste}
                onChange={(e) => setEndWaste(parseFloat(e.target.value) || 0)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
              />
              <p className="mt-1 text-[11px] text-stone-500">Default 2&quot; total (~1&quot; per end)</p>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-stone-600">Saw Blade Kerf (in)</label>
              <input
                type="number"
                step="0.0625"
                min={0}
                max={0.5}
                value={kerf}
                onChange={(e) => setKerf(parseFloat(e.target.value) || 0)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 tabular-nums focus:border-amber-600 focus:outline-none"
              />
              <p className="mt-1 text-[11px] text-stone-500">Standard blade = 0.125&quot; (1/8&quot;)</p>
            </div>
          </div>

          {activePlan && (
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-stone-200 bg-stone-50 px-3 py-2.5">
              <input
                type="checkbox"
                checked={applyGlobal}
                onChange={(e) => setApplyGlobal(e.target.checked)}
                className="h-4 w-4 rounded accent-amber-700"
              />
              <span className="text-xs font-medium text-stone-700">
                Also save as default for future plans
              </span>
            </label>
          )}
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-stone-200 px-4 py-2 text-xs font-semibold text-stone-600 hover:bg-stone-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={busy || minFt > maxFt}
            className="rounded-xl bg-amber-800 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-900 disabled:opacity-50"
          >
            Save Rules
          </button>
        </div>
      </form>
    </div>
  );
}
