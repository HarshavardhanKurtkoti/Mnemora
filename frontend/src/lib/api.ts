// API client for FastAPI Backend
function getApiBaseUrl(): string {
  const envUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!envUrl) {
    return "http://localhost:8000/api/v1";
  }
  let cleanUrl = envUrl.trim().replace(/\/+$/, "");
  
  // Ensure protocol scheme is present; without http(s)://, browsers interpret the domain as a relative path
  if (!/^https?:\/\//i.test(cleanUrl)) {
    const isLocalhost = cleanUrl.startsWith("localhost") || cleanUrl.startsWith("127.0.0.1");
    cleanUrl = `${isLocalhost ? "http" : "https"}://${cleanUrl}`;
  }

  if (cleanUrl.endsWith("/api/v1")) {
    return cleanUrl;
  }
  return `${cleanUrl}/api/v1`;
}

export const API_BASE_URL = getApiBaseUrl();

export type Workspace = { workspace: string; role: "viewer" | "editor"; authenticated: boolean };
let workspaceKey = "";

export function endSession() {
  workspaceKey = "";
  window.location.replace("/ask");
}

export async function connectWorkspace(key: string, signal?: AbortSignal): Promise<Workspace> {
  const res = await fetch(API_BASE_URL + "/session", {
    signal, cache: "no-store", redirect: "error",
    headers: key ? { Authorization: "Bearer " + key } : {},
  });
  if (res.status === 401) throw new Error(key ? "Workspace key rejected." : "Enter your workspace key to continue.");
  const workspace = await handleResponse(res);
  if (!signal?.aborted) workspaceKey = key;
  return workspace;
}

async function request(url: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers);
  if (workspaceKey) headers.set("Authorization", "Bearer " + workspaceKey);
  const response = await fetch(url, { ...options, headers, cache: "no-store", redirect: "error" });
  if (response.status === 401 && workspaceKey) endSession();
  return response;
}

export type IndexedFile = { name: string; chunks: number; tokens: number; size_bytes: number | null; indexed_at: string | null };
export async function fetchDocuments(signal: AbortSignal): Promise<IndexedFile[]> {
  return handleResponse(await request(API_BASE_URL + "/documents", { signal }));
}

async function handleResponse(res: Response) {
  let data;
  try {
    data = await res.json();
  } catch {
    if (!res.ok) throw new Error(`HTTP Error: ${res.status} ${res.statusText}`);
    throw new Error('Invalid JSON response from server');
  }

  if (data && data.status === "error") {
    throw new Error(data.message || data.error?.message || "Unknown server error");
  }
  
  if (!res.ok) {
     throw new Error(data.detail || `HTTP Error: ${res.status}`);
  }

  return data.data !== undefined ? data.data : data; 
}

export async function askMnemora(query: string, signal?: AbortSignal) {
  const res = await request(`${API_BASE_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    signal,
    body: JSON.stringify({ query }),
  });
  return handleResponse(res);
}

export const fetchOverviewStats = async () => {
  const res = await request(`${API_BASE_URL}/stats/overview`, { cache: 'no-store' });
  return handleResponse(res);
};

export const fetchRecentQueries = async (limit?: number) => {
  const url = limit ? `${API_BASE_URL}/queries/recent?limit=${limit}` : `${API_BASE_URL}/queries/recent`;
  const res = await request(url, { cache: 'no-store' });
  return handleResponse(res);
};

export const fetchHealthServices = async () => {
  const res = await request(`${API_BASE_URL}/health/services`, { cache: 'no-store' });
  return handleResponse(res);
};

export const uploadDocument = async (file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const res = await request(`${API_BASE_URL}/ingest/file`, {
    method: 'POST',
    body: formData,
  });
  
  return handleResponse(res);
};

export const inspectRetrieval = async (query: string, top_k?: number) => {
  const res = await request(`${API_BASE_URL}/retrieval/inspect`, {
    method: 'POST',
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: top_k || 5 }),
  });
  return handleResponse(res);
};

export const fetchSystemDiagnostics = async () => {
  const res = await request(`${API_BASE_URL}/system/diagnostics`, { cache: 'no-store' });
  return handleResponse(res);
};

