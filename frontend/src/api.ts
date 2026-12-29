import type { Asset, AssetDocument, DashboardSummary, Inspection } from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: init?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string } | null;
    throw new Error(body?.detail ?? `Request failed with ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  summary: () => request<DashboardSummary>('/api/dashboard/summary'),
  assets: (params: URLSearchParams) => request<Asset[]>(`/api/assets?${params.toString()}`),
  createAsset: (payload: Record<string, string>) =>
    request<Asset>('/api/assets', { method: 'POST', body: JSON.stringify(payload) }),
  inspections: (assetId: number) => request<Inspection[]>(`/api/assets/${assetId}/inspections`),
  createInspection: (assetId: number, payload: Record<string, string>) =>
    request<Inspection>(`/api/assets/${assetId}/inspections`, {
      method: 'POST', body: JSON.stringify(payload),
    }),
  updateInspectionStatus: (inspectionId: number, status: string) =>
    request<Inspection>(`/api/inspections/${inspectionId}/status`, {
      method: 'PATCH', body: JSON.stringify({ status }),
    }),
  documents: (assetId: number) => request<AssetDocument[]>(`/api/assets/${assetId}/documents`),
  uploadDocument: (assetId: number, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<AssetDocument>(`/api/assets/${assetId}/documents`, {
      method: 'POST', body: form,
    });
  },
};
