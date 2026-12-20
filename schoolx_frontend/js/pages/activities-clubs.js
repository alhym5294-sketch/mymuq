// Activities and Clubs Management System

// Sample Data
let activities = [
    {
        id: 1,
        name: "بطولة كرة القدم المدرسية",
        category: "رياضي",
        clubId: 1,
        clubName: "نادي الرياضة",
        description: "بطولة كرة القدم السنوية بين الفصول",
        startDate: "2024-11-01",
        endDate: "2024-11-15",
        startTime: "14:00",
        endTime: "16:00",
        location: "الملاعب الرياضية",
        supervisor: "أحمد محمد",
        maxParticipants: 100,
        currentParticipants: 85,
        status: "قادم"
    },
    {
        id: 2,
        name: "معرض الفنون",
        category: "فني",
        clubId: 2,
        clubName: "نادي الفنون",
        description: "معرض لعرض أعمال الطلاب الفنية",
        startDate: "2024-11-05",
        endDate: "2024-11-07",
        startTime: "09:00",
        endTime: "15:00",
        location: "قاعة الفنون",
        supervisor: "سارة أحمد",
        maxParticipants: 200,
        currentParticipants: 150,
        status: "قادم"
    },
    {
        id: 3,
        name: "مسابقة الروبوت",
        category: "تقني",
        clubId: 3,
        clubName: "نادي التقنية",
        description: "مسابقة بناء وبرمجة الروبوتات",
        startDate: "2024-10-20",
        endDate: "2024-10-25",
        startTime: "10:00",
        endTime: "14:00",
        location: "المختبر التقني",
        supervisor: "محمد علي",
        maxParticipants: 50,
        currentParticipants: 48,
        status: "جاري"
    }
];

let clubs = [
    {
        id: 1,
        name: "نادي الرياضة",
        category: "رياضي",
        description: "نادي للأنشطة الرياضية المختلفة",
        supervisor: "أحمد محمد",
        maxMembers: 150,
        currentMembers: 120,
        imageUrl: "",
        status: "نشط"
    },
    {
        id: 2,
        name: "نادي الفنون",
        category: "فني",
        description: "نادي للفنون التشكيلية والموسيقية",
        supervisor: "سارة أحمد",
        maxMembers: 100,
        currentMembers: 85,
        imageUrl: "",
        status: "نشط"
    },
    {
        id: 3,
        name: "نادي التقنية",
        category: "تقني",
        description: "نادي للبرمجة والروبوتات",
        supervisor: "محمد علي",
        maxMembers: 80,
        currentMembers: 65,
        imageUrl: "",
        status: "نشط"
    },
    {
        id: 4,
        name: "نادي القراءة",
        category: "ثقافي",
        description: "نادي لتشجيع القراءة والمناقشات الأدبية",
        supervisor: "فاطمة حسن",
        maxMembers: 100,
        currentMembers: 70,
        imageUrl: "",
        status: "نشط"
    }
];

let registrations = [
    {
        id: 1,
        studentId: 1,
        studentName: "عمر خالد",
        activityId: 1,
        activityName: "بطولة كرة القدم المدرسية",
        clubName: "نادي الرياضة",
        registrationDate: "2024-10-15",
        status: "مقبول"
    },
    {
        id: 2,
        studentId: 2,
        studentName: "ليلى أحمد",
        activityId: 2,
        activityName: "معرض الفنون",
        clubName: "نادي الفنون",
        registrationDate: "2024-10-16",
        status: "مقبول"
    },
    {
        id: 3,
        studentId: 3,
        studentName: "يوسف محمد",
        activityId: 3,
        activityName: "مسابقة الروبوت",
        clubName: "نادي التقنية",
        registrationDate: "2024-10-10",
        status: "قيد المراجعة"
    }
];

let currentMonth = new Date();
let activityIdCounter = 4;
let clubIdCounter = 5;
let registrationIdCounter = 4;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadActivities();
    loadClubs();
    loadRegistrations();
    loadCalendar();
    loadClubSelects();
    loadActivitySelect();
    loadStudentSelect();
});

