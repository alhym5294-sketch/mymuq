/* منطق صفحة أداء الامتحان */
const TakeExam = {
  exam: null,
  currentQuestion: 0,
  answers: {},
  timer: null,
  timeRemaining: 0,

  init() {
    const examId = Utils.storage.get('current_exam_id');
    if (!examId) {
      Router.navigate('online-exams.html');
      return;
    }

    this.exam = ExamsData.getExamById(examId);
    if (!this.exam) {
      Toast.show('لم يتم العثور على الاختبار', 'error');
      Router.navigate('online-exams.html');
      return;
    }

    // ضبط معلومات الامتحان
    document.getElementById('exam-subtitle').textContent = `${this.exam.name} - ${I18n.t('onlineExams.grade')} ${this.exam.grade}`;
    document.getElementById('total-questions').textContent = this.exam.questions.length;

    // عرض التعليمات
    document.getElementById('exam-instructions').innerHTML = this.exam.instructions.map(i => `<li>${Utils.escapeHtml(i)}</li>`).join('');

    // بدء المؤقت
    this.timeRemaining = this.exam.duration * 60;
    this.startTimer();

    // عرض متصفح الأسئلة
    this.renderQuestionNavigator();

    // عرض السؤال الأول
    this.renderQuestion(0);

    // ربط الأحداث
    this.bindEvents();
  },

  bindEvents() {
    document.getElementById('btn-previous')?.addEventListener('click', () => {
      this.previousQuestion();
    });

    document.getElementById('btn-next')?.addEventListener('click', () => {
      this.nextQuestion();
    });

    document.getElementById('btn-submit')?.addEventListener('click', () => {
      this.submitExam();
    });

    // مراقبة تغيّر الإجابات
    document.querySelectorAll('input[name="answer"]').forEach(input => {
      input.addEventListener('change', (e) => {
        this.answers[this.currentQuestion] = e.target.value;
        this.updateQuestionNavigator();
      });
    });
  },

  startTimer() {
    this.updateTimerDisplay();
    this.timer = setInterval(() => {
      this.timeRemaining--;
      this.updateTimerDisplay();

      if (this.timeRemaining <= 0) {
        clearInterval(this.timer);
        this.submitExam();
      }
    }, 1000);
  },

  updateTimerDisplay() {
    const minutes = Math.floor(this.timeRemaining / 60);
    const seconds = this.timeRemaining % 60;
    document.getElementById('timer-display').textContent = 
      `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
  },

  renderQuestionNavigator() {
    const nav = document.getElementById('question-nav');
    nav.innerHTML = this.exam.questions.map((_, index) => `
      <button class="question-nav__button" data-index="${index}" onclick="TakeExam.goToQuestion(${index})">
        ${index + 1}
      </button>
    `).join('');
  },

  updateQuestionNavigator() {
    document.querySelectorAll('.question-nav__button').forEach((btn, index) => {
      if (this.answers[index] !== undefined) {
        btn.classList.add('question-nav__button--answered');
      }
      if (index === this.currentQuestion) {
        btn.classList.add('question-nav__button--active');
      } else {
        btn.classList.remove('question-nav__button--active');
      }
    });
  },

  renderQuestion(index) {
    this.currentQuestion = index;
    const question = this.exam.questions[index];

    document.getElementById('current-question').textContent = index + 1;
    document.getElementById('question-text').textContent = question.text;

    const optionsContainer = document.getElementById('question-options');

    if (question.type === 'multipleChoice' || question.type === 'trueFalse') {
      optionsContainer.innerHTML = question.options.map((option, i) => `
        <label class="radio-option">
          <input type="radio" name="answer" value="${String.fromCharCode(65 + i)}" 
                 ${this.answers[index] === String.fromCharCode(65 + i) ? 'checked' : ''} />
          <span class="radio-option__text">${Utils.escapeHtml(option)}</span>
        </label>
      `).join('');
    } else if (question.type === 'shortAnswer') {
      optionsContainer.innerHTML = `
        <input type="text" class="form-input" name="answer" value="${Utils.escapeHtml(this.answers[index] || '')}"
               placeholder="${I18n.t('onlineExams.enterAnswer')}" />
      `;
    } else if (question.type === 'essay') {
      optionsContainer.innerHTML = `
        <textarea class="form-input" name="answer" rows="6" placeholder="${I18n.t('onlineExams.writeAnswer')}">${Utils.escapeHtml(this.answers[index] || '')}</textarea>
      `;
    }

    // تحديث أزرار التنقل
    document.getElementById('btn-previous').disabled = index === 0;
    document.getElementById('btn-next').textContent = index === this.exam.questions.length - 1 ? I18n.t('onlineExams.submitExam') : I18n.t('common.next');

    // إعادة ربط مستمعي الإجابات
    document.querySelectorAll('input[name="answer"], textarea[name="answer"]').forEach(input => {
      input.addEventListener('change', (e) => {
        this.answers[index] = e.target.value;
        this.updateQuestionNavigator();
      });
    });

    this.updateQuestionNavigator();
  },

  goToQuestion(index) {
    this.renderQuestion(index);
  },

  previousQuestion() {
    if (this.currentQuestion > 0) {
      this.renderQuestion(this.currentQuestion - 1);
    }
  },

  nextQuestion() {
    if (this.currentQuestion < this.exam.questions.length - 1) {
      this.renderQuestion(this.currentQuestion + 1);
    }
  },

  submitExam() {
    if (!confirm(I18n.t('onlineExams.confirmSubmit'))) return;

    clearInterval(this.timer);

    // احتساب الدرجة
    const result = ExamsData.calculateScore(this.exam, this.answers);

    // حفظ النتيجة
    const examResult = {
      examId: this.exam.id,
      examName: this.exam.name,
      studentId: Utils.storage.get('auth')?.email || 'unknown',
      studentName: Utils.storage.get('auth')?.name || 'غير معروف',
      answers: this.answers,
      score: result.score,
      percentage: result.percentage,
      passed: result.passed,
      submittedAt: new Date().toISOString()
    };

    ExamsData.saveResult(examResult);

    // حفظ النتيجة لصفحة النتائج
    Utils.storage.set('last_exam_result', examResult);

    Toast.show(I18n.t('onlineExams.examSubmitted'), 'success');

    // الانتقال إلى النتائج إن كان إظهارها مفعلاً
    if (this.exam.settings.showResults) {
      Router.navigate('exam-results.html');
    } else {
      Router.navigate('online-exams.html');
    }
  }
};

// التهيئة عند جاهزية هيكل الصفحة
document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('question-card')) {
    await I18n.init();
    TakeExam.init();
    I18n.apply();
  }
});
