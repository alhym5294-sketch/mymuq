document.addEventListener('DOMContentLoaded', () => {
    // إنشاء حاوية التنبيهات
    const toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container';
    document.body.appendChild(toastContainer);

    // دالة عرض التنبيهات
    window.showToast = (message, type = 'info') => {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        let icon = 'fa-info-circle';
        if (type === 'success') icon = 'fa-check-circle';
        if (type === 'error') icon = 'fa-exclamation-circle';
        
        toast.innerHTML = `
            <i class="fas ${icon}"></i>
            <span>${message}</span>
        `;
        
        toastContainer.appendChild(toast);
        
        setTimeout(() => {
            toast.style.animation = 'fadeOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    };

    const userInfo = document.getElementById('userInfo');
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}');
    
    if (currentUser.username) {
        userInfo.textContent = `مرحباً ${currentUser.username}، تم تسجيل دخولك كمتدرب بنجاح!`;
    } else {
        userInfo.textContent = 'لم يتم العثور على معلومات المستخدم.';
        // توجيه المستخدم لصفحة تسجيل الدخول إذا لم يكن مسجل دخول
        setTimeout(() => {
            window.location.href = '../index.html';
        }, 2000);
    }

    // تحديث الإحصائيات (يمكن ربطها بقاعدة بيانات لاحقاً)
    updateStats();

    // إعداد الرسوم البيانية
    initCharts(currentUser);

    // إعداد الجدول الزمني
    setupSchedule(currentUser);

    // إعداد عرض جدول المدربين
    setupTrainerScheduleViewer(currentUser);

    // إعداد نافذة الاشتراك
    setupSubscriptionModal(currentUser);
});

function updateStats() {
    // مثال: يمكن جلب البيانات من localStorage أو API
    const programStatus = document.getElementById('programStatus');
    const sessionsCount = document.getElementById('sessionsCount');
    
    if (programStatus) {
        programStatus.textContent = 'غير محدد'; // سيتم تحديثها لاحقاً
    }
    if (sessionsCount) {
        sessionsCount.textContent = '0'; // سيتم تحديثها لاحقاً
    }
}

function initCharts(currentUser) {
    const ctx = document.getElementById('attendanceChart');
    if (!ctx) return;

    // محاكاة بيانات الحضور (يمكن استبدالها ببيانات حقيقية)
    const attendanceData = [0, 1, 1, 0, 1, 0, 0]; // مثال: 1 حضر، 0 غاب (أحد -> سبت)
    const days = ['أحد', 'إثنين', 'ثلاثاء', 'أربعاء', 'خميس', 'جمعة', 'سبت'];

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: days,
            datasets: [{
                label: 'ساعات التدريب',
                data: [1.5, 2, 0, 1.5, 2, 0, 3], // بيانات تجريبية
                backgroundColor: 'rgba(243, 156, 18, 0.6)',
                borderColor: 'rgba(243, 156, 18, 1)',
                borderWidth: 1,
                borderRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.1)'
                    },
                    ticks: { color: '#bbb' }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#bbb', font: { family: 'Cairo' } }
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
}

function setupSchedule(currentUser) {
    const openBtn = document.getElementById('openScheduleBtn');
    const modal = document.getElementById('scheduleModal');
    const closeBtn = document.getElementById('closeScheduleBtn');
    const saveBtn = document.getElementById('saveScheduleBtn');

    if (!openBtn || !modal || !closeBtn || !saveBtn) return;

    // تحميل الجدول المحفوظ
    const savedSchedule = loadScheduleForUser(currentUser?.username, 'trainee') || {
        weekly: {},
        monthly: [],
        custom: []
    };

    // إعداد التبويبات
    setupTabs();
    
    // إعداد الجدول الأسبوعي
    setupWeeklySchedule(savedSchedule.weekly || {});
    
    // إعداد التقويم الشهري
    setupMonthlyCalendar(savedSchedule.monthly || []);
    
    // إعداد الأيام المخصصة
    setupCustomDates(savedSchedule.custom || []);

    openBtn.addEventListener('click', () => {
        modal.classList.add('show');
        updateWeeklyPreview();
    });

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('show');
    });

    saveBtn.addEventListener('click', () => {
        saveBtn.classList.add('loading');
        setTimeout(() => {
            const schedule = {
                weekly: getWeeklySchedule(),
                monthly: getMonthlySchedule(),
                custom: getCustomDates()
            };

            saveScheduleForUser(currentUser?.username, schedule, 'trainee');
            saveBtn.classList.remove('loading');
            window.showToast('تم حفظ الجدول الزمني بنجاح', 'success');
            modal.classList.remove('show');
        }, 600);
    });
}

