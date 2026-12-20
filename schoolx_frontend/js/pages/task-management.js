// Task Management System

// Sample Data
let tasks = [
    {
        id: 1,
        title: "إعداد تقرير درجات الفصل الأول",
        description: "إعداد تقرير شامل لدرجات جميع الطلاب",
        priority: "عالية",
        category: "أكاديمي",
        dueDate: "2024-11-05",
        dueTime: "14:00",
        assignee: "أحمد محمد",
        assigneeId: 1,
        status: "قيد الانتظار",
        completed: false,
        reminderMinutes: 30,
        createdAt: "2024-10-20"
    },
    {
        id: 2,
        title: "مراجعة قوائم الرواتب",
        description: "مراجعة قوائم الرواتب الشهرية",
        priority: "متوسطة",
        category: "مالي",
        dueDate: "2024-11-01",
        dueTime: "10:00",
        assignee: "سارة أحمد",
        assigneeId: 2,
        status: "جاري",
        completed: false,
        reminderMinutes: 60,
        createdAt: "2024-10-18"
    },
    {
        id: 3,
        title: "تحديث سجل التطعيمات",
        description: "تحديث سجل تطعيمات الطلاب الجدد",
        priority: "منخفضة",
        category: "صحي",
        dueDate: "2024-11-10",
        dueTime: "16:00",
        assignee: "محمد علي",
        assigneeId: 3,
        status: "قيد الانتظار",
        completed: false,
        reminderMinutes: 0,
        createdAt: "2024-10-22"
    },
    {
        id: 4,
        title: "إعداد اجتماع مجلس الإدارة",
        description: "تحضير جدول أعمال الاجتماع القادم",
        priority: "عالية",
        category: "إداري",
        dueDate: "2024-10-25",
        dueTime: "09:00",
        assignee: "فاطمة حسن",
        assigneeId: 4,
        status: "مكتمل",
        completed: true,
        reminderMinutes: 15,
        createdAt: "2024-10-15"
    }
];

let reminders = [
    {
        id: 1,
        title: "اجتماع مجلس الإدارة",
        description: "اجتماع شهري لمجلس الإدارة",
        date: "2024-11-01",
        time: "09:00",
        repeat: "شهري",
        notificationType: "إشعار التطبيق",
        active: true
    },
    {
        id: 2,
        title: "تسليم التقرير الشهري",
        description: "تسليم تقرير الأداء الشهري",
        date: "2024-11-05",
        time: "12:00",
        repeat: "شهري",
        notificationType: "بريد إلكتروني",
        active: true
    },
    {
        id: 3,
        title: "فحص الأجهزة",
        description: "فحص دوري للأجهزة والمعدات",
        date: "2024-11-15",
        time: "10:00",
        repeat: "أسبوعي",
        notificationType: "رسالة نصية",
        active: true
    }
];

let assignees = [
    { id: 1, name: "أحمد محمد" },
    { id: 2, name: "سارة أحمد" },
    { id: 3, name: "محمد علي" },
    { id: 4, name: "فاطمة حسن" },
    { id: 5, name: "يوسف خالد" }
];

let currentMonth = new Date();
let taskIdCounter = 5;
let reminderIdCounter = 4;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadTasks();
    loadReminders();
    loadCalendar();
    loadKanban();
    loadAssigneeSelects();
    startReminderCheck();
});

// Load Stats
function loadStats() {
    const total = tasks.length;
    const pending = tasks.filter(t => t.status === 'قيد الانتظار').length;
    const completed = tasks.filter(t => t.status === 'مكتمل').length;
    const overdue = tasks.filter(t => {
        const dueDate = new Date(t.dueDate + ' ' + (t.dueTime || '00:00'));
        return !t.completed && dueDate < new Date();
    }).length;
    
    document.getElementById('totalTasks').textContent = total;
    document.getElementById('pendingTasks').textContent = pending;
    document.getElementById('completedTasks').textContent = completed;
    document.getElementById('overdueTasks').textContent = overdue;
}

