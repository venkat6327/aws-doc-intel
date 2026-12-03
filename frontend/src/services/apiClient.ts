import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Attach Cognito JWT (or local dev user header) to every request
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('docintel_id_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  } else {
    config.headers['X-Dev-User-Id'] = 'user-1';
  }
  return config;
});

// Normalize backend AppError JSON into readable Error messages
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const backendMessage = error.response?.data?.error?.message;
    const message = backendMessage || error.message || 'An unexpected API error occurred.';
    return Promise.reject(new Error(message));
  }
);