function setupTabs() {
    const tabs = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetTab = tab.dataset.tab;
            
            tabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(tc => tc.classList.remove('active'));
            
            tab.classList.add('active');
            document.getElementById(`${targetTab}Tab`).classList.add('active');
        });
    });
}

function setupWeeklySchedule(saved) {
    const weekdays = [
        { name: 'الأحد', value: 0 },
        { name: 'الإثنين', value: 1 },
        { name: 'الثلاثاء', value: 2 },
        { name: 'الأربعاء', value: 3 },
        { name: 'الخميس', value: 4 },
        { name: 'الجمعة', value: 5 },
        { name: 'السبت', value: 6 }
    ];

    const selector = document.getElementById('weekdaysSelector');
    selector.innerHTML = weekdays.map(day => `
        <label class="weekday-checkbox">
            <input type="checkbox" value="${day.value}" data-day="${day.name}" 
                   ${saved[day.name] ? 'checked' : ''}>
            <span>${day.name}</span>
        </label>
    `).join('');

    // تحديث المعاينة عند التغيير
    ['weekdaysSelector', 'startTime', 'endTime'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('change', updateWeeklyPreview);
            el.addEventListener('input', updateWeeklyPreview);
        }
    });

    // تحميل الأوقات المحفوظة
    if (saved.startTime) document.getElementById('startTime').value = saved.startTime;
    if (saved.endTime) document.getElementById('endTime').value = saved.endTime;
}

function updateWeeklyPreview() {
    const preview = document.getElementById('weeklyPreview');
    const selectedDays = Array.from(document.querySelectorAll('#weekdaysSelector input:checked'))
        .map(cb => cb.dataset.day);
    const startTime = document.getElementById('startTime').value;
    const endTime = document.getElementById('endTime').value;

    if (!selectedDays.length) {
        preview.innerHTML = '<p style="color:#999; text-align:center;">اختر أيام الأسبوع</p>';
        return;
    }

    preview.innerHTML = `
        <h4>معاينة الجدول الأسبوعي:</h4>
        <div class="preview-list">
            ${selectedDays.map(day => `
                <div class="preview-item">
                    <strong>${day}:</strong> ${startTime} - ${endTime}
                </div>
            `).join('')}
        </div>
    `;
}

function getWeeklySchedule() {
    const selectedDays = {};
    Array.from(document.querySelectorAll('#weekdaysSelector input:checked')).forEach(cb => {
        selectedDays[cb.dataset.day] = {
            startTime: document.getElementById('startTime').value,
            endTime: document.getElementById('endTime').value
        };
    });
    return selectedDays;
}

