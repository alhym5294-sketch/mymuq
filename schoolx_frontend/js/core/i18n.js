/* تعدد اللغات — تحميل اللغة وتبديل اتجاه الواجهة */
const I18n = {
  _locale: Config.DEFAULT_LOCALE,
  _strings: {},

  init(locale) {
    const saved = Utils.storage.get('locale');
    this._locale = [locale, saved].find(l => l && Config.SUPPORTED_LOCALES.includes(l)) || Config.DEFAULT_LOCALE;
    this._strings = LocaleAr;
    this.apply();
  },

  setLocale(locale) {
    if (!Config.SUPPORTED_LOCALES.includes(locale)) return;
    this._locale = locale;
    Utils.storage.set('locale', locale);
    this.apply();
    Events.emit('locale:change', locale);
  },

  getLocale() {
    return this._locale;
  },

  isRTL() {
    return this._locale === 'ar';
  },

  t(key, params = {}) {
    const keys = key.split('.');
    let value = this._strings;
    for (const k of keys) {
      if (value && typeof value === 'object' && k in value) {
        value = value[k];
      } else {
        return key;
      }
    }
    if (typeof value !== 'string') return key;
    return value.replace(/\{\{(\w+)\}\}/g, (_, param) => params[param] ?? `{{${param}}}`);
  },

  apply() {
    const html = document.documentElement;
    html.setAttribute('lang', this._locale);
    html.setAttribute('dir', this.isRTL() ? 'rtl' : 'ltr');

    Utils.$$('[data-i18n-placeholder]').forEach(el => {
      el.placeholder = this.t(el.getAttribute('data-i18n-placeholder'));
    });

    Utils.$$('[data-i18n-title]').forEach(el => {
      el.title = this.t(el.getAttribute('data-i18n-title'));
    });

    Utils.$$('[data-i18n-html]').forEach(el => {
      el.innerHTML = this.t(el.getAttribute('data-i18n-html'));
    });

    Utils.$$('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const text = this.t(key);
      if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        if (!el.hasAttribute('data-i18n-placeholder')) {
          if (el.hasAttribute('placeholder')) {
            el.placeholder = text;
          } else {
            el.value = text;
          }
        }
      } else if (el.tagName === 'OPTION') {
        el.textContent = text;
      } else {
        el.textContent = text;
      }
    });
  }
};
