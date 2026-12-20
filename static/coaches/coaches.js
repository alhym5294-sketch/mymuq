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
        userInfo.textContent = `مرحباً ${currentUser.username}، تم تسجيل دخولك كمدرب بنجاح!`;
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
    initCharts();

    // إعداد اختيار البرامج التدريبية
    setupProgramSelector(currentUser);

    // إعداد إدارة المتدربين
    setupTraineeManager(currentUser);

    // إعداد الجدول الزمني
    setupSchedule(currentUser);

    // إعداد معلومات الحساب
    setupAccountInfo(currentUser);
});

function updateStats() {
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}');
    const traineesCount = document.getElementById('traineesCount');
    const sessionsCount = document.getElementById('sessionsCount');
    
    if (traineesCount) {
        const trainees = loadTraineesForUser(currentUser?.username);
        traineesCount.textContent = trainees.length;
    }
    if (sessionsCount) {
        sessionsCount.textContent = '0'; // سيتم تحديثها لاحقاً
    }
}

function initCharts() {
    const ctx = document.getElementById('subscriptionsChart');
    if (!ctx) return;

    const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}');
    const trainees = loadTraineesForUser(currentUser?.username);
    
    const stats = {
        'يومي': 0,
        'شهري': 0,
        'سنوي': 0,
        'غير محدد': 0
    };

    trainees.forEach(username => {
        const info = loadTraineeInfo(username);
        if (info && info.subscriptionType) {
            stats[info.subscriptionType] = (stats[info.subscriptionType] || 0) + 1;
        } else {
            stats['غير محدد']++;
        }
    });

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(stats),
            datasets: [{
                data: Object.values(stats),
                backgroundColor: [
                    '#d0d0d0',
                    '#8a8a8a',
                    '#ffb700',
                    '#333333'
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
                        color: '#fff',
                        font: { family: 'Cairo' }
                    }
                }
            }
        }
    });
}

function setupProgramSelector(currentUser) {
    const openBtn = document.getElementById('openProgramBtn');
    const modal = document.getElementById('programModal');
    const closeBtn = document.getElementById('closeProgramBtn');
    const saveBtn = document.getElementById('saveProgramBtn');
    const grid = document.getElementById('programGrid');
    const programTypeLabel = document.getElementById('programType');
    const selectedInput = document.getElementById('selectedProgram');

    if (!openBtn || !modal || !closeBtn || !saveBtn || !grid || !programTypeLabel) return;

    const sportsList = [
        { name: 'كمال أجسام', icon: 'fa-dumbbell' },
        { name: 'لياقة بدنية', icon: 'fa-heartbeat' },
        { name: 'يوغا', icon: 'fa-spa' },
        { name: 'بيلاتس', icon: 'fa-child' },
        { name: 'جري', icon: 'fa-running' },
        { name: 'سباحة', icon: 'fa-swimmer' },
        { name: 'دراجات', icon: 'fa-bicycle' },
        { name: 'ملاكمة', icon: 'fa-fist-raised' },
        { name: 'كاراتيه', icon: 'fa-hand-rock' },
        { name: 'كرة قدم', icon: 'fa-futbol' },
        { name: 'كرة سلة', icon: 'fa-basketball-ball' },
        { name: 'تنس', icon: 'fa-table-tennis' },
        { name: 'كروس فيت', icon: 'fa-fire' },
        { name: 'تمارين وزن الجسم', icon: 'fa-user' }
    ];

    // تعبئة الشبكة
    grid.innerHTML = sportsList.map(s => `
        <div class="program-option" onclick="selectProgram(this, '${s.name}')">
            <i class="fas ${s.icon}"></i>
            <span>${s.name}</span>
        </div>
    `).join('');

    window.selectProgram = (el, name) => {
        document.querySelectorAll('.program-option').forEach(opt => opt.classList.remove('selected'));
        el.classList.add('selected');
        selectedInput.value = name;
    };

    // تحميل الاختيار المحفوظ
    const storedProgram = loadProgramForUser(currentUser?.username);
    if (storedProgram && programTypeLabel) {
        programTypeLabel.textContent = storedProgram;
        selectedInput.value = storedProgram;
        // تحديد العنصر في الشبكة (قد يحتاج لمنطق إضافي عند الفتح)
    }

    openBtn.addEventListener('click', () => {
        modal.classList.add('show');
        const current = selectedInput.value;
        if (current) {
            const options = document.querySelectorAll('.program-option');
            options.forEach(opt => {
                if (opt.querySelector('span').textContent === current) {
                    opt.classList.add('selected');
                }
            });
        }
    });

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('show');
    });

    saveBtn.addEventListener('click', () => {
        const value = selectedInput.value;
        if (!value) {
            window.showToast('يرجى اختيار نوع التدريب أولاً', 'error');
            return;
        }
        programTypeLabel.textContent = value;
        saveProgramForUser(currentUser?.username, value);
        modal.classList.remove('show');
        window.showToast(`تم حفظ نوع التدريب: ${value}`, 'success');
    });
}

