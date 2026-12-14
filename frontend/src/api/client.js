export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export async function parseResponseBody(res) {
  const rawText = await res.text();
  if (!rawText) return {};
  try {
    return JSON.parse(rawText);
  } catch {
    return { detail: rawText };
  }
}

export function extractList(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.results)) return payload.results;
  return [];
}

export function buildHeaders(authHeader) {
  const headers = {
    Accept: "application/json",
    "Content-Type": "application/json",
  };
  if (authHeader && authHeader.trim()) {
    headers.Authorization = authHeader.trim();
  }
  return headers;
}

export async function postJson(path, body, authHeader) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: buildHeaders(authHeader),
    body: JSON.stringify(body),
  });
  const data = await parseResponseBody(res);
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (HTTP ${res.status})`);
  }
  return data;
}