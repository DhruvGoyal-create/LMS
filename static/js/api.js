/**
 * API client for same-origin LMS requests.
 *
 * Uses session cookies (credentials: 'same-origin') + CSRF for browser pages.
 * JWT helpers (tokens / refresh) remain for programmatic or API-only flows.
 */

class ApiClient {
    constructor() {
        this.baseUrl = '/api';
        this.defaultHeaders = {
            'Content-Type': 'application/json',
        };
    }

    /**
     * Get the access token from localStorage (optional; not sent automatically)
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
     * True if a stored JWT exists (optional API flows). Session-only pages may still be logged in.
     */
    isAuthenticated() {
        return !!this.getAccessToken();
    }

    /**
     * Headers for JSON + CSRF (no Authorization Bearer — DRF uses SessionAuthentication)
     */
    getHeaders() {
        const headers = { ...this.defaultHeaders };

        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
        if (csrfToken) {
            headers['X-CSRFToken'] = csrfToken;
        }

        return headers;
    }

    /**
     * Refresh JWT (optional; not used by default request() path)
     */
    async refreshToken() {
        const refreshToken = this.getRefreshToken();

        if (!refreshToken) {
            throw new Error('No refresh token available');
        }

        try {
            const response = await fetch(`${this.baseUrl}/auth/refresh/`, {
                method: 'POST',
                credentials: 'same-origin',
                headers: this.defaultHeaders,
                body: JSON.stringify({ refresh: refreshToken })
            });

            if (response.ok) {
                const data = await response.json();
                localStorage.setItem('access_token', data.access);
                return data.access;
            } else {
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
     * Clear stored JWT payload (session logout is separate)
     */
    clearTokens() {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        localStorage.removeItem('user');
    }

    /**
     * Make an API request (session cookie + CSRF)
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const includeAuth = options.includeAuth !== false;

        const config = {
            ...options,
            credentials: options.credentials ?? 'same-origin',
            headers: {
                ...this.getHeaders(),
                ...(options.headers || {}),
            },
        };

        try {
            const response = await fetch(url, config);

            if (response.status === 401 && includeAuth) {
                const next = encodeURIComponent(window.location.pathname + window.location.search);
                window.location.href = '/login/?next=' + next;
                let errData = {};
                try {
                    errData = await response.json();
                } catch (e) {
                    /* empty body */
                }
                throw new ApiError(errData.detail || 'Unauthorized', 401, errData);
            }

            const data = await response.json().catch(() => ({}));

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

// Global instance for inline templates and page scripts
const api = new ApiClient();
if (typeof window !== 'undefined') {
    window.api = api;
    window.ApiClient = ApiClient;
    window.ApiError = ApiError;
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { ApiClient, ApiError, api };
}
