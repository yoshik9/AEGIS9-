/**
 * Axios API Client
 * -----------------
 * Configured base Axios instance used by all API modules.
 *
 * All API calls in this project go through this client — never import
 * axios directly in a component or hook.
 *
 * Features:
 *   - Base URL from environment variable (VITE_API_BASE_URL)
 *   - Automatic JSON content-type
 *   - Request interceptor: attaches X-Request-ID header
 *   - Response interceptor: unwraps APIResponse<T> envelope
 *   - Centralized error normalization
 */

import axios, {
  type AxiosInstance,
  type AxiosResponse,
  type InternalAxiosRequestConfig,
} from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15_000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ── Request Interceptor ────────────────────────────────────────────────────────
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    // Attach a unique request ID so logs can be correlated with backend logs
    config.headers['X-Request-ID'] = crypto.randomUUID();
    return config;
  },
  (error) => Promise.reject(error),
);

// ── Response Interceptor ───────────────────────────────────────────────────────
apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error) => {
    // Normalize error shape for consistent handling in the UI
    const message =
      error.response?.data?.detail?.message ??
      error.response?.data?.message ??
      error.message ??
      'An unexpected error occurred';

    const normalizedError = new Error(message) as Error & { statusCode?: number };
    normalizedError.statusCode = error.response?.status;

    return Promise.reject(normalizedError);
  },
);

export default apiClient;
