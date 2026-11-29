const TOKEN_KEY = "knap.token";

export const token = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (value: string) => sessionStorage.setItem(TOKEN_KEY, value),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

const FRIENDLY: Record<number, string> = {
  401: "Your session has ended. Sign in again to continue.",
  404: "We couldn't find that record.",
  409: "We couldn't fit your facts on one page for this job. Pin fewer facts and try again.",
  422: "Some details were not accepted. Check the fields and try again.",
  503: "The rewriting service is not reachable. Your record is safe; try again in a moment.",
};

async function request(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  const jwt = token.get();
  if (jwt) headers.Authorization = `Bearer ${jwt}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "We couldn't reach the server. Check that it is running and try again.");
  }
  if (res.status === 401) {
    token.clear();
    window.dispatchEvent(new Event("knap:signed-out"));
  }
  if (!res.ok) {
    const detail = await res
      .json()
      .then((j: { message?: string }) => j.message)
      .catch(() => undefined);
    throw new ApiError(res.status, detail || FRIENDLY[res.status] || "Something went wrong. Try again.");
  }
  return res;
}

async function json<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await request(method, path, body);
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export const api = {
  get: <T>(path: string) => json<T>("GET", path),
  post: <T>(path: string, body?: unknown) => json<T>("POST", path, body ?? {}),
  put: <T>(path: string, body: unknown) => json<T>("PUT", path, body),
  patch: <T>(path: string, body: unknown) => json<T>("PATCH", path, body),
  del: (path: string) => json<void>("DELETE", path),
  blob: async (path: string) => (await request("GET", path)).blob(),
};

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
