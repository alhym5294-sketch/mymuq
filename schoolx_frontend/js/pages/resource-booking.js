// Resource Booking System JavaScript

// Sample Data
const resources = [
    {
        id: 1,
        name: 'قاعة الاجتماعات الرئيسية',
        type: 'meeting_room',
        capacity: 20,
        status: 'available',
        amenities: ['شاشة عرض', 'نظام صوتي', 'واي فاي', 'مكيف'],
        description: 'قاعة اجتماعات كبيرة مجهزة بأحدث التقنيات',
        location: 'الطابق الأول',
        specs: {
            area: '60 م²',
            tables: 10,
            chairs: 20,
            projectors: 2
        }
    },
    {
        id: 2,
        name: 'مختبر الحاسوب 1',
        type: 'lab',
        capacity: 30,
        status: 'available',
        amenities: ['حاسوب لكل طالب', 'شاشة تفاعلية', 'إنترنت عالي السرعة'],
        description: 'مختبر حاسوب مجهز بأحدث الأجهزة',
        location: 'الطابق الثاني',
        specs: {
            area: '80 م²',
            computers: 30,
            projectors: 1,
            smartBoard: 1
        }
    },
    {
        id: 3,
        name: 'مختبر العلوم',
        type: 'lab',
        capacity: 25,
        status: 'maintenance',
        amenities: ['أدوات معملية', 'خزائن مواد', 'طاولات عمل'],
        description: 'مختبر علوم متكامل للتجارب العملية',
        location: 'الطابق الثالث',
        specs: {
            area: '70 م²',
            tables: 12,
            microscopes: 15,
            safetyEquipment: true
        }
    },
    {
        id: 4,
        name: 'صالة الرياضة',
        type: 'sports',
        capacity: 100,
        status: 'available',
        amenities: ['أرضية خشبية', 'إضاءة جيدة', 'نظام صوتي', 'خزائن'],
        description: 'صالة رياضية كبيرة للأنشطة المختلفة',
        location: 'الطابق الأرضي',
        specs: {
            area: '200 م²',
            basketball: true,
            volleyball: true,
            showers: 4
        }
    },
    {
        id: 5,
        name: 'المكتبة الرقمية',
        type: 'library',
        capacity: 50,
        status: 'available',
        amenities: ['أجهزة حاسوب', 'مساحة قراءة', 'واي فاي'],
        description: 'مكتبة رقمية مع مساحة للقراءة والبحث',
        location: 'الطابق الثاني',
        specs: {
            area: '150 م²',
            computers: 20,
            books: 5000,
            studyRooms: 5
        }
    },
    {
        id: 6,
        name: 'الفصل 101',
        type: 'classroom',
        capacity: 35,
        status: 'booked',
        amenities: ['شاشة تفاعلية', 'مكيف', 'واي فاي'],
        description: 'فصل دراسي عادي مجهز',
        location: 'الطابق الأول',
        specs: {
            area: '50 م²',
            tables: 18,
            chairs: 35,
            smartBoard: 1
        }
    },
    {
        id: 7,
        name: 'قاعة المحاضرات',
        type: 'meeting_room',
        capacity: 100,
        status: 'available',
        amenities: ['شاشة عرض كبيرة', 'نظام صوتي متقدم', 'مسرح'],
        description: 'قاعة محاضرات كبيرة للمؤتمرات والندوات',
        location: 'الطابق الأرضي',
        specs: {
            area: '150 م²',
            seats: 100,
            projectors: 3,
            soundSystem: true
        }
    },
    {
        id: 8,
        name: 'مختبر اللغات',
        type: 'lab',
        capacity: 25,
        status: 'available',
        amenities: ['أجهزة صوتية', 'سماعات', ' booths'],
        description: 'مختبر تعليم اللغات المتقدم',
        location: 'الطابق الثالث',
        specs: {
            area: '60 م²',
            booths: 25,
            audioSystem: true,
            videoSystem: true
        }
    }
];

