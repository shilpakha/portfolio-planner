export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || ""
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

// Tells the app that the server no longer accepts this sign-in.
export function reportSignedOut(authHeader) {
  window.dispatchEvent(new CustomEvent("signed-out", { detail: authHeader }));
}

// The server's explanation, such as "Units: A valid number is required."
function explain(data) {
  if (data.detail) return [].concat(data.detail).join(" ");
  return Object.entries(data)
    .map(([field, problems]) => {
      const text = [].concat(problems).join(" ");
      if (field === "non_field_errors") return text;
      const label = field.replaceAll("_", " ");
      return `${label[0].toUpperCase()}${label.slice(1)}: ${text}`;
    })
    .join(" ");
}

export async function requestJson(method, path, authHeader, body) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: buildHeaders(authHeader),
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await parseResponseBody(res);
  if (res.status === 401 && authHeader) reportSignedOut(authHeader);
  if (!res.ok) {
    throw new Error(explain(data) || `Request failed (HTTP ${res.status})`);
  }
  return data;
}

export function postJson(path, body, authHeader) {
  return requestJson("POST", path, authHeader, body);
}