// Load Stats
function loadStats() {
    document.getElementById('totalActivities').textContent = activities.length;
    document.getElementById('totalClubs').textContent = clubs.length;
    document.getElementById('totalParticipants').textContent = registrations.length;
    
    const upcoming = activities.filter(a => a.status === 'قادم').length;
    document.getElementById('upcomingActivities').textContent = upcoming;
}

// Load Activities
function loadActivities() {
    const grid = document.getElementById('activitiesGrid');
    grid.innerHTML = '';

    const filteredActivities = filterActivitiesData();

    filteredActivities.forEach(activity => {
        const card = document.createElement('div');
        card.className = 'activity-card';
        card.onclick = () => showActivityDetails(activity.id);
        
        card.innerHTML = `
            <div class="activity-header">
                <h3 class="activity-title">${Utils.escapeHtml(activity.name)}</h3>
                <span class="activity-badge ${Utils.escapeHtml(activity.category)}">${Utils.escapeHtml(activity.category)}</span>
            </div>
            <div class="activity-info">
                <div class="activity-info-item">
                    <i class="fas fa-calendar"></i>
                    <span>${Utils.escapeHtml(formatDate(activity.startDate))} - ${Utils.escapeHtml(formatDate(activity.endDate))}</span>
                </div>
                <div class="activity-info-item">
                    <i class="fas fa-clock"></i>
                    <span>${Utils.escapeHtml(activity.startTime)} - ${Utils.escapeHtml(activity.endTime)}</span>
                </div>
                <div class="activity-info-item">
                    <i class="fas fa-map-marker-alt"></i>
                    <span>${Utils.escapeHtml(activity.location)}</span>
                </div>
                <div class="activity-info-item">
                    <i class="fas fa-users"></i>
                    <span>${activity.currentParticipants}/${activity.maxParticipants || '∞'}</span>
                </div>
            </div>
            <div class="activity-footer">
                <span class="activity-status ${Utils.escapeHtml(activity.status)}">${Utils.escapeHtml(activity.status)}</span>
                <div class="activity-actions">
                    <button class="btn-edit" onclick="event.stopPropagation(); editActivity(${activity.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn-delete" onclick="event.stopPropagation(); deleteActivity(${activity.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `;
        
        grid.appendChild(card);
    });
}

// Load Clubs
function loadClubs() {
    const grid = document.getElementById('clubsGrid');
    grid.innerHTML = '';

    clubs.forEach(club => {
        const card = document.createElement('div');
        card.className = 'club-card';
        
        const categoryIcon = getCategoryIcon(club.category);
        
        card.innerHTML = `
            <div class="club-image">
                <i class="fas ${categoryIcon}"></i>
            </div>
            <div class="club-content">
                <h3 class="club-name">${Utils.escapeHtml(club.name)}</h3>
                <p class="club-description">${Utils.escapeHtml(club.description)}</p>
                <div class="club-stats">
                    <div class="club-stat">
                        <i class="fas fa-users"></i>
                        <span>${club.currentMembers}/${club.maxMembers || '∞'}</span>
                    </div>
                    <div class="club-stat">
                        <i class="fas fa-calendar-alt"></i>
                        <span>${getClubActivitiesCount(club.id)} نشاط</span>
                    </div>
                </div>
                <div class="club-footer">
                    <span class="club-status ${club.status === 'نشط' ? 'نشط' : 'غير-نشط'}">${Utils.escapeHtml(club.status)}</span>
                    <div class="activity-actions">
                        <button class="btn-edit" onclick="editClub(${club.id})">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button class="btn-delete" onclick="deleteClub(${club.id})">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        grid.appendChild(card);
    });
}

// Load Registrations
function loadRegistrations() {
    const tbody = document.getElementById('registrationsTableBody');
    tbody.innerHTML = '';

    registrations.forEach(reg => {
        const row = document.createElement('tr');
        
        row.innerHTML = `
            <td>${Utils.escapeHtml(reg.studentName)}</td>
            <td>${Utils.escapeHtml(reg.activityName)}</td>
            <td>${Utils.escapeHtml(reg.clubName)}</td>
            <td>${Utils.escapeHtml(formatDate(reg.registrationDate))}</td>
            <td><span class="activity-status ${reg.status === 'مقبول' ? 'قادم' : 'ملغي'}">${Utils.escapeHtml(reg.status)}</span></td>
            <td>
                <button class="btn-edit" onclick="editRegistration(${reg.id})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn-delete" onclick="deleteRegistration(${reg.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        `;
        
        tbody.appendChild(row);
    });
}

