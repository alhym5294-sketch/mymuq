// Behavior Management System JavaScript

// Sample Data
const students = [
    {
        id: 1,
        name: 'أحمد محمد',
        code: 'STU001',
        section: 'primary',
        class: '5',
        achievements: 15,
        incidents: 2,
        totalPoints: 130,
        behaviorScore: 85
    },
    {
        id: 2,
        name: 'سارة أحمد',
        code: 'STU002',
        section: 'primary',
        class: '4',
        achievements: 20,
        incidents: 1,
        totalPoints: 185,
        behaviorScore: 92
    },
    {
        id: 3,
        name: 'خالد علي',
        code: 'STU003',
        section: 'middle',
        class: '2',
        achievements: 8,
        incidents: 5,
        totalPoints: 55,
        behaviorScore: 65
    },
    {
        id: 4,
        name: 'فاطمة حسن',
        code: 'STU004',
        section: 'middle',
        class: '3',
        achievements: 25,
        incidents: 0,
        totalPoints: 250,
        behaviorScore: 98
    },
    {
        id: 5,
        name: 'محمد يوسف',
        code: 'STU005',
        section: 'secondary',
        class: '1',
        achievements: 12,
        incidents: 3,
        totalPoints: 95,
        behaviorScore: 78
    },
    {
        id: 6,
        name: 'ليلى عبدالله',
        code: 'STU006',
        section: 'secondary',
        class: '2',
        achievements: 18,
        incidents: 2,
        totalPoints: 160,
        behaviorScore: 88
    }
];

const incidents = [
    {
        id: 1,
        studentId: 1,
        studentName: 'أحمد محمد',
        type: 'disruption',
        typeName: 'إزعاج في الصف',
        description: 'تحدث بشكل مستمر أثناء الشرح',
        date: '2026-10-25',
        points: 5,
        recordedBy: 'المعلم أحمد',
        status: 'resolved',
        action: 'warning'
    },
    {
        id: 2,
        studentId: 3,
        studentName: 'خالد علي',
        type: 'late',
        typeName: 'تأخر',
        description: 'تأخر عن الحصة 15 دقيقة',
        date: '2026-10-26',
        points: 3,
        recordedBy: 'المعلمة سارة',
        status: 'pending',
        action: 'warning'
    },
    {
        id: 3,
        studentId: 3,
        studentName: 'خالد علي',
        type: 'homework',
        typeName: 'عدم إنجاز الواجب',
        description: 'لم يسلم الواجب المنزلي',
        date: '2026-10-27',
        points: 5,
        recordedBy: 'المعلم محمد',
        status: 'pending',
        action: 'warning_written'
    },
    {
        id: 4,
        studentId: 5,
        studentName: 'محمد يوسف',
        type: 'misbehavior',
        typeName: 'سلوك سيء',
        description: 'استخدام لغة غير لائقة',
        date: '2026-10-28',
        points: 10,
        recordedBy: 'المعلم خالد',
        status: 'escalated',
        action: 'parent_call'
    }
];

const achievements = [
    {
        id: 1,
        studentId: 2,
        studentName: 'سارة أحمد',
        type: 'academic',
        typeName: 'إنجاز أكاديمي',
        description: 'حصلت على الدرجة الكاملة في الاختبار',
        date: '2026-10-20',
        points: 15,
        recordedBy: 'المعلمة فاطمة',
        reward: 'certificate'
    },
    {
        id: 2,
        studentId: 4,
        studentName: 'فاطمة حسن',
        type: 'behavioral',
        typeName: 'سلوك ممتاز',
        description: 'ساعدت زميلتها في فهم الدرس',
        date: '2026-10-22',
        points: 10,
        recordedBy: 'المعلم أحمد',
        reward: 'badge'
    },
    {
        id: 3,
        studentId: 4,
        studentName: 'فاطمة حسن',
        type: 'leadership',
        typeName: 'قيادة',
        description: 'قادت فريق المشروع بنجاح',
        date: '2026-10-24',
        points: 20,
        recordedBy: 'المعيرة سارة',
        reward: 'privilege'
    },
    {
        id: 4,
        studentId: 6,
        studentName: 'ليلى عبدالله',
        type: 'creativity',
        typeName: 'إبداع',
        description: 'قدمت فكرة مبتكرة للمشروع',
        date: '2026-10-26',
        points: 15,
        recordedBy: 'المعلم محمد',
        reward: 'certificate'
    }
];

