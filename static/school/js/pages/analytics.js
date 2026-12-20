/* صفحة الإحصائيات — ترسم بمخططات Canvas المحلية (js/components/charts.js)
   بدل Chart.js الخارجية. البيانات المعروضة تجريبية حتى يوفر خادم التقارير
   نقاط تجميع فعلية؛ المدخل الوحيد للتنفيذ هو App.init عبر pageModules. */
const AnalyticsPage = {
  _months: ['أيلول', 'تشرين الأول', 'تشرين الثاني', 'كانون الأول', 'كانون الثاني', 'شباط'],

  _data() {
    return {
      performance: [
        { label: 'الابتدائية', data: [85, 87, 89, 88, 90, 92] },
        { label: 'المتوسطة', data: [82, 84, 85, 86, 87, 88] },
        { label: 'الثانوية', data: [78, 80, 82, 83, 84, 86] }
      ],
      grades: [25, 35, 22, 12, 6],
      attendance: [92, 94, 91, 93, 95, 92],
      subjects: [85, 88, 92, 80, 87, 90],
      behavior: [65, 20, 10, 3, 2],
      financeFees: [45, 52, 48, 55, 60, 58],
      financeSpend: [35, 38, 40, 42, 45, 43]
    };
  },

  init() {
    this.renderCharts();
    this.bindEvents();
    Events.on('theme:change', () => this.renderCharts());
  },

  _palette() {
    const s = getComputedStyle(document.documentElement);
    return [1, 2, 3, 4, 5].map(i => s.getPropertyValue(`--color-chart-${i}`).trim() || '#6366f1');
  },

  renderCharts() {
    const d = this._data();
    const colors = this._palette();
    const el = (id) => document.getElementById(id);

    if (el('performanceChart')) {
      Charts.line(el('performanceChart'), {
        labels: this._months,
        datasets: d.performance.map((s, i) => ({ data: s.data, color: colors[i], fill: i === 0 }))
      });
    }
    if (el('gradesChart')) {
      Charts.doughnut(el('gradesChart'), { data: d.grades, labels: { center: 'الدرجات' } });
    }
    if (el('attendanceChart')) {
      Charts.bar(el('attendanceChart'), {
        labels: ['أسبوع 1', 'أسبوع 2', 'أسبوع 3', 'أسبوع 4', 'أسبوع 5', 'أسبوع 6'],
        data: d.attendance
      });
    }
    if (el('subjectsChart')) {
      Charts.bar(el('subjectsChart'), {
        labels: ['رياضيات', 'علوم', 'عربي', 'إنجليزي', 'اجتماعيات', 'إسلامية'],
        data: d.subjects
      });
    }
    if (el('behaviorChart')) {
      Charts.doughnut(el('behaviorChart'), { data: d.behavior, labels: { center: 'السلوك' } });
    }
    if (el('financeChart')) {
      Charts.line(el('financeChart'), {
        labels: this._months,
        datasets: [
          { data: d.financeFees, color: colors[2], fill: true },
          { data: d.financeSpend, color: colors[4] }
        ]
      });
    }
  },

  bindEvents() {
    document.getElementById('btn-filter')?.addEventListener('click', () => this.showFilterModal());
    document.getElementById('btn-export')?.addEventListener('click', () => this.showExportModal());
    ['year-filter', 'stage-filter', 'grade-filter', 'period-filter'].forEach((id) => {
      document.getElementById(id)?.addEventListener('change', () => this.renderCharts());
    });
  },

  showFilterModal() {
    Modal.open({
      title: 'تصفية البيانات',
      content: `
        <div class="form-group">
          <label class="form-label" for="report-type">نوع التقرير</label>
          <select class="form-select" id="report-type">
            <option>الأداء الأكاديمي</option>
            <option>الحضور والغياب</option>
            <option>السلوك</option>
            <option>المالية</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">المدة</label>
          <div style="display:flex;gap:8px">
            <input type="date" class="form-input" />
            <input type="date" class="form-input" />
          </div>
        </div>`,
      footer: `
        <button class="btn btn--secondary" id="modal-cancel-filter">إلغاء</button>
        <button class="btn btn--primary" id="modal-apply-filter">تطبيق</button>`
    });
    document.getElementById('modal-cancel-filter')?.addEventListener('click', () => Modal.close());
    document.getElementById('modal-apply-filter')?.addEventListener('click', () => {
      Modal.close();
      this.renderCharts();
      Toast.success('تم تحديث البيانات');
    });
  },

  showExportModal() {
    Modal.open({
      title: 'تصدير التقرير',
      content: `
        <div style="display:flex;flex-direction:column;gap:10px">
          <button class="btn btn--secondary" data-export="pdf">PDF — تقرير بصيغة PDF</button>
          <button class="btn btn--secondary" data-export="excel">Excel — ملف بيانات</button>
          <button class="btn btn--secondary" data-export="csv">CSV — ملف للتحليل</button>
        </div>`
    });
    document.querySelectorAll('[data-export]').forEach(btn =>
      btn.addEventListener('click', () => this.exportTo(btn.dataset.export)));
  },

  /* CSV حقيقي يُبنى من جدول تفاصيل الأداء في الصفحة بدل محاكاة فارغة */
  exportTo(format) {
    if (format !== 'csv') {
      Toast.info('تنبيه', 'تصدير PDF/Excel يحتاج طبقة تقارير على الخادم — المتاح حالياً CSV.');
      Modal.close();
      return;
    }
    const table = document.querySelector('table');
    Modal.close();
    if (!table) return;
    const rows = [...table.querySelectorAll('tr')].map(tr =>
      [...tr.querySelectorAll('th,td')].map(c => `"${(c.textContent || '').trim()}"`).join(','));
    const blob = new Blob([`${rows.join('\n')}`], { type: 'text/csv;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'analytics.csv';
    link.click();
    URL.revokeObjectURL(link.href);
    Toast.success('تم تصدير التقرير');
  }
};
