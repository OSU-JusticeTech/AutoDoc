import axios from "axios";

const tokenKey = "autodoc-token";
let authRequestHandler = null;

export function getAuthToken() {
  return sessionStorage.getItem(tokenKey);
}

export function setAuthToken(token) {
  if (token) {
    sessionStorage.setItem(tokenKey, token);
  } else {
    sessionStorage.removeItem(tokenKey);
  }
}

export function setAuthRequestHandler(handler) {
  authRequestHandler = handler;
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "",
});

function isAuthRequest(config) {
  return config.url?.startsWith("/api/auth/");
}

api.interceptors.request.use(async (config) => {
  if (!isAuthRequest(config) && !config.skipAuthRenewal && authRequestHandler) {
    await authRequestHandler();
  }

  const token = getAuthToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
    config.authToken = token;
  }
  return config;
});

export default api;
