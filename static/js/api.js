(function (global) {
  const TOKEN_KEY = "hq_access_token";

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
  }

  function setToken(token) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }

  async function request(url, options = {}) {
    const headers = new Headers(options.headers || {});
    const token = getToken();
    if (token && !headers.has("Authorization")) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    const res = await fetch(url, {
      credentials: "same-origin",
      ...options,
      headers,
    });

    if (res.status === 204) return null;
    const contentType = res.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await res.json() : await res.text();

    if (!res.ok) {
      const msg = (data && data.detail) || `Request failed (${res.status})`;
      const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
      err.status = res.status;
      throw err;
    }
    return data;
  }

  global.HQApi = {
    getToken,
    setToken,
    signup: (body) => request("/api/v1/auth/signup", { method: "POST", body: JSON.stringify(body) }),
    login: (body) => request("/api/v1/auth/login", { method: "POST", body: JSON.stringify(body) }),
    logout: () => request("/api/v1/auth/logout", { method: "POST" }),
    me: () => request("/api/v1/auth/me"),
    updateSettings: (body) => request("/api/v1/auth/settings", { method: "PATCH", body: JSON.stringify(body) }),
    getDashboard: () => request("/api/v1/analytics/dashboard"),
    notificationStatus: () => request("/api/v1/notifications/status"),
    sendTestEmail: () => request("/api/v1/notifications/test-email", { method: "POST" }),
    createRoutine: (body) => request("/api/v1/routines", { method: "POST", body: JSON.stringify(body) }),
    updateRoutine: (id, body) => request(`/api/v1/routines/${id}`, { method: "PUT", body: JSON.stringify(body) }),
    deleteRoutine: (id) => request(`/api/v1/routines/${id}`, { method: "DELETE" }),
    loadSamples: () => request("/api/v1/routines/sample", { method: "POST" }),
    toggleCheckin: (routineId, checkinDate) =>
      request("/api/v1/checkins/toggle", {
        method: "POST",
        body: JSON.stringify({ routine_id: routineId, checkin_date: checkinDate || null }),
      }),
    importJson: (payload) => request("/api/v1/backup/import/json", { method: "POST", body: JSON.stringify(payload) }),
    importCsv: (file, replaceExisting) => {
      const fd = new FormData();
      fd.append("file", file);
      return request(`/api/v1/backup/import/csv?replace_existing=${replaceExisting ? "true" : "false"}`, {
        method: "POST",
        body: fd,
      });
    },
  };
})(window);
