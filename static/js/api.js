/**
 * API Utility Module
 * 
 * Handles all API calls with authentication, error handling, and token refresh.
 */

class ApiClient {
    constructor() {
        this.baseUrl = '/api';
        this.defaultHeaders = {
            'Content-Type': 'application/json',
        };
    }

    /**
     * Get the access token from localStorage
     */
    getAccessToken() {
        return localStorage.getItem('access_token');
    }

    /**
     * Get the refresh token from localStorage
     */
    getRefreshToken() {
        return localStorage.getItem('refresh_token');
    }

    /**
     * Check if user is authenticated
     */
    isAuthenticated() {
        return !!this.getAccessToken();
    }

    /**
     * Get headers with authentication
     */
    getHeaders(includeAuth = true) {
        const headers = { ...this.defaultHeaders };
        
        if (includeAuth) {
            const token = this.getAccessToken();
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }
        }
        
        // Add CSRF token for non-GET requests
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }
        
        return headers;
    }

    /**
     * Refresh the access token
     */
    async refreshToken() {
        const refreshToken = this.getRefreshToken();
        
        if (!refreshToken) {
            throw new Error('No refresh token available');
        }

        try {
            const response = await fetch(`${this.baseUrl}/auth/refresh/`, {
                method: 'POST',
                headers: this.defaultHeaders,
                body: JSON.stringify({ refresh: refreshToken })
            });

            if (response.ok) {
                const data = await response.json();
                localStorage.setItem('access_token', data.access);
                return data.access;
            } else {
                // Refresh failed, clear tokens and redirect to login
                this.clearTokens();
                window.location.href = '/login/';
                throw new Error('Token refresh failed');
            }
        } catch (error) {
            this.clearTokens();
            window.location.href = '/login/';
            throw error;
        }
    }

    /**
     * Clear all stored tokens
     */
    clearTokens() {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        localStorage.removeItem('user');
    }

    /**
     * Make an API request
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const includeAuth = options.includeAuth !== false;
        
        const config = {
            ...options,
            headers: {
                ...this.getHeaders(includeAuth),
                ...options.headers,
            },
        };

        try {
            let response = await fetch(url, config);

            // If unauthorized, try to refresh token
            if (response.status === 401 && includeAuth) {
                try {
                    await this.refreshToken();
                    // Retry request with new token
                    config.headers['Authorization'] = `Bearer ${this.getAccessToken()}`;
                    response = await fetch(url, config);
                } catch (refreshError) {
                    throw refreshError;
                }
            }

            const data = await response.json();

            if (!response.ok) {
                throw new ApiError(
                    data.detail || data.message || 'Request failed',
                    response.status,
                    data
                );
            }

            return data;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError('Network error', 0, { originalError: error.message });
        }
    }

    // ==================== AUTHENTICATION ====================

    /**
     * Login user
     */
    async login(email, password) {
        const data = await this.request('/auth/login/', {
            method: 'POST',
            includeAuth: false,
            body: JSON.stringify({ email, password }),
        });
        
        localStorage.setItem('access_token', data.access);
        localStorage.setItem('refresh_token', data.refresh);
        
        return data;
    }

    /**
     * Register new user
     */
    async register(userData) {
        const data = await this.request('/auth/register/', {
            method: 'POST',
            includeAuth: false,
            body: JSON.stringify(userData),
        });
        
        localStorage.setItem('access_token', data.access);
        localStorage.setItem('refresh_token', data.refresh);
        
        return data;
    }

    /**
     * Logout user
     */
    async logout() {
        try {
            await this.request('/auth/logout/', {
                method: 'POST',
            });
        } finally {
            this.clearTokens();
        }
    }

    /**
     * Get current user
     */
    async getCurrentUser() {
        return await this.request('/auth/me/');
    }

    // ==================== COURSES ====================

    /**
     * Get all courses
     */
    async getCourses(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/courses/?${queryString}` : '/courses/';
        return await this.request(endpoint);
    }

    /**
     * Get course details
     */
    async getCourse(slug) {
        return await this.request(`/courses/${slug}/`);
    }

    /**
     * Enroll in a course
     */
    async enrollInCourse(slug) {
        return await this.request(`/courses/${slug}/enroll/`, {
            method: 'POST',
        });
    }

    // ==================== DASHBOARD ====================

    /**
     * Get dashboard stats
     */
    async getDashboardStats() {
        return await this.request('/dashboard/stats/');
    }

    /**
     * Get my courses
     */
    async getMyCourses() {
        return await this.request('/dashboard/my-courses/');
    }

    /**
     * Get recent activity
     */
    async getRecentActivity() {
        return await this.request('/dashboard/activity/');
    }
}

/**
 * Custom API Error class
 */
class ApiError extends Error {
    constructor(message, status, data) {
        super(message);
        this.name = 'ApiError';
        this.status = status;
        this.data = data;
    }
}

// Create global API client instance
const api = new ApiClient();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { ApiClient, ApiError, api };
}
