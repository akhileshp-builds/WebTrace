import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 45000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('webtrace_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      const refresh = localStorage.getItem('webtrace_refresh_token');
      if (refresh) {
        originalRequest._retry = true;
        try {
          const res = await axios.post('/api/auth/token/refresh/', { refresh });
          const newAccess = res.data.access;
          localStorage.setItem('webtrace_access_token', newAccess);
          if (res.data.refresh) {
            localStorage.setItem('webtrace_refresh_token', res.data.refresh);
          }
          originalRequest.headers.Authorization = `Bearer ${newAccess}`;
          return api(originalRequest);
        } catch {
          localStorage.removeItem('webtrace_access_token');
          localStorage.removeItem('webtrace_refresh_token');
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;