function setupMonthlyCalendar(savedDates) {
    let currentMonth = new Date().getMonth();
    let currentYear = new Date().getFullYear();
    const monthYearEl = document.getElementById('currentMonthYear');
    const calendarGrid = document.getElementById('calendarGrid');
    const prevBtn = document.getElementById('prevMonth');
    const nextBtn = document.getElementById('nextMonth');

    const monthNames = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 
                       'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
    const dayNames = ['أحد', 'إثنين', 'ثلاثاء', 'أربعاء', 'خميس', 'جمعة', 'سبت'];

    function renderCalendar() {
        const firstDay = new Date(currentYear, currentMonth, 1).getDay();
        const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
        
        monthYearEl.textContent = `${monthNames[currentMonth]} ${currentYear}`;
        
        calendarGrid.innerHTML = '';
        
        // رأس الأيام
        dayNames.forEach(day => {
            const header = document.createElement('div');
            header.className = 'calendar-day-header';
            header.textContent = day;
            calendarGrid.appendChild(header);
        });

        // أيام فارغة في البداية
        for (let i = 0; i < firstDay; i++) {
            const empty = document.createElement('div');
            empty.className = 'calendar-day empty';
            calendarGrid.appendChild(empty);
        }

        // أيام الشهر
        for (let day = 1; day <= daysInMonth; day++) {
            const dateStr = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
            const isSelected = savedDates.includes(dateStr);
            
            const dayEl = document.createElement('div');
            dayEl.className = `calendar-day ${isSelected ? 'selected' : ''}`;
            dayEl.textContent = day;
            dayEl.dataset.date = dateStr;
            
            dayEl.addEventListener('click', () => {
                dayEl.classList.toggle('selected');
                updateSelectedDates();
            });
            
            calendarGrid.appendChild(dayEl);
        }
        
        updateSelectedDates();
    }

    function updateSelectedDates() {
        const selected = Array.from(document.querySelectorAll('.calendar-day.selected'))
            .map(el => el.dataset.date)
            .filter(Boolean);
        
        const infoEl = document.getElementById('selectedDatesInfo');
        if (selected.length) {
            infoEl.innerHTML = `<strong>${selected.length}</strong> يوم محدد`;
        } else {
            infoEl.innerHTML = 'لم يتم تحديد أي أيام';
        }
    }

    prevBtn.addEventListener('click', () => {
        currentMonth--;
        if (currentMonth < 0) {
            currentMonth = 11;
            currentYear--;
        }
        renderCalendar();
    });

    nextBtn.addEventListener('click', () => {
        currentMonth++;
        if (currentMonth > 11) {
            currentMonth = 0;
            currentYear++;
        }
        renderCalendar();
    });

    renderCalendar();
}

function getMonthlySchedule() {
    return Array.from(document.querySelectorAll('.calendar-day.selected'))
        .map(el => el.dataset.date)
        .filter(Boolean);
}

function setupCustomDates(savedDates) {
    const addBtn = document.getElementById('addCustomDateBtn');
    const list = document.getElementById('customDatesList');
    
    function renderCustomDates() {
        if (!savedDates.length) {
            list.innerHTML = '<p style="color:#999; text-align:center;">لا توجد أيام مخصصة</p>';
            return;
        }
        
        list.innerHTML = savedDates.map((date, idx) => `
            <div class="custom-date-item">
                <span><strong>${date.date}</strong> ${date.startTime} - ${date.endTime}</span>
                <button class="remove-custom-date" data-index="${idx}">حذف</button>
            </div>
        `).join('');
        
        list.querySelectorAll('.remove-custom-date').forEach(btn => {
            btn.addEventListener('click', () => {
                savedDates.splice(parseInt(btn.dataset.index), 1);
                localStorage.setItem('temp_custom_dates_trainee', JSON.stringify(savedDates));
                renderCustomDates();
            });
        });
    }
    
    // تحميل من localStorage مؤقت
    if (savedDates.length) {
        localStorage.setItem('temp_custom_dates_trainee', JSON.stringify(savedDates));
    }
    
    addBtn.addEventListener('click', () => {
        const date = document.getElementById('customDate').value;
        const startTime = document.getElementById('customStartTime').value;
        const endTime = document.getElementById('customEndTime').value;
        
        if (!date || !startTime || !endTime) {
            window.showToast('يرجى ملء جميع الحقول', 'error');
            return;
        }
        
        const tempDates = JSON.parse(localStorage.getItem('temp_custom_dates_trainee') || '[]');
        tempDates.push({ date, startTime, endTime });
        localStorage.setItem('temp_custom_dates_trainee', JSON.stringify(tempDates));
        
        renderCustomDates();
        document.getElementById('customDate').value = '';
    });
    
    renderCustomDates();
}

function getCustomDates() {
    return JSON.parse(localStorage.getItem('temp_custom_dates_trainee') || '[]');
}

