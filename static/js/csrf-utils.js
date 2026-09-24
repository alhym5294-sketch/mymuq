/**
 * CSRF Token Utility Functions
 * Unified CSRF token handling for HttpOnly cookies
 */

/**
 * Get CSRF token from meta tag (works with HttpOnly cookies)
 * @returns {string} CSRF token or empty string
 */
function getCsrfTokenFromMeta() {
    const metaTag = document.querySelector('meta[name="csrf-token"]');
    if (metaTag) {
        return metaTag.getAttribute('content');
    }
    return '';
}

/**
 * Get CSRF token from form input (csrfmiddlewaretoken)
 * @returns {string} CSRF token or empty string
 */
function getCsrfTokenFromForm() {
    const formInput = document.querySelector('[name=csrfmiddlewaretoken]');
    if (formInput) {
        return formInput.value;
    }
    return '';
}

/**
 * Get CSRF token from cookie (fallback - won't work with HttpOnly)
 * @returns {string} CSRF token or empty string
 */
function getCsrfTokenFromCookie() {
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'csrftoken') {
            return decodeURIComponent(value);
        }
    }
    return '';
}

/**
 * Get CSRF token using unified approach
 * Priority: meta tag > form input > cookie
 * @returns {string} CSRF token or empty string
 */
function getCsrfToken() {
    // Try meta tag first (works with HttpOnly cookies)
    const token = getCsrfTokenFromMeta();
    if (token) {
        return token;
    }
    
    // Try form input (works with HttpOnly cookies)
    const formToken = getCsrfTokenFromForm();
    if (formToken) {
        return formToken;
    }
    
    // Fallback to cookie (won't work with HttpOnly, but kept for compatibility)
    const cookieToken = getCsrfTokenFromCookie();
    if (cookieToken) {
        console.warn('CSRF token retrieved from cookie - this won\'t work with HttpOnly cookies');
        return cookieToken;
    }
    
    console.error('Unable to retrieve CSRF token');
    return '';
}

/**
 * Add CSRF token to fetch request headers
 * @param {Object} headers - Existing headers object
 * @returns {Object} Headers with CSRF token
 */
function addCsrfTokenToHeaders(headers = {}) {
    const token = getCsrfToken();
    if (token) {
        headers['X-CSRFToken'] = token;
    }
    return headers;
}

/**
 * Add CSRF token to form data
 * @param {FormData} formData - Existing FormData object
 * @returns {FormData} FormData with CSRF token
 */
function addCsrfTokenToFormData(formData) {
    const token = getCsrfToken();
    if (token) {
        formData.append('csrfmiddlewaretoken', token);
    }
    return formData;
}

// Export functions for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        getCsrfToken,
        getCsrfTokenFromMeta,
        getCsrfTokenFromForm,
        getCsrfTokenFromCookie,
        addCsrfTokenToHeaders,
        addCsrfTokenToFormData
    };
}
