/* نظام النوافذ المنبثقة */
const Modal = {
  _activeModal: null,

  open({ title, content, footer, size = '', onClose }) {
    this.close();

    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-labelledby', 'modal-title');

    const sizeClass = size ? `modal--${size}` : '';

    overlay.innerHTML = `
      <div class="modal ${sizeClass}">
        <div class="modal__header">
          <h2 class="modal__title" id="modal-title">${Utils.escapeHtml(title || '')}</h2>
          <button class="modal__close" aria-label="إغلاق">${Icons.get('x', 'icon-md')}</button>
        </div>
        <div class="modal__body">${content || ''}</div>
        ${footer ? `<div class="modal__footer">${footer}</div>` : ''}
      </div>
    `;

    const closeModal = () => {
      overlay.classList.remove('modal-overlay--open');
      overlay.addEventListener('transitionend', () => {
        overlay.remove();
        document.body.style.overflow = '';
        this._activeModal = null;
        onClose?.();
      }, { once: true });
    };

    overlay.querySelector('.modal__close').addEventListener('click', closeModal);
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) closeModal();
    });

    document.addEventListener('keydown', function escHandler(e) {
      if (e.key === 'Escape') {
        closeModal();
        document.removeEventListener('keydown', escHandler);
      }
    });

    document.body.appendChild(overlay);
    document.body.style.overflow = 'hidden';
    this._activeModal = overlay;
    I18n.apply();

    requestAnimationFrame(() => {
      overlay.classList.add('modal-overlay--open');
      Utils.trapFocus(overlay.querySelector('.modal'));
    });

    return { close: closeModal, element: overlay };
  },

  close() {
    if (this._activeModal) {
      this._activeModal.querySelector('.modal__close')?.click();
    }
  },

  confirm({ title, message, confirmText, cancelText, onConfirm }) {
    const confirmLabel = confirmText || I18n.t('common.confirm');
    const cancelLabel = cancelText || I18n.t('common.cancel');

    const { close, element } = this.open({
      title,
      content: `<p class="text-secondary">${Utils.escapeHtml(message)}</p>`,
      footer: `
        <button class="btn btn--secondary" data-action="cancel">${Utils.escapeHtml(cancelLabel)}</button>
        <button class="btn btn--primary" data-action="confirm">${Utils.escapeHtml(confirmLabel)}</button>
      `
    });

    element.querySelector('[data-action="cancel"]').addEventListener('click', close);
    element.querySelector('[data-action="confirm"]').addEventListener('click', () => {
      onConfirm?.();
      close();
    });
  }
};
