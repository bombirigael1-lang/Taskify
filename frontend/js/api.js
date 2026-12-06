/**
 * Client HTTP centralisé pour communiquer avec l'API REST FastAPI (/api/v1).
 */
(function (global) {
  "use strict";

  const TOKEN_STORAGE_KEY = "mytasks_access_token";

  function resolveApiBaseUrl() {
    if (global.MYTASKS_API_URL) {
      return global.MYTASKS_API_URL.replace(/\/$/, "");
    }
    const { protocol, hostname, port } = global.location;
    const staticDevPorts = new Set(["3000", "4173", "5173", "5500", "5501"]);
    if (protocol.startsWith("http")) {
      if (staticDevPorts.has(port) && hostname) {
        return `${protocol}//${hostname}:8000/api/v1`;
      }
      return "/api/v1";
    }
    return "http://127.0.0.1:8000/api/v1";
  }

  const API_BASE_URL = resolveApiBaseUrl();

  function getToken() {
    return global.sessionStorage.getItem(TOKEN_STORAGE_KEY) || global.localStorage.getItem(TOKEN_STORAGE_KEY);
  }

  function setToken(token) {
    global.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  }

  function clearToken() {
    global.localStorage.removeItem(TOKEN_STORAGE_KEY);
    global.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  }

  function extractErrorMessage(payload, statusCode) {
    if (payload && typeof payload === "object") {
      if (Array.isArray(payload.errors) && payload.errors.length > 0) {
        return payload.errors[0].message || payload.detail || "Données invalides.";
      }
      if (typeof payload.detail === "string") {
        return payload.detail;
      }
    }
    if (statusCode === 401) return "Session expirée ou non autorisée.";
    if (statusCode === 404) return "Ressource introuvable.";
    return "Une erreur est survenue lors de la communication avec le serveur.";
  }

  async function apiRequest(path, options = {}) {
    const { method = "GET", body = null, auth = true, redirectOn401 = true } = options;
    const headers = {};
    if (body !== null) {
      headers["Content-Type"] = "application/json";
    }
    if (auth) {
      const token = getToken();
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
    }

    let response;
    try {
      response = await global.fetch(`${API_BASE_URL}${path}`, {
        method,
        headers,
        body: body !== null ? JSON.stringify(body) : undefined,
      });
    } catch (_networkError) {
      throw new Error("Impossible de joindre le serveur API. Vérifiez que le backend FastAPI est démarré.");
    }

    if (response.status === 204) {
      return null;
    }

    let data = null;
    try {
      data = await response.json();
    } catch (_parseErr) {
      data = null;
    }

    if (!response.ok) {
      if (
        response.status === 401 &&
        auth &&
        redirectOn401 &&
        !global.__MYTASKS_LOGGING_OUT &&
        !path.startsWith("/auth/login") &&
        !path.startsWith("/auth/register")
      ) {
        clearToken();
        if (!global.location.pathname.endsWith("login.html")) {
          global.location.href = "login.html?expired=1";
        }
      }
      const err = new Error(extractErrorMessage(data, response.status));
      err.status = response.status;
      err.payload = data;
      throw err;
    }

    return data;
  }

  const authApi = {
    register: (payload) => apiRequest("/auth/register", { method: "POST", body: payload, auth: false }),
    login: (payload) => apiRequest("/auth/login", { method: "POST", body: payload, auth: false }),
    logout: (options = {}) => apiRequest("/auth/logout", { method: "POST", redirectOn401: false, ...options }),
    me: (options = {}) => apiRequest("/auth/me", options),
    updateMe: (payload) => apiRequest("/auth/me", { method: "PATCH", body: payload }),
  };

  const tasksApi = {
    list: (params = {}) => {
      const searchParams = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== null && value !== undefined && value !== "") {
          searchParams.set(key, String(value));
        }
      });
      const qs = searchParams.toString();
      return apiRequest(`/tasks${qs ? `?${qs}` : ""}`);
    },
    get: (taskId) => apiRequest(`/tasks/${taskId}`),
    create: (payload) => apiRequest("/tasks", { method: "POST", body: payload }),
    update: (taskId, payload) => apiRequest(`/tasks/${taskId}`, { method: "PUT", body: payload }),
    patch: (taskId, payload) => apiRequest(`/tasks/${taskId}`, { method: "PATCH", body: payload }),
    remove: (taskId) => apiRequest(`/tasks/${taskId}`, { method: "DELETE" }),
  };

  const categoriesApi = {
    list: () => apiRequest("/categories"),
    create: (payload) => apiRequest("/categories", { method: "POST", body: payload }),
    update: (categoryId, payload) => apiRequest(`/categories/${categoryId}`, { method: "PUT", body: payload }),
    remove: (categoryId) => apiRequest(`/categories/${categoryId}`, { method: "DELETE" }),
  };

  const statsApi = {
    dashboard: () => apiRequest("/stats/dashboard"),
  };

  global.MyTasksApi = {
    API_BASE_URL,
    authApi,
    categoriesApi,
    clearToken,
    getToken,
    setToken,
    statsApi,
    tasksApi,
  };
})(window);
