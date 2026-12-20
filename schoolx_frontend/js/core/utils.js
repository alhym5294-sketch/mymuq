/* الدوال المساعدة */
const Utils = {
  $(selector, parent = document) {
    return parent.querySelector(selector);
  },

  $$(selector, parent = document) {
    return [...parent.querySelectorAll(selector)];
  },

  debounce(fn, delay = 300) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delay);
    };
  },

  throttle(fn, limit = 200) {
    let inThrottle;
    return (...args) => {
      if (!inThrottle) {
        fn.apply(this, args);
        inThrottle = true;
        setTimeout(() => { inThrottle = false; }, limit);
      }
    };
  },

  storage: {
    get(key) {
      try {
        const val = localStorage.getItem(Config.STORAGE_PREFIX + key);
        return val ? JSON.parse(val) : null;
      } catch {
        return null;
      }
    },
    set(key, value) {
      localStorage.setItem(Config.STORAGE_PREFIX + key, JSON.stringify(value));
    },
    remove(key) {
      localStorage.removeItem(Config.STORAGE_PREFIX + key);
    }
  },

  formatNumber(num, locale) {
    return new Intl.NumberFormat(locale || I18n.getLocale()).format(num);
  },

  formatCurrency(amount, locale) {
    return new Intl.NumberFormat(locale || I18n.getLocale(), {
      style: 'currency',
      currency: locale === 'ar' ? 'SAR' : 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount);
  },

  formatDate(date, locale) {
    return new Intl.DateTimeFormat(locale || I18n.getLocale(), {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    }).format(date);
  },

  formatRelativeTime(date, locale) {
    const rtf = new Intl.RelativeTimeFormat(locale || I18n.getLocale(), { numeric: 'auto' });
    const diff = date - Date.now();
    const minutes = Math.round(diff / 60000);
    if (Math.abs(minutes) < 60) return rtf.format(minutes, 'minute');
    const hours = Math.round(minutes / 60);
    if (Math.abs(hours) < 24) return rtf.format(hours, 'hour');
    const days = Math.round(hours / 24);
    return rtf.format(days, 'day');
  },

  getInitials(name) {
    return name
      .split(' ')
      .map(w => w[0])
      .join('')
      .toUpperCase()
      .slice(0, 2);
  },

  escapeHtml(str) {
    return String(str ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  },

  /* تهريب آمن لقيمة تُحقن داخل سلسلة JS ضمن خاصية on*="..." */
  escapeJs(str) {
    const js = String(str ?? '')
      .replace(/\\/g, '\\\\')
      .replace(/'/g, "\\'")
      .replace(/\n/g, '\\n')
      .replace(/\r/g, '')
      .replace(/\u2028|\u2029/g, (c) => (c === '\u2028' ? '\\u2028' : '\\u2029'));
    return this.escapeHtml(js);
  },

  /* وسيط آمن لخصائص on*="fn(${Utils.jsArg(v)})": أرقام بدون اقتباس، نصوص مقتبسة ومهرّبة */
  jsArg(v) {
    if (typeof v === 'number' && Number.isFinite(v)) return String(v);
    return `'${this.escapeJs(v)}'`;
  },

  /* آمن لحقن قيمة في خاصية href/src — يمنع javascript: و data: */
  safeUrl(url) {
    const u = String(url ?? '').trim();
    if (!u) return '#';
    return /^(javascript|data|vbscript):/i.test(u) ? '#' : this.escapeHtml(u);
  },

  /* تعقيم HTML غني (محتوى محرر النصوص): يزيل السكربتات ومعالجات الأحداث والروابط الخطرة */
  sanitizeHtml(html) {
    try {
      const doc = new DOMParser().parseFromString(`<div>${String(html ?? '')}</div>`, 'text/html');
      const root = doc.body.firstElementChild;
      if (!root) return '';
      const BLOCKED = new Set(['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'LINK', 'META', 'BASE', 'TEMPLATE']);
      const walk = (el) => {
        for (const child of [...el.children]) {
          if (BLOCKED.has(child.tagName)) { child.remove(); continue; }
          for (const attr of [...child.attributes]) {
            const n = attr.name.toLowerCase();
            const v = attr.value;
            if (n.startsWith('on') || n === 'srcdoc') { child.removeAttribute(attr.name); continue; }
            if (/^(href|src|xlink:href|action|formaction)$/i.test(n)) {
              const t = v.replace(/[\u0000-\u0020]+/g, '').toLowerCase();
              const bad = /^(javascript|vbscript):/.test(t) || (/^data:/.test(t) && !/^data:image\//.test(t));
              if (bad) child.removeAttribute(attr.name);
            }
          }
          walk(child);
        }
      };
      walk(root);
      return root.innerHTML;
    } catch {
      return '';
    }
  },

  /* تعقيم خلية CSV ضد حقن الصيغ (= + - @) وعلامات الاقتباس */
  csvCell(value) {
    let s = String(value ?? '');
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  },

  generateId(prefix = 'id') {
    return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  },

  isMobile() {
    return window.innerWidth < Config.BREAKPOINTS.lg;
  },

  trapFocus(element) {
    const focusable = element.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    );
    const first = focusable[0];
    const last = focusable[focusable.length - 1];

    element.addEventListener('keydown', (e) => {
      if (e.key !== 'Tab') return;
      if (e.shiftKey) {
        if (document.activeElement === first) {
          e.preventDefault();
          last.focus();
        }
      } else {
        if (document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });

    first?.focus();
  },

  sectionLabel(section) {
    const key = String(section || '').trim().toUpperCase();
    const label = I18n.t(`sections.${key}`);
    return label === `sections.${key}` ? section : label;
  },

  classLabel(value) {
    const match = String(value || '').match(/^(\d+)\s*[-—]\s*([A-Za-z])$/);
    return match ? `${match[1]} — ${this.sectionLabel(match[2])}` : value;
  },

  termLabel(term) {
    const labels = { midterm: I18n.t('results.midterm'), final: I18n.t('results.final') };
    return labels[term] || term;
  },

  subjectCodeLabel(code) {
    const key = String(code || '').trim().toUpperCase();
    const label = I18n.t(`subjectCodes.${key}`);
    return label === `subjectCodes.${key}` ? code : label;
  },

  bloodLabel(value) {
    const raw = String(value || '').trim().toUpperCase();
    const groups = { O: 'و', A: 'أ', B: 'ب', AB: 'أب' };
    const match = raw.match(/^(O|A|B|AB)([+-])?$/);
    if (!match) return value;
    const sign = match[2] ? (match[2] === '+' ? ' موجب' : ' سالب') : '';
    return `${groups[match[1]]}${sign}`;
  }
};
// ملاحظة: شرح الرياضيات وكيفية بناء مشروع
