import axios from 'axios';

export const API_BASE_URL = (
  process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1'
).replace(/\/+$/, '');

export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, '');

/**
 * Generates the tenant-scoped embeddable chat widget <script> tag using
 * the active frontend and backend origins.
 * @param {string} tenantId
 * @returns {string}
 */
export function buildWidgetEmbedSnippet(tenantId = 'ten_your_id') {
  const frontendOrigin =
    typeof window !== 'undefined' && window.location?.origin
      ? window.location.origin
      : 'https://your-orvan-app.vercel.app';

  return `<script 
  src="${frontendOrigin}/widget.js" 
  data-tenant-id="${tenantId || 'ten_your_id'}"
  data-api-base="${API_ORIGIN}"
  async>
</script>`;
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor: Attach JWT Bearer token and X-Tenant-ID
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('orvan_token');
    const tenantId = localStorage.getItem('orvan_tenant_id');

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    if (tenantId) {
      config.headers['X-Tenant-ID'] = tenantId;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Handle auth expiration
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Clear token if expired or invalid
      localStorage.removeItem('orvan_token');
      localStorage.removeItem('orvan_tenant_id');
      localStorage.removeItem('orvan_user');
      if (window.location.pathname.startsWith('/dashboard')) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
