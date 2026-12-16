export async function getHealth(
  signal?: AbortSignal,
): Promise<{ status: string }> {
  const response = await fetch("/api/health/", { signal });
  if (!response.ok) throw new Error("Service unavailable");
  return response.json();
}

let account: number | undefined;
let access = "";
let csrf = "";
let pending: Promise<void> | undefined;
export function forget() {
  account = undefined;
  access = "";
}
export async function call(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  retry = true,
): Promise<any> {
  const banking =
    path === "notifications" ||
    path === "notifications/check" ||
    path === "reports" ||
    path === "reports/export" ||
    path === "recurring" ||
    path === "goals" ||
    path.startsWith("budgets/") ||
    path.startsWith("banking/") ||
    path.startsWith("intelligence/");
  const origin = account;
  const headers = new Headers();
  if (method !== "GET") {
    if (!csrf) csrf = (await call("csrf")).csrf;
    headers.set("X-CSRFToken", csrf);
  }
  if (banking && (origin === undefined || origin !== account))
    throw Error("Sign in again.");
  const sent = access;
  if (access) headers.set("Authorization", "Bearer " + access);
  if (body && !(body instanceof FormData))
    headers.set("Content-Type", "application/json");
  const res = await fetch((banking ? "/api/" : "/api/auth/") + path + "/", {
    method,
    headers,
    body: body instanceof FormData ? body : JSON.stringify(body),
  });
  if (res.status === 204) {
    if (!banking) forget();
    return;
  }
  if (res.ok && path === "reports/export") {
    const file = await res.blob();
    if (origin !== account) throw Error("Session changed.");
    return file;
  }
  const result = await res
    .json()
    .catch(() => ({ detail: "Service unavailable. Please retry." }));
  if (!res.ok) {
    if (
      retry &&
      res.status === 403 &&
      (banking || ["me", "avatar", "change"].includes(path))
    ) {
      if (result.detail?.startsWith("CSRF")) csrf = "";
      else if (sent === access) await restore();
      if (account !== origin) throw Error("Account changed. Sign in again.");
      return call(path, body, method, false);
    }
    if (res.status === 401) {
      forget();
      window.dispatchEvent(new Event("expired"));
    }
    if (res.status === 403) csrf = "";
    throw new Error(
      res.status === 429
        ? "Too many attempts. Please wait before trying again."
        : result.detail ||
            (Array.isArray(result)
              ? result.join(" ")
              : Object.entries(result)
                  .map(([k, v]) => k + ": " + JSON.stringify(v))
                  .join(" ")),
    );
  }
  if (banking && origin !== account) throw Error("Session changed.");
  if (!banking && result.access) {
    if (
      path === "refresh" &&
      account !== undefined &&
      account !== result.user_id
    ) {
      forget();
      window.dispatchEvent(new Event("expired"));
      throw Error("Account changed. Sign in again.");
    }
    account = result.user_id;
    access = result.access;
  }
  return result;
}
export function restore() {
  if (!pending)
    pending = call("refresh", {})
      .then(() => {})
      .finally(() => {
        pending = undefined;
      });
  return pending;
}