function saveProgramForUser(username, program) {
    if (!username) return;
    localStorage.setItem(`trainer_program_${username}`, program);
}

function loadProgramForUser(username) {
    if (!username) return null;
    return localStorage.getItem(`trainer_program_${username}`);
}

function setupTraineeManager(currentUser) {
    const openBtn = document.getElementById('openTraineeBtn');
    const modal = document.getElementById('traineeModal');
    const closeBtn = document.getElementById('closeTraineeBtn');
    const addBtn = document.getElementById('addTraineeBtn');
    const input = document.getElementById('traineeInput');
    const list = document.getElementById('traineesList');

    if (!openBtn || !modal || !closeBtn || !addBtn || !input || !list) return;

    const username = currentUser?.username;
    let trainees = loadTraineesForUser(username);

    renderTrainees(list, trainees, username);

    openBtn.addEventListener('click', () => {
        modal.classList.add('show');
    });

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('show');
    });

    addBtn.addEventListener('click', () => {
        const name = input.value.trim();
        if (!name) {
            window.showToast('يرجى إدخال اسم المستخدم للمتدرب', 'error');
            return;
        }
        
        // التحقق من وجود المتدرب في قاعدة البيانات
        const allAccounts = JSON.parse(localStorage.getItem('gymAccounts') || '[]');
        const traineeAccount = allAccounts.find(acc => 
            acc.username === name && acc.accountType === 'trainee'
        );
        
        if (!traineeAccount) {
            window.showToast('اسم المستخدم غير موجود أو ليس متدرباً', 'error');
            return;
        }
        
        // منع تكرار الاسم
        if (trainees.includes(name)) {
            window.showToast('المتدرب مضاف مسبقاً', 'info');
            return;
        }
        
        trainees.push(name);
        saveTraineesForUser(username, trainees);
        
        // ربط المدرب بحساب المتدرب
        linkTrainerToTrainee(name, username);
        
        renderTrainees(list, trainees, username);
        updateStats();
        initCharts(); // تحديث الرسم البياني
        input.value = '';
        window.showToast(`تم إضافة المتدرب ${name} بنجاح`, 'success');
    });
}

function renderTrainees(listEl, trainees, username) {
    listEl.innerHTML = '';
    if (!trainees.length) {
        listEl.innerHTML = '<p style=\"color:#bbb; margin:6px 0;\">لا يوجد متدربين مضافين بعد.</p>';
        return;
    }
    trainees.forEach((t, idx) => {
        const row = document.createElement('div');
        row.className = 'trainee-item';
        row.innerHTML = `
            <span>${t}</span>
            <div class="trainee-actions">
                <button class="info-btn" data-trainee="${t}">حول الحساب</button>
                <button class="remove-btn" data-idx="${idx}">إزالة</button>
            </div>
        `;
        listEl.appendChild(row);
    });

    listEl.querySelectorAll('.remove-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const i = Number(btn.dataset.idx);
            trainees.splice(i, 1);
            saveTraineesForUser(username, trainees);
            renderTrainees(listEl, trainees, username);
            updateStats();
        });
    });

    // إعداد أزرار "حول الحساب"
    listEl.querySelectorAll('.info-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const traineeUsername = btn.dataset.trainee;
            openTraineeInfo(traineeUsername);
        });
    });
}

function saveTraineesForUser(username, list) {
    if (!username) return;
    localStorage.setItem(`trainer_trainees_${username}`, JSON.stringify(list));
}

function loadTraineesForUser(username) {
    if (!username) return [];
    try {
        const raw = localStorage.getItem(`trainer_trainees_${username}`);
        if (!raw) return [];
        const parsed = JSON.parse(raw);
        return Array.isArray(parsed) ? parsed : [];
    } catch {
        return [];
    }
}

function linkTrainerToTrainee(traineeUsername, trainerUsername) {
    // حفظ اسم المدرب في حساب المتدرب
    const traineeTrainers = JSON.parse(localStorage.getItem(`trainee_trainers_${traineeUsername}`) || '[]');
    if (!traineeTrainers.includes(trainerUsername)) {
        traineeTrainers.push(trainerUsername);
        localStorage.setItem(`trainee_trainers_${traineeUsername}`, JSON.stringify(traineeTrainers));
    }
}

