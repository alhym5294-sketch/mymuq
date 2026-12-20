(() => {
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const unionTitleMap = {doctors:'نقابة الأطباء',ambulance:'نقابة الإسعاف',labs:'نقابة التحليلات',nursing:'نقابة التمريض',radiology:'نقابة الأشعة',physio:'نقابة العلاج الطبيعي',pharmacy:'نقابة الصيدلة',clinics:'نقابة المستوصفات',hospitals:'نقابة المستشفيات'};
  const pageUnion = document.body.dataset.union;
  const session = JSON.parse(localStorage.getItem('sessionAdmin')||'null');
  if(!session){ window.location.href = 'unions.html'; return; }
  if(session.union !== pageUnion){
    const redirectMap = {doctors:'admin-doctors.html', ambulance:'admin-ambulance.html', labs:'admin-labs.html', nursing:'admin-nursing.html', radiology:'admin-radiology.html', physio:'admin-physio.html', pharmacy:'admin-pharmacy.html', clinics:'admin-clinics.html', hospitals:'admin-hospitals.html'};
    window.location.href = redirectMap[session.union] || 'unions.html';
    return;
  }

  document.getElementById('unionTitle').textContent = unionTitleMap[pageUnion];
  const getCadres = () => (window.StorageLayer.get('staff')||[]).filter(s=>s.union===pageUnion);
  const refreshStats = () => {
    const arr = getCadres();
    const total = arr.length;
    const totalExp = arr.reduce((sum,s)=> sum + (Number(s.yearsExperience)||0), 0);
    const avgExp = total>0 ? (totalExp/total) : 0;
    document.getElementById('statTotal').textContent = total;
    document.getElementById('statActive').textContent = avgExp.toFixed(1);
    document.getElementById('statTotalBar').style.width = total>0 ? '100%' : '15%';
    document.getElementById('statActiveBar').style.width = Math.min(100, Math.round((avgExp/30)*100)) + '%';
    window.StorageLayer.renderRequestStats(pageUnion);
    window.StorageLayer.renderFinanceStats(pageUnion);
    window.StorageLayer.renderRatingsPanel(pageUnion);
    window.StorageLayer.renderUnionCompareChart(pageUnion);
    window.StorageLayer.renderAdminRequests(pageUnion);
  };
  const renderTable = () => {
    const tbody = document.querySelector('#staffTable tbody');
    const q = document.getElementById('searchStaff').value.trim().toLowerCase();
    let rows = getCadres();
    if(q){
      rows = rows.filter(s=>{
        return [s.name, s.jobTitle, s.department, s.specialization, s.idNumber, s.phone, s.email]
          .some(field => (field||'').toString().toLowerCase().includes(q));
      });
    }
    tbody.innerHTML='';
    rows.forEach(s=>{
      const notePreview = s.notes ? (s.notes.length>24 ? s.notes.slice(0,24)+'...' : s.notes) : '-';
      const avgR = window.StorageLayer.avgRatingByPin(s.pin);
      const suspended = s.active === false;
      const _td = new Date().toISOString().slice(0,10);
      const onLeave = s.schedule && s.schedule.status==='off' && (!s.schedule.until || s.schedule.until >= _td);
      const ratingBadge = avgR!==null ? ` <span class="badge progress" style="font-size:11px;">⭐ ${avgR.toFixed(1)}</span>` : '';
      const stateBadge = suspended ? ` <span class="badge new" style="font-size:11px;">⛔ موقوف</span>` : (onLeave ? ` <span class="badge progress" style="font-size:11px;">🏖 في إجازة${s.schedule.until ? ' حتى '+esc(s.schedule.until) : ''}</span>` : '');
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${esc(s.name)}${ratingBadge}${stateBadge}</td>
        <td>${esc(s.jobTitle||'-')}</td>
        <td>${esc(s.department||'-')}</td>
        <td>${esc(s.specialization||'-')}</td>
        <td>${s.yearsExperience ?? '-'}</td>
        <td>${esc(s.phone||'-')}</td>
        <td>${esc(notePreview)}</td>
        <td>
          <button class="btn small info" data-act="view" data-id="${s.id}">عرض</button>
          <button class="btn small dark" data-act="edit" data-id="${s.id}">ملاحظات</button>
          <button class="btn small ${suspended?'primary':'dark'}" data-act="toggle" data-id="${s.id}">${suspended?'تفعيل':'تعطيل'}</button>
          <button class="btn small danger" data-act="delete" data-id="${s.id}">حذف</button>
          <button class="btn small primary" data-act="export" data-id="${s.id}">تصدير</button>
        </td>`;
      tbody.appendChild(tr);
    });
  };
  document.getElementById('logoutAdmin').addEventListener('click', ()=>{ localStorage.setItem('sessionAdmin','null'); window.location.href='unions.html'; });
  document.getElementById('searchStaff').addEventListener('input', renderTable);
  const formField = (id) => document.getElementById(id);
  document.getElementById('createStaffForm').addEventListener('submit', function(e){
    e.preventDefault();
    const payload = {
      union: pageUnion,
      name: formField('csFullName').value.trim(),
      gender: formField('csGender').value,
      age: parseInt(formField('csAge').value, 10) || null,
      idNumber: formField('csIdNumber').value.trim(),
      phone: formField('csPhone').value.trim(),
      email: formField('csEmail').value.trim(),
      address: formField('csAddress').value.trim(),
      jobTitle: formField('csJobTitle').value.trim(),
      department: formField('csDepartment').value.trim(),
      appointmentDate: formField('csAppointmentDate').value,
      education: formField('csEducation').value.trim(),
      specialization: formField('csSpecialization').value.trim(),
      yearsExperience: parseFloat(formField('csExperience').value) || 0,
      notes: formField('csNotes').value.trim()
    };
    const noteEl = document.getElementById('csNote');
    const optVal = (id) => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
    const facilityPin = optVal('csHospitalPIN') || optVal('csClinicPIN');
    const linkedPin = optVal('csPatientPIN');
    if (facilityPin && !/^\d{6}$/.test(facilityPin)) { noteEl.textContent = 'PIN المنشأة يجب أن يكون 6 أرقام'; return; }
    if (facilityPin && window.StorageLayer.findStaffByPin(facilityPin)) { noteEl.textContent = 'هذا PIN مستخدم من كادر آخر — اختر رقمًا غير مستخدم'; return; }
    if (linkedPin && !/^\d{6}$/.test(linkedPin)) { noteEl.textContent = 'PIN المريض المرتبط يجب أن يكون 6 أرقام'; return; }
    payload.pin = facilityPin;
    payload.facilityName = optVal('csClinicName');
    payload.staffType = optVal('csStaffType');
    payload.careType = optVal('csCareType');
    payload.linkedPatientPin = linkedPin;
    const created = window.StorageLayer.addStaff(payload);
    document.getElementById('csNote').innerHTML = `تم إنشاء الكادر وحفظ بياناته.<br>اسم الدخول: <code>${esc(created.username)}</code> - كلمة المرور: <code>${esc(created.password)}</code> - PIN: <code>${esc(created.pin)}</code>`;
    this.reset();
    refreshStats();
    renderTable();
  });
  document.querySelector('#staffTable').addEventListener('click', function(e){
    const btn = e.target.closest('button[data-id]');
    if(!btn) return;
    const id = btn.getAttribute('data-id');
    const act = btn.getAttribute('data-act');
    const arr = window.StorageLayer.get('staff')||[];
    const cadre = arr.find(x=>x.id===id);
    if(!cadre) return;
    if(act==='delete'){
      const open = (window.StorageLayer.get('requests')||[]).filter(r => r.pin === cadre.pin && !['completed','rejected','cancelled'].includes(r.status)).length;
      if (!confirm(open
        ? `حذف الكادر ${cadre.name} نهائيًا؟ لديه ${open} طلب غير مكتمل لن يظهر لأي كادر بعد الحذف.`
        : `حذف الكادر ${cadre.name} نهائيًا؟ يمكن بدل ذلك تعطيله للحفاظ على سجله.`)) return;
      window.StorageLayer.deleteStaff(id); refreshStats(); renderTable();
    }
    if(act==='toggle'){
      const next = cadre.active === false;
      window.StorageLayer.updateStaff(id, {active: next});
      alert(next ? 'تم تفعيل الكادر ' + cadre.name : 'تم إيقاف الكادر ' + cadre.name + ' — لن يستطيع الدخول حتى التفعيل');
      renderTable();
    }
    if(act==='edit'){
      const notes = prompt('حدّث الملاحظات للكادر', cadre.notes||'');
      if(notes!==null){ window.StorageLayer.updateStaff(id, {notes}); renderTable(); }
    }
    if(act==='view'){
      const avgR = window.StorageLayer.avgRatingByPin(cadre.pin);
      const ratingCount = window.StorageLayer.getRatingsByPin(cadre.pin).length;
      const details = [
        `الاسم: ${cadre.name}`,
        `الجنس: ${cadre.gender||'-'}`,
        `العمر: ${cadre.age||'-'}`,
        `الرقم القومي: ${cadre.idNumber||'-'}`,
        `الهاتف: ${cadre.phone||'-'}`,
        `البريد: ${cadre.email||'-'}`,
        `العنوان: ${cadre.address||'-'}`,
        `المسمى الوظيفي: ${cadre.jobTitle||'-'}`,
        `القسم: ${cadre.department||'-'}`,
        `تاريخ التعيين: ${cadre.appointmentDate||'-'}`,
        `المؤهل الدراسي: ${cadre.education||'-'}`,
        `التخصص: ${cadre.specialization||'-'}`,
        `PIN الاستقبال: ${cadre.pin}`,
        `المنشأة: ${cadre.facilityName||'-'}`,
        `نوع الكادر: ${cadre.staffType||'-'}`,
        `نوع الرعاية: ${cadre.careType||'-'}`,
        `PIN المريض المرتبط: ${cadre.linkedPatientPin||'-'}`,
        `سنوات الخبرة: ${cadre.yearsExperience||0}`,
        `التقييم: ${avgR!==null ? avgR.toFixed(1)+'/5 ('+ratingCount+' تقييم)' : 'لا توجد تقييمات'}`,
        `الملاحظات: ${cadre.notes||'-'}`
      ].join('\n');
      alert(details);
    }
    if(act==='export'){
      const avgR = window.StorageLayer.avgRatingByPin(cadre.pin);
      const revenuePaid = window.StorageLayer.getInvoicesByUnion(pageUnion)
        .filter(i => i.staffPin === cadre.pin && i.status === 'paid')
        .reduce((s,i)=>s+(Number(i.amount)||0),0);
      window.StorageLayer.exportCSV(
        [{ ...cadre, ratingAvg: avgR!==null ? avgR.toFixed(2) : '', revenuePaid: String(revenuePaid) }],
        ['name','gender','age','idNumber','phone','email','address','jobTitle','department','appointmentDate','education','specialization','yearsExperience','facilityName','staffType','careType','linkedPatientPin','notes','union','active','ratingAvg','revenuePaid','username','password','pin']
      );
    }
  });
  if (pageUnion === 'pharmacy') {
    const S = window.StorageLayer;
    const tableEl = document.querySelector('#staffTable');
    const anchor = tableEl && tableEl.closest('section');
    const panel = document.createElement('section');
    panel.className = 'panel';
    panel.id = 'stockPanel';
    panel.innerHTML = `<h2>💊 مخزون الأدوية</h2>
      <div class="field" style="display:flex;gap:8px;flex-wrap:wrap;">
        <input id="medName" type="text" placeholder="اسم الدواء" style="flex:2;min-width:140px;" />
        <input id="medQty" type="number" min="0" step="1" value="0" placeholder="الكمية" style="flex:1;min-width:80px;" />
        <button type="button" class="btn small primary" id="medAddBtn">إضافة / تزويد الرصيد</button>
      </div>
      <table id="medTable"><thead><tr><th>الدواء</th><th>الرصيد</th><th>حد التنبيه</th><th>إجراءات</th></tr></thead><tbody></tbody></table>`;
    if (anchor) anchor.insertAdjacentElement('beforebegin', panel);
    else (document.querySelector('main')||document.body).appendChild(panel);
    const renderStock = () => {
      const tb = panel.querySelector('#medTable tbody');
      tb.innerHTML = '';
      S.getMedications().forEach(m => {
        const low = m.qty <= (Number(m.min)||0);
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${esc(m.name)}</td><td><span class="badge ${low?'new':'done'}">${m.qty}</span>${low?' ⚠️ ناقص':''}</td><td>${m.min ?? 10}</td>
          <td><button class="btn small info" data-med="inc" data-id="${m.id}">+10</button>
          <button class="btn small dark" data-med="dec" data-id="${m.id}">-10</button>
          <button class="btn small danger" data-med="del" data-id="${m.id}">حذف</button></td>`;
        tb.appendChild(tr);
      });
      if (!S.getMedications().length) tb.innerHTML = '<tr><td colspan="4">لا توجد أدوية مسجلة بعد — أضف دواء بالأعلى</td></tr>';
    };
    document.getElementById('medAddBtn').addEventListener('click', () => {
      const name = document.getElementById('medName').value.trim();
      const qty = parseInt(document.getElementById('medQty').value, 10) || 0;
      if (!name) { alert('أدخل اسم الدواء أولاً'); return; }
      const existing = S.getMedications().find(x => x.name.toLowerCase() === name.toLowerCase());
      if (existing) S.updateMedication(existing.id, { qty: (Number(existing.qty)||0) + qty });
      else S.addMedication({ name, qty });
      document.getElementById('medName').value = '';
      document.getElementById('medQty').value = '0';
      renderStock();
    });
    panel.addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-med]');
      if (!btn) return;
      const med = S.getMedications().find(x => x.id === btn.dataset.id);
      if (!med) return;
      if (btn.dataset.med === 'inc') S.updateMedication(med.id, { qty: med.qty + 10 });
      if (btn.dataset.med === 'dec') S.updateMedication(med.id, { qty: med.qty - 10 });
      if (btn.dataset.med === 'del' && confirm('حذف ' + med.name + ' من المخزون؟')) S.deleteMedication(med.id);
      renderStock();
    });
    renderStock();
  }
  const invScope = (mode) => {
    const all = window.StorageLayer.getInvoicesByUnion(pageUnion);
    if (mode === 'unpaid') return all.filter(i => i.status !== 'paid');
    if (mode === 'paid') return all.filter(i => i.status === 'paid');
    return all;
  };
  const invFilter = { mode: 'unpaid' };
  const renderInvoices = () => {
    const list = invScope(invFilter.mode).slice().sort((a,b)=> (b.ts||0)-(a.ts||0));
    const sum = (arr) => arr.reduce((s,i)=>s+(Number(i.amount)||0),0);
    const all = window.StorageLayer.getInvoicesByUnion(pageUnion);
    const fmt = (n) => Number(n||0).toLocaleString('en-US');
    const summary = document.getElementById('invSummary');
    const unpaidArr = all.filter(i=>i.status!=='paid'), paidArr = all.filter(i=>i.status==='paid');
    summary.textContent = `الإجمالي ${all.length} فاتورة — غير مدفوعة ${unpaidArr.length} (${fmt(sum(unpaidArr))}) د.ع — مدفوعة ${paidArr.length} (${fmt(sum(paidArr))}) د.ع`;
    const tb = document.getElementById('invTableBody');
    tb.innerHTML = '';
    list.slice(0, 40).forEach(i => {
      const p = window.StorageLayer.findPatientById(i.patientId);
      const unpaid = i.status !== 'paid';
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${esc(p ? p.name : 'مريض محذوف')}</td>
        <td>${esc(i.service||'خدمة طبية')}</td>
        <td>${fmt(i.amount)} د.ع</td>
        <td><span class="badge ${unpaid?'new':'done'}">${unpaid?'غير مدفوعة':'مدفوعة'}</span></td>
        <td>${unpaid ? `<button class="btn small primary" data-inv-pay="${i.id}">تحصيل</button>` : '-'}</td>`;
      tb.appendChild(tr);
    });
    if (!list.length) tb.innerHTML = '<tr><td colspan="5">لا توجد فواتير في هذا التصنيف</td></tr>';
  };
  const staffSection = document.querySelector('#staffTable') && document.querySelector('#staffTable').closest('section');
  const invPanel = document.createElement('section');
  invPanel.className = 'panel';
  invPanel.id = 'invoicePanel';
  invPanel.innerHTML = `<h2>🧾 فواتير النقابة والتحصيل</h2>
    <p id="invSummary" style="color:var(--muted);font-size:13px;margin-bottom:10px;"></p>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
      <button class="btn small dark" data-inv-filter="unpaid">غير المدفوعة</button>
      <button class="btn small info" data-inv-filter="paid">المدفوعة</button>
      <button class="btn small" data-inv-filter="all">الكل</button>
    </div>
    <table id="invTable"><thead><tr><th>المريض</th><th>الخدمة</th><th>المبلغ</th><th>الحالة</th><th>إجراء</th></tr></thead><tbody id="invTableBody"></tbody></table>`;
  if (staffSection) staffSection.insertAdjacentElement('afterend', invPanel);
  else (document.querySelector('main')||document.body).appendChild(invPanel);
  invPanel.addEventListener('click', (e) => {
    const f = e.target.closest('button[data-inv-filter]');
    if (f) { invFilter.mode = f.dataset.invFilter; renderInvoices(); return; }
    const pay = e.target.closest('button[data-inv-pay]');
    if (!pay) return;
    const inv = window.StorageLayer.findInvoiceById(pay.dataset.invPay);
    if (!inv) return;
    if (!confirm('تأكيد تحصيل ' + Number(inv.amount).toLocaleString('en-US') + ' د.ع من المريض؟')) return;
    window.StorageLayer.payInvoice(inv.id);
    renderInvoices();
    refreshStats();
  });
  renderInvoices();
  refreshStats();
  renderTable();
  if (window.StorageLayer.onLiveChange) {
    window.StorageLayer.onLiveChange(() => { refreshStats(); renderTable(); renderInvoices(); });
  }
})();