import type { ApiErrorPayload, RefreshResponse } from "../types/auth";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "/api"
).replace(/\/+$/, "");

const ACCESS_TOKEN_KEY = "dataguard_access_token";
const REFRESH_TOKEN_KEY = "dataguard_refresh_token";

export class ApiClientError extends Error {
  status: number;
  code: string;
  details?: Record<string, string[]>;

  constructor(status: number, payload: ApiErrorPayload) {
    super(payload.message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = payload.code;
    this.details = payload.details;
  }
}

export const tokenStorage = {
  getAccess: (): string | null => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: (): string | null => localStorage.getItem(REFRESH_TOKEN_KEY),
  setTokens: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
  },
  setAccess: (access: string) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
  },
  clear: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};

let refreshPromise: Promise<string | null> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export function setOnSessionExpired(cb: (() => void) | null) {
  onSessionExpiredCallback = cb;
}

async function attemptTokenRefresh(): Promise<string | null> {
  const refreshToken = tokenStorage.getRefresh();
  if (!refreshToken) {
    tokenStorage.clear();
    onSessionExpiredCallback?.();
    return null;
  }

  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: "POST",
          headers: { Authorization: `Bearer ${refreshToken}` },
        });
        if (!res.ok) {
          tokenStorage.clear();
          onSessionExpiredCallback?.();
          return null;
        }
        const json = (await res.json()) as { data: RefreshResponse };
        tokenStorage.setAccess(json.data.access_token);
        return json.data.access_token;
      } catch {
        return null;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

interface RequestOptions extends RequestInit {
  skipAuth?: boolean;
  retryOnUnauthorized?: boolean;
}

async function performFetch(
  path: string,
  options: RequestOptions = {}
): Promise<Response> {
  const {
    skipAuth = false,
    retryOnUnauthorized = true,
    headers,
    ...rest
  } = options;

  const finalHeaders = new Headers(headers);
  if (
    rest.body &&
    !(rest.body instanceof FormData) &&
    !finalHeaders.has("Content-Type")
  ) {
    finalHeaders.set("Content-Type", "application/json");
  }
  if (!skipAuth) {
    const token = tokenStorage.getAccess();
    if (token) {
      finalHeaders.set("Authorization", `Bearer ${token}`);
    }
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: finalHeaders,
  });

  if (response.status === 401 && !skipAuth && retryOnUnauthorized) {
    const newAccessToken = await attemptTokenRefresh();
    if (newAccessToken) {
      return performFetch(path, {
        ...options,
        retryOnUnauthorized: false,
      });
    }
  }

  return response;
}

export async function apiRequestEnvelope<T, M = Record<string, unknown>>(
  path: string,
  options: RequestOptions = {}
): Promise<{ data: T; meta?: M }> {
  const response = await performFetch(path, options);
  const json = await response.json().catch(() => null);
  if (!response.ok) {
    const errorPayload: ApiErrorPayload = json?.error ?? {
      code: "request_failed",
      message: `Request failed with status ${response.status}.`,
    };
    throw new ApiClientError(response.status, errorPayload);
  }
  return { data: json.data as T, meta: json.meta as M | undefined };
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { data } = await apiRequestEnvelope<T>(path, options);
  return data;
}

export async function apiDownloadBlob(
  path: string,
  options: RequestOptions = {}
): Promise<Blob> {
  const response = await performFetch(path, options);
  if (!response.ok) {
    const json = await response.json().catch(() => null);
    throw new ApiClientError(
      response.status,
      json?.error ?? {
        code: "download_failed",
        message: `Download failed (${response.status}).`,
      }
    );
  }
  return response.blob();
}