function setupSchedule(currentUser) {
    const openBtn = document.getElementById('openScheduleBtn');
    const modal = document.getElementById('scheduleModal');
    const closeBtn = document.getElementById('closeScheduleBtn');
    const saveBtn = document.getElementById('saveScheduleBtn');

    if (!openBtn || !modal || !closeBtn || !saveBtn) return;

    // تحميل الجدول المحفوظ
    const savedSchedule = loadScheduleForUser(currentUser?.username, 'trainer') || {
        weekly: {},
        monthly: [],
        custom: [],
        lunchBreak: false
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
        // التحقق من خيار "يوم غداً عطلة"
        const tomorrowHolidayCheckbox = document.getElementById('tomorrowHoliday');
        if (tomorrowHolidayCheckbox && tomorrowHolidayCheckbox.checked) {
            const tomorrow = new Date();
            tomorrow.setDate(tomorrow.getDate() + 1);
            const dateStr = tomorrow.toISOString().split('T')[0];
            
            // إضافة للتخزين المؤقت للأيام المخصصة إذا لم يكن موجوداً
            const tempDates = JSON.parse(localStorage.getItem('temp_custom_dates') || '[]');
            const exists = tempDates.find(d => d.date === dateStr);
            
            if (!exists) {
                tempDates.push({ 
                    date: dateStr, 
                    startTime: 'عطلة', 
                    endTime: 'رسمية' 
                });
                localStorage.setItem('temp_custom_dates', JSON.stringify(tempDates));
            }
        }

        const schedule = {
            weekly: getWeeklySchedule(),
            monthly: getMonthlySchedule(),
            custom: getCustomDates(),
            lunchBreak: document.getElementById('lunchBreak').checked
        };

        saveScheduleForUser(currentUser?.username, schedule, 'trainer');
        window.showToast('تم حفظ الجدول الزمني وتحديث العطلات', 'success');
        modal.classList.remove('show');
        
        // إعادة تعيين خيار العطلة
        if (tomorrowHolidayCheckbox) tomorrowHolidayCheckbox.checked = false;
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
                localStorage.setItem('temp_custom_dates', JSON.stringify(savedDates));
                renderCustomDates();
            });
        });
    }
    
    // تحميل من localStorage مؤقت
    if (savedDates.length) {
        localStorage.setItem('temp_custom_dates', JSON.stringify(savedDates));
    }
    
    addBtn.addEventListener('click', () => {
        const date = document.getElementById('customDate').value;
        const startTime = document.getElementById('customStartTime').value;
        const endTime = document.getElementById('customEndTime').value;
        
        if (!date || !startTime || !endTime) {
            window.showToast('يرجى ملء جميع الحقول', 'error');
            return;
        }
        
        const tempDates = JSON.parse(localStorage.getItem('temp_custom_dates') || '[]');
        tempDates.push({ date, startTime, endTime });
        localStorage.setItem('temp_custom_dates', JSON.stringify(tempDates));
        
        renderCustomDates();
        document.getElementById('customDate').value = '';
    });
    
    renderCustomDates();
}

