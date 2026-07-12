import type { ApiError, Orchestration, OrchestrationCreated, Preview, ProxyNode } from "./types";

const api = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as ApiError;
    throw new Error(body.error?.message ?? `请求失败 (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
};

export const listNodes = () => api<ProxyNode[]>("/api/nodes");
export const getNode = (id: string) => api<ProxyNode>(`/api/nodes/${id}`);
export const importNode = (uri: string) =>
  api<{ node: ProxyNode; created: boolean }>("/api/nodes/import", {
    method: "POST",
    body: JSON.stringify({ uri }),
  });
export const patchNode = (id: string, data: { name?: string; enabled?: boolean }) =>
  api<ProxyNode>(`/api/nodes/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const deleteNode = (id: string) => api<void>(`/api/nodes/${id}`, { method: "DELETE" });
export const listOrchestrations = () => api<Orchestration[]>("/api/orchestrations");
export const getOrchestration = (id: string) => api<Orchestration>(`/api/orchestrations/${id}`);
export const createOrchestration = (data: { name: string; description?: string; node_ids: string[] }) =>
  api<OrchestrationCreated>("/api/orchestrations", {
    method: "POST",
    body: JSON.stringify(data),
  });
export const updateOrchestration = (id: string, data: { name: string; description?: string; node_ids: string[] }) =>
  api<Orchestration>(`/api/orchestrations/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
export const deleteOrchestration = (id: string) => api<void>(`/api/orchestrations/${id}`, { method: "DELETE" });
export const previewOrchestration = (id: string) => api<Preview>(`/api/orchestrations/${id}/preview`);
export const rotateToken = (id: string) =>
  api<{ subscription_token: string; subscription_url: string; token_hint: string }>(
    `/api/orchestrations/${id}/token`,
    { method: "POST" },
  );
