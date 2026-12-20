/* متحكم صفحة استعادة كلمة المرور — الطلب يذهب إلى الخادم ولا يُوهِى بالنجاح */
const ForgotPasswordPage = {
  init() {
    Router.redirectIfAuthenticated();
    this.bindTheme();
    this.bindForm();
  },

  bindTheme() {
    document.getElementById('auth-theme-toggle')?.addEventListener('click', () => {
      Theme.toggle();
      const btn = document.getElementById('auth-theme-toggle');
      if (btn) btn.innerHTML = Theme.isDark() ? Icons.get('sun', 'icon-md') : Icons.get('moon', 'icon-md');
    });
  },

  bindForm() {
    const form = document.getElementById('forgot-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('email');
      const submitBtn = form.querySelector('[type="submit"]');

      Utils.$$('.form-input--error').forEach(el => el.classList.remove('form-input--error'));
      const err = document.getElementById('email-error');
      if (err) { err.hidden = true; err.textContent = ''; }

      if (!email.value.trim()) {
        email.classList.add('form-input--error');
        if (err) { err.textContent = I18n.t('auth.emailRequired'); err.hidden = false; }
        return;
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
        email.classList.add('form-input--error');
        if (err) { err.textContent = I18n.t('auth.emailInvalid'); err.hidden = false; }
        return;
      }

      submitBtn.classList.add('btn--loading');
      submitBtn.disabled = true;

      /* الخادم يرد نفس الجملة سواء وُجد البريد أو لا — لا كشف للحسابات من هنا */
      try {
        const result = await Api.post('/api/auth/forgot-password/', { email: email.value.trim() });
        document.getElementById('form-state').hidden = true;
        const success = document.getElementById('success-state');
        const detail = document.getElementById('reset-sent-detail');
        if (detail) detail.textContent = result.detail || I18n.t('auth.resetSentText');
        success.hidden = false;
        Toast.success(I18n.t('auth.resetSentTitle'));
      } catch (error) {
        this.reportFailure(error);
      } finally {
        submitBtn.classList.remove('btn--loading');
        submitBtn.disabled = false;
      }
    });
  },

  reportFailure(error) {
    if (!(error instanceof ApiError)) {
      this.setFormError(I18n.t('auth.serverRequired'));
      return;
    }
    const fields = error.fieldErrors || {};
    const message = this.asText(fields.email) || this.asText(fields.detail) ||
      error.message || I18n.t('auth.resetSendFailed');
    if (fields.email) {
      const input = document.getElementById('email');
      const err = document.getElementById('email-error');
      input?.classList.add('form-input--error');
      if (err) { err.textContent = message; err.hidden = false; }
      return;
    }
    this.setFormError(message);
  },

  setFormError(message) {
    let box = document.getElementById('forgot-alert');
    if (!box) {
      box = document.createElement('div');
      box.id = 'forgot-alert';
      box.className = 'form-error';
      const form = document.getElementById('forgot-form');
      form?.insertBefore(box, form.querySelector('button[type="submit"]'));
    }
    box.textContent = message;
    box.hidden = false;
  },

  asText(value) {
    if (Array.isArray(value)) return value.join(' ');
    return value ? String(value) : '';
  }
};
