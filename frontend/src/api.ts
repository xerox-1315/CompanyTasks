const tokenKey = "company-tasks-token";

export function getToken() {
  return sessionStorage.getItem(tokenKey);
}

export function signIn(token: string) {
  sessionStorage.setItem(tokenKey, token);
  window.location.assign("/");
}

export function signOut() {
  sessionStorage.removeItem(tokenKey);
  window.location.assign("/login");
}

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message);
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body) headers.set("Content-Type", "application/json");

  const response = await fetch(`/api${path}`, { ...options, headers });
  if (response.status === 204) return undefined as T;
  const result = await response.json();
  if (!response.ok) {
    throw new ApiError(
      typeof result.detail === "string" ? result.detail : "Запрос не выполнен.",
      response.status,
    );
  }
  return result as T;
}