// Load Calendar
function loadCalendar() {
    const grid = document.getElementById('calendarGrid');
    const monthDisplay = document.getElementById('currentMonth');
    
    grid.innerHTML = '';
    
    const year = currentMonth.getFullYear();
    const month = currentMonth.getMonth();
    
    const monthNames = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
    
    monthDisplay.textContent = `${monthNames[month]} ${year}`;
    
    // Day headers
    const dayHeaders = ['الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
    dayHeaders.forEach(day => {
        const header = document.createElement('div');
        header.className = 'calendar-day-header';
        header.textContent = day;
        grid.appendChild(header);
    });
    
    // Get first day of month and total days
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    
    // Empty cells before first day
    for (let i = 0; i < firstDay; i++) {
        const emptyDay = document.createElement('div');
        emptyDay.className = 'calendar-day empty';
        grid.appendChild(emptyDay);
    }
    
    // Days
    for (let day = 1; day <= daysInMonth; day++) {
        const dayCell = document.createElement('div');
        dayCell.className = 'calendar-day';
        
        const dayNumber = document.createElement('div');
        dayNumber.className = 'calendar-day-number';
        dayNumber.textContent = day;
        dayCell.appendChild(dayNumber);
        
        // Check for activities on this day
        const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const dayActivities = activities.filter(a => 
            a.startDate <= dateStr && a.endDate >= dateStr
        );
        
        dayActivities.forEach(activity => {
            const event = document.createElement('div');
            event.className = `calendar-event ${activity.category}`;
            event.textContent = activity.name.substring(0, 15) + '...';
            event.onclick = () => showActivityDetails(activity.id);
            dayCell.appendChild(event);
        });
        
        grid.appendChild(dayCell);
    }
}

// Filter Activities
function filterActivitiesData() {
    const category = document.getElementById('categoryFilter').value;
    const status = document.getElementById('statusFilter').value;
    const club = document.getElementById('clubFilter').value;
    const search = document.getElementById('searchInput').value.toLowerCase();
    
    return activities.filter(activity => {
        if (category && activity.category !== category) return false;
        if (status && activity.status !== status) return false;
        if (club && activity.clubId !== parseInt(club)) return false;
        if (search && !activity.name.toLowerCase().includes(search)) return false;
        return true;
    });
}

function filterActivities() {
    loadActivities();
}

// Switch Tabs
function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.closest('.tab-btn').classList.add('active');
    document.getElementById(tabName + 'Tab').classList.add('active');
}

// Modal Functions
function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

// Add Activity
function handleAddActivity(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const newActivity = {
        id: activityIdCounter++,
        name: formData.get('name'),
        category: formData.get('category'),
        clubId: parseInt(formData.get('clubId')),
        clubName: clubs.find(c => c.id === parseInt(formData.get('clubId'))).name,
        description: formData.get('description'),
        startDate: formData.get('startDate'),
        endDate: formData.get('endDate'),
        startTime: formData.get('startTime'),
        endTime: formData.get('endTime'),
        location: formData.get('location'),
        supervisor: formData.get('supervisor'),
        maxParticipants: formData.get('maxParticipants') ? parseInt(formData.get('maxParticipants')) : null,
        currentParticipants: 0,
        status: formData.get('status')
    };
    
    activities.push(newActivity);
    loadStats();
    loadActivities();
    loadCalendar();
    closeModal('addActivityModal');
    form.reset();
    showToast('تم إضافة النشاط بنجاح', 'success');
}

