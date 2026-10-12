/**
 * Super Admin Dashboard JavaScript
 * Modern interactive dashboard with real-time updates and animations
 */

class SuperAdminDashboard {
    constructor() {
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.setupRealTimeUpdates();
        this.setupNotifications();
        this.setupCharts();
        this.setupAnimations();
        this.setupKeyboardShortcuts();
        this.setupTooltips();
        this.setupDragAndDrop();
        this.setupLocalStorage();
    }
    
    /**
     * Setup Event Listeners
     */
    setupEventListeners() {
        // Menu Toggle
        const menuToggle = document.getElementById('menuToggle');
        const sidebar = document.getElementById('sidebar');
        
        if (menuToggle && sidebar) {
            menuToggle.addEventListener('click', () => {
                sidebar.classList.toggle('open');
            });
            
            // Close sidebar when clicking outside
            document.addEventListener('click', (e) => {
                if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
                    sidebar.classList.remove('open');
                }
            });
        }
        
        // Search functionality
        const searchInput = document.querySelector('.search-box input');
        if (searchInput) {
            searchInput.addEventListener('input', this.debounce((e) => {
                this.handleSearch(e.target.value);
            }, 300));
        }
        
        // Notification button
        const notificationBtn = document.querySelector('.notification-btn');
        if (notificationBtn) {
            notificationBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.toggleNotifications();
            });
        }
        
        // User menu
        const userMenu = document.querySelector('.user-menu');
        if (userMenu) {
            userMenu.addEventListener('click', (e) => {
                e.stopPropagation();
                this.toggleUserMenu();
            });
        }
        
        // Close dropdowns when clicking outside
        document.addEventListener('click', () => {
            this.closeAllDropdowns();
        });
        
        // Button ripple effect
        document.querySelectorAll('.btn').forEach(btn => {
            btn.addEventListener('click', this.createRipple);
        });
        
        // Card hover effects
        document.querySelectorAll('.card').forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.classList.add('hover-lift');
            });
            card.addEventListener('mouseleave', () => {
                card.classList.remove('hover-lift');
            });
        });
    }
    
    /**
     * Setup Real-time Updates
     */
    setupRealTimeUpdates() {
        // WebSocket connection for real-time updates
        if (typeof WebSocket !== 'undefined') {
            this.connectWebSocket();
        }
        
        // Polling as fallback
        this.startPolling();
    }
    
    connectWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/super-admin/`;
            
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.ws.send(JSON.stringify({
                    type: 'subscribe',
                    channels: ['stats', 'notifications', 'alerts']
                }));
            };
            
            this.ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                this.handleWebSocketMessage(data);
            };
            
            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
            };
            
            this.ws.onclose = () => {
                console.log('WebSocket disconnected, reconnecting in 5 seconds...');
                setTimeout(() => this.connectWebSocket(), 5000);
            };
        } catch (error) {
            console.error('Failed to connect WebSocket:', error);
        }
    }
    
    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'stats_update':
                this.updateStats(data.payload);
                break;
            case 'notification':
                this.showNotification(data.payload);
                break;
            case 'alert':
                this.showAlert(data.payload);
                break;
            case 'system_health':
                this.updateSystemHealth(data.payload);
                break;
        }
    }
    
    startPolling() {
        // Poll for updates every 30 seconds
        setInterval(() => {
            this.fetchUpdates();
        }, 30000);
    }
    
    async fetchUpdates() {
        try {
            const response = await fetch('/super-admin/api/updates/');
            const data = await response.json();
            
            if (data.stats) {
                this.updateStats(data.stats);
            }
            
            if (data.notifications) {
                this.updateNotifications(data.notifications);
            }
            
            if (data.system_health) {
                this.updateSystemHealth(data.system_health);
            }
        } catch (error) {
            console.error('Failed to fetch updates:', error);
        }
    }
    
    /**
     * Setup Notifications
     */
    setupNotifications() {
        // Request notification permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }
        
        // Initialize notification panel
        this.notificationPanel = document.querySelector('.notification-panel');
        this.notificationList = document.querySelector('.notification-list');
    }
    
    toggleNotifications() {
        if (this.notificationPanel) {
            this.notificationPanel.classList.toggle('open');
        }
    }
    
    showNotification(notification) {
        // Show in-app notification
        const toast = this.createToast(notification);
        document.body.appendChild(toast);
        
        // Show browser notification if permitted
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(notification.title, {
                body: notification.message,
                icon: '/static/images/logo.jpg'
            });
        }
        
        // Play sound
        this.playNotificationSound();
    }
    
    createToast(notification) {
        const toast = document.createElement('div');
        toast.className = `toast ${notification.type || 'info'}`;
        toast.innerHTML = `
            <div class="toast-content">
                <div class="toast-title">${notification.title}</div>
                <div class="toast-message">${notification.message}</div>
            </div>
            <button class="toast-close" onclick="this.parentElement.remove()">
                <span class="material-icons-round">close</span>
            </button>
        `;
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            toast.classList.add('animate-slide-out-right');
            setTimeout(() => toast.remove(), 300);
        }, 5000);
        
        return toast;
    }
    
    playNotificationSound() {
        const audio = new Audio('/static/sounds/notification.mp3');
        audio.play().catch(e => console.log('Could not play notification sound'));
    }
    
    /**
     * Setup Charts
     */
    setupCharts() {
        // Initialize charts if Chart.js is available
        if (typeof Chart !== 'undefined') {
            this.initStatCharts();
            this.initActivityChart();
            this.initPerformanceChart();
        }
    }
    
    initStatCharts() {
        // Stat card sparklines
        document.querySelectorAll('.stat-card').forEach(card => {
            const canvas = card.querySelector('canvas');
            if (canvas) {
                const ctx = canvas.getContext('2d');
                const gradient = ctx.createLinearGradient(0, 0, 0, canvas.height);
                gradient.addColorStop(0, 'rgba(13, 148, 136, 0.3)');
                gradient.addColorStop(1, 'rgba(13, 148, 136, 0)');
                
                new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                        datasets: [{
                            data: this.generateRandomData(7),
                            borderColor: '#0d9488',
                            backgroundColor: gradient,
                            fill: true,
                            tension: 0.4,
                            pointRadius: 0
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: { display: false },
                            y: { display: false }
                        }
                    }
                });
            }
        });
    }
    
    initActivityChart() {
        const activityCanvas = document.getElementById('activityChart');
        if (activityCanvas) {
            new Chart(activityCanvas, {
                type: 'bar',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Activity',
                        data: this.generateRandomData(7),
                        backgroundColor: '#0d9488',
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: { display: false }
                        },
                        x: {
                            grid: { display: false }
                        }
                    }
                }
            });
        }
    }
    
    initPerformanceChart() {
        const performanceCanvas = document.getElementById('performanceChart');
        if (performanceCanvas) {
            new Chart(performanceCanvas, {
                type: 'doughnut',
                data: {
                    labels: ['Database', 'API', 'Frontend', 'Background'],
                    datasets: [{
                        data: [30, 25, 25, 20],
                        backgroundColor: [
                            '#0d9488',
                            '#10b981',
                            '#f59e0b',
                            '#6366f1'
                        ],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                padding: 20,
                                usePointStyle: true
                            }
                        }
                    },
                    cutout: '70%'
                }
            });
        }
    }
    
    generateRandomData(count) {
        return Array.from({ length: count }, () => Math.floor(Math.random() * 100));
    }
    
    /**
     * Setup Animations
     */
    setupAnimations() {
        // Intersection Observer for scroll animations
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-fade-in');
                }
            });
        }, { threshold: 0.1 });
        
        document.querySelectorAll('.card, .stat-card').forEach(el => {
            observer.observe(el);
        });
        
        // Stagger animation for lists
        document.querySelectorAll('.stagger-children').forEach(container => {
            const children = container.children;
            Array.from(children).forEach((child, index) => {
                child.style.animationDelay = `${index * 0.1}s`;
            });
        });
    }
    
    /**
     * Setup Keyboard Shortcuts
     */
    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K for search
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                const searchInput = document.querySelector('.search-box input');
                if (searchInput) {
                    searchInput.focus();
                }
            }
            
            // Escape to close modals/dropdowns
            if (e.key === 'Escape') {
                this.closeAllDropdowns();
                this.closeAllModals();
            }
            
            // Ctrl/Cmd + / for keyboard shortcuts help
            if ((e.ctrlKey || e.metaKey) && e.key === '/') {
                e.preventDefault();
                this.showKeyboardShortcuts();
            }
        });
    }
    
    showKeyboardShortcuts() {
        const modal = document.createElement('div');
        modal.className = 'modal-overlay';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h2>Keyboard Shortcuts</h2>
                    <button class="modal-close" onclick="this.closest('.modal-overlay').remove()">
                        <span class="material-icons-round">close</span>
                    </button>
                </div>
                <div class="modal-body">
                    <div class="shortcut-item">
                        <kbd>Ctrl</kbd> + <kbd>K</kbd>
                        <span>Search</span>
                    </div>
                    <div class="shortcut-item">
                        <kbd>Escape</kbd>
                        <span>Close modals</span>
                    </div>
                    <div class="shortcut-item">
                        <kbd>Ctrl</kbd> + <kbd>/</kbd>
                        <span>Show shortcuts</span>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }
    
    /**
     * Setup Tooltips
     */
    setupTooltips() {
        document.querySelectorAll('[data-tooltip]').forEach(el => {
            el.classList.add('tooltip');
        });
    }
    
    /**
     * Setup Drag and Drop
     */
    setupDragAndDrop() {
        const draggables = document.querySelectorAll('[draggable="true"]');
        
        draggables.forEach(draggable => {
            draggable.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('text/plain', draggable.dataset.id);
                draggable.classList.add('dragging');
            });
            
            draggable.addEventListener('dragend', () => {
                draggable.classList.remove('dragging');
            });
        });
        
        const dropZones = document.querySelectorAll('.drop-zone');
        
        dropZones.forEach(zone => {
            zone.addEventListener('dragover', (e) => {
                e.preventDefault();
                zone.classList.add('drag-over');
            });
            
            zone.addEventListener('dragleave', () => {
                zone.classList.remove('drag-over');
            });
            
            zone.addEventListener('drop', (e) => {
                e.preventDefault();
                zone.classList.remove('drag-over');
                const id = e.dataTransfer.getData('text/plain');
                this.handleDrop(id, zone);
            });
        });
    }
    
    handleDrop(id, zone) {
        console.log(`Dropped item ${id} into zone`, zone);
        // Handle drop logic
    }
    
    /**
     * Setup Local Storage
     */
    setupLocalStorage() {
        // Save user preferences
        this.savePreferences();
        
        // Load saved preferences
        this.loadPreferences();
    }
    
    savePreferences() {
        const preferences = {
            sidebarCollapsed: document.getElementById('sidebar')?.classList.contains('collapsed'),
            theme: document.documentElement.getAttribute('data-theme'),
            dashboardLayout: this.getDashboardLayout()
        };
        
        localStorage.setItem('superAdminPreferences', JSON.stringify(preferences));
    }
    
    loadPreferences() {
        const saved = localStorage.getItem('superAdminPreferences');
        if (saved) {
            const preferences = JSON.parse(saved);
            
            if (preferences.sidebarCollapsed) {
                document.getElementById('sidebar')?.classList.add('collapsed');
            }
            
            if (preferences.theme) {
                document.documentElement.setAttribute('data-theme', preferences.theme);
            }
        }
    }
    
    getDashboardLayout() {
        // Get current dashboard widget layout
        const widgets = document.querySelectorAll('.dashboard-widget');
        return Array.from(widgets).map(widget => ({
            id: widget.dataset.id,
            position: widget.dataset.position
        }));
    }
    
    /**
     * Utility Functions
     */
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
    
    createRipple(event) {
        const button = event.currentTarget;
        const circle = document.createElement('span');
        const diameter = Math.max(button.clientWidth, button.clientHeight);
        const radius = diameter / 2;
        
        circle.style.width = circle.style.height = `${diameter}px`;
        circle.style.left = `${event.clientX - button.offsetLeft - radius}px`;
        circle.style.top = `${event.clientY - button.offsetTop - radius}px`;
        circle.classList.add('ripple');
        
        const ripple = button.getElementsByClassName('ripple')[0];
        if (ripple) {
            ripple.remove();
        }
        
        button.appendChild(circle);
    }
    
    handleSearch(query) {
        console.log('Searching for:', query);
        // Implement search logic
    }
    
    toggleUserMenu() {
        const dropdown = document.querySelector('.user-menu-dropdown');
        if (dropdown) {
            dropdown.classList.toggle('open');
        }
    }
    
    closeAllDropdowns() {
        document.querySelectorAll('.dropdown.open, .user-menu-dropdown.open, .notification-panel.open').forEach(el => {
            el.classList.remove('open');
        });
    }
    
    closeAllModals() {
        document.querySelectorAll('.modal-overlay').forEach(modal => {
            modal.remove();
        });
    }
    
    updateStats(stats) {
        // Update stat cards with new data
        Object.keys(stats).forEach(key => {
            const element = document.querySelector(`[data-stat="${key}"]`);
            if (element) {
                element.textContent = stats[key];
                element.classList.add('animate-pulse');
                setTimeout(() => element.classList.remove('animate-pulse'), 1000);
            }
        });
    }
    
    updateNotifications(notifications) {
        // Update notification badge
        const badge = document.querySelector('.notification-badge');
        if (badge && notifications.unread_count !== undefined) {
            badge.textContent = notifications.unread_count;
            badge.style.display = notifications.unread_count > 0 ? 'block' : 'none';
        }
    }
    
    updateSystemHealth(health) {
        // Update system health display
        const healthElement = document.querySelector('[data-health="overall"]');
        if (healthElement && health.overall_score !== undefined) {
            healthElement.textContent = `${health.overall_score}%`;
            healthElement.style.color = this.getHealthColor(health.overall_score);
        }
    }
    
    getHealthColor(score) {
        if (score >= 80) return 'var(--success-color)';
        if (score >= 60) return 'var(--warning-color)';
        return 'var(--danger-color)';
    }
    
    showAlert(alert) {
        // Show system alert
        const alertElement = document.createElement('div');
        alertElement.className = `alert alert-${alert.type || 'info'}`;
        alertElement.innerHTML = `
            <span class="material-icons-round">${this.getAlertIcon(alert.type)}</span>
            <span>${alert.message}</span>
            <button onclick="this.parentElement.remove()">
                <span class="material-icons-round">close</span>
            </button>
        `;
        document.body.appendChild(alertElement);
        
        setTimeout(() => alertElement.remove(), 10000);
    }
    
    getAlertIcon(type) {
        const icons = {
            success: 'check_circle',
            warning: 'warning',
            error: 'error',
            info: 'info'
        };
        return icons[type] || 'info';
    }
}

// Initialize dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.superAdminDashboard = new SuperAdminDashboard();
});

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SuperAdminDashboard;
}
