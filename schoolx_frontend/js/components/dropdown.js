/* مكوّن القوائم المنسدلة */
const Dropdown = {
  _openMenu: null,

  init() {
    document.addEventListener('click', (e) => {
      const trigger = e.target.closest('[data-dropdown]');
      if (trigger) {
        e.stopPropagation();
        const menuId = trigger.getAttribute('data-dropdown');
        const menu = document.getElementById(menuId);
        if (!menu) return;
        const isOpen = menu.classList.contains('dropdown__menu--open');
        this.closeAll();
        if (!isOpen) this.open(menu, trigger);
        return;
      }
      if (!e.target.closest('.dropdown__menu')) {
        this.closeAll();
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') this.closeAll();
    });
  },

  open(menu, trigger) {
    menu.classList.add('dropdown__menu--open');
    trigger?.setAttribute('aria-expanded', 'true');
    this._openMenu = menu;
  },

  close(menu) {
    menu.classList.remove('dropdown__menu--open');
    const trigger = document.querySelector(`[data-dropdown="${menu.id}"]`);
    trigger?.setAttribute('aria-expanded', 'false');
    if (this._openMenu === menu) this._openMenu = null;
  },

  closeAll() {
    Utils.$$('.dropdown__menu--open').forEach(m => this.close(m));
  }
};