// Add Club
function handleAddClub(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const newClub = {
        id: clubIdCounter++,
        name: formData.get('name'),
        category: formData.get('category'),
        description: formData.get('description'),
        supervisor: formData.get('supervisor'),
        maxMembers: formData.get('maxMembers') ? parseInt(formData.get('maxMembers')) : null,
        currentMembers: 0,
        imageUrl: formData.get('imageUrl'),
        status: formData.get('status')
    };
    
    clubs.push(newClub);
    loadStats();
    loadClubs();
    loadClubSelects();
    closeModal('addClubModal');
    form.reset();
    showToast('تم إضافة النادي بنجاح', 'success');
}

// Add Registration
function handleAddRegistration(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const activity = activities.find(a => a.id === parseInt(formData.get('activityId')));
    
    const newRegistration = {
        id: registrationIdCounter++,
        studentId: parseInt(formData.get('studentId')),
        studentName: document.getElementById('studentSelect').selectedOptions[0].text,
        activityId: parseInt(formData.get('activityId')),
        activityName: activity.name,
        clubName: activity.clubName,
        registrationDate: new Date().toISOString().split('T')[0],
        status: 'قيد المراجعة'
    };
    
    registrations.push(newRegistration);
    
    // Update activity participants
    activity.currentParticipants++;
    
    loadStats();
    loadRegistrations();
    loadActivities();
    closeModal('addRegistrationModal');
    form.reset();
    showToast('تم تسجيل الطالب بنجاح', 'success');
}

// Delete Functions
function deleteActivity(id) {
    if (confirm('هل أنت متأكد من حذف هذا النشاط؟')) {
        activities = activities.filter(a => a.id !== id);
        registrations = registrations.filter(r => r.activityId !== id);
        loadStats();
        loadActivities();
        loadRegistrations();
        loadCalendar();
        showToast('تم حذف النشاط بنجاح', 'success');
    }
}

function deleteClub(id) {
    if (confirm('هل أنت متأكد من حذف هذا النادي؟ سيتم حذف جميع الأنشطة المرتبطة به.')) {
        clubs = clubs.filter(c => c.id !== id);
        activities = activities.filter(a => a.clubId !== id);
        registrations = registrations.filter(r => r.activityId !== null && 
            !activities.find(a => a.id === r.activityId));
        loadStats();
        loadClubs();
        loadActivities();
        loadRegistrations();
        loadClubSelects();
        showToast('تم حذف النادي بنجاح', 'success');
    }
}

function deleteRegistration(id) {
    if (confirm('هل أنت متأكد من حذف هذا التسجيل؟')) {
        const reg = registrations.find(r => r.id === id);
        if (reg) {
            const activity = activities.find(a => a.id === reg.activityId);
            if (activity) {
                activity.currentParticipants--;
            }
        }
        registrations = registrations.filter(r => r.id !== id);
        loadStats();
        loadRegistrations();
        loadActivities();
        showToast('تم حذف التسجيل بنجاح', 'success');
    }
}

// Show Activity Details
function showActivityDetails(id) {
    const activity = activities.find(a => a.id === id);
    if (!activity) return;
    
    const content = document.getElementById('activityDetailsContent');
    content.innerHTML = `
        <div class="activity-details">
            <h3>${Utils.escapeHtml(activity.name)}</h3>
            <div class="detail-row">
                <span class="label">التصنيف:</span>
                <span class="value activity-badge ${Utils.escapeHtml(activity.category)}">${Utils.escapeHtml(activity.category)}</span>
            </div>
            <div class="detail-row">
                <span class="label">النادي:</span>
                <span class="value">${Utils.escapeHtml(activity.clubName)}</span>
            </div>
            <div class="detail-row">
                <span class="label">الوصف:</span>
                <span class="value">${Utils.escapeHtml(activity.description || 'لا يوجد')}</span>
            </div>
            <div class="detail-row">
                <span class="label">التاريخ:</span>
                <span class="value">${Utils.escapeHtml(formatDate(activity.startDate))} - ${Utils.escapeHtml(formatDate(activity.endDate))}</span>
            </div>
            <div class="detail-row">
                <span class="label">الوقت:</span>
                <span class="value">${Utils.escapeHtml(activity.startTime)} - ${Utils.escapeHtml(activity.endTime)}</span>
            </div>
            <div class="detail-row">
                <span class="label">المكان:</span>
                <span class="value">${Utils.escapeHtml(activity.location)}</span>
            </div>
            <div class="detail-row">
                <span class="label">المشرف:</span>
                <span class="value">${Utils.escapeHtml(activity.supervisor)}</span>
            </div>
            <div class="detail-row">
                <span class="label">المشاركون:</span>
                <span class="value">${activity.currentParticipants}/${activity.maxParticipants || '∞'}</span>
            </div>
            <div class="detail-row">
                <span class="label">الحالة:</span>
                <span class="value activity-status ${Utils.escapeHtml(activity.status)}">${Utils.escapeHtml(activity.status)}</span>
            </div>
        </div>
    `;
    
    openModal('activityDetailsModal');
}

