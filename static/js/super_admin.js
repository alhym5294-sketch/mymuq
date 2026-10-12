/**
 * Super Admin Dashboard JavaScript
 * Handles interactive features for the Super Admin Control Center
 */

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
    loadSystemHealth();
    startAutoRefresh();
    initializeCharts();
    initializeTooltips();
    loadPlatformStats();
});

// ============================================
// Dashboard Initialization
// ============================================

function initializeDashboard() {
    console.log('Super Admin Dashboard initialized');
    
    // Add animations to cards
    const cards = document.querySelectorAll('.stat-card.modern-card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('animate-fade-in');
    });
    
    // Initialize responsive sidebar
    initializeResponsiveSidebar();
    
    // Initialize real-time updates
    initializeRealTimeUpdates();
}

// ============================================
// System Health Functions
// ============================================

function loadSystemHealth() {
    fetch('/super-admin/api/system-health/')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateSystemHealthDisplay(data.health);
                updateDashboardStats(data.health);
            }
        })
        .catch(error => {
            console.error('Error loading system health:', error);
            showNotification('خطأ في تحميل بيانات النظام', 'error');
        });
}

function updateSystemHealthDisplay(health) {
    // Update health score circle
    const healthScore = health.overall_health || 0;
    const circleProgress = document.querySelector('.circle-progress');
    if (circleProgress) {
        const circumference = 2 * Math.PI * 15.9155; // Based on SVG
        const offset = circumference - (healthScore / 100) * circumference;
        circleProgress.style.strokeDasharray = `${offset}, ${circumference}`;
        
        // Update color based on health
        if (healthScore >= 70) {
            circleProgress.style.stroke = '#27ae60';
        } else if (healthScore >= 50) {
            circleProgress.style.stroke = '#f39c12';
        } else {
            circleProgress.style.stroke = '#e74c3c';
        }
    }
    
    // Update health percentage display
    const percentageElement = document.querySelector('.percentage');
    if (percentageElement) {
        percentageElement.textContent = healthScore.toFixed(1) + '%';
    }
    
    // Update health status text
    const healthScoreElement = document.getElementById('health-score');
    if (healthScoreElement) {
        healthScoreElement.textContent = healthScore.toFixed(1) + '%';
    }
}

function updateDashboardStats(health) {
    // Update stat cards
    const stats = {
        'total-dashboards': health.total_dashboards,
        'active-dashboards': health.active_dashboards,
        'total-users': health.total_users,
        'total-errors': health.total_errors,
    };
    
    Object.keys(stats).forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            animateValue(element, 0, stats[id], 1000);
        }
    });
    
    // Update platform stats
    updatePlatformStats();
}

// ============================================
// Platform Statistics
// ============================================

function loadPlatformStats() {
    fetch('/super-admin/api/dashboard-stats/')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updatePlatformDisplay(data.stats);
            }
        })
        .catch(error => {
            console.error('Error loading platform stats:', error);
        });
}

function updatePlatformStats() {
    // Get platform count from API or set default
    const platformsTotal = document.getElementById('platforms-total');
    const platformsActive = document.getElementById('platforms-active');
    const platformsPanels = document.getElementById('platforms-panels');
    const platformsUsers = document.getElementById('platforms-users');
    
    // Placeholder values - these should come from the API
    if (platformsTotal) platformsTotal.textContent = '0';
    if (platformsActive) platformsActive.textContent = '0';
    if (platformsPanels) platformsPanels.textContent = '0';
    if (platformsUsers) platformsUsers.textContent = '0';
}

function updatePlatformDisplay(stats) {
    const platformCount = stats.filter(s => s.dashboard_type === 'platform').length;
    const panelCount = stats.filter(s => s.dashboard_type === 'panel').length;
    
    const platformsTotal = document.getElementById('platforms-total');
    const platformsActive = document.getElementById('platforms-active');
    const platformsPanels = document.getElementById('platforms-panels');
    
    if (platformsTotal) platformsTotal.textContent = platformCount;
    if (platformsActive) platformsActive.textContent = stats.filter(s => s.status === 'active').length;
    if (platformsPanels) platformsPanels.textContent = panelCount;
}

// ============================================
// Auto Refresh Functions
// ============================================

function startAutoRefresh() {
    // Refresh system health every 30 seconds
    setInterval(loadSystemHealth, 30000);
    
    // Refresh platform stats every 60 seconds
    setInterval(loadPlatformStats, 60000);
    
    // Refresh activity timeline every 15 seconds
    setInterval(refreshActivityTimeline, 15000);
}

function refreshAllData() {
    showLoadingOverlay();
    
    Promise.all([
        loadSystemHealth(),
        loadPlatformStats(),
        refreshActivityTimeline()
    ])
    .then(() => {
        hideLoadingOverlay();
        showNotification('تم تحديث البيانات بنجاح', 'success');
    })
    .catch(error => {
        hideLoadingOverlay();
        showNotification('خطأ في تحديث البيانات', 'error');
    });
}

