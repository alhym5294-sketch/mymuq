/* متحكم صفحة تسجيل الدخول — التحقق يتم على الخادم فقط */
const LoginPage = {
  init() {
    this.bindTheme();
    this.bindPasswordToggle();
    this.bindForm();
    this.checkExistingSession();
    this.warnIfOffline();
  },

  async checkExistingSession() {
    const session = await Session.load();
    if (session && session.user) Router.navigate(Config.ROUTES.dashboard);
  },

  warnIfOffline() {
    if (Api.ONLINE) return;
    this.setFormError(I18n.t('auth.serverRequired'));
  },

  bindTheme() {
    document.getElementById('auth-theme-toggle')?.addEventListener('click', () => {
      Theme.toggle();
      const btn = document.getElementById('auth-theme-toggle');
      if (btn) btn.innerHTML = Theme.isDark() ? Icons.get('sun', 'icon-md') : Icons.get('moon', 'icon-md');
    });
  },

  bindPasswordToggle() {
    document.getElementById('toggle-password')?.addEventListener('click', () => {
      const input = document.getElementById('password');
      const btn = document.getElementById('toggle-password');
      if (!input) return;
      const isPass = input.type === 'password';
      input.type = isPass ? 'text' : 'password';
      btn.innerHTML = isPass ? Icons.get('eye-off', 'icon-sm') : Icons.get('eye', 'icon-sm');
    });
  },

  bindForm() {
    const form = document.getElementById('login-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('email');
      const password = document.getElementById('password');
      const submitBtn = form.querySelector('[type="submit"]');
      let valid = true;

      this.clearErrors();

      if (!email.value.trim()) {
        this.setError('email', I18n.t('auth.emailRequired'));
        valid = false;
      } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
        this.setError('email', I18n.t('auth.emailInvalid'));
        valid = false;
      }

      if (!password.value) {
        this.setError('password', I18n.t('auth.passwordRequired'));
        valid = false;
      }

      if (!valid) return;

      this.setLoading(submitBtn, true);
      try {
        const session = await Session.login(email.value.trim(), password.value);
        if (!session.activeSchool) {
          this.setFormError(I18n.t('auth.noMembership'));
          return;
        }
        Toast.success(I18n.t('auth.welcomeBack'), session.user.fullName);
        Router.navigate(Config.ROUTES.dashboard);
      } catch (error) {
        this.reportFailure(error, submitBtn);
      } finally {
        this.setLoading(submitBtn, false);
      }
    });
  },

  /* الخادم يرفض بيانات الدخول الخاطئة — والرسالة العربية تأتي منه لا من المتصفح */
  reportFailure(error, submitBtn) {
    submitBtn.classList.remove('btn--loading');
    submitBtn.disabled = false;
    if (!(error instanceof ApiError)) {
      this.setFormError(I18n.t('auth.serverRequired'));
      return;
    }
    const fields = error.fieldErrors || {};
    if (fields.email) return this.setError('email', this.asText(fields.email));
    if (fields.password) return this.setError('password', this.asText(fields.password));
    this.setFormError(this.asText(fields.detail || fields.non_field_errors) ||
      error.message || I18n.t('auth.signingInFailed'));
  },

  asText(value) {
    if (Array.isArray(value)) return value.join(' ');
    return value ? String(value) : '';
  },

  setLoading(button, isLoading) {
    if (!button) return;
    button.classList.toggle('btn--loading', isLoading);
    button.disabled = isLoading;
  },

  setFormError(message) {
    let box = document.getElementById('login-alert');
    if (!box) {
      box = document.createElement('div');
      box.id = 'login-alert';
      box.className = 'form-error';
      const form = document.getElementById('login-form');
      form?.insertBefore(box, form.querySelector('button[type="submit"]'));
    }
    box.textContent = message;
    box.hidden = false;
  },

  setError(field, message) {
    const input = document.getElementById(field);
    const err = document.getElementById(`${field}-error`);
    input?.classList.add('form-input--error');
    if (err) {
      err.textContent = message;
      err.hidden = false;
    }
  },

  clearErrors() {
    Utils.$$('.form-input--error').forEach(el => el.classList.remove('form-input--error'));
    Utils.$$('.form-error').forEach(el => { el.hidden = true; el.textContent = ''; });
  }
};