// Load Selects
function loadClubSelects() {
    const activityClubSelect = document.getElementById('activityClubSelect');
    const clubFilter = document.getElementById('clubFilter');
    
    activityClubSelect.innerHTML = '<option value="">اختر النادي</option>';
    clubFilter.innerHTML = '<option value="">الكل</option>';
    
    clubs.forEach(club => {
        activityClubSelect.innerHTML += `<option value="${Utils.escapeHtml(club.id)}">${Utils.escapeHtml(club.name)}</option>`;
        clubFilter.innerHTML += `<option value="${Utils.escapeHtml(club.id)}">${Utils.escapeHtml(club.name)}</option>`;
    });
}

function loadActivitySelect() {
    const activitySelect = document.getElementById('activitySelect');
    activitySelect.innerHTML = '<option value="">اختر النشاط</option>';
    
    activities.filter(a => a.status === 'قادم' || a.status === 'جاري').forEach(activity => {
        activitySelect.innerHTML += `<option value="${Utils.escapeHtml(activity.id)}">${Utils.escapeHtml(activity.name)}</option>`;
    });
}

function loadStudentSelect() {
    const studentSelect = document.getElementById('studentSelect');
    studentSelect.innerHTML = '<option value="">اختر الطالب</option>';
    
    // Sample students
    const students = [
        { id: 1, name: 'عمر خالد' },
        { id: 2, name: 'ليلى أحمد' },
        { id: 3, name: 'يوسف محمد' },
        { id: 4, name: 'فاطمة حسن' },
        { id: 5, name: 'أحمد علي' }
    ];
    
    students.forEach(student => {
        studentSelect.innerHTML += `<option value="${Utils.escapeHtml(student.id)}">${Utils.escapeHtml(student.name)}</option>`;
    });
}

function loadClubByActivity() {
    const activityId = parseInt(document.getElementById('activitySelect').value);
    const activity = activities.find(a => a.id === activityId);
    if (activity) {
        document.getElementById('clubNameInput').value = activity.clubName;
    }
}

// Change Month
function changeMonth(delta) {
    currentMonth.setMonth(currentMonth.getMonth() + delta);
    loadCalendar();
}

// Helper Functions
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('ar-SA');
}

function getCategoryIcon(category) {
    const icons = {
        'رياضي': 'fa-running',
        'ثقافي': 'fa-book',
        'علمي': 'fa-flask',
        'فني': 'fa-palette',
        'اجتماعي': 'fa-users',
        'تقني': 'fa-laptop-code'
    };
    return icons[category] || 'fa-star';
}

function getClubActivitiesCount(clubId) {
    return activities.filter(a => a.clubId === clubId).length;
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast show ${type}`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Edit Functions (placeholder)
function editActivity(id) {
    showToast('سيتم إضافة وظيفة التعديل قريباً', 'success');
}

function editClub(id) {
    showToast('سيتم إضافة وظيفة التعديل قريباً', 'success');
}

function editRegistration(id) {
    showToast('سيتم إضافة وظيفة التعديل قريباً', 'success');
}
