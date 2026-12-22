/**
 * Web Push Notifications System (MUQANO)
 * - Service worker registered at /sw.js with root scope (served by Django)
 * - Subscription is created only on explicit user action (enable button)
 * - Subscription stored server-side (endpoint + p256dh + auth + user + device)
 * - Test button reports real server/push-service result
 */

class PushNotificationManager {
    constructor() {
        this.vapidPublicKey = null;
        this.subscription = null;
        this.isSupported = ('serviceWorker' in navigator) && ('PushManager' in window);
    }

    async getRegistration() {
        return navigator.serviceWorker.register('/sw.js', { scope: '/' });
    }

    async getVapidPublicKey() {
        try {
            const response = await fetch('/api/push/vapid-key/');
            if (!response.ok) return null;
            const data = await response.json();
            if (!data.enabled || !data.publicKey) return null;
            this.vapidPublicKey = data.publicKey;
            return this.vapidPublicKey;
        } catch (e) {
            return null;
        }
    }

    /**
     * Full enable flow (called from a click handler so the permission
     * prompt is a user gesture). Returns {success, error?, message?}.
     */
    async enablePush() {
        if (!this.isSupported) {
            return { success: false, error: 'unsupported', message: 'متصفحك لا يدعم الإشعارات' };
        }
        if (!('Notification' in window)) {
            return { success: false, error: 'unsupported', message: 'متصفحك لا يدعم الإشعارات' };
        }

        const key = this.vapidPublicKey || await this.getVapidPublicKey();
        if (!key) {
            return { success: false, error: 'vapid_missing', message: 'الإشعارات غير مفعّلة على الخادم (مفاتيح VAPID غير مضبوطة)' };
        }

        let permission = Notification.permission;
        if (permission === 'denied') {
            return { success: false, error: 'permission_denied', message: 'تم رفض إذن الإشعارات من المتصفح. فعّله من إعدادات الموقع ثم أعد المحاولة' };
        }
        if (permission !== 'granted') {
            permission = await Notification.requestPermission();
            if (permission !== 'granted') {
                return { success: false, error: 'permission_denied', message: 'لم يتم منح إذن الإشعارات' };
            }
        }

        try {
            const registration = await this.getRegistration();
            await navigator.serviceWorker.ready;

            let subscription = await registration.pushManager.getSubscription();
            if (!subscription) {
                subscription = await registration.pushManager.subscribe({
                    userVisibleOnly: true,
                    applicationServerKey: this.urlBase64ToUint8Array(key),
                });
            }
            this.subscription = subscription;

            const result = await this.sendSubscriptionToServer(subscription);
            if (!result || !result.success) {
                return { success: false, error: (result && result.error) || 'server_error',
                         message: (result && result.message) || 'فشل حفظ الاشتراك على الخادم' };
            }
            return { success: true, subscriptionId: result.subscriptionId };
        } catch (error) {
            console.error('Push subscription error:', error);
            return { success: false, error: 'subscribe_failed', message: 'تعذّر إنشاء الاشتراك: ' + (error.message || error) };
        }
    }

    async disablePush() {
        try {
            const registration = await navigator.serviceWorker.getRegistration('/');
            const subscription = this.subscription ||
                (registration && await registration.pushManager.getSubscription());
            if (!subscription) {
                return { success: true, alreadyUnsubscribed: true };
            }
            const result = await this.sendUnsubscriptionToServer(subscription);
            await subscription.unsubscribe();
            if (registration) {
                await registration.sync && registration.sync.unregister &&
                    registration.sync.unregister('push').catch(() => {});
            }
            this.subscription = null;
            return { success: !result || result.success !== false };
        } catch (error) {
            console.error('Push unsubscription error:', error);
            return { success: false, error: error.message };
        }
    }

