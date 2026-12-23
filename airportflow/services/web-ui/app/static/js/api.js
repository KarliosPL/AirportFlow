/* Klient API komunikujacy sie wylacznie przez API Gateway AirportFlow */
(function () {
  const configuredBaseUrl = (window.AIRPORTFLOW_CONFIG && window.AIRPORTFLOW_CONFIG.apiBaseUrl) || "http://localhost:8000";
  const host = window.location.hostname;
  const isDefaultLocal = /^https?:\/\/(localhost|127\.0\.0\.1):8000\/?$/i.test(configuredBaseUrl);
  const baseUrl = (isDefaultLocal && host && host !== "localhost" && host !== "127.0.0.1")
    ? `http://${host}:8000`
    : configuredBaseUrl.replace(/\/+$/, "");

  function getToken() {
    return localStorage.getItem("af_token");
  }

  function setSession(token, user, permissions) {
    localStorage.setItem("af_token", token);
    localStorage.setItem("af_user", JSON.stringify(user));
    localStorage.setItem("af_perms", JSON.stringify(permissions || []));
  }

  function clearSession() {
    localStorage.removeItem("af_token");
    localStorage.removeItem("af_user");
    localStorage.removeItem("af_perms");
  }

  function getStoredUser() {
    try {
      return JSON.parse(localStorage.getItem("af_user") || "null");
    } catch {
      return null;
    }
  }

  async function request(path, options = {}) {
    const headers = Object.assign({}, options.headers || {});
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    if (options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const resp = await fetch(`${baseUrl}${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
    if (resp.status === 401 && path !== "/api/v1/auth/login") {
      clearSession();
      window.dispatchEvent(new CustomEvent("af:unauthorized"));
      throw new Error("Sesja wygasla. Zaloguj sie ponownie.");
    }
    if (options.rawResponse) {
      if (!resp.ok) {
        const text = await resp.text();
        throw new Error(text || `HTTP ${resp.status}`);
      }
      return resp;
    }
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const msg = typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data || `HTTP ${resp.status}`);
      const err = new Error(msg);
      err.status = resp.status;
      throw err;
    }
    return data;
  }

  window.API = { baseUrl, getToken, setSession, clearSession, getStoredUser, request };
})();
