import { callMock } from "./mock";

type PywebviewApi = Record<string, (...args: unknown[]) => Promise<unknown>>;

declare global {
  interface Window {
    pywebview?: {
      api?: PywebviewApi;
      platform?: string;
    };
  }
}

const MOCK_MODE =
  process.env.NODE_ENV === "development" ||
  (typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).has("mock"));

let bridgePromise: Promise<boolean> | null = null;

function hasBridge(method?: string): boolean {
  if (typeof window === "undefined") return false;
  const api = window.pywebview?.api;
  if (!api) return false;
  if (!method) return true;
  return typeof api[method] === "function";
}

export function waitForBridge(timeoutMs = 8000): Promise<boolean> {
  if (typeof window === "undefined") return Promise.resolve(false);
  if (hasBridge()) return Promise.resolve(true);
  if (MOCK_MODE) return Promise.resolve(false);
  if (bridgePromise) return bridgePromise;

  bridgePromise = new Promise<boolean>((resolve) => {
    const started = Date.now();
    const check = () => {
      if (hasBridge()) {
        resolve(true);
        return;
      }
      if (Date.now() - started > timeoutMs) {
        bridgePromise = null;
        resolve(false);
        return;
      }
      window.setTimeout(check, 40);
    };
    window.addEventListener("pywebviewready", check, { once: true });
    check();
  });
  return bridgePromise;
}

/**
 * pywebview can expose `window.pywebview.api` before all Python methods are
 * attached. Wait for the exact method we are about to call so the first
 * dashboard refresh never races the bridge handshake.
 */
function waitForMethod(method: string, timeoutMs = 8000): Promise<boolean> {
  if (typeof window === "undefined") return Promise.resolve(false);
  if (hasBridge(method)) return Promise.resolve(true);
  return new Promise<boolean>((resolve) => {
    const started = Date.now();
    const check = () => {
      if (hasBridge(method)) {
        resolve(true);
        return;
      }
      if (Date.now() - started > timeoutMs) {
        resolve(false);
        return;
      }
      window.setTimeout(check, 50);
    };
    window.addEventListener("pywebviewready", check, { once: true });
    check();
  });
}

interface ApiEnvelope<T> {
  ok?: boolean;
  result?: T;
  error?: string;
}

/**
 * Same-origin loopback API exposed by the background service (and by the
 * desktop shell's embedded UI server). This lets the dashboard work in a
 * normal browser, 9router-style, without the pywebview bridge.
 */
async function callHttp<T = unknown>(method: string, args: unknown[]): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${encodeURIComponent(method)}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-OUC-Client": "dashboard",
      },
      body: JSON.stringify({ args }),
    });
  } catch {
    throw new Error(
      `Dashboard service is unavailable (${method}). Start the background app with "VoidPT background" or launch VoidPT-Desktop.exe.`,
    );
  }
  const payload = (await response.json().catch(() => null)) as ApiEnvelope<T> | null;
  if (!response.ok || !payload || payload.ok === false) {
    throw new Error(
      payload?.error || `Request failed (${response.status}) for ${method}.`,
    );
  }
  return payload.result as T;
}

export async function callApi<T = unknown>(
  method: string,
  ...args: unknown[]
): Promise<T> {
  if (MOCK_MODE) {
    return callMock<T>(method, ...args);
  }
  const api = window.pywebview?.api;
  if (api && typeof api[method] === "function") {
    return (await api[method](...args)) as T;
  }
  try {
    return await callHttp<T>(method, args);
  } catch (httpError) {
    // In the desktop shell pywebview may still be injecting its bridge.
    const available = await waitForMethod(method, 1500);
    const bridgeApi = window.pywebview?.api;
    if (available && bridgeApi && typeof bridgeApi[method] === "function") {
      return (await bridgeApi[method](...args)) as T;
    }
    throw httpError instanceof Error ? httpError : new Error(String(httpError));
  }
}

export const isDesktop = () => hasBridge();
export const isMockMode = () => MOCK_MODE;