    async sendSubscriptionToServer(subscription) {
        try {
            const json = subscription.toJSON();
            const response = await fetch('/api/push/subscribe/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    endpoint: json.endpoint,
                    keys: json.keys,
                    expirationTime: json.expirationTime || null
                })
            });
            return await response.json();
        } catch (error) {
            console.error('Error sending subscription to server:', error);
            return { success: false, error: 'network_error' };
        }
    }

    async sendUnsubscriptionToServer(subscription) {
        try {
            const response = await fetch('/api/push/unsubscribe/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ endpoint: subscription.endpoint })
            });
            return await response.json();
        } catch (error) {
            console.error('Error sending unsubscription to server:', error);
            return { success: false, error: 'network_error' };
        }
    }

    async getSubscriptionState() {
        if (!this.isSupported) return { subscribed: false, supported: false };
        try {
            const registration = await navigator.serviceWorker.getRegistration('/');
            const subscription = registration && await registration.pushManager.getSubscription();
            this.subscription = subscription;
            return {
                subscribed: !!subscription,
                supported: true,
                permission: ('Notification' in window) ? Notification.permission : 'unsupported'
            };
        } catch (e) {
            return { subscribed: false, supported: this.isSupported, error: e.message };
        }
    }

    async testPush() {
        try {
            const response = await fetch('/api/push/test/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'X-CSRFToken': this.getCsrfToken() }
            });
            const data = await response.json();
            return data;
        } catch (e) {
            return { success: false, error: 'network_error', message: 'تعذّر الاتصال بالخادم' };
        }
    }

    async listDevices() {
        try {
            const response = await fetch('/api/push/subscriptions/', { credentials: 'same-origin' });
            return await response.json();
        } catch (e) {
            return { count: 0, subscriptions: [], error: 'network_error' };
        }
    }

    async removeDevice(subscriptionId) {
        try {
            const response = await fetch('/api/push/subscriptions/' + subscriptionId + '/', {
                method: 'DELETE',
                credentials: 'same-origin',
                headers: { 'X-CSRFToken': this.getCsrfToken() }
            });
            return await response.json();
        } catch (e) {
            return { success: false, error: 'network_error' };
        }
    }

    urlBase64ToUint8Array(base64String) {
        const padding = '='.repeat((4 - base64String.length % 4) % 4);
        const base64 = (base64String + padding)
            .replace(/-/g, '+')
            .replace(/_/g, '/');

        const rawData = window.atob(base64);
        const outputArray = new Uint8Array(rawData.length);

        for (let i = 0; i < rawData.length; ++i) {
            outputArray[i] = rawData.charCodeAt(i);
        }

        return outputArray;
    }

    getCsrfToken() {
        const metaTag = document.querySelector('meta[name="csrf-token"]');
        if (metaTag) {
            const content = metaTag.getAttribute('content') || '';
            // Some pages render {% csrf_token %} inside the meta (full <input> HTML)
            const m = content.match(/value="([^"]+)"/);
            if (m) return m[1];
            if (content && !content.includes('<')) return content;
        }
        const formInput = document.querySelector('[name=csrfmiddlewaretoken]');
        if (formInput) {
            return formInput.value;
        }
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [name, value] = cookie.trim().split('=');
            if (name === 'csrftoken') {
                return decodeURIComponent(value);
            }
        }
        return '';
    }

    showLocalNotification(title, options = {}) {
        if ('Notification' in window && Notification.permission === 'granted') {
            const notification = new Notification(title, {
                icon: '/static/images/favicon.svg',
                badge: '/static/images/favicon.svg',
                ...options
            });

            notification.onclick = (event) => {
                event.preventDefault();
                if (options.data && options.data.link) {
                    window.location.href = options.data.link;
                }
                notification.close();
            };

            setTimeout(() => notification.close(), 5000);
            return notification;
        }
    }
}

// Toast Notification Display
class ToastManager {
    constructor() {
        this.container = this.createContainer();
    }

