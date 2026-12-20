/* متحكم تعيين كلمة مرور جديدة — الرمز يُتحقق منه على الخادم، والمطابقة هنا راحة للمستخدم فقط */
const ResetPasswordPage = {
  init() {
    this.token = new URLSearchParams(window.location.search).get('token') || '';
    this.bindTheme();
    this.bindPasswordToggle();
    this.bindForm();
    if (!this.token) this.showInvalid();
  },

  bindTheme() {
    document.getElementById('auth-theme-toggle')?.addEventListener('click', () => {
      Theme.toggle();
      const btn = document.getElementById('auth-theme-toggle');
      if (btn) btn.innerHTML = Theme.isDark() ? Icons.get('sun', 'icon-md') : Icons.get('moon', 'icon-md');
    });
  },

  bindPasswordToggle() {
    document.getElementById('toggle-new-password')?.addEventListener('click', () => {
      const input = document.getElementById('new_password');
      const btn = document.getElementById('toggle-new-password');
      if (!input) return;
      const isPass = input.type === 'password';
      input.type = isPass ? 'text' : 'password';
      btn.innerHTML = isPass ? Icons.get('eye-off', 'icon-sm') : Icons.get('eye', 'icon-sm');
    });
  },

  bindForm() {
    const form = document.getElementById('reset-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const submitBtn = form.querySelector('[type="submit"]');
      const password = document.getElementById('new_password');
      const confirm = document.getElementById('confirm_password');

      this.clearErrors();
      if (!this.token) return this.showInvalid();

      if (!password.value) {
        this.setError('new_password', I18n.t('auth.passwordRequired'));
        return;
      }
      if (password.value !== confirm.value) {
        this.setError('confirm_password', I18n.t('auth.passwordsMismatch'));
        return;
      }

      submitBtn.classList.add('btn--loading');
      submitBtn.disabled = true;
      try {
        const result = await Api.post('/api/auth/reset-password/', {
          token: this.token,
          new_password: password.value
        });
        document.getElementById('form-state').hidden = true;
        const detail = document.getElementById('reset-done-detail');
        if (detail) detail.textContent = result.detail || I18n.t('auth.resetDoneText');
        document.getElementById('success-state').hidden = false;
        Toast.success(I18n.t('auth.resetDoneTitle'));
      } catch (error) {
        this.reportFailure(error);
      } finally {
        submitBtn.classList.remove('btn--loading');
        submitBtn.disabled = false;
      }
    });
  },

  /* رمز منتهي أو مستعمل: الأنموذج بلا معنى — يُعاد الزائر إلى طلب رابط جديد */
  reportFailure(error) {
    if (!(error instanceof ApiError)) {
      this.setFormError(I18n.t('auth.serverRequired'));
      return;
    }
    const fields = error.fieldErrors || {};
    if (fields.token) return this.showInvalid();
    if (fields.new_password) {
      return this.setError('new_password', this.asText(fields.new_password) || error.message);
    }
    this.setFormError(this.asText(fields.detail) || error.message || I18n.t('auth.resetFailed'));
  },

  showInvalid() {
    document.getElementById('form-state').hidden = true;
    document.getElementById('invalid-state').hidden = false;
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

  setFormError(message) {
    let box = document.getElementById('reset-alert');
    if (!box) {
      box = document.createElement('div');
      box.id = 'reset-alert';
      box.className = 'form-error';
      const form = document.getElementById('reset-form');
      form?.insertBefore(box, form.querySelector('button[type="submit"]'));
    }
    box.textContent = message;
    box.hidden = false;
  },

  clearErrors() {
    Utils.$$('.form-input--error').forEach(el => el.classList.remove('form-input--error'));
    Utils.$$('.form-error').forEach(el => { el.hidden = true; el.textContent = ''; });
  },

  asText(value) {
    if (Array.isArray(value)) return value.join(' ');
    return value ? String(value) : '';
  }
};