const rewards = [
    {
        id: 1,
        name: 'شهادة تقدير',
        description: 'شهادة تقدير للطلاب المتميزين',
        points: 50,
        type: 'certificate',
        icon: '📜'
    },
    {
        id: 2,
        name: 'شارة التميز',
        description: 'شارة للطلاب ذوي السلوك الممتاز',
        points: 100,
        type: 'badge',
        icon: '🏅'
    },
    {
        id: 3,
        name: 'امتياز خاص',
        description: 'امتياز في اختيار المقعد أو الفصل',
        points: 75,
        type: 'privilege',
        icon: '⭐'
    },
    {
        id: 4,
        name: 'هدية تشجيعية',
        description: 'هدية للطلاب المتميزين',
        points: 150,
        type: 'gift',
        icon: '🎁'
    },
    {
        id: 5,
        name: 'رحلة تعليمية',
        description: 'رحلة تعليمية للطلاب المتميزين',
        points: 300,
        type: 'trip',
        icon: '🚌'
    }
];

// Current State
let currentTab = 'overview';
let selectedStudent = null;
let charts = {};

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    updateStats();
    renderStudents();
    renderIncidents();
    renderAchievements();
    renderRewards();
    initializeCharts();
    populateStudentSelects();
    setDefaultDates();
}

// Update Statistics
function updateStats() {
    document.getElementById('totalAchievements').textContent = achievements.length;
    document.getElementById('totalIncidents').textContent = incidents.length;
    document.getElementById('outstandingStudents').textContent = students.filter(s => s.behaviorScore >= 90).length;
    document.getElementById('needsAttention').textContent = students.filter(s => s.behaviorScore < 70).length;
}

// Tab Switching
function switchTab(tab) {
    currentTab = tab;
    
    // Update buttons
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`${tab}Tab`).classList.add('active');
    
    // Update content
    document.querySelectorAll('.tab-content').forEach(content => content.classList.add('hidden'));
    document.getElementById(`${tab}Content`).classList.remove('hidden');
    
    // Re-render if needed
    if (tab === 'overview') {
        initializeCharts();
    }
}

// Render Students
function renderStudents() {
    const grid = document.getElementById('studentsGrid');
    grid.innerHTML = '';
    
    const filteredStudents = getFilteredStudents();
    
    filteredStudents.forEach(student => {
        const card = document.createElement('div');
        card.className = 'student-card';
        card.onclick = () => viewStudentDetail(student.id);
        
        const behaviorClass = student.behaviorScore >= 80 ? '' : 
                             student.behaviorScore >= 60 ? 'warning' : 'danger';
        
        card.innerHTML = `
            <div class="student-card-header">
                <div class="student-avatar">${Utils.escapeHtml(student.name.charAt(0))}</div>
                <div class="student-info">
                    <h4>${Utils.escapeHtml(student.name)}</h4>
                    <p>${Utils.escapeHtml(student.code)} - الصف ${Utils.escapeHtml(student.class)}</p>
                </div>
            </div>
            <div class="student-stats">
                <div class="stat-item">
                    <div class="stat-item-value positive">${Utils.escapeHtml(student.achievements)}</div>
                    <div class="stat-item-label">إنجازات</div>
                </div>
                <div class="stat-item">
                    <div class="stat-item-value negative">${Utils.escapeHtml(student.incidents)}</div>
                    <div class="stat-item-label">مخالفات</div>
                </div>
            </div>
            <div class="student-behavior-bar">
                <div class="student-behavior-fill ${Utils.escapeHtml(behaviorClass)}" style="width: ${Utils.escapeHtml(student.behaviorScore)}%"></div>
            </div>
            <p style="margin-top: 0.5rem; font-size: 0.85rem; color: #666;">
                درجة السلوك: ${Utils.escapeHtml(student.behaviorScore)}%
            </p>
        `;
        
        grid.appendChild(card);
    });
}

