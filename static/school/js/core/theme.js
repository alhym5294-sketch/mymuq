/* مدير السمة — الوضع النهاري والليلي مع حفظ الاختيار */
const Theme = {
  _current: null,

  init() {
    const saved = Utils.storage.get('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    this._current = saved || (prefersDark ? 'dark' : Config.DEFAULT_THEME);
    this.apply(this._current);

    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
      if (!Utils.storage.get('theme')) {
        this.apply(e.matches ? 'dark' : 'light');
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
