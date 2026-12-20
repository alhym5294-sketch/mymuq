/* نماذج إضافة وتعديل الكيانات — نوافذ جاهزة لنظام إدارة المدارس */
const EntityForms = {
  field(id, labelKey, inputHtml) {
    return `<div class="form-group">
      <label class="form-label" for="${id}" data-i18n="${labelKey}">${I18n.t(labelKey)}</label>
      ${inputHtml}
      <div class="form-error" id="${id}-err" hidden></div>
    </div>`;
  },

  setError(id, msg) {
    const input = document.getElementById(id);
    const err = document.getElementById(`${id}-err`);
    input?.classList.add('form-input--error');
    if (err) { err.textContent = msg; err.hidden = false; }
  },

  clearErrors(root) {
    root.querySelectorAll('.form-input--error').forEach(el => el.classList.remove('form-input--error'));
    root.querySelectorAll('.form-error').forEach(el => { el.hidden = true; el.textContent = ''; });
  },

  val(id) {
    return document.getElementById(id)?.value?.trim() || '';
  },

  /* ——— الطالب ——— */
  openStudent(onSaved, existing = null) {
    const isEdit = !!existing;
    const govOptions = Store.IRAQ_GOVERNORATES.map(g =>
      `<option value="${g}" ${(existing?.governorate || 'بغداد') === g ? 'selected' : ''}>${g}</option>`
    ).join('');

    const gradeOpts = [...Array(12)].map((_, i) => {
      const g = String(i + 1);
      const stage = i < 6 ? 'ابتدائي' : i < 9 ? 'متوسط' : 'إعدادي';
      return `<option value="${g}" ${existing?.grade === g ? 'selected' : ''}>${g} — ${stage}</option>`;
    }).join('');

    const content = `
      <form id="entity-student-form" novalidate>
        <div class="info-grid">
          ${this.field('st-name-ar', 'forms.nameAr', `<input id="st-name-ar" class="form-input" required value="${Utils.escapeHtml(existing?.nameAr || '')}" placeholder="فاطمة الزهراء حسن" />`)}
          ${this.field('st-parent', 'forms.parentName', `<input id="st-parent" class="form-input" required value="${Utils.escapeHtml(existing?.parent || '')}" />`)}
          ${this.field('st-phone', 'forms.mobile', `<input id="st-phone" class="form-input" required dir="ltr" inputmode="tel" placeholder="0770 123 4567" value="${Utils.escapeHtml(existing?.phone || '')}" />`)}
          ${this.field('st-grade', 'students.grade', `<select id="st-grade" class="form-select" required>${gradeOpts}</select>`)}
          ${this.field('st-section', 'students.section', `<select id="st-section" class="form-select">
            ${['A', 'B', 'C'].map(value => `<option value="${value}" ${(existing?.section === value || Utils.sectionLabel(existing?.section) === Utils.sectionLabel(value)) ? 'selected' : ''}>${Utils.sectionLabel(value)}</option>`).join('')}
          </select>`)}
          ${this.field('st-gender', 'profile.gender', `<select id="st-gender" class="form-select">
            <option value="M" ${existing?.gender !== 'F' ? 'selected' : ''}>${I18n.t('profile.male')}</option>
            <option value="F" ${existing?.gender === 'F' ? 'selected' : ''}>${I18n.t('profile.female')}</option>
          </select>`)}
          ${this.field('st-dob', 'profile.dob', `<input id="st-dob" type="date" class="form-input" dir="ltr" value="${existing?.dob || ''}" />`)}
          ${this.field('st-blood', 'profile.bloodType', `<select id="st-blood" class="form-select">
            ${['','O+','O-','A+','A-','B+','B-','AB+','AB-'].map(b => `<option value="${b}" ${existing?.blood === b ? 'selected' : ''}>${b || '—'}</option>`).join('')}
          </select>`)}
          ${this.field('st-national-id', 'forms.nationalId', `<input id="st-national-id" class="form-input" dir="ltr" maxlength="12" placeholder="123456789012" value="${Utils.escapeHtml(existing?.nationalId || '')}" />`)}
          ${this.field('st-gov', 'forms.governorate', `<select id="st-gov" class="form-select">${govOptions}</select>`)}
          ${this.field('st-address', 'profile.address', `<input id="st-address" class="form-input" value="${Utils.escapeHtml(existing?.address || '')}" placeholder="الكرادة، شارع 42" />`)}
        </div>
      </form>`;

    const { close, element } = Modal.open({
      title: I18n.t(isEdit ? 'forms.editStudent' : 'forms.addStudent'),
      size: 'lg',
      content,
      footer: `
        <button type="button" class="btn btn--secondary" data-action="cancel">${I18n.t('common.cancel')}</button>
        <button type="button" class="btn btn--primary" data-action="save">${I18n.t('common.save')}</button>`
    });

    element.querySelector('[data-action="cancel"]').addEventListener('click', close);
    element.querySelector('[data-action="save"]').addEventListener('click', () => {
      this.clearErrors(element);
      let ok = true;
      const nameAr = this.val('st-name-ar');
      const parent = this.val('st-parent');
      const phone = this.val('st-phone');

      if (!nameAr) { this.setError('st-name-ar', I18n.t('forms.required')); ok = false; }
      if (!parent) { this.setError('st-parent', I18n.t('forms.required')); ok = false; }
      if (!phone) { this.setError('st-phone', I18n.t('forms.required')); ok = false; }
      else if (!Store.isValidIraqiPhone(phone)) { this.setError('st-phone', I18n.t('forms.invalidPhone')); ok = false; }
      if (Api.ONLINE && !this.val('st-dob')) {
        this.setError('st-dob', I18n.t('forms.required'));
        ok = false;
      }
      if (!ok) return;

      const payload = {
        nameAr,
        name: nameAr,
        parent,
        phone,
        grade: this.val('st-grade'),
        section: this.val('st-section'),
        gender: this.val('st-gender'),
        dob: this.val('st-dob'),
        blood: this.val('st-blood'),
        nationalId: this.val('st-national-id'),
        governorate: this.val('st-gov'),
        address: this.val('st-address'),
        nationality: 'عراقي',
        status: 'active'
      };

      if (Api.ONLINE) {
        this.saveStudentOnServer(payload, existing, element, close, onSaved);
        return;
      }

      const record = isEdit
        ? Store.students.update(existing.id, payload)
        : Store.students.create(payload);

      Toast.success(I18n.t(isEdit ? 'forms.updated' : 'forms.studentAdded'), record.id);
      close();
      onSaved?.(record);
    });
  },

  /* الحفظ على جانغو — أخطاء الخادم تُعرض على حقولها، والرسالة لا تسبق النجاح */
  async saveStudentOnServer(payload, existing, root, close, onSaved) {
    const save = root.querySelector('[data-action="save"]');
    const fields = {
      full_name: 'st-name-ar',
      birth_date: 'st-dob',
      code: 'st-name-ar',
      primary_phone: 'st-phone',
      national_id: 'st-national-id',
      current_class: 'st-grade',
      non_field_errors: 'st-name-ar',
    };
    save?.setAttribute('disabled', '');
    try {
      const { row, guardianError } = await StudentsApi.save(payload, existing);
      close();
      Toast.success(I18n.t(existing ? 'forms.updated' : 'forms.studentAdded'), row.code);
      if (guardianError) Toast.warning(I18n.t('forms.guardianNotLinked'), guardianError.message);
      onSaved?.(row);
    } catch (error) {
      this.clearErrors(root);
      Object.entries(error.fieldErrors || {}).forEach(([name, messages]) => {
        const id = fields[name];
        if (id) this.setError(id, Array.isArray(messages) ? messages[0] : String(messages));
      });
      if (!Object.keys(error.fieldErrors || {}).length) {
        Toast.error(I18n.t('common.requestFailed'), error.message);
      }
    } finally {
      save?.removeAttribute('disabled');
    }
  },

  /* ——— المعلم ——— */
  openTeacher(onSaved, existing = null) {
    const isEdit = !!existing;
    const subjectOpts = Store.SUBJECTS.map(s =>
      `<option value="${s}" ${(existing?.subject === s || existing?.subjectAr === s) ? 'selected' : ''}>${s}</option>`
    ).join('');

    const content = `
      <form id="entity-teacher-form" novalidate>
        <div class="info-grid">
          ${this.field('te-name-ar', 'forms.nameAr', `<input id="te-name-ar" class="form-input" required value="${Utils.escapeHtml(existing?.nameAr || '')}" />`)}
          ${this.field('te-subject', 'teachers.subject', `<select id="te-subject" class="form-select">${subjectOpts}</select>`)}
          ${this.field('te-phone', 'forms.mobile', `<input id="te-phone" class="form-input" required dir="ltr" placeholder="0770 123 4567" value="${Utils.escapeHtml(existing?.phone || '')}" />`)}
          ${this.field('te-email', 'auth.email', `<input id="te-email" type="email" class="form-input" dir="ltr" value="${Utils.escapeHtml(existing?.email || '')}" placeholder="teacher@school.iq" />`)}
          ${this.field('te-years', 'teachers.experience', `<input id="te-years" type="number" min="0" max="45" class="form-input" dir="ltr" value="${existing?.years ?? 1}" />`)}
          ${this.field('te-status', 'common.status', `<select id="te-status" class="form-select">
            <option value="active" ${existing?.status !== 'inactive' ? 'selected' : ''}>${I18n.t('common.active')}</option>
            <option value="inactive" ${existing?.status === 'inactive' ? 'selected' : ''}>${I18n.t('common.inactive')}</option>
          </select>`)}
        </div>
      </form>`;

    const { close, element } = Modal.open({
      title: I18n.t(isEdit ? 'forms.editTeacher' : 'forms.addTeacher'),
      size: 'lg',
      content,
      footer: `
        <button type="button" class="btn btn--secondary" data-action="cancel">${I18n.t('common.cancel')}</button>
        <button type="button" class="btn btn--primary" data-action="save">${I18n.t('common.save')}</button>`
    });

    element.querySelector('[data-action="cancel"]').addEventListener('click', close);
    element.querySelector('[data-action="save"]').addEventListener('click', () => {
      this.clearErrors(element);
      let ok = true;
      const nameAr = this.val('te-name-ar');
      const phone = this.val('te-phone');
      if (!nameAr) { this.setError('te-name-ar', I18n.t('forms.required')); ok = false; }
      if (!phone) { this.setError('te-phone', I18n.t('forms.required')); ok = false; }
      else if (!Store.isValidIraqiPhone(phone)) { this.setError('te-phone', I18n.t('forms.invalidPhone')); ok = false; }
      if (!ok) return;

      const subEl = document.getElementById('te-subject');
      const subjectAr = subEl.value;

      const payload = {
        nameAr,
        name: nameAr,
        subject: subjectAr,
        subjectAr,
        phone,
        email: this.val('te-email'),
        years: this.val('te-years'),
        status: this.val('te-status')
      };

      const record = isEdit
        ? Store.teachers.update(existing.id, payload)
        : Store.teachers.create(payload);

      Toast.success(I18n.t(isEdit ? 'forms.updated' : 'forms.teacherAdded'), record.id);
      close();
      onSaved?.(record);
    });
  }
};
