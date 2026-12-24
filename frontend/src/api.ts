import type {
  BoardItemInput,
  LumberSizeOption,
  PartInput,
  PlanDetail,
  PlanSummary,
  Settings,
} from "./types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getCatalog: () => request<LumberSizeOption[]>("/api/catalog"),
  getSettings: () => request<Settings>("/api/settings"),
  updateSettings: (payload: Partial<Settings>) =>
    request<Settings>("/api/settings", { method: "PUT", body: JSON.stringify(payload) }),

  listPlans: () => request<PlanSummary[]>("/api/plans"),
  getPlan: (id: number) => request<PlanDetail>(`/api/plans/${id}`),
  createPlan: (payload: {
    title: string;
    description?: string;
    source_notes?: string;
    parts?: PartInput[];
    steps?: Array<{ step_number: number; title: string; summary_md: string; diagram_svg?: string | null }>;
  }) => request<PlanDetail>("/api/plans", { method: "POST", body: JSON.stringify(payload) }),

  updatePlanRules: (
    planId: number,
    payload: {
      title?: string;
      description?: string;
      min_board_length_ft?: number;
      max_board_length_ft?: number;
      min_end_waste_in?: number;
      kerf_in?: number;
    }
  ) => request<PlanDetail>(`/api/plans/${planId}`, { method: "PUT", body: JSON.stringify(payload) }),

  deletePlan: (planId: number) =>
    request<{ deleted: boolean }>(`/api/plans/${planId}`, { method: "DELETE" }),

  addPart: (planId: number, payload: PartInput) =>
    request<PlanDetail>(`/api/plans/${planId}/parts`, { method: "POST", body: JSON.stringify(payload) }),

  updatePart: (planId: number, partId: number, payload: Partial<PartInput> & { is_cut?: boolean }) =>
    request<PlanDetail>(`/api/plans/${planId}/parts/${partId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deletePart: (planId: number, partId: number) =>
    request<PlanDetail>(`/api/plans/${planId}/parts/${partId}`, { method: "DELETE" }),

  updateStep: (planId: number, stepId: number, payload: { is_done?: boolean; title?: string; summary_md?: string }) =>
    request<PlanDetail>(`/api/plans/${planId}/steps/${stepId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  uploadStepImage: (planId: number, stepId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<PlanDetail>(`/api/plans/${planId}/steps/${stepId}/image`, {
      method: "POST",
      body: form,
    });
  },

  deleteStepImage: (planId: number, stepId: number) =>
    request<PlanDetail>(`/api/plans/${planId}/steps/${stepId}/image`, { method: "DELETE" }),

  replaceCart: (planId: number, boards: BoardItemInput[]) =>
    request<PlanDetail>(`/api/plans/${planId}/cart`, {
      method: "PUT",
      body: JSON.stringify({ boards }),
    }),

  resetCart: (planId: number) =>
    request<PlanDetail>(`/api/plans/${planId}/cart/reset`, { method: "POST" }),

  regenerateSuggested: (planId: number, applyToCart = true) =>
    request<PlanDetail>(`/api/plans/${planId}/suggest?apply_to_cart=${applyToCart}`, {
      method: "POST",
    }),
};
