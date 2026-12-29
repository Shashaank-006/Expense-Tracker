import axios from 'axios';

const rawBase = import.meta.env.VITE_API_URL || 'http://localhost:8000/';
const API_BASE_URL = rawBase.endsWith('/') ? rawBase : `${rawBase}/`;

const API = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach JWT access token to every request
API.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    if (config.data instanceof FormData) {
      delete config.headers['Content-Type'];
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Concurrency queue for token refresh
let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

const PUBLIC_AUTH_PATHS = ['/login', '/register', '/verify-email', '/forgot-password', '/reset-password'];

// Handle 401 unauthorized errors with auto-refresh queue
API.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (!error.response || !originalRequest) {
      return Promise.reject(error);
    }

    const url = originalRequest.url || '';
    const isAuthEndpoint =
      url.includes('api/v1/auth/login') ||
      url.includes('api/v1/auth/register') ||
      url.includes('api/v1/auth/token/refresh') ||
      url.includes('api/v1/auth/verify-email') ||
      url.includes('api/v1/auth/resend-verification') ||
      url.includes('api/v1/auth/forgot-password') ||
      url.includes('api/v1/auth/reset-password');

    if (error.response.status === 401 && !originalRequest._retry && !isAuthEndpoint) {
      const refreshToken = localStorage.getItem('refresh_token');

      if (!refreshToken) {
        logoutUser();
        if (!PUBLIC_AUTH_PATHS.includes(window.location.pathname)) {
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((newToken) => {
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            return API(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const refreshResponse = await axios.post(`${API_BASE_URL}api/v1/auth/token/refresh`, {
          refresh: refreshToken,
        });

        const newAccessToken = refreshResponse.data.access;
        const newRefreshToken = refreshResponse.data.refresh;

        localStorage.setItem('access_token', newAccessToken);
        if (newRefreshToken) {
          localStorage.setItem('refresh_token', newRefreshToken);
        }

        API.defaults.headers.common['Authorization'] = `Bearer ${newAccessToken}`;
        originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;

        window.dispatchEvent(
          new CustomEvent('auth:refresh', { detail: { access: newAccessToken } })
        );

        processQueue(null, newAccessToken);
        isRefreshing = false;

        return API(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        isRefreshing = false;

        logoutUser();
        window.dispatchEvent(new CustomEvent('auth:logout'));
        if (!PUBLIC_AUTH_PATHS.includes(window.location.pathname)) {
          window.location.href = '/login';
        }
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// === Auth APIs ===
export const loginUser = (data) => API.post('api/v1/auth/login', data);
export const registerUser = (data) => API.post('api/v1/auth/register', data);
export const verifyEmail = (data) => API.post('api/v1/auth/verify-email', data);
export const resendVerification = (data) => API.post('api/v1/auth/resend-verification', data);
export const forgotPassword = (data) => API.post('api/v1/auth/forgot-password', data);
export const resetPassword = (data) => API.post('api/v1/auth/reset-password', data);
export const changePassword = (data) => API.post('api/v1/auth/change-password', data);
export const logoutAllSessions = () => API.post('api/v1/auth/logout-all');
export const refreshTokenRequest = (refreshToken) =>
  axios.post(`${API_BASE_URL}api/v1/auth/token/refresh`, { refresh: refreshToken });

export const logoutUser = () => {
  const refreshToken = localStorage.getItem('refresh_token');
  if (refreshToken) {
    try {
      axios.post(`${API_BASE_URL}api/v1/auth/logout`, { refresh_token: refreshToken });
    } catch {
      // ignore network errors on fire-and-forget logout
    }
  }
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('finsight_user');
  delete API.defaults.headers.common['Authorization'];
};

// === User Profile APIs ===
export const getProfile = () => API.get('api/v1/users/profile');
export const updateProfile = (data) => API.put('api/v1/users/profile', data);

// === Income APIs ===
export const getIncomes = (params) => API.get('api/v1/incomes', { params });
export const postIncome = (data) => API.post('api/v1/incomes', data);
export const updateIncome = (id, data) => API.patch(`api/v1/incomes/${id}`, data);
export const deleteIncome = (id) => API.delete(`api/v1/incomes/${id}`);

// === Expense APIs ===
export const getExpense = (params) => API.get('api/v1/expenses', { params });
export const getExpenses = (params) => API.get('api/v1/expenses', { params });
export const postExpense = (data) => API.post('api/v1/expenses', data);
export const updateExpense = (id, data) => API.patch(`api/v1/expenses/${id}`, data);
export const deleteExpense = (id) => API.delete(`api/v1/expenses/${id}`);

// === Budget APIs ===
export const getBudgets = (params) => API.get('api/v1/budgets', { params });
export const postBudget = (data) => API.post('api/v1/budgets', data);
export const updateBudget = (id, data) => API.patch(`api/v1/budgets/${id}`, data);
export const deleteBudget = (id) => API.delete(`api/v1/budgets/${id}`);

// === Transactions APIs (Unified Pagination, Filtering, Search & CSV) ===
export const getTransactions = (params) => API.get('api/v1/transactions', { params });
export const exportTransactionsCSV = (params) =>
  API.get('api/v1/transactions', {
    params: { ...params, export: 'csv' },
    responseType: 'blob',
  });

// === Analytics APIs ===
export const getAnalyticsSummary = (params) => API.get('api/v1/analytics/summary', { params });

export default API;
