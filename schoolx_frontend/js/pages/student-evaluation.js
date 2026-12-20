// نظام تقييم الطلاب
(function() {
  'use strict';

  const STORAGE_KEY = 'student_evaluations';
  const STUDENTS_KEY = 'students_data';
  const TEACHERS_KEY = 'teachers_data';

  let evaluations = [];
  let students = [];
  let teachers = [];
  let currentCriteria = {
    participation: 0,
    homework: 0,
    understanding: 0,
    behavior: 0,
    teamwork: 0
  };

  // تهيئة النظام
  function init() {
    loadData();
    bindEvents();
    renderEvaluations();
    updateStats();
    populateDropdowns();
  }

  // تحميل البيانات
  function loadData() {
    const storedEvaluations = localStorage.getItem(STORAGE_KEY);
    const storedStudents = localStorage.getItem(STUDENTS_KEY);
    const storedTeachers = localStorage.getItem(TEACHERS_KEY);

    evaluations = storedEvaluations ? JSON.parse(storedEvaluations) : [];
    students = storedStudents ? JSON.parse(storedStudents) : [];
    teachers = storedTeachers ? JSON.parse(storedTeachers) : [];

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

    if (teachers.length === 0) {
      teachers = [
        { id: 't1', name: 'محمد علي', subject: 'math' },
        { id: 't2', name: 'فاطمة حسن', subject: 'science' },
        { id: 't3', name: 'أحمد محمد', subject: 'language' }
      ];
    }

    if (evaluations.length === 0) {
      evaluations = [
        {
          id: 'eval_1',
          studentId: 's1',
          studentName: 'أحمد محمد',
          teacherId: 't1',
          teacherName: 'محمد علي',
          subject: 'math',
          period: 'q1',
          date: '2026-10-29',
          criteria: {
            participation: 5,
            homework: 4,
            understanding: 5,
            behavior: 5,
            teamwork: 4
          },
          totalScore: 23,
          maxScore: 25,
          percentage: 92,
          overallRating: 'excellent',
          comments: 'طالب نشط ومشارك',
          recommendations: 'الاستمرار في المشاركة'
        },
        {
          id: 'eval_2',
          studentId: 's2',
          studentName: 'فاطمة علي',
          teacherId: 't2',
          teacherName: 'فاطمة حسن',
          subject: 'science',
          period: 'q1',
          date: '2026-10-28',
          criteria: {
            participation: 4,
            homework: 5,
            understanding: 4,
            behavior: 5,
            teamwork: 5
          },
          totalScore: 23,
          maxScore: 25,
          percentage: 92,
          overallRating: 'excellent',
          comments: 'طالبة مجتهدة',
          recommendations: 'تحسين المشاركة'
        }
      ];
      saveData();
    }
  }

  // حفظ البيانات
  function saveData() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(evaluations));
  }

  // ربط الأحداث
  function bindEvents() {
    // نموذج التقييم
    const form = document.getElementById('form-student-evaluation');
    if (form) {
      form.addEventListener('submit', handleFormSubmit);
      form.addEventListener('reset', handleFormReset);
    }

    // نظام النجوم
    document.querySelectorAll('.star-rating').forEach(rating => {
      rating.addEventListener('click', handleStarClick);
      rating.addEventListener('mouseover', handleStarHover);
      rating.addEventListener('mouseout', handleStarOut);
    });

    // الفلاتر
    const searchInput = document.getElementById('eval-search');
    if (searchInput) {
      searchInput.addEventListener('input', handleSearch);
    }

    ['eval-student', 'eval-teacher', 'eval-subject', 'eval-rating'].forEach(id => {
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

    // إضافة معيار
    const addCriteriaBtn = document.getElementById('btn-add-criteria');
    if (addCriteriaBtn) {
      addCriteriaBtn.addEventListener('click', handleAddCriteria);
    }
  }

  // معالجة النقر على النجوم
  function handleStarClick(e) {
    const star = e.target;
    const rating = star.closest('.star-rating');
    const criteria = rating.dataset.criteria;
    const value = parseInt(star.dataset.value);

    currentCriteria[criteria] = value;
    updateStarDisplay(rating, value);
    updateScores();
  }

  // معالجة التمرير على النجوم
  function handleStarHover(e) {
    const star = e.target;
    const rating = star.closest('.star-rating');
    const value = parseInt(star.dataset.value);
    updateStarDisplay(rating, value);
  }

  // معالجة الخروج من النجوم
  function handleStarOut(e) {
    const rating = e.target.closest('.star-rating');
    const criteria = rating.dataset.criteria;
    updateStarDisplay(rating, currentCriteria[criteria]);
  }

  // تحديث عرض النجوم
  function updateStarDisplay(rating, value) {
    rating.querySelectorAll('.star').forEach(star => {
      const starValue = parseInt(star.dataset.value);
      star.classList.toggle('active', starValue <= value);
    });
  }

  // تحديث النقاط
  function updateScores() {
    const total = Object.values(currentCriteria).reduce((sum, val) => sum + val, 0);
    const maxScore = 25;
    const percentage = Math.round((total / maxScore) * 100);
    const rating = getOverallRating(percentage);

    document.getElementById('total-score').textContent = total;
    document.getElementById('percentage').textContent = percentage + '%';
    document.getElementById('overall-rating').textContent = rating;

    // تحديث علامات المعايير
    Object.keys(currentCriteria).forEach(criteria => {
      const scoreEl = document.getElementById(`score-${criteria}`);
      if (scoreEl) {
        scoreEl.textContent = `${currentCriteria[criteria]}/5`;
      }
    });
  }

  // الحصول على التقييم العام
  function getOverallRating(percentage) {
    if (percentage >= 90) return 'ممتاز';
    if (percentage >= 80) return 'جيد جداً';
    if (percentage >= 70) return 'جيد';
    if (percentage >= 60) return 'متوسط';
    return 'يحتاج تحسين';
  }

  // معالجة إرسال النموذج
  function handleFormSubmit(e) {
    e.preventDefault();

    const studentId = document.getElementById('se-student').value;
    const subject = document.getElementById('se-subject').value;
    const period = document.getElementById('se-period').value;
    const date = document.getElementById('se-date').value;
    const comments = document.getElementById('se-comments').value;
    const recommendations = document.getElementById('se-recommendations').value;

    const student = students.find(s => s.id === studentId);
    const auth = JSON.parse(localStorage.getItem('auth') || '{}');

    const total = Object.values(currentCriteria).reduce((sum, val) => sum + val, 0);
    const maxScore = 25;
    const percentage = Math.round((total / maxScore) * 100);

    const evaluation = {
      id: 'eval_' + Date.now(),
      studentId: studentId,
      studentName: student ? student.name : '',
      teacherId: auth.id || 't1',
      teacherName: auth.name || 'محمد علي',
      subject: subject,
      period: period,
      date: date,
      criteria: { ...currentCriteria },
      totalScore: total,
      maxScore: maxScore,
      percentage: percentage,
      overallRating: getOverallRating(percentage),
      comments: comments,
      recommendations: recommendations
    };

    evaluations.push(evaluation);
    saveData();
    renderEvaluations();
    updateStats();
    handleFormReset();

    Toast.show('تم حفظ التقييم بنجاح', 'success');
  }

  // معالجة إعادة تعيين النموذج
  function handleFormReset() {
    currentCriteria = {
      participation: 0,
      homework: 0,
      understanding: 0,
      behavior: 0,
      teamwork: 0
    };

    document.querySelectorAll('.star-rating').forEach(rating => {
      const criteria = rating.dataset.criteria;
      updateStarDisplay(rating, 0);
    });

    updateScores();
  }

  // ملء القوائم المنسدلة
  function populateDropdowns() {
    // الطلاب
    const studentSelect = document.getElementById('se-student');
    const filterStudent = document.getElementById('eval-student');
    
    [studentSelect, filterStudent].forEach(select => {
      if (select) {
        students.forEach(student => {
          const option = document.createElement('option');
          option.value = student.id;
          option.textContent = student.name;
          select.appendChild(option);
        });
      }
    });

    // المعلمون
    const filterTeacher = document.getElementById('eval-teacher');
    if (filterTeacher) {
      teachers.forEach(teacher => {
        const option = document.createElement('option');
        option.value = teacher.id;
        option.textContent = teacher.name;
        filterTeacher.appendChild(option);
      });
    }
  }

  // عرض التقييمات
  function renderEvaluations() {
    const tbody = document.getElementById('eval-tbody');
    const emptyState = document.getElementById('eval-empty');

    if (!tbody) return;

    const filtered = getFilteredEvaluations();

    if (filtered.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = filtered.map(ev => `
      <tr>
        <td>
          <div style="font-weight: 500;">${Utils.escapeHtml(ev.studentName)}</div>
        </td>
        <td>${Utils.escapeHtml(ev.teacherName)}</td>
        <td>${Utils.escapeHtml(getSubjectName(ev.subject))}</td>
        <td>${Utils.escapeHtml(ev.date)}</td>
        <td>
          <span style="font-weight: 600;">${Utils.escapeHtml(ev.totalScore)}/${Utils.escapeHtml(ev.maxScore)}</span>
        </td>
        <td>
          <span class="badge badge--${Utils.escapeHtml(getRatingBadgeClass(ev.overallRating))}">
            ${Utils.escapeHtml(getOverallRating(ev.percentage))}
          </span>
        </td>
        <td>
          <button class="btn btn--icon btn--sm" onclick="window.StudentEvaluation.viewEvaluation(${Utils.jsArg(ev.id)})" title="عرض">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
          </button>
          <button class="btn btn--icon btn--sm" onclick="window.StudentEvaluation.deleteEvaluation(${Utils.jsArg(ev.id)})" title="حذف">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          </button>
        </td>
      </tr>
    `).join('');
  }

  // الحصول على التقييمات المفلترة
  function getFilteredEvaluations() {
    const search = document.getElementById('eval-search')?.value.toLowerCase() || '';
    const student = document.getElementById('eval-student')?.value || '';
    const teacher = document.getElementById('eval-teacher')?.value || '';
    const subject = document.getElementById('eval-subject')?.value || '';
    const rating = document.getElementById('eval-rating')?.value || '';

    return evaluations.filter(ev => {
      const matchSearch = ev.studentName.toLowerCase().includes(search) ||
                         ev.teacherName.toLowerCase().includes(search);
      const matchStudent = !student || ev.studentId === student;
      const matchTeacher = !teacher || ev.teacherId === teacher;
      const matchSubject = !subject || ev.subject === subject;
      const matchRating = !rating || ev.overallRating === rating;

      return matchSearch && matchStudent && matchTeacher && matchSubject && matchRating;
    });
  }

  // معالجة البحث
  function handleSearch() {
    renderEvaluations();
  }

  // معالجة الفلترة
  function handleFilter() {
    renderEvaluations();
  }

  // تحديث الإحصائيات
  function updateStats() {
    const total = evaluations.length;
    const avgPercentage = total > 0 
      ? Math.round(evaluations.reduce((sum, e) => sum + e.percentage, 0) / total)
      : 0;
    const excellent = evaluations.filter(e => e.overallRating === 'excellent').length;
    const needsImprovement = evaluations.filter(e => e.overallRating === 'يحتاج تحسين').length;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-average').textContent = avgPercentage + '%';
    document.getElementById('stat-excellent').textContent = excellent;
    document.getElementById('stat-improvement').textContent = needsImprovement;

    // تحديث تقارير التبويب
    document.getElementById('report-total').textContent = total;
    document.getElementById('report-excellent').textContent = excellent;
    document.getElementById('report-very-good').textContent = evaluations.filter(e => e.overallRating === 'جيد جداً').length;
    document.getElementById('report-good').textContent = evaluations.filter(e => e.overallRating === 'جيد').length;
    document.getElementById('report-fair').textContent = evaluations.filter(e => e.overallRating === 'متوسط').length;
    document.getElementById('report-needs-improvement').textContent = needsImprovement;
  }

  // الحصول على اسم المادة
  function getSubjectName(subject) {
    const names = {
      math: 'الرياضيات',
      science: 'العلوم',
      language: 'اللغات',
      arts: 'الفنون'
    };
    return names[subject] || subject;
  }

  // الحصول على فئة الشارة
  function getRatingBadgeClass(rating) {
    const classes = {
      'ممتاز': 'success',
      'جيد جداً': 'info',
      'جيد': 'primary',
      'متوسط': 'warning',
      'يحتاج تحسين': 'danger'
    };
    return classes[rating] || 'default';
  }

  // عرض التقييم
  function viewEvaluation(id) {
    const evaluation = evaluations.find(e => e.id === id);
    if (!evaluation) return;

    const details = `
      <div style="padding: 1rem;">
        <h3>تفاصيل التقييم</h3>
        <p><strong>الطالب:</strong> ${Utils.escapeHtml(evaluation.studentName)}</p>
        <p><strong>المعلم:</strong> ${Utils.escapeHtml(evaluation.teacherName)}</p>
        <p><strong>المادة:</strong> ${Utils.escapeHtml(getSubjectName(evaluation.subject))}</p>
        <p><strong>التاريخ:</strong> ${Utils.escapeHtml(evaluation.date)}</p>
        <p><strong>المجموع:</strong> ${Utils.escapeHtml(evaluation.totalScore)}/${Utils.escapeHtml(evaluation.maxScore)}</p>
        <p><strong>النسبة:</strong> ${Utils.escapeHtml(evaluation.percentage)}%</p>
        <p><strong>التقييم العام:</strong> ${Utils.escapeHtml(getOverallRating(evaluation.percentage))}</p>
        <hr style="margin: 1rem 0;">
        <h4>المعايير:</h4>
        <ul>
          <li>المشاركة: ${Utils.escapeHtml(evaluation.criteria.participation)}/5</li>
          <li>الواجبات: ${Utils.escapeHtml(evaluation.criteria.homework)}/5</li>
          <li>الفهم: ${Utils.escapeHtml(evaluation.criteria.understanding)}/5</li>
          <li>السلوك: ${Utils.escapeHtml(evaluation.criteria.behavior)}/5</li>
          <li>العمل الجماعي: ${Utils.escapeHtml(evaluation.criteria.teamwork)}/5</li>
        </ul>
        <hr style="margin: 1rem 0;">
        <p><strong>ملاحظات:</strong> ${Utils.escapeHtml(evaluation.comments || '-')}</p>
        <p><strong>توصيات:</strong> ${Utils.escapeHtml(evaluation.recommendations || '-')}</p>
      </div>
    `;

    Modal.show(details);
  }

  // حذف التقييم
  function deleteEvaluation(id) {
    if (!confirm('هل أنت متأكد من حذف هذا التقييم؟')) return;

    evaluations = evaluations.filter(e => e.id !== id);
    saveData();
    renderEvaluations();
    updateStats();

    Toast.show('تم حذف التقييم بنجاح', 'success');
  }

  // معالجة التصدير
  function handleExport() {
    const headers = ['الطالب', 'المعلم', 'المادة', 'التاريخ', 'المجموع', 'النسبة', 'التقييم العام', 'ملاحظات'];
    const rows = evaluations.map(e => [
      e.studentName,
      e.teacherName,
      getSubjectName(e.subject),
      e.date,
      `${e.totalScore}/${e.maxScore}`,
      `${e.percentage}%`,
      getOverallRating(e.percentage),
      e.comments || ''
    ]);

    const csv = [headers.join(','), ...rows.map(r => r.map(c => Utils.csvCell(c)).join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'student_evaluations.csv';
    link.click();

    Toast.show('تم تصدير التقرير بنجاح', 'success');
  }

  // معالجة إضافة معيار
  function handleAddCriteria() {
    Toast.show('ميزة قريباً', 'info');
  }

  // تصدير الوظائف العامة
  window.StudentEvaluation = {
    viewEvaluation,
    deleteEvaluation
  };

  // بدء التهيئة
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
