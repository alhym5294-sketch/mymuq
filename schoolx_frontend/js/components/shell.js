/* هيكل التطبيق — الشريط الجانبي والعلوي والتذييل ومسار التنقل */
const Shell = {
  _collapsed: false,

  init({ breadcrumbs = [], activeNav = 'dashboard' } = {}) {
    this._collapsed = Utils.storage.get('sidebar_collapsed') || false;
    this._activeNav = activeNav;
    this._breadcrumbs = breadcrumbs;
    this.render();
    this.bindEvents();
    if (this._collapsed) {
      document.getElementById('app-shell')?.classList.add('app-shell--collapsed');
    }
  },

  render() {
    const shellEl = document.getElementById('app-shell');
    if (!shellEl) return;

    const content = shellEl.querySelector('[data-page-content]');
    const pageHTML = content ? content.innerHTML : '';

    shellEl.innerHTML = `
      <div class="sidebar-overlay" id="sidebar-overlay"></div>
      <aside class="app-shell__sidebar">
        ${this._renderSidebar()}
      </aside>
      <div class="app-shell__main">
        <header class="app-shell__topbar">
          ${this._renderTopbar()}
        </header>
        <div class="app-shell__breadcrumb">
          ${this._renderBreadcrumbs()}
        </div>
        <main class="app-shell__content" id="main-content">
          ${pageHTML}
        </main>
        <footer class="app-shell__footer">
          ${this._renderFooter()}
        </footer>
      </div>
    `;
  },

  _renderSidebar() {
    const visible = (item) => !Api.ONLINE || Session.can(Config.pagePermission(item.id));
    const nav = Config.SIDEBAR_NAV
      .map(section => ({ ...section, items: section.items.filter(visible) }))
      .filter(section => section.items.length)
      .map(section => `
      <div class="sidebar__section">
        <div class="sidebar__section-title" data-i18n="${section.section}">${I18n.t(section.section)}</div>
        ${section.items.map(item => {
          const isActive = item.id === this._activeNav;
          const disabled = item.disabled ? 'opacity-50' : '';
          return `
            <a href="${item.disabled ? '#' : Utils.safeUrl(item.href)}"
               class="sidebar__item ${isActive ? 'sidebar__item--active' : ''} ${disabled}"
               ${item.disabled ? 'aria-disabled="true" onclick="return false;"' : ''}
               data-nav="${item.id}">
              <span class="sidebar__item-icon">${Icons.get(item.icon, 'icon-md')}</span>
              <span class="sidebar__nav-label" data-i18n="${item.label}">${I18n.t(item.label)}</span>
              ${item.badge ? `<span class="sidebar__badge">${item.badge}</span>` : ''}
            </a>
          `;
        }).join('')}
      </div>
    `).join('');

    return `
      <div class="sidebar">
        <div class="sidebar__header">
          <div class="sidebar__logo">
            <div class="sidebar__logo-icon">${Icons.get('school', 'icon-md')}</div>
            <div>
              <div class="sidebar__logo-text" data-i18n="app.name">${I18n.t('app.name')}</div>
              <div class="sidebar__logo-sub" data-i18n="app.tagline">${I18n.t('app.tagline')}</div>
            </div>
          </div>
        </div>
        <nav class="sidebar__nav">${nav}</nav>
        <div class="sidebar__footer">
          <button class="sidebar__collapse-btn" id="sidebar-collapse" aria-label="طي الشريط الجانبي">
            ${Icons.get('chevron-left', 'icon-md')}
          </button>
        </div>
      </div>
    `;
  },

  _renderTopbar() {
    return `
      <div class="topbar">
        <button class="topbar__menu-btn" id="mobile-menu-btn" aria-label="القائمة">
          ${Icons.get('menu', 'icon-md')}
        </button>
        <div class="topbar__search">
          <div class="form-search">
            <span class="form-search__icon">${Icons.get('search', 'icon-sm')}</span>
            <input type="search" class="form-input" id="global-search"
                   data-i18n-placeholder="search.placeholder"
                   placeholder="${I18n.t('search.placeholder')}" />
            <kbd class="topbar__search-kbd">⌘K</kbd>
          </div>
        </div>
        <div class="topbar__actions">
          <button class="topbar__action" id="theme-toggle" aria-label="تبديل المظهر">
            ${Theme.isDark() ? Icons.get('sun', 'icon-md') : Icons.get('moon', 'icon-md')}
          </button>

          <div class="dropdown">
            <button class="topbar__action" data-dropdown="notif-menu" aria-expanded="false" aria-label="الإشعارات">
              ${Icons.get('bell', 'icon-md')}
              <span class="topbar__badge">3</span>
            </button>
            <div class="dropdown__menu" id="notif-menu">
              <div class="notification-panel">
                <div class="notification-panel__header">
                  <span class="font-semibold text-sm" data-i18n="notifications.title">${I18n.t('notifications.title')}</span>
                  <button class="btn btn--link btn--sm" data-i18n="notifications.markAll">${I18n.t('notifications.markAll')}</button>
                </div>
                <div class="notification-panel__list">
                  ${this._renderNotifications()}
                </div>
                <div class="notification-panel__footer">
                  <a href="notifications.html" class="btn btn--link btn--sm" data-i18n="notifications.viewAll">${I18n.t('notifications.viewAll')}</a>
                </div>
              </div>
            </div>
          </div>

          <div class="topbar__divider"></div>

          <div class="dropdown">
            <button class="topbar__profile" data-dropdown="profile-menu" aria-expanded="false">
              <div class="topbar__avatar">${this._escape(this._profile().initials)}</div>
              <div class="topbar__profile-info">
                <span class="topbar__profile-name">${this._escape(this._profile().name)}</span>
                <span class="topbar__profile-role">${this._escape(this._profile().role)}</span>
              </div>
              ${Icons.get('chevron-down', 'icon-sm')}
            </button>
            <div class="dropdown__menu" id="profile-menu">
              <div class="dropdown__header">
                <div class="dropdown__header-title">${this._escape(this._profile().name)}</div>
                <div class="dropdown__header-subtitle">${this._escape(this._profile().email)}</div>
              </div>
              ${this._renderSchoolSwitcher()}
              <a href="settings.html" class="dropdown__item">
                ${Icons.get('settings', 'icon-sm')}
                <span data-i18n="nav.settings">${I18n.t('nav.settings')}</span>
              </a>
              <div class="dropdown__divider"></div>
              <button class="dropdown__item dropdown__item--danger" id="logout-btn">
                ${Icons.get('log-out', 'icon-sm')}
                <span data-i18n="auth.logout">${I18n.t('auth.logout')}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    `;
  },

  /* كل شيء هنا يأتي من جلسة الخادم — لا أسماء ولا أدوار مكتوبة في الكود */
  _profile() {
    if (!Api.ONLINE) {
      return { name: I18n.t('app.offlineTitle'), email: '', role: I18n.t('app.tagline'), initials: '—' };
    }
    const user = Session.user();
    const school = Session.school();
    const membership = Session.memberships()
      .find((m) => school && m.school && m.school.id === school.id) || {};
    return {
      name: user.fullName || user.email || '',
      email: user.email || '',
      role: membership.role_name || (user.isSuperuser ? I18n.t('roles.admin') : I18n.t('users.title')),
      initials: Session.initials() || '—'
    };
  },

  _renderSchoolSwitcher() {
    const memberships = Session.memberships();
    if (memberships.length < 2) return '';
    const activeId = Session.school()?.id;
    return memberships.map((m) => {
      const isActive = m.school && m.school.id === activeId;
      return `
        <button class="dropdown__item ${isActive ? 'dropdown__item--active' : ''}"
                data-school-id="${this._escape(m.school.id)}" type="button">
          ${Icons.get(isActive ? 'check-circle' : 'school', 'icon-sm')}
          <span>${this._escape(m.school.name)}</span>
        </button>`;
    }).join('');
  },

  _escape(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => (
      { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  },

  _renderNotifications() {
    const items = [
      { type: 'info', title: 'notifications.item1.title', text: 'notifications.item1.text', time: 'notifications.item1.time', unread: true },
      { type: 'success', title: 'notifications.item2.title', text: 'notifications.item2.text', time: 'notifications.item2.time', unread: true },
      { type: 'warning', title: 'notifications.item3.title', text: 'notifications.item3.text', time: 'notifications.item3.time', unread: false }
    ];
    return items.map(n => `
      <div class="notification-item ${n.unread ? 'notification-item--unread' : ''}">
        <div class="notification-item__icon notification-item__icon--${n.type}">
          ${Icons.get(n.type === 'success' ? 'check-circle' : n.type === 'warning' ? 'alert-circle' : 'info', 'icon-sm')}
        </div>
        <div class="notification-item__content">
          <div class="notification-item__title" data-i18n="${n.title}">${I18n.t(n.title)}</div>
          <div class="notification-item__text" data-i18n="${n.text}">${I18n.t(n.text)}</div>
          <div class="notification-item__time" data-i18n="${n.time}">${I18n.t(n.time)}</div>
        </div>
      </div>
    `).join('');
  },

  _renderBreadcrumbs() {
    if (!this._breadcrumbs.length) return '';
    const items = this._breadcrumbs.map((crumb, i) => {
      const isLast = i === this._breadcrumbs.length - 1;
      return `
        <li class="breadcrumb__item">
          ${i > 0 ? `<span class="breadcrumb__separator">${Icons.get('chevron-right', 'icon-xs')}</span>` : ''}
          ${isLast
            ? `<span data-i18n="${crumb.label}">${I18n.t(crumb.label)}</span>`
            : `<a href="${Utils.safeUrl(crumb.href || '#')}" class="breadcrumb__link" data-i18n="${crumb.label}">${I18n.t(crumb.label)}</a>`
          }
        </li>
      `;
    }).join('');

    return `
      <nav aria-label="مسار التنقل">
        <ol class="breadcrumb">
          <li class="breadcrumb__item">
            <a href="dashboard.html" class="breadcrumb__home" aria-label="الرئيسية">${Icons.get('home', 'icon-sm')}</a>
          </li>
          ${items}
        </ol>
      </nav>
    `;
  },

  _renderFooter() {
    return `
      <div class="footer">
        <span>&copy; ${new Date().getFullYear()} ${I18n.t('app.name')} — <span data-i18n="footer.rights">${I18n.t('footer.rights')}</span></span>
        <div class="footer__links">
          <a href="#" class="footer__link" data-i18n="footer.help">${I18n.t('footer.help')}</a>
          <a href="#" class="footer__link" data-i18n="footer.privacy">${I18n.t('footer.privacy')}</a>
          <span class="footer__version">v${Config.APP_VERSION}</span>
        </div>
      </div>
    `;
  },

  bindEvents() {
    const shell = document.getElementById('app-shell');

    document.getElementById('sidebar-collapse')?.addEventListener('click', () => {
      this._collapsed = !this._collapsed;
      shell?.classList.toggle('app-shell--collapsed', this._collapsed);
      Utils.storage.set('sidebar_collapsed', this._collapsed);
    });

    document.getElementById('mobile-menu-btn')?.addEventListener('click', () => {
      shell?.classList.add('app-shell--sidebar-open');
      document.getElementById('sidebar-overlay')?.classList.add('sidebar-overlay--visible');
    });

    document.getElementById('sidebar-overlay')?.addEventListener('click', () => {
      shell?.classList.remove('app-shell--sidebar-open');
      document.getElementById('sidebar-overlay')?.classList.remove('sidebar-overlay--visible');
    });

    document.getElementById('theme-toggle')?.addEventListener('click', () => {
      Theme.toggle();
      const btn = document.getElementById('theme-toggle');
      if (btn) btn.innerHTML = Theme.isDark() ? Icons.get('sun', 'icon-md') : Icons.get('moon', 'icon-md');
    });

    document.getElementById('logout-btn')?.addEventListener('click', async () => {
      if (!Api.ONLINE) {
        Router.navigate(Config.ROUTES.login);
        return;
      }
      try {
        await Session.logout();
      } catch (error) {
        Toast.error(I18n.t('auth.sessionExpired'), error.message);
      }
      Router.navigate(Config.ROUTES.login);
    });

    shell?.addEventListener('click', async (e) => {
      const button = e.target.closest('[data-school-id]');
      if (!button) return;
      try {
        await Session.switchSchool(Number(button.dataset.schoolId));
        Toast.success(I18n.t('app.name'), Session.school()?.name || '');
        window.location.reload();
      } catch (error) {
        Toast.error(I18n.t('auth.noAccess'), error.message);
      }
    });

    document.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        document.getElementById('global-search')?.focus();
      }
    });
  }
};
