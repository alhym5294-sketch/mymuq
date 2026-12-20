/* صفحة المقصف — الوجبات والتغذية والحميات الخاصة */
const CafeteriaPage = {
  _filtered: [],
  _page: 1,
  _perPage: 10,

  init() {
    CafeteriaData.init();
    this._filtered = [...CafeteriaData.list];
    this.renderStats();
    this.renderTable();
    this.bindFilters();
  },

  refresh() {
    CafeteriaData.init();
    this._page = 1;
    const search = document.getElementById('meal-search');
    const category = document.getElementById('filter-category');
    const diet = document.getElementById('filter-diet');
    const q = (search?.value || '').toLowerCase().trim();
    this._filtered = CafeteriaData.list.filter(item => {
      const matchQ = !q || [item.name, item.nameAr, item.description, item.ingredients.join(' ')].some(v => (v || '').toLowerCase().includes(q));
      const matchCategory = !category?.value || item.category === category.value;
      const matchDiet = !diet?.value || item.specialDiet === diet.value;
      return matchQ && matchCategory && matchDiet;
    });
    this.renderStats();
    this.renderTable();
  },

  renderStats() {
    const stats = CafeteriaData.getStats();
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('stat-meals', stats.total);
    set('stat-calories', stats.avgCalories);
    set('stat-special', stats.special);
    set('stat-active', stats.active);
  },

  bindFilters() {
    const search = document.getElementById('meal-search');
    const category = document.getElementById('filter-category');
    const diet = document.getElementById('filter-diet');

    const apply = Utils.debounce(() => this.refresh(), 200);
    [search, category, diet].forEach(el => {
      el?.addEventListener('input', apply);
      el?.addEventListener('change', apply);
    });

    document.getElementById('btn-add-meal')?.addEventListener('click', () => {
      this.openMealModal();
    });

    document.getElementById('btn-export-meals')?.addEventListener('click', () => {
      this.exportCsv();
    });
  },

  openMealModal(meal = null) {
    const isEdit = !!meal;
    Modal.open({
      title: isEdit ? I18n.t('cafeteria.editMeal') : I18n.t('cafeteria.addMeal'),
      content: `
        <form id="meal-form" novalidate>
          <div class="form-group">
            <label class="form-label form-label--required" for="meal-name" data-i18n="cafeteria.mealName">${I18n.t('cafeteria.mealName')}</label>
            <input type="text" id="meal-name" name="name" class="form-input" value="${Utils.escapeHtml(meal?.name || '')}" required />
          </div>
          <div class="form-group">
            <label class="form-label form-label--required" for="meal-category" data-i18n="cafeteria.category">${I18n.t('cafeteria.category')}</label>
            <select id="meal-category" name="category" class="form-select" required>
              <option value="breakfast" ${meal?.category === 'breakfast' ? 'selected' : ''} data-i18n="cafeteria.breakfast">${I18n.t('cafeteria.breakfast')}</option>
              <option value="lunch" ${meal?.category === 'lunch' ? 'selected' : ''} data-i18n="cafeteria.lunch">${I18n.t('cafeteria.lunch')}</option>
              <option value="snack" ${meal?.category === 'snack' ? 'selected' : ''} data-i18n="cafeteria.snack">${I18n.t('cafeteria.snack')}</option>
              <option value="dinner" ${meal?.category === 'dinner' ? 'selected' : ''} data-i18n="cafeteria.dinner">${I18n.t('cafeteria.dinner')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-calories" data-i18n="cafeteria.calories">${I18n.t('cafeteria.calories')}</label>
            <input type="number" id="meal-calories" name="calories" class="form-input" value="${meal?.calories || 0}" min="0" />
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-protein" data-i18n="cafeteria.protein">${I18n.t('cafeteria.protein')}</label>
            <input type="number" id="meal-protein" name="protein" class="form-input" value="${meal?.protein || 0}" min="0" />
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-carbs" data-i18n="cafeteria.carbs">${I18n.t('cafeteria.carbs')}</label>
            <input type="number" id="meal-carbs" name="carbs" class="form-input" value="${meal?.carbs || 0}" min="0" />
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-fat" data-i18n="cafeteria.fat">${I18n.t('cafeteria.fat')}</label>
            <input type="number" id="meal-fat" name="fat" class="form-input" value="${meal?.fat || 0}" min="0" />
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-special-diet" data-i18n="cafeteria.specialDiet">${I18n.t('cafeteria.specialDiet')}</label>
            <select id="meal-special-diet" name="specialDiet" class="form-select">
              <option value="none" ${!meal?.specialDiet || meal?.specialDiet === 'none' ? 'selected' : ''} data-i18n="cafeteria.none">${I18n.t('cafeteria.none')}</option>
              <option value="vegetarian" ${meal?.specialDiet === 'vegetarian' ? 'selected' : ''} data-i18n="cafeteria.vegetarian">${I18n.t('cafeteria.vegetarian')}</option>
              <option value="vegan" ${meal?.specialDiet === 'vegan' ? 'selected' : ''} data-i18n="cafeteria.vegan">${I18n.t('cafeteria.vegan')}</option>
              <option value="gluten-free" ${meal?.specialDiet === 'gluten-free' ? 'selected' : ''} data-i18n="cafeteria.glutenFree">${I18n.t('cafeteria.glutenFree')}</option>
              <option value="halal" ${meal?.specialDiet === 'halal' ? 'selected' : ''} data-i18n="cafeteria.halal">${I18n.t('cafeteria.halal')}</option>
              <option value="allergen-free" ${meal?.specialDiet === 'allergen-free' ? 'selected' : ''} data-i18n="cafeteria.allergenFree">${I18n.t('cafeteria.allergenFree')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-status" data-i18n="common.status">${I18n.t('common.status')}</label>
            <select id="meal-status" name="status" class="form-select">
              <option value="active" ${meal?.status === 'active' ? 'selected' : ''} data-i18n="common.active">${I18n.t('common.active')}</option>
              <option value="inactive" ${meal?.status === 'inactive' ? 'selected' : ''} data-i18n="common.inactive">${I18n.t('common.inactive')}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-description" data-i18n="cafeteria.description">${I18n.t('cafeteria.description')}</label>
            <textarea id="meal-description" name="description" class="form-textarea" rows="3">${Utils.escapeHtml(meal?.description || '')}</textarea>
          </div>
          <div class="form-group">
            <label class="form-label" for="meal-ingredients" data-i18n="cafeteria.ingredients">${I18n.t('cafeteria.ingredients')}</label>
            <input type="text" id="meal-ingredients" name="ingredients" class="form-input" value="${Utils.escapeHtml(meal?.ingredients ? meal.ingredients.join(', ') : '')}" placeholder="مثال: دجاج، أرز، خضار" />
          </div>
        </form>
      `,
      actions: [
        { label: I18n.t('common.cancel'), type: 'secondary', action: () => Modal.close() },
        { label: isEdit ? I18n.t('common.save') : I18n.t('common.add'), type: 'primary', action: () => this.saveMeal(meal?.id) }
      ]
    });
  },

  saveMeal(id) {
    const name = document.getElementById('meal-name').value.trim();
    const category = document.getElementById('meal-category').value;
    const calories = parseInt(document.getElementById('meal-calories').value) || 0;
    const protein = parseInt(document.getElementById('meal-protein').value) || 0;
    const carbs = parseInt(document.getElementById('meal-carbs').value) || 0;
    const fat = parseInt(document.getElementById('meal-fat').value) || 0;
    const specialDiet = document.getElementById('meal-special-diet').value;
    const status = document.getElementById('meal-status').value;
    const description = document.getElementById('meal-description').value.trim();
    const ingredientsStr = document.getElementById('meal-ingredients').value.trim();
    const ingredients = ingredientsStr ? ingredientsStr.split(',').map(i => i.trim()).filter(i => i) : [];

    if (!name || !category) {
      Toast.error(I18n.t('cafeteria.requiredFields'));
      return;
    }

    const data = {
      name,
      category,
      calories,
      protein,
      carbs,
      fat,
      specialDiet,
      status,
      description,
      ingredients
    };

    if (id) {
      CafeteriaData.update(id, data);
      Toast.success(I18n.t('cafeteria.updateSuccess'));
    } else {
      CafeteriaData.add(data);
      Toast.success(I18n.t('cafeteria.addSuccess'));
    }

    Modal.close();
    this.refresh();
  },

  exportCsv() {
    const rows = [['الرقم', 'الاسم', 'الفئة', 'السعرات الحرارية', 'البروتين', 'الكربوهيدرات', 'الدهون', 'النظام الغذائي الخاص', 'الحالة']];
    CafeteriaData.list.forEach(item => {
      rows.push([item.id, item.name, this._getCategoryLabel(item.category), item.calories, item.protein, item.carbs, item.fat, this._getDietLabel(item.specialDiet), this._getStatusLabel(item.status)]);
    });
    const csv = rows.map(r => r.map(c => Utils.csvCell(c)).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `وجبات-المقصف_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    Toast.success(I18n.t('common.export'), a.download);
  },

  renderTable() {
    const tbody = document.getElementById('meals-tbody');
    const empty = document.getElementById('meals-empty');
    const pagination = document.getElementById('meals-pagination');
    if (!tbody) return;

    const total = this._filtered.length;
    const start = (this._page - 1) * this._perPage;
    const pageItems = this._filtered.slice(start, start + this._perPage);

    if (!total) {
      tbody.innerHTML = '';
      empty?.removeAttribute('hidden');
      if (pagination) pagination.innerHTML = '';
      return;
    }
    empty?.setAttribute('hidden', '');

    tbody.innerHTML = pageItems.map(item => {
      const categoryLabel = this._getCategoryLabel(item.category);
      const dietLabel = this._getDietLabel(item.specialDiet);
      const statusClass = item.status === 'active' ? 'active' : 'inactive';
      const icon = this._getCategoryIcon(item.category);
      return `
        <tr>
          <td>
            <div class="table__file-cell">
              <div class="table__file-icon">${icon}</div>
              <div>
                <div class="font-medium">${Utils.escapeHtml(item.name)}</div>
                <div class="caption">${Utils.escapeHtml(item.id)}</div>
              </div>
            </div>
          </td>
          <td><span class="table__badge">${Utils.escapeHtml(categoryLabel)}</span></td>
          <td>${item.calories}</td>
          <td>${item.protein} غ</td>
          <td>${item.carbs} غ</td>
          <td>${item.fat} غ</td>
          <td><span class="table__badge">${Utils.escapeHtml(dietLabel)}</span></td>
          <td><span class="table__status table__status--${statusClass}">${item.status === 'active' ? I18n.t('common.active') : I18n.t('common.inactive')}</span></td>
          <td class="table__cell--actions">
            <div class="btn-group">
              <button type="button" class="btn btn--ghost btn--sm" data-view="${Utils.escapeHtml(item.id)}">${I18n.t('common.view')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-nutrition="${Utils.escapeHtml(item.id)}">${I18n.t('cafeteria.nutrition')}</button>
              <button type="button" class="btn btn--ghost btn--sm" data-edit="${Utils.escapeHtml(item.id)}">${I18n.t('common.edit')}</button>
              <button type="button" class="btn btn--ghost btn--sm btn--danger" data-delete="${Utils.escapeHtml(item.id)}">${I18n.t('common.delete')}</button>
            </div>
          </td>
        </tr>`;
    }).join('');

    tbody.querySelectorAll('[data-view]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = CafeteriaData.getById(btn.getAttribute('data-view'));
        this.viewMeal(item);
      });
    });

    tbody.querySelectorAll('[data-nutrition]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = CafeteriaData.getById(btn.getAttribute('data-nutrition'));
        this.viewNutrition(item);
      });
    });

    tbody.querySelectorAll('[data-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const item = CafeteriaData.getById(btn.getAttribute('data-edit'));
        this.openMealModal(item);
      });
    });

    tbody.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-delete');
        if (confirm(I18n.t('cafeteria.deleteConfirm'))) {
          CafeteriaData.delete(id);
          Toast.success(I18n.t('cafeteria.deleteSuccess'));
          this.refresh();
        }
      });
    });

    this.renderPagination(total, pagination);
  },

  _getCategoryLabel(category) {
    const labels = {
      breakfast: I18n.t('cafeteria.breakfast'),
      lunch: I18n.t('cafeteria.lunch'),
      snack: I18n.t('cafeteria.snack'),
      dinner: I18n.t('cafeteria.dinner')
    };
    return labels[category] || category;
  },

  _getStatusLabel(status) {
    const labels = {
      active: I18n.t('common.active'),
      inactive: I18n.t('common.inactive')
    };
    return labels[status] || status;
  },

  _getDietLabel(diet) {
    const labels = {
      none: I18n.t('cafeteria.none'),
      vegetarian: I18n.t('cafeteria.vegetarian'),
      vegan: I18n.t('cafeteria.vegan'),
      'gluten-free': I18n.t('cafeteria.glutenFree'),
      halal: I18n.t('cafeteria.halal'),
      'allergen-free': I18n.t('cafeteria.allergenFree')
    };
    return labels[diet] || diet;
  },

  _getCategoryIcon(category) {
    const icons = {
      breakfast: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><line x1="6" y1="1" x2="6" y2="4"/><line x1="10" y1="1" x2="10" y2="4"/><line x1="14" y1="1" x2="14" y2="4"/></svg>',
      lunch: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><circle cx="9" cy="12" r="2"/><circle cx="15" cy="12" r="2"/></svg>',
      snack: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5"/><path d="M8.5 8.5a2.5 2.5 0 0 0-4.5 0 2.5 2.5 0 0 0 4.5 0z"/><path d="M15.5 15.5a2.5 2.5 0 0 0-4.5 0 2.5 2.5 0 0 0 4.5 0z"/></svg>',
      dinner: '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2v0a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/></svg>'
    };
    return icons[category] || icons.lunch;
  },

  viewMeal(item) {
    if (!item) return;
    Modal.open({
      title: item.name,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.id">${I18n.t('cafeteria.id')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.id)}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.category">${I18n.t('cafeteria.category')}</span>
            <span class="detail-value">${Utils.escapeHtml(this._getCategoryLabel(item.category))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.specialDiet">${I18n.t('cafeteria.specialDiet')}</span>
            <span class="detail-value">${Utils.escapeHtml(this._getDietLabel(item.specialDiet))}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.description">${I18n.t('cafeteria.description')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.description || '—')}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.ingredients">${I18n.t('cafeteria.ingredients')}</span>
            <span class="detail-value">${Utils.escapeHtml(item.ingredients ? item.ingredients.join(', ') : '—')}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="common.status">${I18n.t('common.status')}</span>
            <span class="detail-value">${Utils.escapeHtml(this._getStatusLabel(item.status))}</span>
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });
  },

  viewNutrition(item) {
    if (!item) return;
    const nutrition = CafeteriaData.getNutritionSummary(item.id);
    Modal.open({
      title: `${I18n.t('cafeteria.nutrition')} - ${item.name}`,
      content: `
        <div class="archive-item-detail">
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.calories">${I18n.t('cafeteria.calories')}</span>
            <span class="detail-value">${nutrition.calories} سعرة حرارية</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.protein">${I18n.t('cafeteria.protein')}</span>
            <span class="detail-value">${nutrition.protein} غ</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.carbs">${I18n.t('cafeteria.carbs')}</span>
            <span class="detail-value">${nutrition.carbs} غ</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.fat">${I18n.t('cafeteria.fat')}</span>
            <span class="detail-value">${nutrition.fat} غ</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.fiber">${I18n.t('cafeteria.fiber')}</span>
            <span class="detail-value">${nutrition.fiber} غ</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.sugar">${I18n.t('cafeteria.sugar')}</span>
            <span class="detail-value">${nutrition.sugar} غ</span>
          </div>
          <div class="detail-row">
            <span class="detail-label" data-i18n="cafeteria.sodium">${I18n.t('cafeteria.sodium')}</span>
            <span class="detail-value">${nutrition.sodium} ملغ</span>
          </div>
        </div>
      `,
      actions: [
        { label: I18n.t('common.close'), type: 'secondary', action: () => Modal.close() }
      ]
    });
  },

  renderPagination(total, el) {
    if (!el) return;
    const pages = Math.ceil(total / this._perPage) || 1;
    const from = total ? (this._page - 1) * this._perPage + 1 : 0;
    const to = Math.min(this._page * this._perPage, total);
    let buttons = '';
    for (let i = 1; i <= pages; i++) {
      buttons += `<button class="pagination__btn ${i === this._page ? 'pagination__btn--active' : ''}" data-page="${i}">${i}</button>`;
    }
    el.innerHTML = `<div class="pagination">
      <div class="pagination__info">${I18n.t('common.showing')} ${from}–${to} ${I18n.t('common.of')} ${total}</div>
      <div class="pagination__nav">
        <button class="pagination__btn" data-page="prev" ${this._page <= 1 ? 'disabled' : ''}>${Icons.get('chevron-left', 'icon-sm')}</button>
        ${buttons}
        <button class="pagination__btn" data-page="next" ${this._page >= pages ? 'disabled' : ''}>${Icons.get('chevron-right', 'icon-sm')}</button>
      </div></div>`;
    el.querySelectorAll('[data-page]').forEach(btn => {
      btn.addEventListener('click', () => {
        const p = btn.getAttribute('data-page');
        if (p === 'prev') this._page = Math.max(1, this._page - 1);
        else if (p === 'next') this._page = Math.min(pages, this._page + 1);
        else this._page = Number(p);
        this.renderTable();
      });
    });
  }
};
