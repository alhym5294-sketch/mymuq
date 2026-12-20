const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const unions = ['doctors','ambulance','labs','clinics','hospitals','nursing','radiology','physio','pharmacy'];
const adminSession = JSON.parse(localStorage.getItem('sessionAdmin')||'null');
const isSuperAdmin = !!(adminSession && adminSession.isSuper);
const params = new URLSearchParams(location.search);
let currentUnion = adminSession ? adminSession.union : (params.get('union') || 'doctors');
const unionTitleMap = {all:'كل النقابات',doctors:'نقابة الأطباء',ambulance:'نقابة الإسعاف',labs:'نقابة التحليلات',clinics:'نقابة المستوصفات',hospitals:'نقابة المستشفيات',nursing:'نقابة التمريض',radiology:'نقابة الأشعة',physio:'نقابة العلاج الطبيعي',pharmacy:'نقابة الصيدلة'};
const sidebar = document.querySelectorAll('.sidebar nav a');
sidebar.forEach(a=>{
  if(adminSession && !isSuperAdmin && a.dataset.union !== currentUnion){ a.style.display='none'; return; }
  if(!isSuperAdmin && a.dataset.union === 'all'){ a.style.display='none'; return; }
  a.addEventListener('click',()=>{ currentUnion = a.dataset.union; sidebar.forEach(x=>x.classList.remove('active')); a.classList.add('active'); document.getElementById('unionTitle').textContent = unionTitleMap[currentUnion]; refreshStats(); renderTable(); });
});
const getCadres = () => {
  const all = window.StorageLayer.get('staff')||[];
  return currentUnion === 'all' ? all : all.filter(s=>s.union===currentUnion);
};
const refreshStats = () => {
  const arr = getCadres();
  const total = arr.length;
  const totalExp = arr.reduce((sum,s)=> sum + (Number(s.yearsExperience)||0), 0);
  const avgExp = total>0 ? (totalExp/total) : 0;
  document.getElementById('statTotal').textContent = total;
  document.getElementById('statActive').textContent = avgExp.toFixed(1);
  document.getElementById('statTotalBar').style.width = total>0 ? '100%' : '15%';
  document.getElementById('statActiveBar').style.width = Math.min(100, Math.round((avgExp/30)*100)) + '%';
  window.StorageLayer.renderRequestStats(currentUnion === 'all' ? null : currentUnion);
  window.StorageLayer.renderFinanceStats(currentUnion);
  window.StorageLayer.renderUnionCompareChart(currentUnion === 'all' ? null : currentUnion);
  window.StorageLayer.renderAdminRequests(currentUnion === 'all' ? 'all' : currentUnion);
  window.StorageLayer.renderRatingsPanel(currentUnion);
  if (typeof syncUnionPicker === 'function') syncUnionPicker();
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
    const suspended = s.active === false;
    const _td2 = new Date().toISOString().slice(0,10);
    const onLeave = s.schedule && s.schedule.status==='off' && (!s.schedule.until || s.schedule.until >= _td2);
    const nameCell = (currentUnion === 'all'
      ? `${esc(s.name)} <span class="badge done" style="font-size:11px;">${esc(unionTitleMap[s.union]||s.union||'-')}</span>`
      : esc(s.name))
      + (() => { const a = window.StorageLayer.avgRatingByPin(s.pin); return a!==null ? ` <span class="badge progress" style="font-size:11px;">⭐ ${a.toFixed(1)}</span>` : ''; })()
      + (!suspended && onLeave ? ` <span class="badge progress" style="font-size:11px;">🏖 في إجازة${s.schedule.until ? ' حتى '+esc(s.schedule.until) : ''}</span>` : '')
      + (suspended ? ' <span class="badge new" style="font-size:11px;">⛔ موقوف</span>' : '');
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${nameCell}</td>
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
document.getElementById('searchStaff').addEventListener('input', renderTable);
const formField = (id) => document.getElementById(id);

// System admin viewing "all unions" needs to pick which union to create staff under.
const createForm = document.getElementById('createStaffForm');
let unionPickerWrap = null;
if (isSuperAdmin && createForm) {
  unionPickerWrap = document.createElement('div');
  unionPickerWrap.className = 'field';
  unionPickerWrap.style.display = currentUnion === 'all' ? '' : 'none';
  unionPickerWrap.innerHTML = `<label>اختر النقابة لهذا الكادر</label>
    <select id="csUnionSelect">${unions.map(u=>`<option value="${u}">${unionTitleMap[u]}</option>`).join('')}</select>`;
  createForm.insertBefore(unionPickerWrap, createForm.firstChild);
}
const syncUnionPicker = () => { if (unionPickerWrap) unionPickerWrap.style.display = currentUnion === 'all' ? '' : 'none'; };

document.getElementById('createStaffForm').addEventListener('submit', function(e){
  e.preventDefault();
  const targetUnion = currentUnion === 'all'
    ? (document.getElementById('csUnionSelect') ? document.getElementById('csUnionSelect').value : null)
    : currentUnion;
  if(!targetUnion){ document.getElementById('csNote').textContent = 'اختر النقابة أولاً'; return; }
  const payload = {
    union: targetUnion,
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
      `الحالة: ${cadre.active === false ? 'موقوف' : 'نشط'}`,
      `سنوات الخبرة: ${cadre.yearsExperience||0}`,
      `التقييم: ${avgR!==null ? avgR.toFixed(1)+'/5 ('+ratingCount+' تقييم)' : 'لا توجد تقييمات'}`,
      `الملاحظات: ${cadre.notes||'-'}`
    ].join('\n');
    alert(details);
  }
  if(act==='export'){
    const avgR = window.StorageLayer.avgRatingByPin(cadre.pin);
    const revenuePaid = window.StorageLayer.getInvoicesByUnion(null)
      .filter(i => i.staffPin === cadre.pin && i.status === 'paid')
      .reduce((s,i)=>s+(Number(i.amount)||0),0);
    window.StorageLayer.exportCSV(
      [{ ...cadre, ratingAvg: avgR!==null ? avgR.toFixed(2) : '', revenuePaid: String(revenuePaid) }],
      ['name','gender','age','idNumber','phone','email','address','jobTitle','department','appointmentDate','education','specialization','yearsExperience','facilityName','staffType','careType','linkedPatientPin','notes','union','active','ratingAvg','revenuePaid','username','password','pin']
    );
  }
});
document.getElementById('unionTitle').textContent = unionTitleMap[currentUnion];
document.querySelectorAll('.sidebar nav a').forEach(a=>{ a.classList.toggle('active', a.dataset.union===currentUnion); });
refreshStats();
renderTable();
if (window.StorageLayer.onLiveChange) {
  window.StorageLayer.onLiveChange(() => { refreshStats(); renderTable(); });
}