import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/';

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

// Handle 401 unauthorized errors with auto-refresh queue
API.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (!error.response || !originalRequest) {
      return Promise.reject(error);
    }

    const isAuthEndpoint =
      originalRequest.url?.includes('tracker/login/') ||
      originalRequest.url?.includes('tracker/register/') ||
      originalRequest.url?.includes('tracker/token/refresh/');

    if (error.response.status === 401 && !originalRequest._retry && !isAuthEndpoint) {
      const refreshToken = localStorage.getItem('refresh_token');

      if (!refreshToken) {
        logoutUser();
        if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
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
        const refreshResponse = await axios.post(`${API_BASE_URL}tracker/token/refresh/`, {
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
        if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
          window.location.href = '/login';
        }
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// === Auth APIs ===
export const loginUser = (data) => API.post('tracker/login/', data);
export const registerUser = (data) => API.post('tracker/register/', data);
export const refreshTokenRequest = (refreshToken) =>
  axios.post(`${API_BASE_URL}tracker/token/refresh/`, { refresh: refreshToken });

export const logoutUser = () => {
  const refreshToken = localStorage.getItem('refresh_token');
  if (refreshToken) {
    try {
      axios.post(`${API_BASE_URL}tracker/logout/`, { refresh_token: refreshToken });
    } catch (e) {
      // ignore network errors on fire-and-forget logout
    }
  }
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('finsight_user');
  delete API.defaults.headers.common['Authorization'];
};

export const getProfile = () => API.get('tracker/profile/');
export const updateProfile = (data) => API.put('tracker/profile/', data);
export const changePassword = (data) => API.post('tracker/change-password/', data);

// === Income APIs ===
export const getIncomes = (params) => API.get('tracker/incomes/', { params });
export const postIncome = (data) => API.post('tracker/incomes/create/', data);
export const updateIncome = (id, data) => API.patch(`tracker/incomes/${id}/`, data);
export const deleteIncome = (id) => API.delete(`tracker/incomes/${id}/`);

// === Expense APIs ===
export const getExpense = (params) => API.get('tracker/expenses/', { params });
export const getExpenses = (params) => API.get('tracker/expenses/', { params });
export const postExpense = (data) => API.post('tracker/expenses/create/', data);
export const updateExpense = (id, data) => API.patch(`tracker/expenses/${id}/`, data);
export const deleteExpense = (id) => API.delete(`tracker/expenses/${id}/`);

// === Budget APIs ===
export const getBudgets = (params) => API.get('tracker/budgets/', { params });
export const postBudget = (data) => API.post('tracker/budgets/', data);
export const updateBudget = (id, data) => API.patch(`tracker/budgets/${id}/`, data);
export const deleteBudget = (id) => API.delete(`tracker/budgets/${id}/`);

// === Transactions APIs (Unified Pagination, Filtering, Search & CSV) ===
export const getTransactions = (params) => API.get('tracker/transactions/', { params });
export const exportTransactionsCSV = (params) =>
  API.get('tracker/transactions/', {
    params: { ...params, export: 'csv' },
    responseType: 'blob',
  });

// === Analytics APIs ===
export const getAnalyticsSummary = (params) => API.get('tracker/analytics/summary/', { params });

export default API;