// Load Tasks
function loadTasks() {
    const list = document.getElementById('tasksList');
    list.innerHTML = '';
    
    const filteredTasks = filterTasksData();
    
    if (filteredTasks.length === 0) {
        list.innerHTML = '<p style="text-align: center; color: #7f8c8d; padding: 40px;">لا توجد مهام</p>';
        return;
    }
    
    filteredTasks.forEach(task => {
        const item = document.createElement('div');
        item.className = `task-item ${task.completed ? 'completed' : ''}`;
        item.onclick = () => showTaskDetails(task.id);
        
        const isOverdue = !task.completed && new Date(task.dueDate + ' ' + (task.dueTime || '00:00')) < new Date();
        
        item.innerHTML = `
            <div class="task-header">
                <h3 class="task-title">${Utils.escapeHtml(task.title)}</h3>
                <span class="task-priority ${Utils.escapeHtml(task.priority)}">${Utils.escapeHtml(task.priority)}</span>
            </div>
            <div class="task-info">
                <div class="task-info-item">
                    <i class="fas fa-calendar"></i>
                    <span>${Utils.escapeHtml(formatDate(task.dueDate))} ${Utils.escapeHtml(task.dueTime || '')}</span>
                </div>
                <div class="task-info-item">
                    <i class="fas fa-tag"></i>
                    <span>${Utils.escapeHtml(task.category)}</span>
                </div>
                <div class="task-info-item">
                    <i class="fas fa-user"></i>
                    <span>${Utils.escapeHtml(task.assignee)}</span>
                </div>
                ${isOverdue ? `
                    <div class="task-info-item" style="color: #c62828;">
                        <i class="fas fa-exclamation-triangle"></i>
                        <span>متأخرة</span>
                    </div>
                ` : ''}
            </div>
            <div class="task-footer">
                <span class="task-status ${Utils.escapeHtml(task.status.replace(' ', '-'))}">${Utils.escapeHtml(task.status)}</span>
                <div class="task-actions">
                    ${!task.completed ? `
                        <button class="btn-complete" onclick="event.stopPropagation(); completeTask(${Utils.jsArg(task.id)})">
                            <i class="fas fa-check"></i>
                        </button>
                    ` : ''}
                    <button class="btn-edit" onclick="event.stopPropagation(); editTask(${Utils.jsArg(task.id)})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn-delete" onclick="event.stopPropagation(); deleteTask(${Utils.jsArg(task.id)})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `;
        
        list.appendChild(item);
    });
}

// Load Reminders
function loadReminders() {
    const list = document.getElementById('remindersList');
    list.innerHTML = '';
    
    if (reminders.length === 0) {
        list.innerHTML = '<p style="text-align: center; color: #7f8c8d; padding: 40px;">لا توجد تذكيرات</p>';
        return;
    }
    
    reminders.forEach(reminder => {
        const item = document.createElement('div');
        item.className = 'reminder-item';
        
        item.innerHTML = `
            <div class="reminder-icon">
                <i class="fas fa-bell"></i>
            </div>
            <div class="reminder-content">
                <div class="reminder-title">${Utils.escapeHtml(reminder.title)}</div>
                <div class="reminder-time">${Utils.escapeHtml(formatDate(reminder.date))} ${Utils.escapeHtml(reminder.time)} • ${Utils.escapeHtml(reminder.repeat)}</div>
            </div>
            <div class="reminder-actions">
                <button onclick="toggleReminder(${Utils.jsArg(reminder.id)})">
                    <i class="fas fa-${reminder.active ? 'toggle-on' : 'toggle-off'}"></i>
                </button>
                <button onclick="deleteReminder(${Utils.jsArg(reminder.id)})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        `;
        
        list.appendChild(item);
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
        
        // Check for tasks on this day
        const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const dayTasks = tasks.filter(t => t.dueDate === dateStr && !t.completed);
        
        dayTasks.forEach(task => {
            const taskBadge = document.createElement('div');
            taskBadge.className = `calendar-task ${task.priority}`;
            taskBadge.textContent = task.title.substring(0, 15) + '...';
            taskBadge.onclick = () => showTaskDetails(task.id);
            dayCell.appendChild(taskBadge);
        });
        
        grid.appendChild(dayCell);
    }
}

// Load Kanban
function loadKanban() {
    const pending = tasks.filter(t => t.status === 'قيد الانتظار');
    const inProgress = tasks.filter(t => t.status === 'جاري');
    const completed = tasks.filter(t => t.status === 'مكتمل');
    
    document.getElementById('pendingCount').textContent = pending.length;
    document.getElementById('inProgressCount').textContent = inProgress.length;
    document.getElementById('completedCount').textContent = completed.length;
    
    renderKanbanColumn('pendingTasksColumn', pending);
    renderKanbanColumn('inProgressTasksColumn', inProgress);
    renderKanbanColumn('completedTasksColumn', completed);
}

function renderKanbanColumn(columnId, tasks) {
    const column = document.getElementById(columnId);
    column.innerHTML = '';
    
    tasks.forEach(task => {
        const taskCard = document.createElement('div');
        taskCard.className = 'kanban-task';
        taskCard.onclick = () => showTaskDetails(task.id);
        
        taskCard.innerHTML = `
            <div class="kanban-task-title">${Utils.escapeHtml(task.title)}</div>
            <div class="kanban-task-meta">
                <span class="kanban-task-priority ${Utils.escapeHtml(task.priority)}">${Utils.escapeHtml(task.priority)}</span>
                <span>${Utils.escapeHtml(formatDate(task.dueDate))}</span>
            </div>
        `;
        
        column.appendChild(taskCard);
    });
}

// Filter Tasks
function filterTasksData() {
    const priority = document.getElementById('priorityFilter').value;
    const status = document.getElementById('statusFilter').value;
    const category = document.getElementById('categoryFilter').value;
    const assignee = document.getElementById('assigneeFilter').value;
    const search = document.getElementById('searchInput').value.toLowerCase();
    
    return tasks.filter(task => {
        if (priority && task.priority !== priority) return false;
        if (status && task.status !== status) return false;
        if (category && task.category !== category) return false;
        if (assignee && task.assigneeId !== parseInt(assignee)) return false;
        if (search && !task.title.toLowerCase().includes(search)) return false;
        return true;
    });
}

function filterTasks() {
    loadTasks();
    loadKanban();
}

// Switch Tabs
function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.closest('.tab-btn').classList.add('active');
    document.getElementById(tabName + 'Tab').classList.add('active');
    
    if (tabName === 'kanban') loadKanban();
}