const bookings = [
    {
        id: 1,
        resourceId: 1,
        resourceName: 'قاعة الاجتماعات الرئيسية',
        resourceType: 'meeting_room',
        booker: 'أحمد محمد',
        purpose: 'اجتماع مجلس الآباء',
        date: '2026-10-29',
        startTime: '09:00',
        endTime: '11:00',
        duration: 2,
        participants: 15,
        status: 'confirmed',
        notes: 'تجهيز القهوة والشاي',
        reminder: '1day',
        recurrence: 'none'
    },
    {
        id: 2,
        resourceId: 2,
        resourceName: 'مختبر الحاسوب 1',
        resourceType: 'lab',
        booker: 'سارة أحمد',
        purpose: 'ورشة عمل برمجة',
        date: '2026-10-30',
        startTime: '14:00',
        endTime: '16:00',
        duration: 2,
        participants: 25,
        status: 'pending',
        notes: 'تثبيت برامج إضافية',
        reminder: '1hour',
        recurrence: 'weekly'
    },
    {
        id: 3,
        resourceId: 4,
        resourceName: 'صالة الرياضة',
        resourceType: 'sports',
        booker: 'خالد علي',
        purpose: 'بطولة كرة السلة',
        date: '2026-10-31',
        startTime: '10:00',
        endTime: '15:00',
        duration: 5,
        participants: 80,
        status: 'confirmed',
        notes: 'الحاجة لحكمين',
        reminder: '1day',
        recurrence: 'none'
    },
    {
        id: 4,
        resourceId: 6,
        resourceName: 'الفصل 101',
        resourceType: 'classroom',
        booker: 'فاطمة حسن',
        purpose: 'حصة دراسية',
        date: '2026-10-29',
        startTime: '08:00',
        endTime: '09:00',
        duration: 1,
        participants: 30,
        status: 'completed',
        notes: '',
        reminder: 'none',
        recurrence: 'daily'
    },
    {
        id: 5,
        resourceId: 5,
        resourceName: 'المكتبة الرقمية',
        resourceType: 'library',
        booker: 'محمد يوسف',
        purpose: 'جلسة دراسة',
        date: '2026-11-01',
        startTime: '13:00',
        endTime: '15:00',
        duration: 2,
        participants: 10,
        status: 'pending',
        notes: 'حجز غرفة دراسة',
        reminder: '30min',
        recurrence: 'none'
    }
];

// Current State
let currentDate = new Date();
let currentView = 'calendar';
let selectedBooking = null;
let selectedResource = null;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    updateStats();
    renderCalendar();
    renderBookingsTable();
    renderTimeline();
    renderResources();
    populateResourceSelect();
    setDefaultDates();
}

// Update Statistics
function updateStats() {
    document.getElementById('totalResources').textContent = resources.length;
    document.getElementById('activeBookings').textContent = bookings.filter(b => b.status === 'confirmed' || b.status === 'pending').length;
    document.getElementById('availableToday').textContent = resources.filter(r => r.status === 'available').length;
    document.getElementById('usageHours').textContent = bookings.reduce((sum, b) => sum + b.duration, 0);
}

// Calendar Functions
function renderCalendar() {
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    
    // Update month header
    const monthNames = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
    document.getElementById('currentMonth').textContent = `${monthNames[month]} ${year}`;
    
    // Get first day of month and total days
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    
    // Clear previous days
    const calendarDays = document.getElementById('calendarDays');
    calendarDays.innerHTML = '';
    
    // Add empty cells for days before first day
    for (let i = 0; i < firstDay; i++) {
        const emptyDay = document.createElement('div');
        emptyDay.className = 'calendar-day empty';
        calendarDays.appendChild(emptyDay);
    }
    
    // Add days
    const today = new Date();
    for (let day = 1; day <= daysInMonth; day++) {
        const dayElement = document.createElement('div');
        dayElement.className = 'calendar-day';
        
        // Check if today
        if (day === today.getDate() && month === today.getMonth() && year === today.getFullYear()) {
            dayElement.classList.add('today');
        }
        
        // Add day number
        const dayNumber = document.createElement('div');
        dayNumber.className = 'day-number';
        dayNumber.textContent = day;
        dayElement.appendChild(dayNumber);
        
        // Add booking dots
        const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        const dayBookings = bookings.filter(b => b.date === dateStr);
        
        if (dayBookings.length > 0) {
            const dotsContainer = document.createElement('div');
            dayBookings.forEach(booking => {
                const dot = document.createElement('span');
                dot.className = `booking-dot ${booking.resourceType}`;
                dotsContainer.appendChild(dot);
            });
            dayElement.appendChild(dotsContainer);
        }
        
        // Add click event
        dayElement.addEventListener('click', () => {
            document.getElementById('bookingDate').value = dateStr;
            openBookingModal();
        });
        
        calendarDays.appendChild(dayElement);
    }
}

