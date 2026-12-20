// نظام تقييم المعلمين
(function() {
  'use strict';

  const STORAGE_KEY = 'teacher_evaluations';
  const CRITERIA = ['teaching', 'management', 'communication', 'professionalism', 'engagement'];
  const CRITERIA_LABELS = {
    teaching: 'جودة التدريس',
    management: 'إدارة الصف',
    communication: 'التواصل مع الطلاب',
    professionalism: 'الاحترافية والالتزام',
    engagement: 'التفاعل مع أولياء الأمور'
  };
  const DEPARTMENT_MAP = {
    math: ['رياضيات', 'رياضة'],
    science: ['علوم', 'فيزياء', 'كيمياء', 'أحياء', 'علوم'],
    language: ['عربية', 'إنجليزية', 'لغات', 'لغة'],
    arts: ['فنون', 'تربية فنية', 'موسيقى', 'رسم'],
    pe: ['تربية بدنية', 'بدنية', 'رياضة بدنية']
  };
  const EVALUATORS = ['مدير المدرسة', 'المشرف التربوي', 'نائب المدير'];

  let evaluations = [];

  function getTeachers() {
    return (typeof TeachersData !== 'undefined' && TeachersData.list) ? TeachersData.list : [];
  }

  function teacherName(id) {
    const t = getTeachers().find(x => x.id === id);
    return t ? (t.nameAr || t.name) : id;
  }

  function teacherDepartment(id) {
    const t = getTeachers().find(x => x.id === id);
    return t ? (t.subjectAr || t.subject || '') : '';
  }

  function init() {
    loadData();
    bindEvents();
    populateTeacherSelect();
    populateEvaluatorSelect();
    bindSliders();
    renderStats();
    renderTable();
    updateOverallScore();
  }

  function loadData() {
    const stored = localStorage.getItem(STORAGE_KEY);
    evaluations = stored ? JSON.parse(stored) : [];
  }

  function saveData() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(evaluations));
  }

  function bindEvents() {
    document.getElementById('eval-search')?.addEventListener('input', renderTable);
    document.getElementById('eval-department')?.addEventListener('change', renderTable);
    document.getElementById('eval-period')?.addEventListener('change', renderTable);
    document.getElementById('eval-year')?.addEventListener('change', renderTable);
    document.getElementById('btn-new-evaluation')?.addEventListener('click', openModal);
    document.getElementById('btn-export')?.addEventListener('click', exportReport);
    document.getElementById('btn-view-all')?.addEventListener('click', () => {
      ['eval-department', 'eval-period', 'eval-year'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
      });
      renderTable();
    });
    document.getElementById('btn-submit-evaluation')?.addEventListener('click', submitEvaluation);
    document.querySelectorAll('[data-close-modal]').forEach(btn => {
      btn.addEventListener('click', closeModal);
    });
    document.getElementById('modal-new-evaluation')?.querySelector('.modal__overlay')?.addEventListener('click', closeModal);
  }

  function populateTeacherSelect() {
    const sel = document.getElementById('eval-teacher');
    if (!sel) return;
    getTeachers().forEach(t => {
      const opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = t.nameAr || t.name;
      sel.appendChild(opt);
    });
  }

  function populateEvaluatorSelect() {
    const sel = document.getElementById('eval-evaluator');
    if (!sel) return;
    EVALUATORS.forEach(name => {
      const opt = document.createElement('option');
      opt.value = name;
      opt.textContent = name;
      sel.appendChild(opt);
    });
  }

  function bindSliders() {
    CRITERIA.forEach(key => {
      const range = document.getElementById('range-' + key);
      const score = document.getElementById('score-' + key);
      if (!range) return;
      range.addEventListener('input', () => {
        if (score) score.textContent = range.value;
        updateOverallScore();
      });
    });
  }

  function currentScores() {
    const scores = {};
    CRITERIA.forEach(key => {
      const range = document.getElementById('range-' + key);
      scores[key] = range ? parseInt(range.value, 10) : 0;
    });
    return scores;
  }

  function updateOverallScore() {
    const scores = currentScores();
    const avg = Math.round(CRITERIA.reduce((s, k) => s + scores[k], 0) / CRITERIA.length);
    const el = document.getElementById('overall-score');
    if (el) el.textContent = avg + '%';
  }

  function openModal() {
    const modal = document.getElementById('modal-new-evaluation');
    if (modal) modal.hidden = false;
  }

  function closeModal() {
    const modal = document.getElementById('modal-new-evaluation');
    if (modal) modal.hidden = true;
  }

  function submitEvaluation() {
    const teacherId = document.getElementById('eval-teacher')?.value;
    const period = document.getElementById('eval-eval-period')?.value;
    const year = document.getElementById('eval-eval-year')?.value;
    const evaluator = document.getElementById('eval-evaluator')?.value;
    const comments = document.getElementById('eval-comments')?.value || '';

    if (!teacherId || !period || !year || !evaluator) {
      if (window.Toast) Toast.show('يرجى ملء جميع الحقول المطلوبة', 'error');
      return;
    }

    const scores = currentScores();
    const avg = Math.round(CRITERIA.reduce((s, k) => s + scores[k], 0) / CRITERIA.length);

    evaluations.push({
      id: 'tev_' + Date.now(),
      teacherId,
      teacherName: teacherName(teacherId),
      department: teacherDepartment(teacherId),
      period,
      year,
      evaluator,
      scores,
      overall: avg,
      comments,
      date: new Date().toISOString().split('T')[0]
    });

    saveData();
    closeModal();
    resetForm();
    renderStats();
    renderTable();
    if (window.Toast) Toast.show('تم حفظ التقييم بنجاح', 'success');
  }

  function resetForm() {
    const form = document.getElementById('form-new-evaluation');
    if (form) form.reset();
    CRITERIA.forEach(key => {
      const range = document.getElementById('range-' + key);
      const score = document.getElementById('score-' + key);
      if (range) range.value = 0;
      if (score) score.textContent = '0';
    });
    const comments = document.getElementById('eval-comments');
    if (comments) comments.value = '';
    updateOverallScore();
  }

  function filtered() {
    const search = (document.getElementById('eval-search')?.value || '').trim().toLowerCase();
    const dept = document.getElementById('eval-department')?.value || '';
    const period = document.getElementById('eval-period')?.value || '';
    const year = document.getElementById('eval-year')?.value || '';

    return evaluations.filter(ev => {
      if (search && !(ev.teacherName || '').toLowerCase().includes(search)) return false;
      if (period && ev.period !== period) return false;
      if (year && ev.year !== year) return false;
      if (dept) {
        const keywords = DEPARTMENT_MAP[dept] || [];
        const match = keywords.some(k => (ev.department || '').includes(k));
        if (!match) return false;
      }
      return true;
    });
  }

  function renderStats() {
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('stat-total', evaluations.length);
    if (evaluations.length === 0) {
      set('stat-average', '0%');
      set('stat-excellent', '0');
      set('stat-improvement', '0');
      return;
    }
    const avg = Math.round(evaluations.reduce((s, e) => s + e.overall, 0) / evaluations.length);
    set('stat-average', avg + '%');
    set('stat-excellent', evaluations.filter(e => e.overall >= 85).length);
    set('stat-improvement', evaluations.filter(e => e.overall < 60).length);
  }

  function ratingBadge(score) {
    if (score >= 85) return { cls: 'success', label: 'ممتاز' };
    if (score >= 70) return { cls: 'info', label: 'جيد جداً' };
    if (score >= 50) return { cls: 'warning', label: 'مقبول' };
    return { cls: 'danger', label: 'يحتاج تحسين' };
  }

  function renderTable() {
    const tbody = document.getElementById('eval-tbody');
    const empty = document.getElementById('eval-empty');
    const pagination = document.getElementById('eval-pagination');
    if (!tbody) return;

    // تجميع حسب المعلم: آخر تقييم + متوسط + عدد
    const byTeacher = {};
    filtered().forEach(ev => {
      if (!byTeacher[ev.teacherId]) byTeacher[ev.teacherId] = { teacherId: ev.teacherId, teacherName: ev.teacherName, department: ev.department, evals: [] };
      byTeacher[ev.teacherId].evals.push(ev);
    });

    const rows = Object.values(byTeacher).map(t => {
      const avg = Math.round(t.evals.reduce((s, e) => s + e.overall, 0) / t.evals.length);
      const last = t.evals[t.evals.length - 1];
      return { ...t, avg, last, count: t.evals.length };
    }).sort((a, b) => b.avg - a.avg);

    if (rows.length === 0) {
      tbody.innerHTML = '';
      if (empty) empty.hidden = false;
      if (pagination) pagination.innerHTML = '';
      return;
    }
    if (empty) empty.hidden = true;

    tbody.innerHTML = rows.map(t => {
      const badge = ratingBadge(t.avg);
      return `
        <tr>
          <td style="font-weight:500;">${Utils.escapeHtml(t.teacherName)}</td>
          <td>${Utils.escapeHtml(t.department || '-')}</td>
          <td><span class="badge badge--${badge.cls}">${t.avg}% — ${badge.label}</span></td>
          <td>${Utils.escapeHtml(t.last.date)} (${Utils.escapeHtml(t.last.period)}/${Utils.escapeHtml(t.last.year)})</td>
          <td>${t.count}</td>
          <td><span class="badge badge--${badge.cls}">${badge.label}</span></td>
          <td>
            <button class="btn btn--link btn--sm" onclick="TeacherEvaluation.showDetails(${Utils.jsArg(t.teacherId)})">عرض</button>
            <button class="btn btn--link btn--sm" onclick="TeacherEvaluation.deleteTeacher(${Utils.jsArg(t.teacherId)})">حذف</button>
          </td>
        </tr>`;
    }).join('');

    if (pagination) pagination.textContent = `إجمالي المعلمين: ${rows.length}`;
  }

  function showDetails(teacherId) {
    const container = document.getElementById('evaluation-details');
    if (!container) return;
    const teacherEvals = evaluations.filter(e => e.teacherId === teacherId);
    if (teacherEvals.length === 0) {
      container.innerHTML = '<div class="empty-state"><div class="empty-state__title">لا توجد تقييمات لهذا المعلم</div></div>';
      return;
    }
    const last = teacherEvals[teacherEvals.length - 1];
    const avg = Math.round(teacherEvals.reduce((s, e) => s + e.overall, 0) / teacherEvals.length);

    container.innerHTML = `
      <div style="padding:1rem;">
        <h3 style="margin-bottom:0.5rem;">${Utils.escapeHtml(last.teacherName)}</h3>
        <p style="color:var(--color-text-muted,#6b7280);margin-bottom:1rem;">المتوسط العام: <strong>${avg}%</strong> — عدد التقييمات: ${teacherEvals.length}</p>
        <table class="table">
          <thead><tr><th>المعيار</th><th>الدرجة</th></tr></thead>
          <tbody>
            ${CRITERIA.map(k => `<tr><td>${CRITERIA_LABELS[k]}</td><td>${last.scores[k] || 0}/100</td></tr>`).join('')}
          </tbody>
        </table>
        ${last.comments ? `<p style="margin-top:1rem;"><strong>ملاحظات:</strong> ${Utils.escapeHtml(last.comments)}</p>` : ''}
        <h4 style="margin-top:1.5rem;">سجل التقييمات</h4>
        <table class="table" style="margin-top:0.5rem;">
          <thead><tr><th>التاريخ</th><th>الفترة</th><th>السنة</th><th>المقيم</th><th>الدرجة</th></tr></thead>
          <tbody>
            ${teacherEvals.slice().reverse().map(e => `<tr><td>${Utils.escapeHtml(e.date)}</td><td>${Utils.escapeHtml(e.period)}</td><td>${Utils.escapeHtml(e.year)}</td><td>${Utils.escapeHtml(e.evaluator)}</td><td>${Utils.escapeHtml(e.overall)}%</td></tr>`).join('')}
          </tbody>
        </table>
      </div>`;
  }

  function deleteTeacher(teacherId) {
    if (!confirm('هل أنت متأكد من حذف جميع تقييمات هذا المعلم؟')) return;
    evaluations = evaluations.filter(e => e.teacherId !== teacherId);
    saveData();
    renderStats();
    renderTable();
    const container = document.getElementById('evaluation-details');
    if (container) container.innerHTML = '<div class="empty-state"><div class="empty-state__title">اختر معلماً لعرض التفاصيل</div></div>';
    if (window.Toast) Toast.show('تم حذف التقييمات', 'success');
  }

  function exportReport() {
    const rows = [
      ['المعلم', 'القسم', 'الفترة', 'السنة', 'المقيم', 'التاريخ', 'الدرجة العامة', 'جودة التدريس', 'إدارة الصف', 'التواصل', 'الاحترافية', 'التفاعل', 'ملاحظات'],
      ...evaluations.map(e => [
        e.teacherName, e.department, e.period, e.year, e.evaluator, e.date, e.overall,
        e.scores.teaching, e.scores.management, e.scores.communication, e.scores.professionalism, e.scores.engagement,
        (e.comments || '').replace(/,/g, '،')
      ])
    ];
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'تقرير-تقييم-المعلمين.csv';
    a.click();
    URL.revokeObjectURL(url);
    if (window.Toast) Toast.show('تم تصدير التقرير', 'success');
  }

  window.TeacherEvaluation = {
    init,
    showDetails,
    deleteTeacher
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  }
})();