// Modal Functions
function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

// Load Assignee Selects
function loadAssigneeSelects() {
    const taskAssigneeSelect = document.getElementById('taskAssigneeSelect');
    const assigneeFilter = document.getElementById('assigneeFilter');
    
    taskAssigneeSelect.innerHTML = '<option value="">اختر المسؤول</option>';
    assigneeFilter.innerHTML = '<option value="">الكل</option>';
    
    assignees.forEach(assignee => {
        taskAssigneeSelect.innerHTML += `<option value="${Utils.escapeHtml(assignee.id)}">${Utils.escapeHtml(assignee.name)}</option>`;
        assigneeFilter.innerHTML += `<option value="${Utils.escapeHtml(assignee.id)}">${Utils.escapeHtml(assignee.name)}</option>`;
    });
}

// Add Task
function handleAddTask(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const assigneeId = parseInt(formData.get('assignee'));
    const assignee = assignees.find(a => a.id === assigneeId);
    
    const newTask = {
        id: taskIdCounter++,
        title: formData.get('title'),
        description: formData.get('description'),
        priority: formData.get('priority'),
        category: formData.get('category'),
        dueDate: formData.get('dueDate'),
        dueTime: formData.get('dueTime'),
        assignee: assignee.name,
        assigneeId: assigneeId,
        status: 'قيد الانتظار',
        completed: false,
        reminderMinutes: formData.get('reminderMinutes') ? parseInt(formData.get('reminderMinutes')) : 0,
        createdAt: new Date().toISOString().split('T')[0]
    };
    
    tasks.push(newTask);
    
    loadStats();
    loadTasks();
    loadCalendar();
    loadKanban();
    closeModal('addTaskModal');
    form.reset();
    showToast('تم إضافة المهمة بنجاح', 'success');
}

// Add Reminder
function handleAddReminder(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const newReminder = {
        id: reminderIdCounter++,
        title: formData.get('title'),
        description: formData.get('description'),
        date: formData.get('date'),
        time: formData.get('time'),
        repeat: formData.get('repeat'),
        notificationType: formData.get('notificationType'),
        active: true
    };
    
    reminders.push(newReminder);
    
    loadReminders();
    closeModal('addReminderModal');
    form.reset();
    showToast('تم إضافة التذكير بنجاح', 'success');
}