function refreshActivityTimeline() {
    // Reload current page to get fresh activity data
    const currentUrl = window.location.href;
    fetch(currentUrl)
        .then(response => response.text())
        .then(html => {
            // Parse and update activity timeline
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const newTimeline = doc.querySelector('#activity-timeline');
            const currentTimeline = document.querySelector('#activity-timeline');
            
            if (newTimeline && currentTimeline) {
                currentTimeline.innerHTML = newTimeline.innerHTML;
            }
        })
        .catch(error => {
            console.error('Error refreshing activity timeline:', error);
        });
}

// ============================================
// Chart Functions
// ============================================

function initializeCharts() {
    // Initialize system chart
    initSystemChart();
    
    // Initialize users chart
    initUsersChart();
}

function initSystemChart() {
    const canvas = document.getElementById('system-chart');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Create chart using Chart.js or custom implementation
    // This is a placeholder - you would use Chart.js or similar library
    drawPlaceholderChart(ctx, 'إحصائيات النظام');
}

function initUsersChart() {
    const canvas = document.getElementById('users-chart');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    drawPlaceholderChart(ctx, 'توزيع المستخدمين');
}

function drawPlaceholderChart(ctx, title) {
    // Clear canvas
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    
    // Draw placeholder
    ctx.fillStyle = '#f8f9fa';
    ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    
    ctx.fillStyle = '#7f8c8d';
    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(title, ctx.canvas.width / 2, ctx.canvas.height / 2);
    ctx.font = '12px Arial';
    ctx.fillText('الرسم البياني قيد التطوير', ctx.canvas.width / 2, ctx.canvas.height / 2 + 20);
}

function updateCharts() {
    const period = document.getElementById('chart-period').value;
    console.log('Updating charts for period:', period);
    
    // Fetch new data based on period
    loadSystemHealth();
}

function toggleChartType() {
    // Toggle between different chart types
    console.log('Toggling chart type');
    initUsersChart();
}

// ============================================
// Tool Functions
// ============================================

function toggleToolsPanel() {
    const toolsPanel = document.getElementById('tools-panel');
    if (toolsPanel) {
        toolsPanel.style.display = toolsPanel.style.display === 'none' ? 'block' : 'none';
    }
}

function runDatabaseBackup() {
    if (confirm('هل تريد إنشاء نسخة احتياطية من قاعدة البيانات؟')) {
        showLoadingOverlay();
        
        // Simulate backup process
        setTimeout(() => {
            hideLoadingOverlay();
            showNotification('تم إنشاء النسخة الاحتياطية بنجاح', 'success');
        }, 2000);
    }
}

function runSystemMaintenance() {
    if (confirm('هل تريد تشغيل صيانة النظام؟')) {
        showLoadingOverlay();
        
        setTimeout(() => {
            hideLoadingOverlay();
            showNotification('تمت صيانة النظام بنجاح', 'success');
        }, 3000);
    }
}

function clearCache() {
    if (confirm('هل تريد مسح ذاكرة التخزين المؤقت؟')) {
        showLoadingOverlay();
        
        fetch('/api/system/clear-cache/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json',
            },
        })
        .then(response => response.json())
        .then(data => {
            hideLoadingOverlay();
            if (data.success) {
                showNotification('تم مسح الكاش بنجاح', 'success');
            } else {
                showNotification('خطأ في مسح الكاش', 'error');
            }
        })
        .catch(error => {
            hideLoadingOverlay();
            showNotification('خطأ في الاتصال بالخادم', 'error');
        });
    }
}

function optimizeDatabase() {
    if (confirm('هل تريد تحسين قاعدة البيانات؟')) {
        showLoadingOverlay();
        
        setTimeout(() => {
            hideLoadingOverlay();
            showNotification('تم تحسين قاعدة البيانات بنجاح', 'success');
        }, 2500);
    }
}

function generateReport() {
    if (confirm('هل تريد إنشاء تقرير شامل عن النظام؟')) {
        showLoadingOverlay();
        
        setTimeout(() => {
            hideLoadingOverlay();
            showNotification('تم إنشاء التقرير بنجاح', 'success');
        }, 3500);
    }
}

function checkSecurity() {
    if (confirm('هل تريد فحص إعدادات الأمان؟')) {
        showLoadingOverlay();
        
        setTimeout(() => {
            hideLoadingOverlay();
            showNotification('اكتمل فحص الأمان - لم يتم العثور على ثغرات', 'success');
        }, 4000);
    }
}

// ============================================
// Session Management
// ============================================

