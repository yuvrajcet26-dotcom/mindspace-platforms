/** Typed REST API client with JWT refresh support. */

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

const ACCESS_KEY = "mindspace_access_token";
const REFRESH_KEY = "mindspace_refresh_token";

export function getStoredTokens() {
  return {
    access: localStorage.getItem(ACCESS_KEY),
    refresh: localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem(ACCESS_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

async function tryRefreshToken(): Promise<string | null> {
  const { refresh } = getStoredTokens();
  if (!refresh) return null;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) {
      clearStoredTokens();
      return null;
    }
    const data = await res.json();
    setStoredTokens(data.access_token, data.refresh_token);
    return data.access_token;
  } catch {
    return null;
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {},
  retryOn401 = true
): Promise<T> {
  const { access } = getStoredTokens();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };
  if (access) {
    headers["Authorization"] = `Bearer ${access}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retryOn401 && !path.startsWith("/auth/login")) {
    const newAccess = await tryRefreshToken();
    if (newAccess) {
      return apiRequest<T>(path, options, false);
    }
  }

  const text = await res.text();
  let parsed: any = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = text;
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    if (typeof parsed?.detail === "string") {
      msg = parsed.detail;
    } else if (Array.isArray(parsed?.detail) && parsed.detail.length > 0) {
      msg = parsed.detail
        .map((d: any) => {
          const field = Array.isArray(d?.loc) ? d.loc.filter((x: any) => x !== "body").join(".") : "";
          return field ? `${field}: ${d?.msg || "Invalid value"}` : d?.msg || "Validation error";
        })
        .join(" | ");
    } else if (parsed?.detail?.message) {
      msg = parsed.detail.message;
    } else if (parsed?.message) {
      msg = parsed.message;
    }
    throw new ApiError(msg, res.status, parsed?.detail);
  }

  return parsed as T;
}
