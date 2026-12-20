/**
 * IRAQ GYM - WebSocket Client
 * Handles real-time WebSocket connections for notifications and updates
 */

class WebSocketClient {
    constructor() {
        this.socket = null;
        this.notificationSocket = null;
        this.attendanceSocket = null;
        this.chatSocket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
    }

    /**
     * Connect to notification WebSocket
     */
    connectNotifications() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const wsUrl = `${protocol}//${host}/ws/notifications/`;

        this.notificationSocket = new WebSocket(wsUrl);

        this.notificationSocket.onopen = () => {
            console.log('[WS] Notifications connected');
            this.reconnectAttempts = 0;
            this.showConnectionStatus('online');
        };

        this.notificationSocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleNotificationMessage(data);
        };

        this.notificationSocket.onerror = (error) => {
            console.error('[WS] Notifications error:', error);
        };

        this.notificationSocket.onclose = () => {
            console.log('[WS] Notifications disconnected');
            this.showConnectionStatus('offline');
            this.attemptReconnect('notifications');
        };
    }

    /**
     * Connect to attendance WebSocket
     */
    connectAttendance() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const wsUrl = `${protocol}//${host}/ws/attendance/`;

        this.attendanceSocket = new WebSocket(wsUrl);

        this.attendanceSocket.onopen = () => {
            console.log('[WS] Attendance connected');
        };

        this.attendanceSocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleAttendanceMessage(data);
        };

        this.attendanceSocket.onerror = (error) => {
            console.error('[WS] Attendance error:', error);
        };

        this.attendanceSocket.onclose = () => {
            console.log('[WS] Attendance disconnected');
            this.attemptReconnect('attendance');
        };
    }

    /**
     * Connect to chat WebSocket
     */
    connectChat() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const wsUrl = `${protocol}//${host}/ws/chat/`;

        this.chatSocket = new WebSocket(wsUrl);

        this.chatSocket.onopen = () => {
            console.log('[WS] Chat connected');
        };

        this.chatSocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleChatMessage(data);
        };

        this.chatSocket.onerror = (error) => {
            console.error('[WS] Chat error:', error);
        };

        this.chatSocket.onclose = () => {
            console.log('[WS] Chat disconnected');
            this.attemptReconnect('chat');
        };
    }

    /**
     * Handle notification messages
     */
    handleNotificationMessage(data) {
        if (data.type === 'notification') {
            this.showNotification(data.notification);
            this.updateNotificationBadge();
        } else if (data.type === 'unread_count') {
            this.updateUnreadCount(data.count);
        }
    }

    /**
     * Handle attendance messages
     */
    handleAttendanceMessage(data) {
        if (data.type === 'attendance_update') {
            console.log('[WS] Attendance update:', data.data);
            // Trigger page refresh or update UI
            if (typeof onAttendanceUpdate === 'function') {
                onAttendanceUpdate(data.data);
            }
        }
    }

    /**
     * Handle chat messages
     */
    handleChatMessage(data) {
        if (data.type === 'chat_message') {
            console.log('[WS] Chat message:', data);
            // Update chat UI
            if (typeof onChatMessage === 'function') {
                onChatMessage(data);
            }
        }
    }

    /**
     * Show browser notification
     */
    showNotification(notification) {
        // Request permission if not granted
        if (Notification.permission === 'default') {
            Notification.requestPermission();
        }

        // Show browser notification if permission granted
        if (Notification.permission === 'granted') {
            const browserNotification = new Notification(notification.title, {
                body: notification.message,
                icon: '/static/icons/icon-192x192.png',
                badge: '/static/icons/icon-72x72.png',
                dir: 'rtl',
                lang: 'ar'
            });

            browserNotification.onclick = () => {
                window.focus();
                browserNotification.close();
            };
        }

        // Show in-app notification
        this.showInAppNotification(notification);
    }

    /**
     * Show in-app notification
     */
    showInAppNotification(notification) {
        const container = document.getElementById('notification-container');
        if (!container) return;

        const notificationElement = document.createElement('div');
        notificationElement.className = 'notification-item';
        notificationElement.innerHTML = `
            <div class="notification-content">
                <h4>${notification.title}</h4>
                <p>${notification.message}</p>
                <small>${new Date(notification.created_at).toLocaleString('ar')}</small>
            </div>
            <button class="notification-close" onclick="this.parentElement.remove()">×</button>
        `;

        container.insertBefore(notificationElement, container.firstChild);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            notificationElement.remove();
        }, 5000);
    }

    /**
     * Update notification badge
     */
    updateNotificationBadge() {
        const badge = document.getElementById('notification-badge');
        if (badge) {
            const currentCount = parseInt(badge.textContent) || 0;
            badge.textContent = currentCount + 1;
            badge.style.display = 'block';
        }
    }

    /**
     * Update unread count
     */
    updateUnreadCount(count) {
        const badge = document.getElementById('notification-badge');
        if (badge) {
            badge.textContent = count;
            badge.style.display = count > 0 ? 'block' : 'none';
        }
    }

    /**
     * Mark notification as read
     */
    markNotificationRead(notificationId) {
        if (this.notificationSocket && this.notificationSocket.readyState === WebSocket.OPEN) {
            this.notificationSocket.send(JSON.stringify({
                action: 'mark_read',
                notification_id: notificationId
            }));
        }
    }

    /**
     * Mark all notifications as read
     */
    markAllNotificationsRead() {
        if (this.notificationSocket && this.notificationSocket.readyState === WebSocket.OPEN) {
            this.notificationSocket.send(JSON.stringify({
                action: 'mark_all_read'
            }));
        }
    }

    /**
     * Send chat message
     */
    sendChatMessage(recipientId, message) {
        if (this.chatSocket && this.chatSocket.readyState === WebSocket.OPEN) {
            this.chatSocket.send(JSON.stringify({
                recipient_id: recipientId,
                message: message
            }));
        }
    }

    /**
     * Attempt to reconnect
     */
    attemptReconnect(type) {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error(`[WS] Max reconnection attempts reached for ${type}`);
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);

        console.log(`[WS] Attempting to reconnect ${type} in ${delay}ms (attempt ${this.reconnectAttempts})`);

        setTimeout(() => {
            if (type === 'notifications') {
                this.connectNotifications();
            } else if (type === 'attendance') {
                this.connectAttendance();
            } else if (type === 'chat') {
                this.connectChat();
            }
        }, delay);
    }

    /**
     * Show connection status
     */
    showConnectionStatus(status) {
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            if (status === 'online') {
                statusElement.textContent = '🟢 متصل';
                statusElement.className = 'online';
            } else {
                statusElement.textContent = '🔴 غير متصل';
                statusElement.className = 'offline';
            }
        }
    }

    /**
     * Disconnect all sockets
     */
    disconnectAll() {
        if (this.notificationSocket) {
            this.notificationSocket.close();
        }
        if (this.attendanceSocket) {
            this.attendanceSocket.close();
        }
        if (this.chatSocket) {
            this.chatSocket.close();
        }
    }
}

// Initialize WebSocket client
const wsClient = new WebSocketClient();

// Connect to WebSockets when page loads
document.addEventListener('DOMContentLoaded', () => {
    // Only connect if user is authenticated
    const isAuthenticated = document.body.getAttribute('data-authenticated') === 'true';
    
    if (isAuthenticated) {
        wsClient.connectNotifications();
        wsClient.connectAttendance();
        
        // Connect to chat only on chat pages
        if (window.location.pathname.includes('chat')) {
            wsClient.connectChat();
        }
    }
});

// Disconnect when page unloads
window.addEventListener('beforeunload', () => {
    wsClient.disconnectAll();
});
