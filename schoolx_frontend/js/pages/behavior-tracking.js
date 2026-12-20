// نظام تتبع السلوك
(function() {
  'use strict';

  const STORAGE_KEY = 'behavior_records';
  const STUDENTS_KEY = 'students_data';

  let records = [];
  let students = [];
  let studentBehaviors = {};

  // تهيئة النظام
  function init() {
    loadData();
    bindEvents();
    renderRecords();
    renderStudentsBehavior();
    renderRewardsPunishments();
    updateStats();
    populateDropdowns();
  }

  // تحميل البيانات
  function loadData() {
    const storedRecords = localStorage.getItem(STORAGE_KEY);
    const storedStudents = localStorage.getItem(STUDENTS_KEY);

    records = storedRecords ? JSON.parse(storedRecords) : [];
    students = storedStudents ? JSON.parse(storedStudents) : [];

    // بيانات تجريبية
    if (students.length === 0) {
      students = [
        { id: 's1', name: 'أحمد محمد', class: 'الصف الأول أ' },
        { id: 's2', name: 'فاطمة علي', class: 'الصف الأول ب' },
        { id: 's3', name: 'محمد حسن', class: 'الصف الثاني أ' },
        { id: 's4', name: 'سارة أحمد', class: 'الصف الثاني ب' },
        { id: 's5', name: 'عمر خالد', class: 'الصف الثالث أ' }
      ];
    }

    if (records.length === 0) {
      records = [
        {
          id: 'beh_1',
          studentId: 's1',
          studentName: 'أحمد محمد',
          type: 'positive',
          category: 'participation',
          description: 'مشاركة ممتازة في النقاش',
          points: 5,
          action: 'praise',
          date: '2026-10-29',
          reporter: 'محمد علي'
        },
        {
          id: 'beh_2',
          studentId: 's2',
          studentName: 'فاطمة علي',
          type: 'positive',
          category: 'academic',
          description: 'إنجاز ممتاز في الواجب',
          points: 5,
          action: 'certificate',
          date: '2026-10-28',
          reporter: 'فاطمة حسن'
        },
        {
          id: 'beh_3',
          studentId: 's3',
          studentName: 'محمد حسن',
          type: 'negative',
          category: 'discipline',
          description: 'تأخر متكرر عن الحصة',
          points: -3,
          action: 'warning',
          date: '2026-10-27',
          reporter: 'أحمد محمد'
        }
      ];
      saveData();
    }

    // حساب سلوك الطلاب
    calculateStudentBehaviors();
  }

  // حساب سلوك الطلاب
  function calculateStudentBehaviors() {
    studentBehaviors = {};

    students.forEach(student => {
      const studentRecords = records.filter(r => r.studentId === student.id);
      const totalPoints = studentRecords.reduce((sum, r) => sum + r.points, 0);
      const positiveRecords = studentRecords.filter(r => r.type === 'positive').length;
      const negativeRecords = studentRecords.filter(r => r.type === 'negative').length;
      const rewards = studentRecords.filter(r => r.action === 'certificate' || r.action === 'reward').length;
      const punishments = studentRecords.filter(r => r.action === 'warning' || r.action === 'written-warning').length;

      let level;
      if (totalPoints >= 90) level = 'excellent';
      else if (totalPoints >= 70) level = 'good';
      else if (totalPoints >= 50) level = 'fair';
      else level = 'poor';

      studentBehaviors[student.id] = {
        ...student,
        totalPoints: Math.max(0, 100 + totalPoints),
        level: level,
        positiveRecords,
        negativeRecords,
        rewards,
        punishments,
        history: studentRecords
      };
    });
  }

  // حفظ البيانات
  function saveData() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(records));
  }

  // ربط الأحداث
  function bindEvents() {
    // نموذج تسجيل سلوك جديد
    const form = document.getElementById('form-new-record');
    if (form) {
      form.addEventListener('submit', handleFormSubmit);
    }

    // البحث والفلاتر
    const searchInput = document.getElementById('behavior-search');
    if (searchInput) {
      searchInput.addEventListener('input', handleSearch);
    }

    ['filter-student', 'filter-type', 'filter-category'].forEach(id => {
      const select = document.getElementById(id);
      if (select) {
        select.addEventListener('change', handleFilter);
      }
    });

    // تصدير
    const exportBtn = document.getElementById('btn-export');
    if (exportBtn) {
      exportBtn.addEventListener('click', handleExport);
    }

    // زر تسجيل سلوك جديد
    const newRecordBtn = document.getElementById('btn-new-record');
    if (newRecordBtn) {
      newRecordBtn.addEventListener('click', () => {
        Modal.show(document.getElementById('modal-new-record'));
      });
    }
  }

  // معالجة إرسال النموذج
  function handleFormSubmit(e) {
    e.preventDefault();

    const studentId = document.getElementById('record-student').value;
    const type = document.getElementById('record-type').value;
    const category = document.getElementById('record-category').value;
    const points = parseInt(document.getElementById('record-points').value);
    const description = document.getElementById('record-description').value;
    const action = document.getElementById('record-action').value;
    const date = document.getElementById('record-date').value;

    const student = students.find(s => s.id === studentId);
    const auth = JSON.parse(localStorage.getItem('auth') || '{}');

    const record = {
      id: 'beh_' + Date.now(),
      studentId: studentId,
      studentName: student ? student.name : '',
      type: type,
      category: category,
      description: description,
      points: points,
      action: action,
      date: date,
      reporter: auth.name || 'محمد علي'
    };

    records.push(record);
    saveData();
    calculateStudentBehaviors();
    renderRecords();
    renderStudentsBehavior();
    renderRewardsPunishments();
    updateStats();

    // إعادة تعيين النموذج
    document.getElementById('form-new-record').reset();

    Modal.hide(document.getElementById('modal-new-record'));
    Toast.show('تم تسجيل السلوك بنجاح', 'success');
  }

  // ملء القوائم المنسدلة
  function populateDropdowns() {
    const recordStudent = document.getElementById('record-student');
    const filterStudent = document.getElementById('filter-student');

    [recordStudent, filterStudent].forEach(select => {
      if (select) {
        students.forEach(student => {
          const option = document.createElement('option');
          option.value = student.id;
          option.textContent = student.name;
          select.appendChild(option);
        });
      }
    });
  }

  // عرض السجلات
  function renderRecords() {
    const tbody = document.getElementById('behavior-tbody');
    const emptyState = document.getElementById('behavior-empty');

    if (!tbody) return;

    const filtered = getFilteredRecords();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = filtered.map(record => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(record.studentName)}</div>
        </td>
        <td>
          <span class="behavior-type ${Utils.escapeHtml(record.type)}">
            ${Utils.escapeHtml(getTypeName(record.type))}
          </span>
        </td>
        <td>${Utils.escapeHtml(getCategoryName(record.category))}</td>
        <td>${Utils.escapeHtml(record.description)}</td>
        <td>
          <span class="points-badge ${Utils.escapeHtml(record.points > 0 ? 'positive' : 'negative')}">
            ${record.points > 0 ? '+' : ''}${Utils.escapeHtml(record.points)}
          </span>
        </td>
        <td>${Utils.escapeHtml(record.date)}</td>
        <td>${Utils.escapeHtml(getActionName(record.action))}</td>
        <td>
          <button class="btn btn--icon btn--sm" onclick="window.BehaviorTracking.deleteRecord(${Utils.jsArg(record.id)})" title="حذف">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          </button>
        </td>
      </tr>
    `).join('');
  }

  // عرض سلوك الطلاب
  function renderStudentsBehavior() {
    const container = document.getElementById('students-behavior-list');
    if (!container) return;

    const filterLevel = document.getElementById('filter-level')?.value || '';
    const filtered = Object.values(studentBehaviors).filter(s => {
      return !filterLevel || s.level === filterLevel;
    });

    if (filtered.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد بيانات</div>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered.map(student => `
      <div class="student-card">
        <div class="student-card__header">
          <div>
            <div style="font-weight: 600; font-size: 1.125rem;">${Utils.escapeHtml(student.name)}</div>
            <div style="color: var(--color-text-secondary); font-size: 0.875rem;">${Utils.escapeHtml(student.class)}</div>
          </div>
          <div class="student-card__points">${Utils.escapeHtml(student.totalPoints)}</div>
        </div>
        <div class="level-indicator">
          <div class="level-indicator__fill ${Utils.escapeHtml(student.level)}" style="width: ${Utils.escapeHtml(student.totalPoints)}%"></div>
        </div>
        <div style="display: flex; justify-content: space-between; margin-top: 0.5rem; font-size: 0.875rem;">
          <span>إيجابي: ${Utils.escapeHtml(student.positiveRecords)}</span>
          <span>سلبي: ${Utils.escapeHtml(student.negativeRecords)}</span>
          <span>مكافآت: ${Utils.escapeHtml(student.rewards)}</span>
          <span>عقوبات: ${Utils.escapeHtml(student.punishments)}</span>
        </div>
        <div style="margin-top: 0.5rem;">
          <span class="badge badge--${Utils.escapeHtml(getLevelBadgeClass(student.level))}">
            ${Utils.escapeHtml(getLevelName(student.level))}
          </span>
        </div>
      </div>
    `).join('');
  }

  // عرض المكافآت والعقوبات
  function renderRewardsPunishments() {
    const rewardsTbody = document.getElementById('rewards-tbody');
    const punishmentsTbody = document.getElementById('punishments-tbody');

    if (rewardsTbody) {
      const rewards = records.filter(r => r.type === 'positive' && (r.action === 'certificate' || r.action === 'reward'));
      rewardsTbody.innerHTML = rewards.length === 0 ? 
        '<tr><td colspan="5" style="text-align: center;">لا توجد مكافآت</td></tr>' :
        rewards.map(r => `
          <tr>
            <td>${Utils.escapeHtml(r.studentName)}</td>
            <td>${Utils.escapeHtml(getActionName(r.action))}</td>
            <td>${Utils.escapeHtml(r.description)}</td>
            <td>${Utils.escapeHtml(r.date)}</td>
            <td>
              <button class="btn btn--icon btn--sm" onclick="window.BehaviorTracking.deleteRecord(${Utils.jsArg(r.id)})">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
              </button>
            </td>
          </tr>
        `).join('');
    }

    if (punishmentsTbody) {
      const punishments = records.filter(r => r.type === 'negative');
      punishmentsTbody.innerHTML = punishments.length === 0 ?
        '<tr><td colspan="5" style="text-align: center;">لا توجد عقوبات</td></tr>' :
        punishments.map(r => `
          <tr>
            <td>${Utils.escapeHtml(r.studentName)}</td>
            <td>${Utils.escapeHtml(getActionName(r.action))}</td>
            <td>${Utils.escapeHtml(r.description)}</td>
            <td>${Utils.escapeHtml(r.date)}</td>
            <td>
              <button class="btn btn--icon btn--sm" onclick="window.BehaviorTracking.deleteRecord(${Utils.jsArg(r.id)})">
                <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
              </button>
            </td>
          </tr>
        `).join('');
    }
  }

  // الحصول على السجلات المفلترة
  function getFilteredRecords() {
    const search = document.getElementById('behavior-search')?.value.toLowerCase() || '';
    const student = document.getElementById('filter-student')?.value || '';
    const type = document.getElementById('filter-type')?.value || '';
    const category = document.getElementById('filter-category')?.value || '';

    return records.filter(record => {
      const matchSearch = record.studentName.toLowerCase().includes(search) ||
                         record.description.toLowerCase().includes(search);
      const matchStudent = !student || record.studentId === student;
      const matchType = !type || record.type === type;
      const matchCategory = !category || record.category === category;

      return matchSearch && matchStudent && matchType && matchCategory;
    });
  }

  // معالجة البحث
  function handleSearch() {
    renderRecords();
  }

  // معالجة الفلترة
  function handleFilter() {
    renderRecords();
    renderStudentsBehavior();
  }

  // تحديث الإحصائيات
  function updateStats() {
    const total = records.length;
    const positive = records.filter(r => r.type === 'positive').length;
    const negative = records.filter(r => r.type === 'negative').length;
    const rewards = records.filter(r => r.action === 'certificate' || r.action === 'reward').length;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-positive').textContent = positive;
    document.getElementById('stat-negative').textContent = negative;
    document.getElementById('stat-rewards').textContent = rewards;

    // تحديث تقارير التبويب
    const behaviors = Object.values(studentBehaviors);
    document.getElementById('report-excellent').textContent = behaviors.filter(s => s.level === 'excellent').length;
    document.getElementById('report-good').textContent = behaviors.filter(s => s.level === 'good').length;
    document.getElementById('report-fair').textContent = behaviors.filter(s => s.level === 'fair').length;
    document.getElementById('report-poor').textContent = behaviors.filter(s => s.level === 'poor').length;
  }

  // الحصول على اسم النوع
  function getTypeName(type) {
    const names = {
      positive: 'إيجابي',
      negative: 'سلبي',
      neutral: 'محايد'
    };
    return names[type] || type;
  }

  // الحصول على اسم الفئة
  function getCategoryName(category) {
    const names = {
      academic: 'الأداء الأكاديمي',
      behavior: 'السلوك في الصف',
      social: 'التعامل مع الزملاء',
      discipline: 'الانضباط',
      participation: 'المشاركة',
      respect: 'الاحترام'
    };
    return names[category] || category;
  }

  // الحصول على اسم الإجراء
  function getActionName(action) {
    const names = {
      praise: 'ثناء شفهي',
      certificate: 'شهادة تقدير',
      reward: 'جائزة',
      privilege: 'امتياز',
      warning: 'تنبيه شفهي',
      'written-warning': 'تنبيه مكتوب',
      'extra-work': 'عمل إضافي',
      'privilege-loss': 'حرمان من الامتيازات',
      'parent-call': 'استدعاء ولي الأمر',
      referral: 'إحالة للإدارة'
    };
    return names[action] || action;
  }

  // الحصول على اسم المستوى
  function getLevelName(level) {
    const names = {
      excellent: 'ممتاز',
      good: 'جيد',
      fair: 'متوسط',
      poor: 'يحتاج تحسين'
    };
    return names[level] || level;
  }

  // الحصول على فئة الشارة
  function getLevelBadgeClass(level) {
    const classes = {
      excellent: 'success',
      good: 'primary',
      fair: 'warning',
      poor: 'danger'
    };
    return classes[level] || 'default';
  }

  // حذف السجل
  function deleteRecord(id) {
    if (!confirm('هل أنت متأكد من حذف هذا السجل؟')) return;

    records = records.filter(r => r.id !== id);
    saveData();
    calculateStudentBehaviors();
    renderRecords();
    renderStudentsBehavior();
    renderRewardsPunishments();
    updateStats();

    Toast.show('تم حذف السجل بنجاح', 'success');
  }

  // معالجة التصدير
  function handleExport() {
    const headers = ['الطالب', 'النوع', 'الفئة', 'الوصف', 'النقاط', 'التاريخ', 'الإجراء'];
    const rows = records.map(r => [
      r.studentName,
      getTypeName(r.type),
      getCategoryName(r.category),
      r.description,
      r.points,
      r.date,
      getActionName(r.action)
    ]);

    const csv = [headers.join(','), ...rows.map(r => r.map(c => Utils.csvCell(c)).join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'behavior_records.csv';
    link.click();

    Toast.show('تم تصدير التقرير بنجاح', 'success');
  }

  // تصدير الوظائف العامة
  window.BehaviorTracking = {
    deleteRecord
  };

  // بدء التهيئة
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