function navigateCalendar(direction) {
    currentDate.setMonth(currentDate.getMonth() + direction);
    renderCalendar();
}

// View Switching
function switchView(view) {
    currentView = view;
    
    // Update buttons
    document.querySelectorAll('.view-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`${view}ViewBtn`).classList.add('active');
    
    // Update views
    document.querySelectorAll('.view-container').forEach(container => container.classList.add('hidden'));
    document.getElementById(`${view}View`).classList.remove('hidden');
    
    // Re-render if needed
    if (view === 'timeline') {
        renderTimeline();
    }
}

// Bookings Table
function renderBookingsTable() {
    const tbody = document.getElementById('bookingsTableBody');
    tbody.innerHTML = '';
    
    const filteredBookings = getFilteredBookings();
    
    filteredBookings.forEach(booking => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${Utils.escapeHtml(booking.resourceName)}</td>
            <td>${Utils.escapeHtml(getResourceTypeLabel(booking.resourceType))}</td>
            <td>${Utils.escapeHtml(booking.booker)}</td>
            <td>${Utils.escapeHtml(booking.startTime)}</td>
            <td>${Utils.escapeHtml(booking.endTime)}</td>
            <td>${booking.duration} ساعة</td>
            <td><span class="status-badge ${Utils.escapeHtml(booking.status)}">${Utils.escapeHtml(getStatusLabel(booking.status))}</span></td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="viewBookingDetails(${booking.id})">عرض</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function getFilteredBookings() {
    const typeFilter = document.getElementById('resourceTypeFilter').value;
    const statusFilter = document.getElementById('statusFilter').value;
    const startDateFilter = document.getElementById('startDateFilter').value;
    const endDateFilter = document.getElementById('endDateFilter').value;
    const searchFilter = document.getElementById('searchFilter').value.toLowerCase();
    
    return bookings.filter(booking => {
        if (typeFilter && booking.resourceType !== typeFilter) return false;
        if (statusFilter && booking.status !== statusFilter) return false;
        if (startDateFilter && booking.date < startDateFilter) return false;
        if (endDateFilter && booking.date > endDateFilter) return false;
        if (searchFilter && !booking.resourceName.toLowerCase().includes(searchFilter) &&
            !booking.booker.toLowerCase().includes(searchFilter) &&
            !booking.purpose.toLowerCase().includes(searchFilter)) return false;
        return true;
    });
}

function filterBookings() {
    renderBookingsTable();
    renderTimeline();
}

// Timeline View
function renderTimeline() {
    const timelineBody = document.getElementById('timelineBody');
    timelineBody.innerHTML = '';
    
    resources.forEach(resource => {
        const row = document.createElement('div');
        row.className = 'timeline-row';
        
        const resourceLabel = document.createElement('div');
        resourceLabel.className = 'timeline-resource';
        resourceLabel.textContent = resource.name;
        row.appendChild(resourceLabel);
        
        const slots = document.createElement('div');
        slots.className = 'timeline-slots';
        
        // Add time slots
        for (let i = 7; i <= 17; i++) {
            const slot = document.createElement('div');
            slot.className = 'timeline-slot';
            slots.appendChild(slot);
        }
        
        // Add bookings
        const resourceBookings = bookings.filter(b => b.resourceId === resource.id);
        resourceBookings.forEach(booking => {
            const bookingElement = document.createElement('div');
            bookingElement.className = 'timeline-booking';
            bookingElement.style.background = getResourceColor(booking.resourceType);
            
            // Calculate position
            const startHour = parseInt(booking.startTime.split(':')[0]);
            const endHour = parseInt(booking.endTime.split(':')[0]);
            const startPercent = ((startHour - 7) / 10) * 100;
            const widthPercent = ((endHour - startHour) / 10) * 100;
            
            bookingElement.style.left = `${startPercent}%`;
            bookingElement.style.width = `${widthPercent}%`;
            bookingElement.textContent = booking.purpose;
            
            bookingElement.addEventListener('click', () => viewBookingDetails(booking.id));
            
            slots.appendChild(bookingElement);
        });
        
        row.appendChild(slots);
        timelineBody.appendChild(row);
    });
}

// Resources Grid
function renderResources() {
    const grid = document.getElementById('resourcesGrid');
    grid.innerHTML = '';
    
    resources.forEach(resource => {
        const card = document.createElement('div');
        card.className = 'resource-card';
        card.onclick = () => viewResourceDetails(resource.id);
        
        card.innerHTML = `
            <div class="resource-card-header">
                <div class="resource-icon" style="background: ${getResourceColor(resource.type)}">
                    ${getResourceIcon(resource.type)}
                </div>
                <span class="resource-status ${Utils.escapeHtml(resource.status)}">${Utils.escapeHtml(getStatusLabel(resource.status))}</span>
            </div>
            <h3>${Utils.escapeHtml(resource.name)}</h3>
            <p>${Utils.escapeHtml(resource.description)}</p>
            <div class="resource-capacity">
                <i class="icon-users"></i>
                السعة: ${resource.capacity} شخص
            </div>
            <div class="resource-amenities">
                ${resource.amenities.slice(0, 3).map(a => `<span class="amenity-tag">${Utils.escapeHtml(a)}</span>`).join('')}
            </div>
        `;
        
        grid.appendChild(card);
    });
}

// Helper Functions
function getResourceTypeLabel(type) {
    const labels = {
        'meeting_room': 'غرفة اجتماعات',
        'lab': 'مختبر',
        'computer': 'حاسوب',
        'sports': 'مرافق رياضية',
        'library': 'مكتبة',
        'classroom': 'فصل دراسي'
    };
    return labels[type] || type;
}

function getStatusLabel(status) {
    const labels = {
        'available': 'متاح',
        'booked': 'محجوز',
        'maintenance': 'صيانة',
        'pending': 'قيد الانتظار',
        'confirmed': 'مؤكد',
        'completed': 'مكتمل',
        'cancelled': 'ملغي'
    };
    return labels[status] || status;
}

function getResourceColor(type) {
    const colors = {
        'meeting_room': '#667eea',
        'lab': '#f5576c',
        'computer': '#4facfe',
        'sports': '#43e97b',
        'library': '#f093fb',
        'classroom': '#ffd93d'
    };
    return colors[type] || '#667eea';
}

function getResourceIcon(type) {
    const icons = {
        'meeting_room': '🏢',
        'lab': '🔬',
        'computer': '💻',
        'sports': '⚽',
        'library': '📚',
        'classroom': '🏫'
    };
    return icons[type] || '📦';
}

// Modal Functions
function openBookingModal() {
    document.getElementById('bookingModal').classList.add('active');
}

function closeBookingModal() {
    document.getElementById('bookingModal').classList.remove('active');
    document.getElementById('bookingForm').reset();
}

function populateResourceSelect() {
    const select = document.getElementById('resourceSelect');
    select.innerHTML = '<option value="">اختر المورد</option>';
    
    resources.filter(r => r.status === 'available').forEach(resource => {
        const option = document.createElement('option');
        option.value = resource.id;
        option.textContent = resource.name;
        select.appendChild(option);
    });
}

function setDefaultDates() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('bookingDate').value = today;
    document.getElementById('startDateFilter').value = today;
}

function toggleRecurrenceOptions() {
    const recurrence = document.getElementById('recurrenceSelect').value;
    const options = document.getElementById('recurrenceOptions');
    
    if (recurrence !== 'none') {
        options.classList.remove('hidden');
    } else {
        options.classList.add('hidden');
    }
}

function submitBooking(event) {
    event.preventDefault();
    
    const resourceId = parseInt(document.getElementById('resourceSelect').value);
    const resource = resources.find(r => r.id === resourceId);
    
    const newBooking = {
        id: bookings.length + 1,
        resourceId: resourceId,
        resourceName: resource.name,
        resourceType: resource.type,
        booker: 'المستخدم الحالي',
        purpose: document.getElementById('purposeInput').value,
        date: document.getElementById('bookingDate').value,
        startTime: document.getElementById('startTime').value,
        endTime: document.getElementById('endTime').value,
        duration: calculateDuration(document.getElementById('startTime').value, document.getElementById('endTime').value),
        participants: parseInt(document.getElementById('participantsCount').value) || 0,
        status: 'pending',
        notes: document.getElementById('notesInput').value,
        reminder: document.getElementById('reminderSelect').value,
        recurrence: document.getElementById('recurrenceSelect').value
    };
    
    bookings.push(newBooking);
    
    // Update UI
    updateStats();
    renderCalendar();
    renderBookingsTable();
    renderTimeline();
    
    closeBookingModal();
    
    // Show success message
    showToast('تم إنشاء الحجز بنجاح!');
}

function calculateDuration(start, end) {
    const startHours = parseInt(start.split(':')[0]);
    const endHours = parseInt(end.split(':')[0]);
    return endHours - startHours;
}

function viewBookingDetails(bookingId) {
    selectedBooking = bookings.find(b => b.id === bookingId);
    
    const content = document.getElementById('bookingDetailsContent');
    content.innerHTML = `
        <div class="detail-row">
            <span class="detail-label">المورد:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.resourceName)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">الحاجز:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.booker)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">الغرض:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.purpose)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">التاريخ:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.date)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">الوقت:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.startTime)} - ${Utils.escapeHtml(selectedBooking.endTime)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">المدة:</span>
            <span class="detail-value">${selectedBooking.duration} ساعة</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">عدد المشاركين:</span>
            <span class="detail-value">${selectedBooking.participants}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">الحالة:</span>
            <span class="detail-value"><span class="status-badge ${Utils.escapeHtml(selectedBooking.status)}">${Utils.escapeHtml(getStatusLabel(selectedBooking.status))}</span></span>
        </div>
        <div class="detail-row">
            <span class="detail-label">ملاحظات:</span>
            <span class="detail-value">${Utils.escapeHtml(selectedBooking.notes || 'لا توجد')}</span>
        </div>
    `;
    
    document.getElementById('bookingDetailsModal').classList.add('active');
}

function closeBookingDetailsModal() {
    document.getElementById('bookingDetailsModal').classList.remove('active');
    selectedBooking = null;
}

function editBooking() {
    closeBookingDetailsModal();
    // TODO: Implement edit functionality
    showToast('سيتم إضافة وظيفة التعديل قريباً');
}

function cancelBooking() {
    if (selectedBooking) {
        selectedBooking.status = 'cancelled';
        updateStats();
        renderCalendar();
        renderBookingsTable();
        renderTimeline();
        closeBookingDetailsModal();
        showToast('تم إلغاء الحجز');
    }
}

function viewResourceDetails(resourceId) {
    selectedResource = resources.find(r => r.id === resourceId);
    
    const content = document.getElementById('resourceDetailsContent');
    content.innerHTML = `
        <div class="resource-detail-section">
            <h4>الوصف</h4>
            <p>${Utils.escapeHtml(selectedResource.description)}</p>
        </div>
        <div class="resource-detail-section">
            <h4>الموقع</h4>
            <p>${Utils.escapeHtml(selectedResource.location)}</p>
        </div>
        <div class="resource-detail-section">
            <h4>المواصفات</h4>
            <div class="resource-specs">
                ${Object.entries(selectedResource.specs).map(([key, value]) => `
                    <div class="spec-item">
                        <div class="spec-label">${Utils.escapeHtml(key)}</div>
                        <div class="spec-value">${Utils.escapeHtml(value)}</div>
                    </div>
                `).join('')}
            </div>
        </div>
        <div class="resource-detail-section">
            <h4>المميزات</h4>
            <div class="resource-amenities">
                ${selectedResource.amenities.map(a => `<span class="amenity-tag">${Utils.escapeHtml(a)}</span>`).join('')}
            </div>
        </div>
    `;
    
    document.getElementById('resourceDetailsModal').classList.add('active');
}

function closeResourceDetailsModal() {
    document.getElementById('resourceDetailsModal').classList.remove('active');
    selectedResource = null;
}

function bookResource() {
    closeResourceDetailsModal();
    document.getElementById('resourceSelect').value = selectedResource.id;
    openBookingModal();
}

// Export Function
function exportBookings() {
    const csvContent = "data:text/csv;charset=utf-8," 
        + "المورد,النوع,الحاجز,الغرض,التاريخ,من,إلى,المدة,الحالة\n"
        + bookings.map(b => 
            [b.resourceName, getResourceTypeLabel(b.resourceType), b.booker, b.purpose, b.date, b.startTime, b.endTime, b.duration, getStatusLabel(b.status)]
                .map(c => Utils.csvCell(c)).join(",")
        ).join("\n");
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "bookings.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showToast('تم تصدير الحجوزات بنجاح');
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
