/* نظام التنبيهات المنبثقة */
const Toast = {
  _container: null,

  init() {
    if (this._container) return;
    this._container = document.createElement('div');
    this._container.className = 'toast-container';
    this._container.setAttribute('role', 'alert');
    this._container.setAttribute('aria-live', 'polite');
    document.body.appendChild(this._container);
  },

  show({ type = 'info', title, message, duration = Config.TOAST_DURATION }) {
    this.init();

    const iconMap = {
      success: 'check-circle',
      warning: 'alert-circle',
      danger: 'alert-circle',
      info: 'info'
    };

    const toast = document.createElement('div');
    toast.className = `toast toast--${type}`;
    toast.innerHTML = `
      <span class="toast__icon">${Icons.get(iconMap[type], 'icon-md')}</span>
      <div class="toast__content">
        ${title ? `<div class="toast__title">${Utils.escapeHtml(title)}</div>` : ''}
        ${message ? `<div class="toast__message">${Utils.escapeHtml(message)}</div>` : ''}
      </div>
      <button class="toast__close" aria-label="إغلاق">${Icons.get('x', 'icon-sm')}</button>
    `;

    const close = () => {
      toast.classList.add('toast--exit');
      toast.addEventListener('animationend', () => toast.remove());
    };

    toast.querySelector('.toast__close').addEventListener('click', close);
    this._container.appendChild(toast);

    if (duration > 0) {
      setTimeout(close, duration);
    }

    return close;
  },

  success(title, message) { return this.show({ type: 'success', title, message }); },
  warning(title, message) { return this.show({ type: 'warning', title, message }); },
  error(title, message) { return this.show({ type: 'danger', title, message }); },
  info(title, message) { return this.show({ type: 'info', title, message }); }
};