function getCustomDates() {
    return JSON.parse(localStorage.getItem('temp_custom_dates') || '[]');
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

let currentTraineeUsername = null;

function openTraineeInfo(username) {
    currentTraineeUsername = username;
    const modal = document.getElementById('traineeInfoModal');
    const nameLabel = document.getElementById('traineeInfoUsername');
    const closeBtn = document.getElementById('closeTraineeInfoBtn');

    if (nameLabel) nameLabel.textContent = username;
    
    if (closeBtn) {
        closeBtn.onclick = () => modal.classList.remove('show');
    }

    modal.classList.add('show');
}

window.openTraineeSubModal = function(type) {
    if (!currentTraineeUsername) return;
    
    const modal = document.getElementById(`modal-${type}`);
    if (!modal) return;

    const traineeInfo = loadTraineeInfo(currentTraineeUsername) || {};

    // تحميل البيانات حسب القسم
    if (type === 'health') {
        if (traineeInfo.weight) document.getElementById('traineeWeight').value = traineeInfo.weight;
        if (traineeInfo.height) document.getElementById('traineeHeight').value = traineeInfo.height;
        if (traineeInfo.bloodType) document.getElementById('traineeBloodType').value = traineeInfo.bloodType;
        if (traineeInfo.lastCheckup) document.getElementById('traineeLastCheckup').value = traineeInfo.lastCheckup;
        if (traineeInfo.injuries) document.getElementById('traineeInjuries').value = traineeInfo.injuries;
        if (traineeInfo.medications) document.getElementById('traineeMedications').value = traineeInfo.medications;
        if (traineeInfo.allergies) document.getElementById('traineeAllergies').value = traineeInfo.allergies;
    } 
    else if (type === 'personal') {
        if (traineeInfo.governorate) document.getElementById('traineeGovernorate').value = traineeInfo.governorate;
        if (traineeInfo.area) document.getElementById('traineeArea').value = traineeInfo.area;
        if (traineeInfo.phone) document.getElementById('traineePhone').value = traineeInfo.phone;
        if (traineeInfo.email) document.getElementById('traineeEmail').value = traineeInfo.email;
        if (traineeInfo.passport) document.getElementById('traineePassport').value = traineeInfo.passport;
        if (traineeInfo.passportExpiry) document.getElementById('traineePassportExpiry').value = traineeInfo.passportExpiry;
        if (traineeInfo.notes) document.getElementById('traineeNotes').value = traineeInfo.notes;
    }
    else if (type === 'subscription') {
        if (traineeInfo.subscriptionType) document.getElementById('subscriptionType').value = traineeInfo.subscriptionType;
        if (traineeInfo.subscriptionStart) document.getElementById('subscriptionStart').value = traineeInfo.subscriptionStart;
        if (traineeInfo.subscriptionEnd) document.getElementById('subscriptionEnd').value = traineeInfo.subscriptionEnd;
        if (traineeInfo.barcode) {
            JsBarcode("#barcode", traineeInfo.barcode, { format: "CODE128", lineColor: "#000", width: 2, height: 50, displayValue: true });
            document.getElementById('barcodeValue').textContent = traineeInfo.barcode;
        } else {
            document.getElementById('barcode').innerHTML = '';
            document.getElementById('barcodeValue').textContent = '';
        }
        setupSubscriptionLogic(currentTraineeUsername);
    }
    else if (type === 'training') {
        loadTrainingProgramUI(traineeInfo.trainingProgram || []);
        // setup logic is handled globally or we ensure listeners are active
    }
    else if (type === 'diet') {
        if (traineeInfo.dietPlan) {
            document.getElementById('dietPlan').value = traineeInfo.dietPlan.plan || '';
            document.getElementById('dietNotes').value = traineeInfo.dietPlan.notes || '';
        } else {
            document.getElementById('dietPlan').value = '';
            document.getElementById('dietNotes').value = '';
        }
    }

    modal.classList.add('show');
};

window.closeSubModal = function(modalId) {
    document.getElementById(modalId).classList.remove('show');
};

window.saveTraineeSection = function(type) {
    if (!currentTraineeUsername) return;
    
    const currentInfo = loadTraineeInfo(currentTraineeUsername) || {};
    let updates = {};

    if (type === 'health') {
        updates = {
            weight: document.getElementById('traineeWeight').value,
            height: document.getElementById('traineeHeight').value,
            bloodType: document.getElementById('traineeBloodType').value,
            lastCheckup: document.getElementById('traineeLastCheckup').value,
            injuries: document.getElementById('traineeInjuries').value,
            medications: document.getElementById('traineeMedications').value,
            allergies: document.getElementById('traineeAllergies').value
        };
    }
    else if (type === 'personal') {
        updates = {
            governorate: document.getElementById('traineeGovernorate').value,
            area: document.getElementById('traineeArea').value,
            phone: document.getElementById('traineePhone').value,
            email: document.getElementById('traineeEmail').value,
            passport: document.getElementById('traineePassport').value,
            passportExpiry: document.getElementById('traineePassportExpiry').value,
            notes: document.getElementById('traineeNotes').value
        };
    }
    else if (type === 'subscription') {
        updates = {
            subscriptionType: document.getElementById('subscriptionType').value,
            subscriptionStart: document.getElementById('subscriptionStart').value,
            subscriptionEnd: document.getElementById('subscriptionEnd').value,
            barcode: document.getElementById('barcodeValue').textContent
        };
    }
    else if (type === 'training') {
        updates = {
            trainingProgram: getTrainingProgramFromUI()
        };
    }
    else if (type === 'diet') {
        updates = {
            dietPlan: {
                plan: document.getElementById('dietPlan').value,
                notes: document.getElementById('dietNotes').value
            }
        };
    }

    const newInfo = { ...currentInfo, ...updates, lastUpdated: new Date().toISOString() };
    saveTraineeInfo(currentTraineeUsername, newInfo);
    window.showToast('تم حفظ القسم بنجاح', 'success');
    closeSubModal(`modal-${type}`);
    
    // تحديث الإحصائيات إذا لزم الأمر
    if (type === 'subscription') initCharts();
};

function loadTrainingProgramUI(program) {
    const list = document.getElementById('trainingProgramList');
    list.innerHTML = '';
    
    if (program && program.length > 0) {
        program.forEach(ex => renderExerciseItem(ex));
    } else {
        list.innerHTML = '<p class="empty-msg" style="text-align: center; color: #777; padding: 20px;">لا يوجد تمارين مضافة بعد</p>';
    }
}

function renderExerciseItem(exercise) {
    const list = document.getElementById('trainingProgramList');
    const item = document.createElement('div');
    item.className = 'training-item';
    item.dataset.day = exercise.day;
    item.dataset.name = exercise.name;
    item.dataset.sets = exercise.sets;
    item.dataset.reps = exercise.reps;
    item.dataset.rest = exercise.rest;
    
    item.innerHTML = `
        <div class="exercise-info">
            <span class="exercise-day">${exercise.day}</span>
            <strong class="exercise-name">${exercise.name}</strong>
            <div class="exercise-details">
                <span><i class="fas fa-layer-group"></i> ${exercise.sets} مجموعات</span>
                <span><i class="fas fa-dumbbell"></i> ${exercise.reps} تكرار</span>
                <span><i class="fas fa-stopwatch"></i> ${exercise.rest}ث راحة</span>
            </div>
        </div>
        <button class="btn-icon remove-exercise"><i class="fas fa-trash"></i></button>
    `;
    
    item.querySelector('.remove-exercise').addEventListener('click', () => item.remove());
    list.appendChild(item);
}

// تهيئة مستمعي الأحداث الثابتة (يتم استدعاؤها مرة واحدة عند التحميل)
function initGlobalListeners() {
    const addExerciseBtn = document.getElementById('addExerciseBtn');
    if (addExerciseBtn) {
        addExerciseBtn.onclick = () => {
            const list = document.getElementById('trainingProgramList');
            const emptyMsg = list.querySelector('.empty-msg');
            if (emptyMsg) emptyMsg.remove();

            const exercise = {
                day: document.getElementById('exerciseDay').value,
                name: document.getElementById('exerciseName').value,
                sets: document.getElementById('exerciseSets').value,
                reps: document.getElementById('exerciseReps').value,
                rest: document.getElementById('exerciseRest').value
            };

            if (!exercise.name || !exercise.sets || !exercise.reps) {
                window.showToast('يرجى ملء تفاصيل التمرين', 'error');
                return;
            }

            renderExerciseItem(exercise);

            document.getElementById('exerciseName').value = '';
            document.getElementById('exerciseSets').value = '';
            document.getElementById('exerciseReps').value = '';
            document.getElementById('exerciseRest').value = '';
            document.getElementById('exerciseName').focus();
        };
    }
}

document.addEventListener('DOMContentLoaded', () => {
    initGlobalListeners();
});

function setupTraineeInfoTabs() { /* Deprecated but kept to avoid errors if referenced elsewhere */ }

function saveTraineeInfo(traineeUsername, info) {
    if (!traineeUsername) return;
    localStorage.setItem(`trainee_info_${traineeUsername}`, JSON.stringify(info));
}

function loadTraineeInfo(traineeUsername) {
    if (!traineeUsername) return null;
    try {
        const raw = localStorage.getItem(`trainee_info_${traineeUsername}`);
        if (!raw) return null;
        return JSON.parse(raw);
    } catch {
        return null;
    }
}

function setupSubscriptionLogic(traineeUsername) {
    const subTypeSelect = document.getElementById('subscriptionType');
    const subStartInput = document.getElementById('subscriptionStart');
    const subEndInput = document.getElementById('subscriptionEnd');
    const renewBtn = document.getElementById('renewSubscriptionBtn');

    if (!subTypeSelect || !subStartInput || !subEndInput || !renewBtn) return;

    // تحديث تاريخ الانتهاء تلقائياً عند تغيير النوع أو تاريخ البدء
    const updateEndDate = () => {
        const subType = subTypeSelect.value;
        const startDateStr = subStartInput.value;
        
        if (!subType || !startDateStr) return;

        const startDate = new Date(startDateStr);
        let endDate = new Date(startDate);

        if (subType === 'يومي') {
            endDate.setDate(startDate.getDate() + 1);
        } else if (subType === 'شهري') {
            endDate.setMonth(startDate.getMonth() + 1);
        } else if (subType === 'سنوي') {
            endDate.setFullYear(startDate.getFullYear() + 1);
        }

        subEndInput.value = endDate.toISOString().split('T')[0];
    };

    subTypeSelect.addEventListener('change', updateEndDate);
    subStartInput.addEventListener('change', updateEndDate);

    // منطق التجديد وتوليد الباركود
    renewBtn.onclick = () => {
        const subType = subTypeSelect.value;
        const startDate = subStartInput.value;
        const endDate = subEndInput.value;

        if (!subType || !startDate) {
            window.showToast('يرجى اختيار نوع الاشتراك وتاريخ البدء', 'error');
            return;
        }

        // توليد رمز باركود فريد (مثلاً: رقم عشوائي أو مبني على اسم المستخدم والوقت)
        const timestamp = Date.now();
        const barcodeValue = `GYM-${traineeUsername}-${timestamp}`.substring(0, 15);

        // رسم الباركود
        JsBarcode("#barcode", barcodeValue, {
            format: "CODE128",
            lineColor: "#000",
            width: 2,
            height: 50,
            displayValue: true
        });

        document.getElementById('barcodeValue').textContent = barcodeValue;
        window.showToast('تم تجديد الاشتراك وتوليد الباركود بنجاح. لا تنسَ الضغط على "حفظ المعلومات" لتأكيد التغييرات.', 'success');
    };
}

function setupTrainingProgramLogic(username, initialProgram) {
    const list = document.getElementById('trainingProgramList');
    const addBtn = document.getElementById('addExerciseBtn');
    
    // حقول الإدخال
    const dayInput = document.getElementById('exerciseDay');
    const nameInput = document.getElementById('exerciseName');
    const setsInput = document.getElementById('exerciseSets');
    const repsInput = document.getElementById('exerciseReps');
    const restInput = document.getElementById('exerciseRest');

    if (!list || !addBtn) return;

    // دالة لعرض تمرين في القائمة
    const renderExercise = (exercise) => {
        const item = document.createElement('div');
        item.className = 'training-item';
        item.dataset.day = exercise.day;
        item.dataset.name = exercise.name;
        item.dataset.sets = exercise.sets;
        item.dataset.reps = exercise.reps;
        item.dataset.rest = exercise.rest;
        
        item.innerHTML = `
            <div class="exercise-info">
                <span class="exercise-day">${exercise.day}</span>
                <strong class="exercise-name">${exercise.name}</strong>
                <div class="exercise-details">
                    <span><i class="fas fa-layer-group"></i> ${exercise.sets} مجموعات</span>
                    <span><i class="fas fa-dumbbell"></i> ${exercise.reps} تكرار</span>
                    <span><i class="fas fa-stopwatch"></i> ${exercise.rest}ث راحة</span>
                </div>
            </div>
            <button class="btn-icon remove-exercise"><i class="fas fa-trash"></i></button>
        `;
        
        // زر الحذف
        item.querySelector('.remove-exercise').addEventListener('click', () => {
            item.remove();
        });

        list.appendChild(item);
    };

    // تهيئة القائمة
    list.innerHTML = '';
    if (initialProgram && initialProgram.length > 0) {
        initialProgram.forEach(ex => renderExercise(ex));
    } else {
        list.innerHTML = '<p class="empty-msg" style="text-align: center; color: #777; padding: 20px;">لا يوجد تمارين مضافة بعد</p>';
    }

    // إضافة تمرين جديد
    addBtn.onclick = () => {
        // إزالة رسالة "لا يوجد تمارين" إذا وجدت
        const emptyMsg = list.querySelector('.empty-msg');
        if (emptyMsg) emptyMsg.remove();

        const exercise = {
            day: dayInput.value,
            name: nameInput.value,
            sets: setsInput.value,
            reps: repsInput.value,
            rest: restInput.value
        };

        if (!exercise.name || !exercise.sets || !exercise.reps) {
            window.showToast('يرجى ملء تفاصيل التمرين الأساسية', 'error');
            return;
        }

        renderExercise(exercise);

        // تفريغ الحقول (عدا اليوم لتسهيل الإدخال المتتابع)
        nameInput.value = '';
        setsInput.value = '';
        repsInput.value = '';
        restInput.value = '';
        nameInput.focus();
    };
}

function getTrainingProgramFromUI() {
    const list = document.getElementById('trainingProgramList');
    if (!list) return [];

    const items = list.querySelectorAll('.training-item');
    return Array.from(items).map(item => ({
        day: item.dataset.day,
        name: item.dataset.name,
        sets: item.dataset.sets,
        reps: item.dataset.reps,
        rest: item.dataset.rest
    }));
}

function setupAccountInfo(currentUser) {
    const openBtn = document.getElementById('openAccountBtn');
    const accountsListModal = document.getElementById('accountsListModal');
    const accountsList = document.getElementById('accountsList');
    const closeAccountsListBtn = document.getElementById('closeAccountsListBtn');
    const accountInfoModal = document.getElementById('accountInfoModal');
    const saveBtn = document.getElementById('saveAccountInfoBtn');
    const closeBtn = document.getElementById('closeAccountInfoBtn');
    const usernameEl = document.getElementById('accountInfoUsername');

    if (!openBtn || !accountsListModal || !accountsList || !closeAccountsListBtn) return;

    // فتح قائمة الحسابات عند الضغط على زر "حول الحساب"
    openBtn.addEventListener('click', () => {
        renderAccountsList(accountsList, currentUser);
        accountsListModal.classList.add('show');
    });

    // إغلاق قائمة الحسابات
    closeAccountsListBtn.addEventListener('click', () => {
        accountsListModal.classList.remove('show');
    });

    // فتح معلومات حساب محدد
    function openAccountInfo(username, accountType) {
        accountsListModal.classList.remove('show');
        
        if (accountType === 'trainer') {
            // فتح معلومات المدرب
            openTrainerAccountInfo(username, accountInfoModal, saveBtn, closeBtn, usernameEl);
        } else {
            // فتح معلومات المتدرب
            openTraineeInfo(username);
        }
    }

    // إعداد قائمة الحسابات
    function renderAccountsList(listEl, currentUser) {
        listEl.innerHTML = '';
        
        // إضافة حساب المدرب نفسه
        const trainerCard = document.createElement('div');
        trainerCard.className = 'account-card trainer-account';
        trainerCard.innerHTML = `
            <div class="account-icon">
                <i class="fas fa-user-tie"></i>
            </div>
            <div class="account-details">
                <h4>${currentUser?.username || 'المدرب'}</h4>
                <p>حساب المدرب</p>
            </div>
            <button class="view-account-btn" data-username="${currentUser?.username}" data-type="trainer">
                <i class="fas fa-chevron-left"></i>
            </button>
        `;
        listEl.appendChild(trainerCard);

        // إضافة المتدربين المضافين
        const trainees = loadTraineesForUser(currentUser?.username);
        if (trainees.length === 0) {
            const noTrainees = document.createElement('div');
            noTrainees.className = 'no-accounts';
            noTrainees.innerHTML = '<p>لا يوجد متدربين مضافين بعد</p>';
            listEl.appendChild(noTrainees);
        } else {
            trainees.forEach(traineeUsername => {
                const traineeCard = document.createElement('div');
                traineeCard.className = 'account-card trainee-account';
                traineeCard.innerHTML = `
                    <div class="account-icon">
                        <i class="fas fa-user"></i>
                    </div>
                    <div class="account-details">
                        <h4>${traineeUsername}</h4>
                        <p>حساب متدرب</p>
                    </div>
                    <button class="view-account-btn" data-username="${traineeUsername}" data-type="trainee">
                        <i class="fas fa-chevron-left"></i>
                    </button>
                `;
                listEl.appendChild(traineeCard);
            });
        }

        // إضافة مستمعي الأحداث للأزرار
        listEl.querySelectorAll('.view-account-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const username = btn.dataset.username;
                const accountType = btn.dataset.type;
                openAccountInfo(username, accountType);
            });
        });
    }

    // فتح معلومات المدرب
    function openTrainerAccountInfo(username, modal, saveBtn, closeBtn, usernameEl) {
        if (!modal || !saveBtn || !closeBtn || !usernameEl) return;

        usernameEl.textContent = `معلومات الحساب: ${username || 'المدرب'}`;
        
        // تحميل المعلومات المحفوظة
        const accountInfo = loadAccountInfo(username);
        
        // تعبئة الحقول
        if (accountInfo) {
            // المعلومات الصحية
            if (accountInfo.weight) document.getElementById('accountWeight').value = accountInfo.weight;
            if (accountInfo.height) document.getElementById('accountHeight').value = accountInfo.height;
            if (accountInfo.bloodType) document.getElementById('accountBloodType').value = accountInfo.bloodType;
            if (accountInfo.lastCheckup) document.getElementById('accountLastCheckup').value = accountInfo.lastCheckup;
            if (accountInfo.injuries) document.getElementById('accountInjuries').value = accountInfo.injuries;
            if (accountInfo.medications) document.getElementById('accountMedications').value = accountInfo.medications;
            if (accountInfo.allergies) document.getElementById('accountAllergies').value = accountInfo.allergies;
            
            // المعلومات الشخصية
            if (accountInfo.governorate) document.getElementById('accountGovernorate').value = accountInfo.governorate;
            if (accountInfo.area) document.getElementById('accountArea').value = accountInfo.area;
            if (accountInfo.phone) document.getElementById('accountPhone').value = accountInfo.phone;
            if (accountInfo.email) document.getElementById('accountEmail').value = accountInfo.email;
            if (accountInfo.passport) document.getElementById('accountPassport').value = accountInfo.passport;
            if (accountInfo.passportExpiry) document.getElementById('accountPassportExpiry').value = accountInfo.passportExpiry;
            if (accountInfo.certifications) document.getElementById('accountCertifications').value = accountInfo.certifications;
            if (accountInfo.notes) document.getElementById('accountNotes').value = accountInfo.notes;
        } else {
            // مسح الحقول إذا لم تكن هناك معلومات محفوظة
            ['accountWeight', 'accountHeight', 'accountBloodType', 'accountLastCheckup', 
             'accountInjuries', 'accountMedications', 'accountAllergies', 'accountGovernorate', 
             'accountArea', 'accountPhone', 'accountEmail', 'accountPassport', 
             'accountPassportExpiry', 'accountCertifications', 'accountNotes'].forEach(id => {
                const el = document.getElementById(id);
                if (el) el.value = '';
            });
        }

        // إعداد التبويبات
        setupAccountInfoTabs();
        
        modal.classList.add('show');
    }
}

