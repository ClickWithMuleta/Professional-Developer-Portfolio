import axios from 'axios';

/**
 * Resolve API Base URL.
 * - Uses VITE_API_BASE_URL from environment.
 * - In local development, aligns 'localhost' vs '127.0.0.1' to avoid Windows loopback mismatches.
 * - In production builds, never falls back to http://localhost:8000 (avoids mixed-content / PNA prompts).
 */
export const getBaseUrl = () => {
  const isProd = typeof import.meta !== 'undefined' && Boolean(import.meta.env?.PROD);
  const configuredUrl =
    (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) ||
    (typeof process !== 'undefined' && process.env?.VITE_API_BASE_URL) ||
    '';

  if (!configuredUrl) {
    if (isProd) {
      return '';
    }
    return 'http://localhost:8000/api/v1';
  }

  const envUrl = configuredUrl.replace(/\/+$/, '');

  if (typeof window !== 'undefined' && window.location) {
    const { hostname } = window.location;
    if (hostname === '127.0.0.1' && envUrl.includes('localhost:8000')) {
      return envUrl.replace('localhost:8000', '127.0.0.1:8000');
    }
    if (hostname === 'localhost' && envUrl.includes('127.0.0.1:8000')) {
      return envUrl.replace('127.0.0.1:8000', 'localhost:8000');
    }
  }
  return envUrl;
};

export const apiClient = axios.create({
  baseURL: getBaseUrl(),
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

// Request Interceptor: Ensure dynamic baseURL alignment & guard missing production API URL
apiClient.interceptors.request.use(
  (config) => {
    const resolvedBaseUrl = getBaseUrl();
    if (!resolvedBaseUrl) {
      return Promise.reject({
        message: 'API base URL is not configured for this production build.',
        status: 503,
        details: null,
        code: 'API_NOT_CONFIGURED',
      });
    }
    config.baseURL = resolvedBaseUrl;
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Standardize API responses & errors
apiClient.interceptors.response.use(
  (response) => {
    // Unpack standard envelope if present: { success: true, data: ... }
    if (response.data && typeof response.data === 'object' && 'data' in response.data) {
      return response.data.data;
    }
    return response.data;
  },
  (error) => {
    if (error?.code === 'API_NOT_CONFIGURED') {
      return Promise.reject(error);
    }

    let normalizedError = {
      message: 'An unexpected error occurred while connecting to the server.',
      status: error.response?.status || 500,
      details: null,
      originalError: error,
    };

    if (error.response?.data?.error) {
      normalizedError = {
        message: error.response.data.error.message || normalizedError.message,
        status: error.response.status,
        details: error.response.data.error.details || null,
        code: error.response.data.error.code,
        originalError: error,
      };
    } else if (error.code === 'ECONNABORTED') {
      normalizedError.message = 'The server took too long to respond (timeout).';
    } else if (!error.response) {
      normalizedError.message = `Network error connecting to ${error.config?.baseURL || 'API'}: Backend server might be sleeping or unreachable.`;
    }

    return Promise.reject(normalizedError);
  }
);

export default apiClient;