// Render Incidents
function renderIncidents() {
    const tbody = document.getElementById('incidentsTableBody');
    tbody.innerHTML = '';
    
    const filteredIncidents = getFilteredIncidents();
    
    filteredIncidents.forEach(incident => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${Utils.escapeHtml(incident.studentName)}</td>
            <td>${Utils.escapeHtml(incident.typeName)}</td>
            <td>${Utils.escapeHtml(incident.description)}</td>
            <td>${Utils.escapeHtml(incident.date)}</td>
            <td><span class="points-badge negative">-${Utils.escapeHtml(incident.points)}</span></td>
            <td>${Utils.escapeHtml(incident.recordedBy)}</td>
            <td><span class="status-badge ${Utils.escapeHtml(incident.status)}">${Utils.escapeHtml(getStatusLabel(incident.status))}</span></td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="viewIncidentDetail(${Utils.jsArg(incident.id)})">عرض</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Render Achievements
function renderAchievements() {
    const tbody = document.getElementById('achievementsTableBody');
    tbody.innerHTML = '';
    
    const filteredAchievements = getFilteredAchievements();
    
    filteredAchievements.forEach(achievement => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${Utils.escapeHtml(achievement.studentName)}</td>
            <td>${Utils.escapeHtml(achievement.typeName)}</td>
            <td>${Utils.escapeHtml(achievement.description)}</td>
            <td>${Utils.escapeHtml(achievement.date)}</td>
            <td><span class="points-badge positive">+${Utils.escapeHtml(achievement.points)}</span></td>
            <td>${Utils.escapeHtml(achievement.recordedBy)}</td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="viewAchievementDetail(${Utils.jsArg(achievement.id)})">عرض</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Render Rewards
function renderRewards() {
    const grid = document.getElementById('rewardsGrid');
    grid.innerHTML = '';
    
    rewards.forEach(reward => {
        const card = document.createElement('div');
        card.className = 'reward-card';
        card.innerHTML = `
            <div class="reward-icon">${Utils.escapeHtml(reward.icon)}</div>
            <h4>${Utils.escapeHtml(reward.name)}</h4>
            <p>${Utils.escapeHtml(reward.description)}</p>
            <span class="reward-points">${Utils.escapeHtml(reward.points)} نقطة</span>
        `;
        grid.appendChild(card);
    });
}

// Initialize Charts
function initializeCharts() {
    // Destroy existing charts
    Object.values(charts).forEach(chart => chart.destroy());
    charts = {};
    
    // Behavior Type Chart
    const behaviorTypeCtx = document.getElementById('behaviorTypeChart').getContext('2d');
    charts.behaviorType = new Chart(behaviorTypeCtx, {
        type: 'doughnut',
        data: {
            labels: ['إنجازات', 'مخالفات'],
            datasets: [{
                data: [achievements.length, incidents.length],
                backgroundColor: ['#43e97b', '#f5576c'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
    
    // Behavior Trend Chart
    const behaviorTrendCtx = document.getElementById('behaviorTrendChart').getContext('2d');
    charts.behaviorTrend = new Chart(behaviorTrendCtx, {
        type: 'line',
        data: {
            labels: ['أسبوع 1', 'أسبوع 2', 'أسبوع 3', 'أسبوع 4'],
            datasets: [{
                label: 'الإنجازات',
                data: [5, 8, 12, 15],
                borderColor: '#43e97b',
                backgroundColor: 'rgba(67, 233, 123, 0.1)',
                fill: true,
                tension: 0.4
            }, {
                label: 'المخالفات',
                data: [3, 2, 4, 2],
                borderColor: '#f5576c',
                backgroundColor: 'rgba(245, 87, 108, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
    
    // Top Students Chart
    const topStudentsCtx = document.getElementById('topStudentsChart').getContext('2d');
    const topStudents = [...students].sort((a, b) => b.totalPoints - a.totalPoints).slice(0, 10);
    charts.topStudents = new Chart(topStudentsCtx, {
        type: 'bar',
        data: {
            labels: topStudents.map(s => s.name),
            datasets: [{
                label: 'النقاط',
                data: topStudents.map(s => s.totalPoints),
                backgroundColor: 'rgba(102, 126, 234, 0.8)',
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            indexAxis: 'y',
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true
                }
            }
        }
    });
    
    // Incident Type Chart
    const incidentTypeCtx = document.getElementById('incidentTypeChart').getContext('2d');
    const incidentTypes = {};
    incidents.forEach(i => {
        incidentTypes[i.typeName] = (incidentTypes[i.typeName] || 0) + 1;
    });
    charts.incidentType = new Chart(incidentTypeCtx, {
        type: 'pie',
        data: {
            labels: Object.keys(incidentTypes),
            datasets: [{
                data: Object.values(incidentTypes),
                backgroundColor: ['#f5576c', '#ffd93d', '#ff6b6b', '#4facfe', '#43e97b'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

// Filter Functions
function getFilteredStudents() {
    const sectionFilter = document.getElementById('sectionFilter').value;
    const classFilter = document.getElementById('classFilter').value;
    const searchFilter = document.getElementById('searchFilter').value.toLowerCase();
    
    return students.filter(student => {
        if (sectionFilter && student.section !== sectionFilter) return false;
        if (classFilter && student.class !== classFilter) return false;
        if (searchFilter && !student.name.toLowerCase().includes(searchFilter) &&
            !student.code.toLowerCase().includes(searchFilter)) return false;
        return true;
    });
}

function getFilteredIncidents() {
    const sectionFilter = document.getElementById('sectionFilter').value;
    const classFilter = document.getElementById('classFilter').value;
    const searchFilter = document.getElementById('searchFilter').value.toLowerCase();
    
    return incidents.filter(incident => {
        const student = students.find(s => s.id === incident.studentId);
        if (sectionFilter && student.section !== sectionFilter) return false;
        if (classFilter && student.class !== classFilter) return false;
        if (searchFilter && !incident.studentName.toLowerCase().includes(searchFilter) &&
            !incident.description.toLowerCase().includes(searchFilter)) return false;
        return true;
    });
}

function getFilteredAchievements() {
    const sectionFilter = document.getElementById('sectionFilter').value;
    const classFilter = document.getElementById('classFilter').value;
    const searchFilter = document.getElementById('searchFilter').value.toLowerCase();
    
    return achievements.filter(achievement => {
        const student = students.find(s => s.id === achievement.studentId);
        if (sectionFilter && student.section !== sectionFilter) return false;
        if (classFilter && student.class !== classFilter) return false;
        if (searchFilter && !achievement.studentName.toLowerCase().includes(searchFilter) &&
            !achievement.description.toLowerCase().includes(searchFilter)) return false;
        return true;
    });
}

function filterData() {
    renderStudents();
    renderIncidents();
    renderAchievements();
}

// Helper Functions
function getStatusLabel(status) {
    const labels = {
        'pending': 'قيد الانتظار',
        'resolved': 'تم الحل',
        'escalated': 'تصعيد'
    };
    return labels[status] || status;
}

// Modal Functions
function openIncidentModal() {
    document.getElementById('incidentModal').classList.add('active');
}

function closeIncidentModal() {
    document.getElementById('incidentModal').classList.remove('active');
    document.getElementById('incidentForm').reset();
}

function openAchievementModal() {
    document.getElementById('achievementModal').classList.add('active');
}

function closeAchievementModal() {
    document.getElementById('achievementModal').classList.remove('active');
    document.getElementById('achievementForm').reset();
}

function openRewardModal() {
    document.getElementById('rewardModal').classList.add('active');
}

function closeRewardModal() {
    document.getElementById('rewardModal').classList.remove('active');
    document.getElementById('rewardForm').reset();
}

function openStudentDetailModal() {
    document.getElementById('studentDetailModal').classList.add('active');
}

function closeStudentDetailModal() {
    document.getElementById('studentDetailModal').classList.remove('active');
}

// Populate Student Selects
function populateStudentSelects() {
    const incidentSelect = document.getElementById('incidentStudent');
    const achievementSelect = document.getElementById('achievementStudent');
    
    students.forEach(student => {
        const option1 = document.createElement('option');
        option1.value = student.id;
        option1.textContent = student.name;
        incidentSelect.appendChild(option1);
        
        const option2 = document.createElement('option');
        option2.value = student.id;
        option2.textContent = student.name;
        achievementSelect.appendChild(option2);
    });
}

// Set Default Dates
function setDefaultDates() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('incidentDate').value = today;
    document.getElementById('achievementDate').value = today;
    document.getElementById('startDateFilter').value = today;
}

// Submit Functions
function submitIncident(event) {
    event.preventDefault();
    
    const studentId = parseInt(document.getElementById('incidentStudent').value);
    const student = students.find(s => s.id === studentId);
    
    const newIncident = {
        id: incidents.length + 1,
        studentId: studentId,
        studentName: student.name,
        type: document.getElementById('incidentType').value,
        typeName: document.getElementById('incidentType').options[document.getElementById('incidentType').selectedIndex].text,
        description: document.getElementById('incidentDescription').value,
        date: document.getElementById('incidentDate').value,
        points: parseInt(document.getElementById('incidentPoints').value),
        recordedBy: 'المستخدم الحالي',
        status: 'pending',
        action: document.getElementById('incidentAction').value
    };
    
    incidents.push(newIncident);
    student.incidents++;
    student.totalPoints -= newIncident.points;
    student.behaviorScore = Math.max(0, Math.min(100, (student.totalPoints / 250) * 100));
    
    updateStats();
    renderStudents();
    renderIncidents();
    initializeCharts();
    
    closeIncidentModal();
    showToast('تم تسجيل المخالفة بنجاح');
}

function submitAchievement(event) {
    event.preventDefault();
    
    const studentId = parseInt(document.getElementById('achievementStudent').value);
    const student = students.find(s => s.id === studentId);
    
    const newAchievement = {
        id: achievements.length + 1,
        studentId: studentId,
        studentName: student.name,
        type: document.getElementById('achievementType').value,
        typeName: document.getElementById('achievementType').options[document.getElementById('achievementType').selectedIndex].text,
        description: document.getElementById('achievementDescription').value,
        date: document.getElementById('achievementDate').value,
        points: parseInt(document.getElementById('achievementPoints').value),
        recordedBy: 'المستخدم الحالي',
        reward: document.getElementById('achievementReward').value
    };
    
    achievements.push(newAchievement);
    student.achievements++;
    student.totalPoints += newAchievement.points;
    student.behaviorScore = Math.max(0, Math.min(100, (student.totalPoints / 250) * 100));
    
    updateStats();
    renderStudents();
    renderAchievements();
    initializeCharts();
    
    closeAchievementModal();
    showToast('تم تسجيل الإنجاز بنجاح');
}

function submitReward(event) {
    event.preventDefault();
    
    const newReward = {
        id: rewards.length + 1,
        name: document.getElementById('rewardName').value,
        description: document.getElementById('rewardDescription').value,
        points: parseInt(document.getElementById('rewardPoints').value),
        type: document.getElementById('rewardType').value,
        icon: '🎁'
    };
    
    rewards.push(newReward);
    renderRewards();
    
    closeRewardModal();
    showToast('تم إضافة المكافأة بنجاح');
}

// View Functions
function viewStudentDetail(studentId) {
    selectedStudent = students.find(s => s.id === studentId);
    
    const content = document.getElementById('studentDetailContent');
    const studentIncidents = incidents.filter(i => i.studentId === studentId);
    const studentAchievements = achievements.filter(a => a.studentId === studentId);
    
    const behaviorClass = selectedStudent.behaviorScore >= 80 ? '' : 
                         selectedStudent.behaviorScore >= 60 ? 'warning' : 'danger';
    
    content.innerHTML = `
        <div class="student-detail-header">
            <div class="student-detail-avatar">${Utils.escapeHtml(selectedStudent.name.charAt(0))}</div>
            <div class="student-detail-info">
                <h3>${Utils.escapeHtml(selectedStudent.name)}</h3>
                <p>الكود: ${Utils.escapeHtml(selectedStudent.code)}</p>
                <p>القسم: ${Utils.escapeHtml(selectedStudent.section)} - الصف ${Utils.escapeHtml(selectedStudent.class)}</p>
                <p>درجة السلوك: ${Utils.escapeHtml(selectedStudent.behaviorScore)}%</p>
            </div>
        </div>
        <div class="student-detail-stats">
            <div class="detail-stat-card">
                <div class="detail-stat-value positive">${Utils.escapeHtml(selectedStudent.achievements)}</div>
                <div class="detail-stat-label">إنجازات</div>
            </div>
            <div class="detail-stat-card">
                <div class="detail-stat-value negative">${Utils.escapeHtml(selectedStudent.incidents)}</div>
                <div class="detail-stat-label">مخالفات</div>
            </div>
            <div class="detail-stat-card">
                <div class="detail-stat-value">${Utils.escapeHtml(selectedStudent.totalPoints)}</div>
                <div class="detail-stat-label">إجمالي النقاط</div>
            </div>
            <div class="detail-stat-card">
                <div class="detail-stat-value ${Utils.escapeHtml(behaviorClass)}">${Utils.escapeHtml(selectedStudent.behaviorScore)}%</div>
                <div class="detail-stat-label">درجة السلوك</div>
            </div>
        </div>
        <div class="student-behavior-history">
            <h4>سجل الإنجازات</h4>
            ${studentAchievements.map(a => `
                <div class="history-item positive">
                    <div class="history-item-content">
                        <h5>${Utils.escapeHtml(a.typeName)}</h5>
                        <p>${Utils.escapeHtml(a.description)}</p>
                    </div>
                    <div class="history-item-date">${Utils.escapeHtml(a.date)} (+${Utils.escapeHtml(a.points)})</div>
                </div>
            `).join('')}
            <h4>سجل المخالفات</h4>
            ${studentIncidents.map(i => `
                <div class="history-item negative">
                    <div class="history-item-content">
                        <h5>${Utils.escapeHtml(i.typeName)}</h5>
                        <p>${Utils.escapeHtml(i.description)}</p>
                    </div>
                    <div class="history-item-date">${Utils.escapeHtml(i.date)} (-${Utils.escapeHtml(i.points)})</div>
                </div>
            `).join('')}
        </div>
    `;
    
    openStudentDetailModal();
}

function viewIncidentDetail(incidentId) {
    const incident = incidents.find(i => i.id === incidentId);
    showToast(`تفاصيل المخالفة: ${incident.description}`);
}

function viewAchievementDetail(achievementId) {
    const achievement = achievements.find(a => a.id === achievementId);
    showToast(`تفاصيل الإنجاز: ${achievement.description}`);
}

// Export Function
function exportReport() {
    const csvContent = "data:text/csv;charset=utf-8," 
        + "الطالب,النوع,الوصف,التاريخ,النقاط,الحالة\n"
        + [...achievements.map(a =>
            `${Utils.csvCell(a.studentName)},إنجاز,${Utils.csvCell(a.description)},${Utils.csvCell(a.date)},${Utils.csvCell('+' + a.points)},مكتمل`),
          ...incidents.map(i =>
            `${Utils.csvCell(i.studentName)},مخالفة,${Utils.csvCell(i.description)},${Utils.csvCell(i.date)},${Utils.csvCell('-' + i.points)},${Utils.csvCell(getStatusLabel(i.status))}`)
        ].join("\n");
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "behavior_report.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showToast('تم تصدير التقرير بنجاح');
}

// Toast Notification
function showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        left: 50%;
        transform: translateX(-50%);
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem 2rem;
        border-radius: 8px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        z-index: 10000;
        animation: slideUp 0.3s ease;
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideDown 0.3s ease';
        setTimeout(() => document.body.removeChild(toast), 300);
    }, 3000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideUp {
        from {
            transform: translateX(-50%) translateY(100px);
            opacity: 0;
        }
        to {
            transform: translateX(-50%) translateY(0);
            opacity: 1;
        }
    }
    
    @keyframes slideDown {
        from {
            transform: translateX(-50%) translateY(0);
            opacity: 1;
        }
        to {
            transform: translateX(-50%) translateY(100px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