// Complete Task
function completeTask(id) {
    const task = tasks.find(t => t.id === id);
    if (task) {
        task.status = 'مكتمل';
        task.completed = true;
        
        loadStats();
        loadTasks();
        loadCalendar();
        loadKanban();
        showToast('تم إكمال المهمة', 'success');
    }
}

// Delete Task
function deleteTask(id) {
    if (confirm('هل أنت متأكد من حذف هذه المهمة؟')) {
        tasks = tasks.filter(t => t.id !== id);
        
        loadStats();
        loadTasks();
        loadCalendar();
        loadKanban();
        showToast('تم حذف المهمة', 'success');
    }
}

// Delete Reminder
function deleteReminder(id) {
    if (confirm('هل أنت متأكد من حذف هذا التذكير؟')) {
        reminders = reminders.filter(r => r.id !== id);
        
        loadReminders();
        showToast('تم حذف التذكير', 'success');
    }
}

// Toggle Reminder
function toggleReminder(id) {
    const reminder = reminders.find(r => r.id === id);
    if (reminder) {
        reminder.active = !reminder.active;
        loadReminders();
    }
}

// Show Task Details
function showTaskDetails(id) {
    const task = tasks.find(t => t.id === id);
    if (!task) return;
    
    const content = document.getElementById('taskDetailsContent');
    content.innerHTML = `
        <div class="task-details">
            <h3>${Utils.escapeHtml(task.title)}</h3>
            <div class="detail-row">
                <span class="label">الوصف:</span>
                <span class="value">${Utils.escapeHtml(task.description || 'لا يوجد')}</span>
            </div>
            <div class="detail-row">
                <span class="label">الأولوية:</span>
                <span class="value task-priority ${Utils.escapeHtml(task.priority)}">${Utils.escapeHtml(task.priority)}</span>
            </div>
            <div class="detail-row">
                <span class="label">الفئة:</span>
                <span class="value">${Utils.escapeHtml(task.category)}</span>
            </div>
            <div class="detail-row">
                <span class="label">تاريخ الاستحقاق:</span>
                <span class="value">${Utils.escapeHtml(formatDate(task.dueDate))} ${Utils.escapeHtml(task.dueTime || '')}</span>
            </div>
            <div class="detail-row">
                <span class="label">المسؤول:</span>
                <span class="value">${Utils.escapeHtml(task.assignee)}</span>
            </div>
            <div class="detail-row">
                <span class="label">الحالة:</span>
                <span class="value task-status ${Utils.escapeHtml(task.status.replace(' ', '-'))}">${Utils.escapeHtml(task.status)}</span>
            </div>
            <div class="detail-row">
                <span class="label">التذكير قبل:</span>
                <span class="value">${Utils.escapeHtml(task.reminderMinutes ? task.reminderMinutes + ' دقيقة' : 'لا يوجد')}</span>
            </div>
            <div class="detail-row">
                <span class="label">تاريخ الإنشاء:</span>
                <span class="value">${Utils.escapeHtml(formatDate(task.createdAt))}</span>
            </div>
        </div>
    `;
    
    openModal('taskDetailsModal');
}

// Change Month
function changeMonth(delta) {
    currentMonth.setMonth(currentMonth.getMonth() + delta);
    loadCalendar();
}

// Check Reminders
function startReminderCheck() {
    setInterval(() => {
        const now = new Date();
        
        reminders.forEach(reminder => {
            if (!reminder.active) return;
            
            const reminderDateTime = new Date(reminder.date + ' ' + reminder.time);
            const timeDiff = reminderDateTime - now;
            
            // Trigger reminder if within 1 minute
            if (timeDiff > 0 && timeDiff < 60000) {
                showToast(`تذكير: ${reminder.title}`, 'success');
            }
        });
        
        // Check task reminders
        tasks.forEach(task => {
            if (task.completed || !task.reminderMinutes) return;
            
            const taskDateTime = new Date(task.dueDate + ' ' + (task.dueTime || '00:00'));
            const timeDiff = taskDateTime - now;
            const reminderTime = task.reminderMinutes * 60 * 1000;
            
            if (timeDiff > 0 && timeDiff <= reminderTime && timeDiff > reminderTime - 60000) {
                showToast(`تذكير بمهمة: ${task.title}`, 'success');
            }
        });
    }, 60000); // Check every minute
}

// Helper Functions
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('ar-SA');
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
function editTask(id) {
    showToast('سيتم إضافة وظيفة التعديل قريباً', 'success');
}
