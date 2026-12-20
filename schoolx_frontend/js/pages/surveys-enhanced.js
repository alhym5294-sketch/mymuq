// نظام الاستبيانات والتصويت المحسّن
(function() {
  'use strict';

  const SURVEYS_KEY = 'surveys_data';
  const POLLS_KEY = 'polls_data';
  const RESPONSES_KEY = 'survey_responses';

  let surveys = [];
  let polls = [];
  let responses = [];
  let currentQuestions = [];
  let currentPollOptions = [];

  // تهيئة النظام
  function init() {
    loadData();
    bindEvents();
    renderSurveys();
    renderPolls();
    renderResponses();
    updateStats();
    updateAnalytics();
  }

  // تحميل البيانات
  function loadData() {
    const storedSurveys = localStorage.getItem(SURVEYS_KEY);
    const storedPolls = localStorage.getItem(POLLS_KEY);
    const storedResponses = localStorage.getItem(RESPONSES_KEY);

    surveys = storedSurveys ? JSON.parse(storedSurveys) : [];
    polls = storedPolls ? JSON.parse(storedPolls) : [];
    responses = storedResponses ? JSON.parse(storedResponses) : [];

    // بيانات تجريبية
    if (surveys.length === 0) {
      surveys = [
        {
          id: 'survey_1',
          title: 'استبيان رضا الطلاب',
          description: 'استبيان لقياس رضا الطلاب عن الخدمات المدرسية',
          target: 'students',
          expiry: '2026-11-30',
          status: 'active',
          questions: [
            { id: 'q1', type: 'rating', text: 'كيف تقيم جودة التعليم؟' },
            { id: 'q2', type: 'multiple-choice', text: 'ما هي أكثر المادة التي تحبها؟', options: ['الرياضيات', 'العلوم', 'اللغات', 'الفنون'] },
            { id: 'q3', type: 'yes-no', text: 'هل توصي بالمدرسة لأصدقائك؟' }
          ],
          author: 'إدارة المدرسة',
          createdAt: '2026-10-29',
          responseCount: 45
        },
        {
          id: 'survey_2',
          title: 'استبيان رضا المعلمين',
          description: 'استبيان لقياس رضا المعلمين عن بيئة العمل',
          target: 'teachers',
          expiry: '2026-11-15',
          status: 'active',
          questions: [
            { id: 'q1', type: 'rating', text: 'كيف تقيم الدعم الإداري؟' },
            { id: 'q2', type: 'text', text: 'ما هي اقتراحاتك للتحسين؟' }
          ],
          author: 'إدارة المدرسة',
          createdAt: '2026-10-28',
          responseCount: 20
        }
      ];
      localStorage.setItem(SURVEYS_KEY, JSON.stringify(surveys));
    }

    if (polls.length === 0) {
      polls = [
        {
          id: 'poll_1',
          question: 'ما هو أفضل يوم للمسابقة الرياضية؟',
          options: [
            { id: 'opt1', text: 'الخميس', votes: 15 },
            { id: 'opt2', text: 'الجمعة', votes: 28 },
            { id: 'opt3', text: 'السبت', votes: 12 }
          ],
          multiple: false,
          expiry: '2026-11-05',
          status: 'active',
          totalVotes: 55,
          author: 'قسم الأنشطة',
          createdAt: '2026-10-29'
        },
        {
          id: 'poll_2',
          question: 'ما هي الأنشطة التي تود إضافتها؟',
          options: [
            { id: 'opt1', text: 'الشطرنج', votes: 20 },
            { id: 'opt2', text: 'الموسيقى', votes: 15 },
            { id: 'opt3', text: 'الرسم', votes: 18 },
            { id: 'opt4', text: 'البرمجة', votes: 25 }
          ],
          multiple: true,
          expiry: '2026-11-10',
          status: 'active',
          totalVotes: 78,
          author: 'قسم الأنشطة',
          createdAt: '2026-10-28'
        }
      ];
      localStorage.setItem(POLLS_KEY, JSON.stringify(polls));
    }

    if (responses.length === 0) {
      responses = [
        { id: 'resp_1', surveyId: 'survey_1', respondent: 'أحمد محمد', date: '2026-10-29' },
        { id: 'resp_2', surveyId: 'survey_1', respondent: 'فاطمة علي', date: '2026-10-29' },
        { id: 'resp_3', surveyId: 'survey_2', respondent: 'محمد علي', date: '2026-10-28' }
      ];
      localStorage.setItem(RESPONSES_KEY, JSON.stringify(responses));
    }
  }

  // حفظ البيانات
  function saveData() {
    localStorage.setItem(SURVEYS_KEY, JSON.stringify(surveys));
    localStorage.setItem(POLLS_KEY, JSON.stringify(polls));
    localStorage.setItem(RESPONSES_KEY, JSON.stringify(responses));
  }

  // ربط الأحداث
  function bindEvents() {
    // نموذج استبيان جديد
    const surveyForm = document.getElementById('form-new-survey');
    if (surveyForm) {
      surveyForm.addEventListener('submit', handleSurveySubmit);
    }

    // إضافة سؤال
    const addQuestionBtn = document.getElementById('btn-add-question');
    if (addQuestionBtn) {
      addQuestionBtn.addEventListener('click', handleAddQuestion);
    }

    // نموذج تصويت جديد
    const pollForm = document.getElementById('form-new-poll');
    if (pollForm) {
      pollForm.addEventListener('submit', handlePollSubmit);
    }

    // إضافة خيار تصويت
    const addPollOptionBtn = document.getElementById('btn-add-poll-option');
    if (addPollOptionBtn) {
      addPollOptionBtn.addEventListener('click', handleAddPollOption);
    }

    // أزرار الإنشاء
    const createSurveyBtn = document.getElementById('btn-create-survey');
    if (createSurveyBtn) {
      createSurveyBtn.addEventListener('click', () => {
        Modal.show(document.getElementById('modal-new-survey'));
      });
    }

    const createPollBtn = document.getElementById('btn-create-poll');
    if (createPollBtn) {
      createPollBtn.addEventListener('click', () => {
        Modal.show(document.getElementById('modal-new-poll'));
      });
    }

    // البحث والفلاتر
    const surveySearch = document.getElementById('survey-search');
    if (surveySearch) {
      surveySearch.addEventListener('input', handleSurveySearch);
    }

    const pollSearch = document.getElementById('poll-search');
    if (pollSearch) {
      pollSearch.addEventListener('input', handlePollSearch);
    }

    ['filter-target', 'filter-status'].forEach(id => {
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
  }

  // معالجة إضافة سؤال
  function handleAddQuestion() {
    const type = document.getElementById('question-type').value;
    const text = document.getElementById('question-text').value.trim();

    if (!text) {
      Toast.show('يرجى إدخال نص السؤال', 'error');
      return;
    }

    const question = {
      id: 'q' + Date.now(),
      type: type,
      text: text,
      options: type === 'multiple-choice' ? [] : null
    };

    currentQuestions.push(question);
    renderQuestions();
    document.getElementById('question-text').value = '';
  }

  // عرض الأسئلة
  function renderQuestions() {
    const container = document.getElementById('questions-list');
    if (!container) return;

    container.innerHTML = currentQuestions.map((q, index) => `
      <div class="question-item">
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <div>
            <span class="question-type">${Utils.escapeHtml(getQuestionTypeName(q.type))}</span>
            <span style="margin-right: 0.5rem;">${Utils.escapeHtml(q.text)}</span>
          </div>
          <button type="button" class="btn btn--icon btn--sm" onclick="window.SurveysEnhanced.removeQuestion(${index})">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
          </button>
        </div>
      </div>
    `).join('');
  }

  // إزالة سؤال
  function removeQuestion(index) {
    currentQuestions.splice(index, 1);
    renderQuestions();
  }

  // معالجة إضافة خيار تصويت
  function handleAddPollOption() {
    const input = document.getElementById('poll-option-input');
    const text = input.value.trim();

    if (!text) {
      Toast.show('يرجى إدخال الخيار', 'error');
      return;
    }

    currentPollOptions.push({
      id: 'opt' + Date.now(),
      text: text,
      votes: 0
    });

    renderPollOptions();
    input.value = '';
  }

  // عرض خيارات التصويت
  function renderPollOptions() {
    const container = document.getElementById('poll-options-list');
    if (!container) return;

    container.innerHTML = currentPollOptions.map((opt, index) => `
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem; background: var(--color-bg-subtle); border-radius: 4px; margin-bottom: 0.5rem;">
        <span>${Utils.escapeHtml(opt.text)}</span>
        <button type="button" class="btn btn--icon btn--sm" onclick="window.SurveysEnhanced.removePollOption(${index})">
          <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
    `).join('');
  }

  // إزالة خيار تصويت
  function removePollOption(index) {
    currentPollOptions.splice(index, 1);
    renderPollOptions();
  }

  // معالجة إرسال استبيان
  function handleSurveySubmit(e) {
    e.preventDefault();

    const title = document.getElementById('survey-title').value;
    const description = document.getElementById('survey-description').value;
    const target = document.getElementById('survey-target').value;
    const expiry = document.getElementById('survey-expiry').value;

    if (currentQuestions.length === 0) {
      Toast.show('يرجى إضافة سؤال واحد على الأقل', 'error');
      return;
    }

    const auth = JSON.parse(localStorage.getItem('auth') || '{}');

    const survey = {
      id: 'survey_' + Date.now(),
      title: title,
      description: description,
      target: target,
      expiry: expiry,
      status: 'active',
      questions: [...currentQuestions],
      author: auth.name || 'إدارة المدرسة',
      createdAt: new Date().toISOString().split('T')[0],
      responseCount: 0
    };

    surveys.push(survey);
    saveData();
    renderSurveys();
    updateStats();
    updateAnalytics();

    // إعادة تعيين
    document.getElementById('form-new-survey').reset();
    currentQuestions = [];
    renderQuestions();

    Modal.hide(document.getElementById('modal-new-survey'));
    Toast.show('تم نشر الاستبيان بنجاح', 'success');
  }

  // معالجة إرسال تصويت
  function handlePollSubmit(e) {
    e.preventDefault();

    const question = document.getElementById('poll-question').value;
    const expiry = document.getElementById('poll-expiry').value;
    const multiple = document.getElementById('poll-multiple').checked;

    if (currentPollOptions.length < 2) {
      Toast.show('يرجى إضافة خيارين على الأقل', 'error');
      return;
    }

    const auth = JSON.parse(localStorage.getItem('auth') || '{}');

    const poll = {
      id: 'poll_' + Date.now(),
      question: question,
      options: [...currentPollOptions],
      multiple: multiple,
      expiry: expiry,
      status: 'active',
      totalVotes: 0,
      author: auth.name || 'إدارة المدرسة',
      createdAt: new Date().toISOString().split('T')[0]
    };

    polls.push(poll);
    saveData();
    renderPolls();
    updateStats();

    // إعادة تعيين
    document.getElementById('form-new-poll').reset();
    currentPollOptions = [];
    renderPollOptions();

    Modal.hide(document.getElementById('modal-new-poll'));
    Toast.show('تم نشر التصويت بنجاح', 'success');
  }

  // عرض الاستبيانات
  function renderSurveys() {
    const container = document.getElementById('surveys-list');
    if (!container) return;

    const filtered = getFilteredSurveys();

    if (filtered.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد استبيانات</div>
          <div class="empty-state__description">ابدأ بإنشاء استبيانات جديدة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered.map(survey => `
      <div class="survey-card">
        <div class="survey-card__header">
          <div>
            <div class="survey-card__title">${Utils.escapeHtml(survey.title)}</div>
            <div class="survey-card__meta">
              <span>${Utils.escapeHtml(getTargetName(survey.target))}</span>
              <span>•</span>
              <span>${survey.responseCount} رد</span>
              <span>•</span>
              <span>${Utils.escapeHtml(survey.createdAt)}</span>
            </div>
          </div>
          <span class="badge badge--${survey.status === 'active' ? 'success' : 'default'}">
            ${survey.status === 'active' ? 'نشط' : 'مغلق'}
          </span>
        </div>
        <p style="color: var(--color-text-secondary); margin-bottom: 0.75rem;">${Utils.escapeHtml(survey.description)}</p>
        <div style="font-size: 0.875rem; color: var(--color-text-secondary);">
          ${survey.questions.length} سؤال
        </div>
        <div class="progress-bar">
          <div class="progress-bar__fill" style="width: ${Math.min(100, (survey.responseCount / 100) * 100)}%"></div>
        </div>
        <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
          <button class="btn btn--sm btn--primary" onclick="window.SurveysEnhanced.viewSurvey(${Utils.jsArg(survey.id)})">عرض</button>
          <button class="btn btn--sm btn--secondary" onclick="window.SurveysEnhanced.closeSurvey(${Utils.jsArg(survey.id)})">إغلاق</button>
          <button class="btn btn--sm btn--icon" onclick="window.SurveysEnhanced.deleteSurvey(${Utils.jsArg(survey.id)})">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          </button>
        </div>
      </div>
    `).join('');
  }

  // عرض التصويتات
  function renderPolls() {
    const container = document.getElementById('polls-list');
    if (!container) return;

    if (polls.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__title">لا توجد تصويتات</div>
          <div class="empty-state__description">ابدأ بإنشاء تصويتات جديدة</div>
        </div>
      `;
      return;
    }

    container.innerHTML = polls.map(poll => `
      <div class="survey-card">
        <div class="survey-card__header">
          <div>
            <div class="survey-card__title">${Utils.escapeHtml(poll.question)}</div>
            <div class="survey-card__meta">
              <span>${poll.totalVotes} صوت</span>
              <span>•</span>
              <span>${Utils.escapeHtml(poll.createdAt)}</span>
            </div>
          </div>
          <span class="badge badge--${poll.status === 'active' ? 'success' : 'default'}">
            ${poll.status === 'active' ? 'نشط' : 'مغلق'}
          </span>
        </div>
        <div style="margin-top: 1rem;">
          ${poll.options.map(opt => {
            const percentage = poll.totalVotes > 0 ? Math.round((opt.votes / poll.totalVotes) * 100) : 0;
            return `
              <div class="poll-option">
                <span style="flex: 1;">${Utils.escapeHtml(opt.text)}</span>
                <div class="poll-option__bar">
                  <div class="poll-option__fill" style="width: ${percentage}%"></div>
                </div>
                <span class="poll-option__percentage">${percentage}%</span>
              </div>
            `;
          }).join('')}
        </div>
        <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
          <button class="btn btn--sm btn--primary" onclick="window.SurveysEnhanced.votePoll(${Utils.jsArg(poll.id)})">تصويت</button>
          <button class="btn btn--sm btn--icon" onclick="window.SurveysEnhanced.deletePoll(${Utils.jsArg(poll.id)})">
            <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          </button>
        </div>
      </div>
    `).join('');
  }

  // عرض الردود
  function renderResponses() {
    const tbody = document.getElementById('responses-tbody');
    if (!tbody) return;

    if (responses.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" style="text-align: center;">لا توجد ردود</td></tr>';
      return;
    }

    tbody.innerHTML = responses.map(resp => {
      const survey = surveys.find(s => s.id === resp.surveyId);
      const title = survey ? survey.title : 'استبيان محذوف';
      return `
        <tr>
          <td>${Utils.escapeHtml(title)}</td>
          <td>${Utils.escapeHtml(resp.respondent)}</td>
          <td>${Utils.escapeHtml(resp.date)}</td>
          <td>
            <button class="btn btn--icon btn--sm" onclick="window.SurveysEnhanced.viewResponse(${Utils.jsArg(resp.id)})">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  }

  // الحصول على الاستبيانات المفلترة
  function getFilteredSurveys() {
    const search = document.getElementById('survey-search')?.value.toLowerCase() || '';
    const target = document.getElementById('filter-target')?.value || '';
    const status = document.getElementById('filter-status')?.value || '';

    return surveys.filter(survey => {
      const matchSearch = survey.title.toLowerCase().includes(search) ||
                         survey.description.toLowerCase().includes(search);
      const matchTarget = !target || survey.target === target;
      const matchStatus = !status || survey.status === status;

      return matchSearch && matchTarget && matchStatus;
    });
  }

  // معالجة البحث
  function handleSurveySearch() {
    renderSurveys();
  }

  function handlePollSearch() {
    // يمكن إضافة فلترة للتصويتات
  }

  // معالجة الفلترة
  function handleFilter() {
    renderSurveys();
  }

  // تحديث الإحصائيات
  function updateStats() {
    const total = surveys.length + polls.length;
    const active = surveys.filter(s => s.status === 'active').length + polls.filter(p => p.status === 'active').length;
    const totalResponses = surveys.reduce((sum, s) => sum + s.responseCount, 0) + polls.reduce((sum, p) => sum + p.totalVotes, 0);
    const completion = total > 0 ? Math.round((totalResponses / (total * 50)) * 100) : 0;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-active').textContent = active;
    document.getElementById('stat-responses').textContent = totalResponses;
    document.getElementById('stat-completion').textContent = Math.min(100, completion) + '%';
  }

  // تحديث التحليلات
  function updateAnalytics() {
    const satisfaction = 85; // قيمة تجريبية
    const topSurvey = surveys.length > 0 ? surveys[0].title : '-';
    const dailyResponses = 12; // قيمة تجريبية

    document.getElementById('analytics-satisfaction').textContent = satisfaction + '%';
    document.getElementById('analytics-top').textContent = topSurvey;
    document.getElementById('analytics-daily').textContent = dailyResponses;
  }

  // الحصول على اسم الفئة
  function getTargetName(target) {
    const names = {
      students: 'الطلاب',
      teachers: 'المعلمون',
      parents: 'أولياء الأمور',
      staff: 'الموظفون'
    };
    return names[target] || target;
  }

  // الحصول على اسم نوع السؤال
  function getQuestionTypeName(type) {
    const names = {
      text: 'نص',
      'multiple-choice': 'اختيار متعدد',
      rating: 'تقييم',
      'yes-no': 'نعم/لا'
    };
    return names[type] || type;
  }

  // عرض استبيان
  function viewSurvey(id) {
    const survey = surveys.find(s => s.id === id);
    if (!survey) return;

    const details = `
      <div style="padding: 1rem;">
        <h3>${Utils.escapeHtml(survey.title)}</h3>
        <p>${Utils.escapeHtml(survey.description)}</p>
        <hr style="margin: 1rem 0;">
        <h4>الأسئلة:</h4>
        ${survey.questions.map(q => `
          <div style="margin-bottom: 1rem;">
            <span class="question-type">${Utils.escapeHtml(getQuestionTypeName(q.type))}</span>
            <span>${Utils.escapeHtml(q.text)}</span>
          </div>
        `).join('')}
        <hr style="margin: 1rem 0;">
        <p><strong>الردود:</strong> ${survey.responseCount}</p>
      </div>
    `;

    Modal.show(details);
  }

  // إغلاق استبيان
  function closeSurvey(id) {
    const survey = surveys.find(s => s.id === id);
    if (!survey) return;

    survey.status = 'closed';
    saveData();
    renderSurveys();
    updateStats();

    Toast.show('تم إغلاق الاستبيان', 'success');
  }

  // حذف استبيان
  function deleteSurvey(id) {
    if (!confirm('هل أنت متأكد من حذف هذا الاستبيان؟')) return;

    surveys = surveys.filter(s => s.id !== id);
    responses = responses.filter(r => r.surveyId !== id);
    saveData();
    renderSurveys();
    renderResponses();
    updateStats();
    updateAnalytics();

    Toast.show('تم حذف الاستبيان بنجاح', 'success');
  }

  // تصويت
  function votePoll(id) {
    Toast.show('ميزة التصويت قريباً', 'info');
  }

  // حذف تصويت
  function deletePoll(id) {
    if (!confirm('هل أنت متأكد من حذف هذا التصويت؟')) return;

    polls = polls.filter(p => p.id !== id);
    saveData();
    renderPolls();
    updateStats();

    Toast.show('تم حذف التصويت بنجاح', 'success');
  }

  // عرض رد
  function viewResponse(id) {
    Toast.show('ميزة عرض الرد قريباً', 'info');
  }

  // معالجة التصدير
  function handleExport() {
    const headers = ['العنوان', 'النوع', 'الفئة', 'الحالة', 'الردود', 'التاريخ'];
    const rows = surveys.map(s => [
      s.title,
      'استبيان',
      getTargetName(s.target),
      s.status,
      s.responseCount,
      s.createdAt
    ]).concat(polls.map(p => [
      p.question,
      'تصويت',
      '-',
      p.status,
      p.totalVotes,
      p.createdAt
    ])).map(r => r.map(c => Utils.csvCell(c)));

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'surveys_report.csv';
    link.click();

    Toast.show('تم تصدير التقرير بنجاح', 'success');
  }

  // تصدير الوظائف العامة
  window.SurveysEnhanced = {
    removeQuestion,
    removePollOption,
    viewSurvey,
    closeSurvey,
    deleteSurvey,
    votePoll,
    deletePoll,
    viewResponse
  };

  // بدء التهيئة
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