function setupAccountInfoTabs() {
    const tabs = document.querySelectorAll('#accountInfoModal .tab-btn');
    const tabContents = document.querySelectorAll('#accountInfoModal .tab-content');

    if (!tabs.length || !tabContents.length) return;

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const targetTab = tab.dataset.tab;
            
            tabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(tc => tc.classList.remove('active'));
            
            tab.classList.add('active');
            const targetContent = document.getElementById(`${targetTab}Tab`);
            if (targetContent) targetContent.classList.add('active');
        });
    });

    // حفظ معلومات المدرب
    const saveBtn = document.getElementById('saveAccountInfoBtn');
    const closeBtn = document.getElementById('closeAccountInfoBtn');
    const modal = document.getElementById('accountInfoModal');

    if (saveBtn) {
        saveBtn.onclick = () => {
            const info = {
                // معلومات صحية
                weight: document.getElementById('accountWeight').value,
                height: document.getElementById('accountHeight').value,
                bloodType: document.getElementById('accountBloodType').value,
                lastCheckup: document.getElementById('accountLastCheckup').value,
                injuries: document.getElementById('accountInjuries').value,
                medications: document.getElementById('accountMedications').value,
                allergies: document.getElementById('accountAllergies').value,
                
                // معلومات شخصية
                governorate: document.getElementById('accountGovernorate').value,
                area: document.getElementById('accountArea').value,
                phone: document.getElementById('accountPhone').value,
                email: document.getElementById('accountEmail').value,
                passport: document.getElementById('accountPassport').value,
                passportExpiry: document.getElementById('accountPassportExpiry').value,
                certifications: document.getElementById('accountCertifications').value,
                notes: document.getElementById('accountNotes').value,
                
                lastUpdated: new Date().toISOString()
            };

            // الحصول على اسم المستخدم الحالي
            const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}');
            saveAccountInfo(currentUser?.username, info);
            
            window.showToast('تم حفظ معلومات الحساب بنجاح', 'success');
            modal.classList.remove('show');
        };
    }

    if (closeBtn) {
        closeBtn.onclick = () => {
            modal.classList.remove('show');
        };
    }
}

function saveAccountInfo(username, info) {
    if (!username) return;
    localStorage.setItem(`trainer_account_info_${username}`, JSON.stringify(info));
}

function loadAccountInfo(username) {
    if (!username) return null;
    try {
        const raw = localStorage.getItem(`trainer_account_info_${username}`);
        if (!raw) return null;
        return JSON.parse(raw);
    } catch {
        return null;
    }
}
