/**
 * AJAX helper - GET request
 */
async function apiGet(url, params = {}) {
    const query = new URLSearchParams(params).toString();
    const fullUrl = query ? `${url}?${query}` : url;
    const res = await fetch(fullUrl);
    if (!res.ok) {
        const err = await res.json().catch(() => ({ message: 'Request failed' }));
        throw new Error(err.message || `HTTP ${res.status}`);
    }
    return res.json();
}

/**
 * AJAX helper - POST request
 */
async function apiPost(url, data = {}) {
    const isFormData = data instanceof FormData;
    const options = {
        method: 'POST',
        body: isFormData ? data : JSON.stringify(data),
    };
    if (!isFormData) {
        options.headers = { 'Content-Type': 'application/json' };
    }
    const res = await fetch(url, options);
    if (!res.ok) {
        const err = await res.json().catch(() => ({ message: 'Request failed' }));
        throw new Error(err.message || `HTTP ${res.status}`);
    }
    return res.json();
}

/**
 * AJAX helper - DELETE request
 */
async function apiDelete(url) {
    const res = await fetch(url, { method: 'DELETE' });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ message: 'Request failed' }));
        throw new Error(err.message || `HTTP ${res.status}`);
    }
    return res.json();
}

/**
 * Show a bootstrap toast notification (falls back to alert)
 */
function showNotification(message, type = 'info') {
    const container = document.querySelector('.flash-container');
    if (container) {
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.role = 'alert';
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        container.appendChild(alert);
        setTimeout(() => alert.remove(), 5000);
    }
}

/**
 * Format a date string
 */
function formatDate(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' });
}

/**
 * Format datetime string
 */
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleString('zh-CN');
}

/**
 * Get stress level name in Chinese
 */
function stressLevelName(level) {
    const map = { green: '正常', yellow: '关注', orange: '预警', red: '警报' };
    return map[level] || level;
}

/**
 * Get stress level color
 */
function stressLevelColor(level) {
    const map = { green: '#2b8a3e', yellow: '#e67700', orange: '#e8590c', red: '#c92a2a' };
    return map[level] || '#666';
}