    createContainer() {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 9999;
                display: flex;
                flex-direction: column;
                gap: 10px;
            `;
            document.body.appendChild(container);
        }
        return container;
    }

    show(title, message, type = 'info', duration = 5000, link = null) {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.style.cssText = `
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 16px 20px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
            display: flex;
            align-items: center;
            gap: 12px;
            min-width: 300px;
            max-width: 400px;
            animation: slideIn 0.3s ease-out;
            cursor: pointer;
        `;

        const icon = this.getIcon(type);
        const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[c]));
        toast.innerHTML = `
            <div style="font-size: 24px;">${icon}</div>
            <div style="flex: 1;">
                <div style="font-weight: bold; margin-bottom: 4px;">${esc(title)}</div>
                <div style="font-size: 14px; opacity: 0.9;">${esc(message)}</div>
            </div>
            <button style="background: none; border: none; color: white; font-size: 20px; cursor: pointer;">&times;</button>
        `;

        toast.addEventListener('click', () => {
            if (link) {
                window.location.href = link;
            }
            this.dismiss(toast);
        });

        const closeBtn = toast.querySelector('button');
        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.dismiss(toast);
        });

        this.container.appendChild(toast);

        if (duration > 0) {
            setTimeout(() => this.dismiss(toast), duration);
        }

        return toast;
    }

    getIcon(type) {
        const icons = {
            info: 'ℹ️',
            success: '✅',
            warning: '⚠️',
            error: '❌',
            message: '💬',
            property: '🏠',
            rating: '⭐',
            subscription: '💳',
            auction: '🔨',
            system: '⚙️'
        };
        return icons[type] || 'ℹ️';
    }

    dismiss(toast) {
        toast.style.animation = 'slideOut 0.3s ease-in';
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
    .toast { backdrop-filter: blur(10px); }
    .toast-success { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%) !important; }
    .toast-error { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%) !important; }
    .toast-warning { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%) !important; }
    .toast-message { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%) !important; }
`;
document.head.appendChild(style);

const pushManager = new PushNotificationManager();
const toastManager = new ToastManager();

// Wire generic enable/disable buttons (any page)
document.addEventListener('DOMContentLoaded', async () => {
    const enableBtn = document.getElementById('push-permission-btn') ||
                      document.getElementById('push-enable-btn');
    const testBtn = document.getElementById('push-test-btn');
    const disableBtn = document.getElementById('push-disable-btn');

    const state = await pushManager.getSubscriptionState();

    const refreshUi = (subscribed) => {
        if (enableBtn) enableBtn.style.display = subscribed ? 'none' : '';
        if (disableBtn) disableBtn.style.display = subscribed ? '' : 'none';
        if (testBtn) testBtn.style.display = subscribed ? '' : 'none';
    };
    refreshUi(state.subscribed);

    if (enableBtn) {
        enableBtn.addEventListener('click', async () => {
            enableBtn.disabled = true;
            enableBtn.textContent = 'جارٍ التفعيل...';
            const result = await pushManager.enablePush();
            enableBtn.disabled = false;
            enableBtn.textContent = 'تفعيل إشعارات المتصفح';
            if (result.success) {
                toastManager.show('تم التفعيل', 'تم تفعيل إشعارات المتصفح بنجاح', 'success');
                refreshUi(true);
                if (typeof window.refreshPushDevices === 'function') window.refreshPushDevices();
            } else {
                toastManager.show('تعذّر التفعيل', result.message || result.error || 'حدث خطأ', 'error');
            }
        });
    }

    if (testBtn) {
        testBtn.addEventListener('click', async () => {
            testBtn.disabled = true;
            testBtn.textContent = 'جارٍ الاختبار...';
            const result = await pushManager.testPush();
            testBtn.disabled = false;
            testBtn.textContent = 'إرسال إشعار تجريبي';
            if (result.success) {
                toastManager.show('نجح الاختبار', 'قبلت خدمة Push الإشعار وسيصلك خلال ثوانٍ', 'success');
            } else {
                const msg = result.message || result.error ||
                    (result.errors && result.errors.length ? JSON.stringify(result.errors[0]) : 'فشل الإرسال');
                toastManager.show('فشل الاختبار', String(msg), 'error');
            }
        });
    }

    if (disableBtn) {
        disableBtn.addEventListener('click', async () => {
            if (!confirm('إلغاء اشتراك إشعارات المتصفح لهذا الجهاز؟')) return;
            const result = await pushManager.disablePush();
            if (result.success) {
                toastManager.show('تم الإلغاء', 'تم إلغاء اشتراك الإشعارات لهذا الجهاز', 'info');
                refreshUi(false);
                if (typeof window.refreshPushDevices === 'function') window.refreshPushDevices();
            } else {
                toastManager.show('خطأ', 'تعذّر إلغاء الاشتراك', 'error');
            }
        });
    }

    // If a push arrives while the page is open, show a toast + refresh badge
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.addEventListener('message', (event) => {
            const msg = event.data || {};
            if (msg.type === 'push_received') {
                const p = msg.payload || {};
                toastManager.show(p.title || 'إشعار جديد', p.body || '',
                    p.type || 'info', 6000, p.link || null);
                if (typeof window.refreshUnreadCount === 'function') window.refreshUnreadCount();
            }
        });
    }
});

// Export for use in other scripts
window.pushManager = pushManager;
window.toastManager = toastManager;