function setupTrainerScheduleViewer(currentUser) {
    const openBtn = document.getElementById('viewTrainerScheduleBtn');
    const modal = document.getElementById('trainerScheduleModal');
    const closeBtn = document.getElementById('closeTrainerScheduleBtn');
    const list = document.getElementById('trainersScheduleList');

    if (!openBtn || !modal || !closeBtn || !list) return;

    openBtn.addEventListener('click', () => {
        // جلب قائمة المدربين المرتبطين
        const trainers = JSON.parse(localStorage.getItem(`trainee_trainers_${currentUser?.username}`) || '[]');
        
        if (!trainers.length) {
            list.innerHTML = '<p style="color:#bbb; text-align:center; padding:20px;">لا يوجد مدربين مرتبطين بحسابك</p>';
            modal.classList.add('show');
            return;
        }

        list.innerHTML = '';
        trainers.forEach(trainerUsername => {
            const trainerSchedule = loadScheduleForUser(trainerUsername, 'trainer');
            const trainerCard = document.createElement('div');
            trainerCard.className = 'trainer-schedule-card';
            
            let scheduleHtml = `<h4>${trainerUsername}</h4>`;
            
            if (trainerSchedule) {
                const days = ['الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
                scheduleHtml += '<div class="trainer-schedule-days">';
                days.forEach(day => {
                    const hours = trainerSchedule[day] || [];
                    if (hours.length > 0) {
                        const hoursStr = hours.map(h => `${h.toString().padStart(2, '0')}:00`).join('، ');
                        scheduleHtml += `<div class="schedule-day-item"><strong>${day}:</strong> ${hoursStr}</div>`;
                    }
                });
                scheduleHtml += '</div>';
            } else {
                scheduleHtml += '<p style="color:#999;">لا يوجد جدول زمني محدد</p>';
            }
            
            trainerCard.innerHTML = scheduleHtml;
            list.appendChild(trainerCard);
        });
        
        modal.classList.add('show');
    });

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('show');
    });
}

function saveScheduleForUser(username, schedule, type) {
    if (!username) return;
    localStorage.setItem(`${type}_schedule_${username}`, JSON.stringify(schedule));
}

function loadScheduleForUser(username, type) {
    if (!username) return null;
    try {
        const raw = localStorage.getItem(`${type}_schedule_${username}`);
        if (!raw) return null;
        return JSON.parse(raw);
    } catch {
        return null;
    }
}

function showSection(section) {
    // تم نقل منطق الجدول الزمني إلى setupSchedule
}

function setupSubscriptionModal(currentUser) {
    const openBtn = document.getElementById('openSubscriptionBtn');
    const modal = document.getElementById('subscriptionModal');
    const closeBtn = document.getElementById('closeSubscriptionBtn');

    if (!openBtn || !modal || !closeBtn) return;

    openBtn.addEventListener('click', () => {
        // تحميل معلومات المتدرب
        const traineeInfo = JSON.parse(localStorage.getItem(`trainee_info_${currentUser?.username}`) || '{}');
        
        const subType = document.getElementById('traineeSubType');
        const subStart = document.getElementById('traineeSubStart');
        const subEnd = document.getElementById('traineeSubEnd');
        const barcodeValue = document.getElementById('traineeBarcodeValue');

        if (traineeInfo.subscriptionType) {
            subType.textContent = traineeInfo.subscriptionType;
            subStart.textContent = traineeInfo.subscriptionStart || '-';
            subEnd.textContent = traineeInfo.subscriptionEnd || '-';
            
            if (traineeInfo.barcode) {
                JsBarcode("#traineeBarcode", traineeInfo.barcode, {
                    format: "CODE128",
                    lineColor: "#000",
                    width: 2,
                    height: 80,
                    displayValue: false
                });
                barcodeValue.textContent = traineeInfo.barcode;
            } else {
                const barcodeSvg = document.getElementById('traineeBarcode');
                if (barcodeSvg) barcodeSvg.innerHTML = '';
                barcodeValue.textContent = 'لا يوجد باركود متاح';
            }
        } else {
            subType.textContent = 'غير مشترك حالياً';
            subStart.textContent = '-';
            subEnd.textContent = '-';
            const barcodeSvg = document.getElementById('traineeBarcode');
            if (barcodeSvg) barcodeSvg.innerHTML = '';
            barcodeValue.textContent = 'يرجى مراجعة المدرب لتجديد الاشتراك';
        }

        modal.classList.add('show');
    });

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('show');
    });
}
