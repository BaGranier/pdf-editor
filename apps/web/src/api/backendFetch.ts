let desktopSession: { baseUrl: string; token: string } | undefined;

export function backendFetch(url: string, init?: RequestInit): Promise<Response> {
  if (desktopSession && new URL(url, window.location.href).origin === desktopSession.baseUrl) {
    const headers = new Headers(init?.headers);
    headers.set("Authorization", `Bearer ${desktopSession.token}`);
    return fetch(url, { ...init, headers, redirect: "error" });
  }
  return fetch(url, init);
}

export function setDesktopBackendSession(baseUrl: string | null, token?: string): void {
  desktopSession = baseUrl && token ? { baseUrl, token } : undefined;
}
