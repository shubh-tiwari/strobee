const TOKEN_KEY = "strobee_access_token";
const REFRESH_KEY = "strobee_refresh_token";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_KEY);
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem(TOKEN_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export function isLoggedIn(): boolean {
  return !!getAccessToken();
}

/**
 * Determine if we need a cross-domain redirect after login.
 *
 * - localhost / vercel.app / app.strobee.in → same domain, just navigate
 * - www.strobee.in / strobee.in → redirect to app.strobee.in with tokens
 */
export function redirectToApp(path: string) {
  if (typeof window === "undefined") return;

  const hostname = window.location.hostname;

  // Only redirect cross-domain when on the marketing site (root or www)
  const needsCrossDomain =
    hostname === "strobdash.com" || hostname === "www.strobdash.com";

  if (!needsCrossDomain) {
    // localhost, vercel.app, app.strobee.in — stay on same domain
    window.location.href = path;
    return;
  }

  // On www/root → redirect to app subdomain with tokens in hash
  const access = getAccessToken();
  const refresh = getRefreshToken();
  if (access && refresh) {
    const encoded = btoa(JSON.stringify({ access, refresh }));
    window.location.href = `https://app.strobdash.com${path}#auth=${encoded}`;
  } else {
    window.location.href = `https://app.strobdash.com${path}`;
  }
}

/**
 * On app subdomain, check URL hash for tokens passed from www domain.
 * Call this on app load.
 */
export function consumeAuthFromHash() {
  if (typeof window === "undefined") return;

  const hash = window.location.hash;
  if (!hash.startsWith("#auth=")) return;

  try {
    const encoded = hash.slice(6);
    const { access, refresh } = JSON.parse(atob(encoded));
    if (access && refresh) {
      setTokens(access, refresh);
    }
  } catch {
    // ignore malformed hash
  }

  // Clean up the URL
  window.history.replaceState(null, "", window.location.pathname);
}
