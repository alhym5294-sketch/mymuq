/* الموجّه — دوال التنقل واكتشاف المسار النشط */
const Router = {
  getCurrentPage() {
    const path = window.location.pathname;
    const filename = path.substring(path.lastIndexOf('/') + 1) || 'index.html';
    return filename.replace('.html', '');
  },

  navigate(href) {
    window.location.href = href;
  },

  isActive(href) {
    const current = this.getCurrentPage();
    const target = href.replace('.html', '').replace(/^\.\//, '');
    return current === target;
  },

  /* الحالة تُقرأ من ذاكرة الجلسة المحمّلة من الخادم — لا تخزّن الدخول في المتصفح */
  requireAuth() {
    if (!Api.ONLINE) return true;
    if (!Session.isAuthenticated()) {
      this.navigate(Config.ROUTES.login);
      return false;
    }
    return true;
  },

  redirectIfAuthenticated() {
    if (Api.ONLINE && Session.isAuthenticated()) {
      this.navigate(Config.ROUTES.dashboard);
      return true;
    }
    return false;
  }
};
