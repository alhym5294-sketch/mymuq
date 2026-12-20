/* دوال مشتركة للقوائم — البحث والتصفية وترقيم الجداول */
const ListHelper = {
  // بقايا متعمدة من نمط الإقلاع: ~23 صفحة تناديها قبل App.init.
  // الصلاحيات الآن تُفرض على الخادم (جلسة + PAGE_PERMISSIONS + API)،
  // فحذفها كان يُسقط TypeError قبل تهيئة الصفحة.
  ensureAuth() {
    return true;
  },

  paginate(items, page, perPage) {
    const total = items.length;
    const pages = Math.max(1, Math.ceil(total / perPage));
    const p = Math.min(Math.max(1, page), pages);
    const start = (p - 1) * perPage;
    return { page: p, pages, total, start, end: Math.min(start + perPage, total), slice: items.slice(start, start + perPage) };
  },

  renderPagination(el, state, onPage) {
    if (!el) return;
    const { page, pages, total, start, end } = state;
    const from = total ? start + 1 : 0;
    let buttons = '';
    for (let i = 1; i <= pages; i++) {
      if (pages > 7 && Math.abs(i - page) > 2 && i !== 1 && i !== pages) {
        if (i === 2 || i === pages - 1) buttons += `<span class="pagination__ellipsis">…</span>`;
        continue;
      }
      buttons += `<button type="button" class="pagination__btn ${i === page ? 'pagination__btn--active' : ''}" data-page="${i}">${i}</button>`;
    }
    el.innerHTML = `
      <div class="pagination">
        <div class="pagination__info">${I18n.t('common.showing')} ${from}–${end} ${I18n.t('common.of')} ${total}</div>
        <div class="pagination__nav">
          <button type="button" class="pagination__btn" data-page="prev" ${page <= 1 ? 'disabled' : ''}>${Icons.get('chevron-left', 'icon-sm')}</button>
          ${buttons}
          <button type="button" class="pagination__btn" data-page="next" ${page >= pages ? 'disabled' : ''}>${Icons.get('chevron-right', 'icon-sm')}</button>
        </div>
      </div>`;
    el.querySelectorAll('[data-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        const v = btn.getAttribute('data-page');
        if (v === 'prev') onPage(page - 1);
        else if (v === 'next') onPage(page + 1);
        else onPage(Number(v));
      });
    });
  },

  statusBadge(status) {
    const map = {
      active: ['active', 'common.active'],
      inactive: ['inactive', 'common.inactive'],
      pending: ['pending', 'common.pending'],
      paid: ['active', 'finance.paid'],
      unpaid: ['inactive', 'finance.unpaid'],
      partial: ['pending', 'finance.partial'],
      overdue: ['inactive', 'finance.overdue'],
      draft: ['pending', 'common.pending'],
      published: ['active', 'common.active'],
      closed: ['inactive', 'common.inactive'],
      issued: ['active', 'common.active'],
      available: ['active', 'common.active'],
      borrowed: ['pending', 'finance.partial'],
      open: ['pending', 'common.pending']
    };
    const [cls, key] = map[status] || ['inactive', 'common.status'];
    return `<span class="table__status table__status--${cls}" data-i18n="${key}">${I18n.t(key)}</span>`;
  }
};
