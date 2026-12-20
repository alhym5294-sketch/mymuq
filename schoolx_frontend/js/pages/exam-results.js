/* منطق صفحة نتائج الامتحان */
const ExamResults = {
  result: null,
  exam: null,

  init() {
    const result = Utils.storage.get('last_exam_result');
    if (!result) {
      document.getElementById('no-results').hidden = false;
      document.getElementById('answers-review').innerHTML = '';
      return;
    }

    this.result = result;
    this.exam = ExamsData.getExamById(result.examId);

    // ضبط معلومات الصفحة
    document.getElementById('result-subtitle').textContent = `${result.examName} - ${result.studentName}`;

    // عرض الدرجة
    document.getElementById('result-score').textContent = `${result.score}/${this.exam?.totalMarks || 100}`;
    document.getElementById('result-percentage').textContent = `${result.percentage}%`;

    const statusElement = document.getElementById('result-status');
    statusElement.textContent = result.passed ? I18n.t('results.pass') : I18n.t('results.fail');
    statusElement.className = `result-score-card__status badge badge--${result.passed ? 'success' : 'danger'}`;

    // تحديث أيقونة بطاقة النتيجة
    const iconElement = document.querySelector('.result-score-card__icon');
    iconElement.className = `result-score-card__icon result-score-card__icon--${result.passed ? 'success' : 'danger'}`;

    // عرض الإحصاءات
    this.renderStats();

    // عرض مراجعة الإجابات
    this.renderAnswersReview();

    // ربط الأحداث
    this.bindEvents();
  },

  bindEvents() {
    document.getElementById('btn-print')?.addEventListener('click', () => {
      window.print();
    });
  },

  renderStats() {
    const results = ExamsData.getResults(this.result.examId);

    if (results.length === 0) {
      document.getElementById('stat-average').textContent = '-';
      document.getElementById('stat-highest').textContent = '-';
      document.getElementById('stat-lowest').textContent = '-';
      document.getElementById('stat-attempts').textContent = '1';
      document.getElementById('stat-pass-rate').textContent = this.result.passed ? '100%' : '0%';
      return;
    }

    const scores = results.map(r => r.percentage);
    const average = Math.round(scores.reduce((a, b) => a + b, 0) / scores.length);
    const highest = Math.max(...scores);
    const lowest = Math.min(...scores);
    const passed = results.filter(r => r.passed).length;
    const passRate = Math.round((passed / results.length) * 100);

    document.getElementById('stat-average').textContent = `${average}%`;
    document.getElementById('stat-highest').textContent = `${highest}%`;
    document.getElementById('stat-lowest').textContent = `${lowest}%`;
    document.getElementById('stat-attempts').textContent = results.length;
    document.getElementById('stat-pass-rate').textContent = `${passRate}%`;
  },

  renderAnswersReview() {
    if (!this.exam) return;

    const container = document.getElementById('answers-review');
    const answerLetterLabels = { A: 'أ', B: 'ب', C: 'ج', D: 'د' };
    container.innerHTML = this.exam.questions.map((question, index) => {
      const userAnswer = this.result.answers[index];
      const isCorrect = userAnswer === question.correctAnswer;
      const isAutoGraded = question.type === 'multipleChoice' || question.type === 'trueFalse';

      return `
        <div class="answer-item ${isAutoGraded ? (isCorrect ? 'answer-item--correct' : 'answer-item--incorrect') : ''}">
          <div class="answer-item__question">
            <span class="answer-item__number">${index + 1}.</span>
            <span class="answer-item__text">${Utils.escapeHtml(question.text)}</span>
          </div>
          <div class="answer-item__response">
            <div class="answer-item__label" data-i18n="onlineExams.yourAnswer">${I18n.t('onlineExams.yourAnswer')}</div>
            <div class="answer-item__value">${Utils.escapeHtml(answerLetterLabels[userAnswer] || userAnswer || 'لم تتم الإجابة')}</div>
            ${isAutoGraded ? `
              <div class="answer-item__label" data-i18n="onlineExams.correctAnswer">${I18n.t('onlineExams.correctAnswer')}</div>
              <div class="answer-item__value">${Utils.escapeHtml(answerLetterLabels[question.correctAnswer] || question.correctAnswer)}</div>
              <div class="answer-item__points badge badge--${isCorrect ? 'success' : 'danger'}">
                ${Utils.escapeHtml(isCorrect ? `+${question.marks}` : '0')}
              </div>
            ` : `
              <div class="answer-item__points badge badge--warning">بانتظار التصحيح اليدوي</div>
            `}
          </div>
        </div>
      `;
    }).join('');
  }
};

// التهيئة عند جاهزية هيكل الصفحة
document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('answers-review')) {
    await I18n.init();
    ExamResults.init();
    I18n.apply();
  }
});