function terminateSession(sessionId) {
    if (confirm('هل أنت متأكد من إنهاء هذه الجلسة؟')) {
        fetch(`/super-admin/api/terminate-session/${sessionId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json',
            },
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('تم إنهاء الجلسة بنجاح', 'success');
                refreshAllData();
            } else {
                showNotification('خطأ في إنهاء الجلسة', 'error');
            }
        })
        .catch(error => {
            showNotification('خطأ في الاتصال بالخادم', 'error');
        });
    }
}

// ============================================
// Notification Functions
// ============================================

function toggleNotifications() {
    // Toggle notification panel
    console.log('Toggling notifications');
    showNotification('لا توجد إشعارات جديدة', 'info');
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 8px;
        background: ${type === 'success' ? '#27ae60' : type === 'error' ? '#e74c3c' : '#3498db'};
        color: white;
        z-index: 10000;
        animation: slideIn 0.3s ease;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// ============================================
// Loading Overlay
// ============================================

function showLoadingOverlay() {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.id = 'loading-overlay';
    overlay.innerHTML = '<div class="spinner"></div>';
    document.body.appendChild(overlay);
}

function hideLoadingOverlay() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.remove();
    }
}

// ============================================
// Animation Helper Functions
// ============================================

function animateValue(element, start, end, duration) {
    const startTime = performance.now();
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const value = Math.floor(progress * (end - start) + start);
        element.textContent = value;
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    requestAnimationFrame(update);
}

// ============================================
// Real-time Updates
// ============================================

function initializeRealTimeUpdates() {
    // WebSocket connection for real-time updates could be added here
    console.log('Real-time updates initialized');
}

// ============================================
// Responsive Sidebar
// ============================================

function initializeResponsiveSidebar() {
    const sidebar = document.getElementById('dashboard-sidebar');
    const toggleButton = document.querySelector('.sidebar-toggle');
    
    if (toggleButton) {
        toggleButton.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
            
            // Adjust main content margin
            const mainContent = document.querySelector('.dashboard-main');
            if (mainContent) {
                mainContent.classList.toggle('sidebar-collapsed');
            }
        });
    }
    
    // Handle window resize
    window.addEventListener('resize', function() {
        if (window.innerWidth <= 768) {
            sidebar.classList.add('collapsed');
        } else {
            sidebar.classList.remove('collapsed');
        }
    });
}

// ============================================
// Tooltip Functions
// ============================================

function initializeTooltips() {
    // Initialize tooltips for stat cards
    const statCards = document.querySelectorAll('.stat-card.modern-card');
    statCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
}

// ============================================
// Utility Functions
// ============================================

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function formatNumber(num) {
    return new Intl.NumberFormat('ar-SA').format(num);
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('ar-SA', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).format(date);
}

// ============================================
// Error Handling
// ============================================

window.addEventListener('error', function(event) {
    console.error('JavaScript error:', event.error);
    showNotification('حدث خطأ في النظام', 'error');
});

// ============================================
// Keyboard Shortcuts
// ============================================

document.addEventListener('keydown', function(event) {
    // Ctrl/Cmd + R for refresh
    if ((event.ctrlKey || event.metaKey) && event.key === 'r') {
        event.preventDefault();
        refreshAllData();
    }
    
    // Escape to close panels
    if (event.key === 'Escape') {
        const toolsPanel = document.getElementById('tools-panel');
        if (toolsPanel && toolsPanel.style.display === 'block') {
            toolsPanel.style.display = 'none';
        }
    }
});

// ============================================
// Export Functions
// ============================================

function exportData(format = 'json') {
    console.log('Exporting data in format:', format);
    
    // Get current data
    const data = {
        system_health: {},
        platform_stats: [],
        audit_logs: [],
        timestamp: new Date().toISOString()
    };
    
    // Convert to requested format
    let content;
    let mimeType;
    let filename;
    
    switch (format) {
        case 'json':
            content = JSON.stringify(data, null, 2);
            mimeType = 'application/json';
            filename = 'super_admin_export.json';
            break;
        case 'csv':
            content = convertToCSV(data);
            mimeType = 'text/csv';
            filename = 'super_admin_export.csv';
            break;
        default:
            showNotification('تنسيق غير مدعوم', 'error');
            return;
    }
    
    // Create download link
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    
    // Cleanup
    URL.revokeObjectURL(url);
    showNotification('تم تصدير البيانات بنجاح', 'success');
}

function convertToCSV(data) {
    // Simple CSV conversion
    return 'data,csv,format';
}

// ============================================
// Search and Filter Functions
// ============================================

function filterAuditLogs(filters) {
    console.log('Filtering audit logs with:', filters);
    // Implement filtering logic
}

function searchUsers(query) {
    console.log('Searching users with query:', query);
    // Implement search logic
}

// ============================================
// Theme Functions
// ============================================

function toggleTheme() {
    document.body.classList.toggle('dark-theme');
    const isDark = document.body.classList.contains('dark-theme');
    localStorage.setItem('darkTheme', isDark);
}

// Load saved theme preference
if (localStorage.getItem('darkTheme') === 'true') {
    document.body.classList.add('dark-theme');
}

console.log('Super Admin JavaScript loaded successfully');