/* مدير السمة — الوضع النهاري والليلي مع حفظ الاختيار */
const Theme = {
  _current: null,

  init() {
    let saved = Utils.storage.get('theme') || localStorage.getItem('dalal_theme') || localStorage.getItem('platform-theme');
    if (saved === 'white') saved = 'light';
    if (saved === 'dark-blue') saved = 'navy';
    this._current = saved || (typeof Config !== 'undefined' && Config.DEFAULT_THEME) || 'light';
    this.apply(this._current);

    window.addEventListener('storage', (e) => {
      if (e.key === 'theme' || e.key === 'dalal_theme' || e.key === 'platform-theme') {
        let updated = localStorage.getItem('theme') || localStorage.getItem('dalal_theme') || localStorage.getItem('platform-theme');
        if (updated === 'white') updated = 'light';
        if (updated === 'dark-blue') updated = 'navy';
        if (updated && updated !== this._current) {
          this.apply(updated);
        }
      }
    });
  },

  get() {
    return this._current;
  },

  apply(theme) {
    this._current = theme;
    document.documentElement.setAttribute('data-theme', theme);
    Utils.storage.set('theme', theme);
    localStorage.setItem('theme', theme);
    localStorage.setItem('platform-theme', theme);
    localStorage.setItem('dalal_theme', (theme === 'light') ? 'white' : ((theme === 'navy') ? 'dark-blue' : theme));
    Events.emit('theme:change', theme);
  },

  toggle() {
    const next = this._current === 'light' ? 'dark' : 'light';
    this.apply(next);
    return next;
  },

  isDark() {
    return this._current === 'dark';
  }
};
