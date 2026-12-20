const session = JSON.parse(localStorage.getItem('sessionPatient')||'null');
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
if(!session){ window.location.href = '../../register.html'; }
document.getElementById('logout').addEventListener('click', ()=>{ localStorage.setItem('sessionPatient','null'); window.location.href='../../index.html'; });

// Personal info card population + toggle
const allPatients = window.StorageLayer.get('patients') || [];
const currentPatient = allPatients.find(p => p.id === session.id) || null;
const unionLabelMap = {doctors:'نقابة الأطباء', pharmacy:'نقابة الصيدلة', radiology:'نقابة الأشعة', nursing:'نقابة التمريض', physio:'نقابة العلاج الطبيعي', ambulance:'نقابة الإسعاف', labs:'نقابة التحليلات', clinics:'نقابة المستوصفات', hospitals:'نقابة المستشفيات'};
const personalCard = document.getElementById('personalInfoCard');
const personalToggle = document.getElementById('togglePersonalInfo');
if(personalCard && personalToggle && currentPatient){
  const fullName = currentPatient.name || [currentPatient.firstName, currentPatient.secondName, currentPatient.thirdName, currentPatient.fourthName].filter(Boolean).join(' ');
  const setVal = (id, value) => { const el = document.getElementById(id); if(el) el.value = value || ''; };
  setVal('piName', fullName);
  setVal('piIdNumber', currentPatient.idNumber);
  setVal('piUsername', currentPatient.username);
  setVal('piCountry', currentPatient.country);
  personalToggle.addEventListener('click', () => {
    const isHidden = personalCard.hasAttribute('data-hidden');
    if(isHidden){
      personalCard.removeAttribute('data-hidden');
      personalCard.style.display = '';
      personalToggle.textContent = 'إخفاء المعلومات الشخصية';
    } else {
      personalCard.setAttribute('data-hidden', 'true');
      personalCard.style.display = 'none';
      personalToggle.textContent = 'عرض المعلومات الشخصية';
    }
  });
}

const tableBody = document.querySelector('#recordsTable tbody');
const getRecordsLive = () => { const arr = window.StorageLayer.get('patients')||[]; const p = arr.find(x=>x.id===session.id); return p?.records||[]; };
const toTime = (d) => { const t = new Date(d).getTime(); return isNaN(t) ? 0 : t; };
const renderRecords = (list) => {
  if (!tableBody) return;
  tableBody.innerHTML = '';
  list.forEach(r=>{
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${new Date(toTime(r.date)||r.date).toLocaleString('ar-SY')}</td><td>${esc(r.diagnosis||'')}</td><td>${esc(r.treatment||'')}</td><td>${esc(r.lab||'')}</td>`;
    tableBody.appendChild(tr);
  });
};
const sortSelect = document.getElementById('recordSort');
const sortAndRender = () => {
  const dir = sortSelect ? sortSelect.value : 'desc';
  const list = [...getRecordsLive()].sort((a,b)=> dir==='desc' ? toTime(b.date) - toTime(a.date) : toTime(a.date) - toTime(b.date));
  renderRecords(list);
};
if (sortSelect) sortSelect.addEventListener('change', sortAndRender);
sortAndRender();

const symptomForm = document.getElementById('symptomForm');
if(symptomForm){
  symptomForm.addEventListener('submit', function(e){
    e.preventDefault();
    const pin = document.getElementById('symPin').value.trim();
    const text = document.getElementById('symText').value.trim();
    const severityEl = document.getElementById('symSeverity');
    const severity = severityEl ? severityEl.value : 'normal';
    const note = document.getElementById('symNote');
    if(!pin || !text){ note.textContent = 'الرجاء إدخال رمز الكادر ووصف الحالة'; return; }
    if(!/^\d{6}$/.test(pin)){ note.textContent = 'رقم PIN يجب أن يكون 6 أرقام'; return; }
    const staffMember = window.StorageLayer.findStaffByPin(pin);
    if(!staffMember){ note.textContent = 'رقم PIN غير صحيح - لا يوجد متخصص بهذا الرقم'; return; }
    const _today = new Date().toISOString().slice(0,10);
    if(staffMember.schedule && staffMember.schedule.status==='off' && (!staffMember.schedule.until || staffMember.schedule.until >= _today)){
      note.textContent = '🏖 هذا الكادر في إجازة' + (staffMember.schedule.until ? ' حتى ' + staffMember.schedule.until : '') + ' — اختر كادرًا آخر'; return;
    }
    const meta = severity !== 'normal' ? { priority: severity } : null;
    const r = window.StorageLayer.addRequest({patientId:session.id, pin, text, union: staffMember.union, kind:'symptom', meta});
    note.textContent = '✅ تم إرسال الحالة إلى ' + staffMember.name + ' برقم: ' + r.id;
    this.reset();
    window.dispatchEvent(new CustomEvent('future:requests-updated'));
  });
}

// Booking by syndicate + doctor PIN
const statusLabelMap = { new:'جديد', in_progress:'قيد الاستقبال', confirmed:'مؤكد', completed:'مكتمل', rejected:'مرفوض', cancelled:'ملغى' };
const bookingsList = document.getElementById('bookingsList');
const bookingsEmpty = document.getElementById('bookingsEmpty');
const renderBookings = () => {
  if(!bookingsList) return;
  const all = window.StorageLayer.get('requests') || [];
  const mine = all.filter(r => r.patientId === session.id && r.kind === 'booking');
  bookingsList.innerHTML = '';
  if(mine.length === 0){
    if(bookingsEmpty) bookingsEmpty.style.display = 'block';
    return;
  }
  if(bookingsEmpty) bookingsEmpty.style.display = 'none';
  const fmtIQD = (n) => Number(n||0).toLocaleString('en-US');
  mine.sort((a,b)=>b.ts-a.ts).forEach(r => {
    const li = document.createElement('li');
    li.className = 'booking-item';
    const unionLabel = unionLabelMap[r.union] || 'غير محدد';
    const staffMember = window.StorageLayer.findStaffByPin(r.pin);
    const doctorName = staffMember ? staffMember.name : 'طبيب غير معروف';
    const specialization = staffMember && (staffMember.specialization || staffMember.jobTitle) ? (staffMember.specialization || staffMember.jobTitle) : '';
    const specializationText = specialization ? ` - ${esc(specialization)}` : '';
    const badgeClass = r.status==='completed' ? 'done' : (r.status==='rejected'||r.status==='cancelled') ? 'new' : 'progress';
    const priorityMap = { urgent:{label:'🚨 طارئة', cls:'new'}, high:{label:'⚡ عالية', cls:'progress'} };
    const pr = r.meta && r.meta.priority ? priorityMap[r.meta.priority] : null;
    const priorityBadge = pr ? ` <span class="badge ${pr.cls}" style="font-size:11px;">${pr.label}</span>` : '';
    const appointmentText = r.meta && r.meta.appointment ? `<div class="booking-meta">📅 ${esc(r.meta.appointment)}${r.meta.rescheduled ? ' <span class="badge progress" style="font-size:11px;">(عُدّل من المريض)</span>' : ''}</div>` : '';
    const reschedBtn = (r.status==='new'||r.status==='confirmed') && r.meta && r.meta.appointment
      ? `<button type="button" class="btn small dark" data-resched="${r.id}">🔁 تغيير الموعد</button>` : '';
    const cancelBtn = (r.status==='new' || r.status==='confirmed') ? `<button type="button" class="btn small danger" data-cancel="${r.id}">إلغاء الحجز</button>` : '';
    const inv = r.status==='completed' ? window.StorageLayer.findInvoiceByRequest(r.id) : null;
    let invoiceText = '';
    if (inv) {
      const receiptBtn = `<button type="button" class="btn small dark" data-receipt="${inv.id}">🖨 إيصال</button>`;
      invoiceText = inv.status === 'paid'
        ? `<div class="booking-meta">💰 ${fmtIQD(inv.amount)} د.ع — <span class="badge done">مدفوعة</span> ${receiptBtn}</div>`
        : `<div class="booking-meta">💰 ${fmtIQD(inv.amount)} د.ع — <span class="badge new">غير مدفوعة</span> <button type="button" class="btn small primary" data-pay="${inv.id}">دفع الآن</button> ${receiptBtn}</div>`;
    }
    let ratingText = '';
    if (r.status==='completed') {
      const myRating = window.StorageLayer.getRatingsByRequest(r.id).find(x => x.patientId === session.id);
      if (myRating) {
        ratingText = `<div class="booking-meta">⭐ ${'★'.repeat(myRating.stars)}${'☆'.repeat(5-myRating.stars)} (${myRating.stars}/5)${myRating.comment ? ' — ' + esc(myRating.comment) : ''}</div>`;
      } else {
        ratingText = `<div class="booking-meta">قيّم الخدمة: ${[1,2,3,4,5].map(n=>`<button type="button" class="star-btn" data-star="${n}" data-req="${r.id}" title="${n}/5" style="background:none;border:none;cursor:pointer;font-size:18px;color:#f59e0b;padding:0 2px;">★</button>`).join('')}</div>`;
      }
    }
    li.innerHTML = `<div class="booking-main"><div class="booking-title">${esc(doctorName)} - ${esc(unionLabel)} <span class="badge ${badgeClass}">${statusLabelMap[r.status]||r.status}</span>${priorityBadge}</div><div class="booking-text">${esc(r.text)}${specializationText}</div>${reschedBtn}${cancelBtn}${invoiceText}${ratingText}</div><div class="booking-meta">${new Date(r.ts).toLocaleString('ar-SY')}${appointmentText}</div>`;
    li.dataset.reqId = r.id;
    bookingsList.appendChild(li);
  });
};
if(bookingsList){
  bookingsList.addEventListener('click', (e)=>{
    const btn = e.target.closest('[data-cancel]');
    if(btn){
      if(confirm('هل تريد إلغاء هذا الحجز؟')){
        const reason = prompt('سبب الإلغاء (اختياري) — يساعد الكادر على فهم السبب', '') || '';
        const req = window.StorageLayer.findRequestById(btn.getAttribute('data-cancel'));
        const meta = Object.assign({}, req && req.meta, reason ? { cancelReason: reason } : {});
        window.StorageLayer.updateRequest(btn.getAttribute('data-cancel'), { status:'cancelled', meta });
        renderBookings();
        window.dispatchEvent(new CustomEvent('future:requests-updated'));
      }
      return;
    }
    const payBtn = e.target.closest('[data-pay]');
    if(payBtn){
      const inv = window.StorageLayer.findInvoiceById(payBtn.getAttribute('data-pay'));
      if(inv && confirm(`دفع ${Number(inv.amount).toLocaleString('en-US')} دينار عراقي للخدمة؟`)){
        window.StorageLayer.payInvoice(inv.id);
        renderBookings();
        window.dispatchEvent(new CustomEvent('future:requests-updated'));
      }
      return;
    }
    const star = e.target.closest('[data-star]');
    if(star){
      const reqId = star.getAttribute('data-req');
      const stars = Number(star.getAttribute('data-star'));
      const req = window.StorageLayer.findRequestById(reqId);
      if(!req) return;
      const comment = prompt('أضف ملاحظة مع التقييم (اختياري)', '') || '';
      window.StorageLayer.addRating({ requestId: reqId, patientId: session.id, staffPin: req.pin, stars, comment });
      renderBookings();
      return;
    }
    const rec = e.target.closest('[data-receipt]');
    if(rec){ openInvoiceReceipt(rec.getAttribute('data-receipt')); return; }
    const resched = e.target.closest('[data-resched]');
    if(resched){
      const reqId = resched.getAttribute('data-resched');
      const old = bookingsList.querySelector('.resched-form');
      if(old) old.remove();
      const req = window.StorageLayer.findRequestById(reqId);
      if(!req || !req.meta || !req.meta.appointment) return;
      const [curDate, curTime=''] = req.meta.appointment.split(' ');
      const form = document.createElement('div');
      form.className = 'resched-form';
      form.style.cssText = 'display:flex;gap:8px;align-items:center;margin-top:8px;flex-wrap:wrap;';
      form.innerHTML = `<input type="date" class="input" data-rs-date value="${esc(curDate)}" min="${new Date().toISOString().slice(0,10)}" style="max-width:170px;">
        <input type="time" class="input" data-rs-time value="${esc(curTime.slice(0,5))}" style="max-width:120px;">
        <button type="button" class="btn small primary" data-resched-save="${reqId}">حفظ الموعد الجديد</button>
        <button type="button" class="btn small" data-rs-close>إلغاء</button>`;
      resched.parentElement.appendChild(form);
      return;
    }
    const rsClose = e.target.closest('[data-rs-close]');
    if(rsClose){ const f = bookingsList.querySelector('.resched-form'); if(f) f.remove(); return; }
    const rsSave = e.target.closest('[data-resched-save]');
    if(rsSave){
      const reqId = rsSave.getAttribute('data-resched-save');
      const form = rsSave.closest('.resched-form');
      const d = form.querySelector('[data-rs-date]').value;
      const t = form.querySelector('[data-rs-time]').value;
      if(!d || !t){ alert('اختر التاريخ والوقت أولاً'); return; }
      const when = new Date(d + 'T' + t);
      if(when.getTime() < Date.now()){ alert('لا يمكن اختيار موعد في الماضي'); return; }
      const req = window.StorageLayer.findRequestById(reqId);
      if(!req) return;
      const meta = Object.assign({}, req.meta, { appointment: d + ' ' + t, rescheduled: true });
      window.StorageLayer.updateRequest(reqId, { meta });
      renderBookings();
      window.dispatchEvent(new CustomEvent('future:requests-updated'));
      return;
    }
  });
}

const openInvoiceReceipt = (invId) => {
  const inv = window.StorageLayer.findInvoiceById(invId);
  if (!inv) return;
  const escR = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const p = (window.StorageLayer.get('patients') || []).find(x => x.id === session.id) || {};
  const staff = window.StorageLayer.findStaffByPin(inv.staffPin);
  const fmt = (n) => Number(n || 0).toLocaleString('en-US');
  const win = window.open('', '_blank');
  if (!win) return;
  win.document.write(`<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>إيصال خدمة — منصة المستقبل</title>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
    <style>body{font-family:Cairo,system-ui;padding:32px;color:#111;max-width:560px;margin:auto}h1{font-size:20px}
    .row{display:flex;justify-content:space-between;border-bottom:1px dashed #ccc;padding:9px 0;font-size:14px}
    .amt{font-size:22px;font-weight:700}
    .st{padding:4px 14px;border-radius:999px;font-size:13px;font-weight:700}
    .paid{background:#dcfce7;color:#166534}.unpaid{background:#fee2e2;color:#991b1b}
    .foot{color:#555;font-size:12px;margin-top:24px}</style></head><body>
    <h1>منصة المستقبل — إيصال خدمة طبية</h1>
    <div class="row"><span>رقم الإيصال</span><b>${escR(inv.id)}</b></div>
    <div class="row"><span>المريض</span><b>${escR(p.name || session.name || '-')}</b></div>
    <div class="row"><span>الرقم الوطني</span><b>${escR(p.idNumber || '-')}</b></div>
    <div class="row"><span>الكادر المعالج</span><b>${escR(staff ? staff.name : '-')}</b></div>
    <div class="row"><span>النقابة</span><b>${escR(unionLabelMap[inv.union] || inv.union || '-')}</b></div>
    <div class="row"><span>الخدمة</span><b>${escR(inv.service)}</b></div>
    <div class="row"><span>تاريخ الخدمة</span><b>${new Date(inv.ts).toLocaleString('ar-SY')}</b></div>
    ${inv.paidAt ? `<div class="row"><span>وقت الدفع</span><b>${new Date(inv.paidAt).toLocaleString('ar-SY')}</b></div>` : ''}
    <div class="row"><span>المبلغ</span><span class="amt">${fmt(inv.amount)} د.ع</span></div>
    <div class="row"><span>الحالة</span><span class="st ${inv.status==='paid'?'paid':'unpaid'}">${inv.status==='paid'?'مدفوعة':'غير مدفوعة'}</span></div>
    <p class="foot">إيصال إلكتروني صادر من منصة المستقبل — ${new Date().toLocaleString('ar-SY')}</p>
    <script>window.onload=()=>{window.print();}<\/script></body></html>`);
  win.document.close();
};

const bookingForm = document.getElementById('bookingForm');
if(bookingForm){
  const unionSelect = document.getElementById('bookingUnion');
  const medsSection = document.getElementById('medicationsSection');
  const medsContainer = document.getElementById('medicationsContainer');
  const addMedBtn = document.getElementById('addMedication');
  const locationSection = document.getElementById('locationSection');
  const captureLocationBtn = document.getElementById('captureLocation');
  const locationStatusEl = document.getElementById('locationStatus');
  const submitAfterLocBtn = document.getElementById('submitAmbulanceAfterLocation');
  let capturedLocation = null;

  const addMedicationInput = () => {
    const idx = (medsContainer?.querySelectorAll('.medication-name').length || 0) + 1;
    const wrapper = document.createElement('div');
    wrapper.className = 'field';
    wrapper.innerHTML = `<input type="text" class="medication-name" placeholder="اسم الدواء ${idx}" />`;
    medsContainer.appendChild(wrapper);
  };

  if (unionSelect) {
    unionSelect.addEventListener('change', () => {
      const isPharmacy = unionSelect.value === 'pharmacy';
      const isAmbulance = unionSelect.value === 'ambulance';
      if (medsSection) medsSection.style.display = isPharmacy ? '' : 'none';
      if (isPharmacy && medsContainer && medsContainer.children.length === 0) {
        addMedicationInput();
      }
      if (locationSection) locationSection.style.display = isAmbulance ? '' : 'none';
      if (!isAmbulance) {
        capturedLocation = null;
        if (locationStatusEl) locationStatusEl.textContent = '';
        if (submitAfterLocBtn) submitAfterLocBtn.style.display = 'none';
      }
    });
  }

  if (addMedBtn) {
    addMedBtn.addEventListener('click', () => addMedicationInput());
  }

  bookingForm.addEventListener('submit', function(e){
    e.preventDefault();
    const union = document.getElementById('bookingUnion').value;
    const details = document.getElementById('bookingDetails').value.trim();
    const pin = document.getElementById('bookingPin').value.trim();
    const note = document.getElementById('bookingNote');
    
    if(!union || !details || !pin){
      if(note) note.textContent = 'الرجاء ملء جميع الحقول';
      return;
    }
    
    // Validate PIN format (should be 6 digits)
    if(!/^\d{6}$/.test(pin)){
      if(note) note.textContent = 'رقم PIN يجب أن يكون 6 أرقام';
      return;
    }
    
    // Check if staff with this PIN exists
    const staffMember = window.StorageLayer.findStaffByPin(pin);
    if(!staffMember){
      if(note) note.textContent = 'رقم PIN غير صحيح - لا يوجد متخصص بهذا الرقم';
      return;
    }
    
    // Check if staff union matches selected union
    if(staffMember.union !== union){
      if(note) note.textContent = 'رقم PIN لا ينتمي إلى ' + (unionLabelMap[union] || union);
      return;
    }

    // Block bookings for staff on leave
    const _todayBk = new Date().toISOString().slice(0,10);
    if(staffMember.schedule && staffMember.schedule.status==='off' && (!staffMember.schedule.until || staffMember.schedule.until >= _todayBk)){
      if(note) note.textContent = '🏖 هذا الكادر في إجازة' + (staffMember.schedule.until ? ' حتى ' + staffMember.schedule.until : '') + ' — حاول لاحقًا أو اختر كادرًا آخر';
      return;
    }

    // Optional appointment date/time
    const dateEl = document.getElementById('bookingDate');
    const timeEl = document.getElementById('bookingTime');
    const apptDate = dateEl ? dateEl.value : '';
    const apptTime = timeEl ? timeEl.value : '';
    if(apptDate){
      const apptTs = new Date(apptDate + 'T' + (apptTime || '23:59')).getTime();
      if(apptTs < Date.now()){
        if(note) note.textContent = 'تاريخ الموعد يجب أن يكون في المستقبل';
        return;
      }
    }

    // Create booking request
    const meta = {};
    if (union === 'pharmacy' && medsContainer) {
      const meds = Array.from(medsContainer.querySelectorAll('.medication-name'))
        .map(i=>i.value.trim()).filter(Boolean);
      if (meds.length) meta.medications = meds;
    }
    if (union === 'ambulance' && capturedLocation) {
      meta.location = capturedLocation;
    }
    if (apptDate) meta.appointment = apptDate + (apptTime ? ' ' + apptTime : '');
    const priorityEl = document.getElementById('bookingPriority');
    const priority = priorityEl ? priorityEl.value : 'normal';
    if (priority !== 'normal') meta.priority = priority;

    const r = window.StorageLayer.addRequest({
      patientId: session.id, 
      pin, 
      text: details, 
      union, 
      kind: 'booking',
      meta: Object.keys(meta).length ? meta : null
    });
    
    if(note) note.textContent = '✅ تم حجز الموعد برقم: ' + r.id + ' - سيتم التواصل معك قريباً';
    this.reset();
    if (medsSection) medsSection.style.display = 'none';
    if (medsContainer) medsContainer.innerHTML = '';
    if (locationSection) locationSection.style.display = 'none';
    capturedLocation = null;
    if (locationStatusEl) locationStatusEl.textContent = '';
    renderBookings();
    window.dispatchEvent(new CustomEvent('future:requests-updated'));
  });
  renderBookings();

  if (captureLocationBtn) {
    captureLocationBtn.addEventListener('click', async () => {
      if (!navigator.geolocation) {
        if (locationStatusEl) locationStatusEl.textContent = 'المتصفح لا يدعم تحديد الموقع';
        return;
      }
      if (locationStatusEl) locationStatusEl.textContent = 'جارٍ تحديد الموقع...';
      navigator.geolocation.getCurrentPosition((pos)=>{
        const { latitude, longitude, accuracy } = pos.coords;
        capturedLocation = { lat: latitude, lng: longitude, accuracy, ts: Date.now() };
        const mapsUrl = `https://www.google.com/maps?q=${latitude},${longitude}`;
        if (locationStatusEl) locationStatusEl.innerHTML = `
          تم تحديد الموقع: (${latitude.toFixed(5)}, ${longitude.toFixed(5)}) — دقة ≈ ${Math.round(accuracy)}م
          — <a href="${mapsUrl}" target="_blank">فتح الخريطة</a>
        `;
        try { window.open(mapsUrl, '_blank'); } catch(e) {}
        if (submitAfterLocBtn) submitAfterLocBtn.style.display = '';
      },(err)=>{
        if (locationStatusEl) locationStatusEl.textContent = 'تعذر تحديد الموقع: ' + (err && err.message ? err.message : 'خطأ غير معروف');
      },{ enableHighAccuracy: true, timeout: 10000, maximumAge: 0 });
    });
  }

  if (submitAfterLocBtn) {
    submitAfterLocBtn.addEventListener('click', () => {
      if (!capturedLocation) {
        if (locationStatusEl) locationStatusEl.textContent = 'يرجى تحديد الموقع أولاً';
        return;
      }
      bookingForm.requestSubmit();
    });
  }
}

// ---- متابعة كل الطلبات (أعراض / حجز / إحالة) مع النتائج والمالية ----
(function(){
  const listEl = document.getElementById('myRequestsList');
  const emptyEl = document.getElementById('myRequestsEmpty');
  if(!listEl) return;
  const S = window.StorageLayer;
  const kindLabelMap = { symptom:'طلب أعراض', booking:'حجز موعد', referral:'إحالة من كادر طبي' };
  const fmtIQD = (n) => Number(n||0).toLocaleString('en-US');
  const mrFilter = { kind:'all', status:'all', q:'' };
  const statusGroupMr = (s) => s==='new' ? 'new' : (s==='in_progress'||s==='confirmed') ? 'progress' : s==='completed' ? 'completed' : 'closed';
  const ensureMrBar = () => {
    if (document.getElementById('mrFilters')) return;
    const bar = document.createElement('div');
    bar.id = 'mrFilters';
    bar.style.cssText = 'display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px;';
    bar.innerHTML = `
      <select id="mrKind" class="input" style="max-width:150px;">
        <option value="all">كل الأنواع</option><option value="booking">حجوزات</option><option value="symptom">طلبات أعراض</option><option value="referral">إحالات</option></select>
      <select id="mrStatus" class="input" style="max-width:160px;">
        <option value="all">كل الحالات</option><option value="new">جديدة</option><option value="progress">قيد المعالجة</option><option value="completed">مكتملة</option><option value="closed">ملغاة/مرفوضة</option></select>
      <input id="mrSearch" type="search" class="input" placeholder="🔍 بحث بنص الطلب أو اسم الكادر" style="flex:1;min-width:170px;" />
      <span id="mrCount" style="color:var(--muted);font-size:13px;"></span>`;
    listEl.parentNode.insertBefore(bar, listEl);
    bar.querySelector('#mrKind').addEventListener('change', (e) => { mrFilter.kind = e.target.value; render(); });
    bar.querySelector('#mrStatus').addEventListener('change', (e) => { mrFilter.status = e.target.value; render(); });
    bar.querySelector('#mrSearch').addEventListener('input', (e) => { mrFilter.q = e.target.value.trim().toLowerCase(); render(); });
  };

  const render = () => {
    const allMine = (S.get('requests')||[]).filter(r => r.patientId === session.id);
    ensureMrBar();
    const mine = allMine.filter(r => {
      if (mrFilter.kind !== 'all' && (r.kind || 'symptom') !== mrFilter.kind) return false;
      if (mrFilter.status !== 'all' && statusGroupMr(r.status) !== mrFilter.status) return false;
      if (mrFilter.q) {
        const staff = S.findStaffByPin(r.pin);
        if (!((r.text + ' ' + (staff ? staff.name : '')).toLowerCase().includes(mrFilter.q))) return false;
      }
      return true;
    });
    const countEl = document.getElementById('mrCount');
    if (countEl) countEl.textContent = `عرض ${mine.length} من ${allMine.length} طلبًا`;
    listEl.innerHTML = '';
    if(emptyEl) emptyEl.style.display = allMine.length ? 'none' : 'block';
    if (!mine.length && allMine.length) {
      const li = document.createElement('li');
      li.style.cssText = 'color:var(--muted);font-size:14px;padding:10px 0;';
      li.textContent = 'لا توجد نتائج مطابقة للفلتر المحدد';
      listEl.appendChild(li);
      return;
    }
    mine.sort((a,b)=>b.ts-a.ts).forEach(r => {
      const staff = S.findStaffByPin(r.pin);
      const badgeClass = r.status==='completed' ? 'done' : (r.status==='rejected'||r.status==='cancelled') ? 'new' : 'progress';
      const parts = [];
      if (r.kind === 'referral' && r.meta && r.meta.referredBy) {
        const referrer = S.findStaffByPin(r.meta.referredBy);
        parts.push(`<div class="booking-meta">↩️ محال من: ${esc(referrer ? referrer.name : 'كادر طبي')}</div>`);
      }
      const d = r.processingDetails || {};
      if (r.status === 'completed') {
        if (d.diagnosis) parts.push(`<div class="booking-meta">🔍 التشخيص: ${esc(d.diagnosis)}</div>`);
        const treatment = (d.prescriptions||[]).map(p => typeof p === 'string' ? p : p.name).filter(Boolean).join('، ') || d.prescription || '';
        if (treatment) parts.push(`<div class="booking-meta">💊 العلاج: ${esc(treatment)}</div>`);
      }
      const results = (r.meta && Array.isArray(r.meta.referralResults)) ? r.meta.referralResults : [];
      if (results.length) {
        parts.push(`<div class="booking-meta">📋 نتائج الإحالات:</div>` + results.map(res =>
          `<div class="booking-meta" style="padding-right:14px;">• ${esc(unionLabelMap[res.union] || res.union)} — ${esc(res.staff || 'كادر')}${res.cancelled ? ' (أُلغيت)' : ''}: ${esc(res.diagnosis || 'بدون تشخيص')}${res.notes && res.cancelled ? ' — ' + esc(res.notes) : ''}</div>`).join(''));
      }
      if (r.status === 'completed' && r.kind !== 'booking') {
        const inv = S.findInvoiceByRequest(r.id);
        if (inv) {
          const recBtn = `<button type="button" class="btn small dark" data-receipt-tr="${inv.id}">🖨 إيصال</button>`;
          parts.push(inv.status === 'paid'
            ? `<div class="booking-meta">💰 ${fmtIQD(inv.amount)} د.ع — <span class="badge done">مدفوعة</span> ${recBtn}</div>`
            : `<div class="booking-meta">💰 ${fmtIQD(inv.amount)} د.ع — <span class="badge new">غير مدفوعة</span> <button type="button" class="btn small primary" data-pay-tr="${inv.id}">دفع الآن</button> ${recBtn}</div>`);
        }
      }
      if (r.status === 'completed' && r.kind !== 'booking') {
        const myRating = S.getRatingsByRequest(r.id).find(x => x.patientId === session.id);
        if (myRating) {
          parts.push(`<div class="booking-meta">⭐ ${'★'.repeat(myRating.stars)}${'☆'.repeat(5 - myRating.stars)} (${myRating.stars}/5)${myRating.comment ? ' — ' + esc(myRating.comment) : ''}</div>`);
        } else {
          parts.push(`<div class="booking-meta">قيّم الخدمة: ${[1,2,3,4,5].map(n => `<button type="button" class="star-btn" data-star-tr="${n}" data-req-tr="${r.id}" title="${n}/5" style="background:none;border:none;cursor:pointer;font-size:18px;color:#f59e0b;padding:0 2px;">★</button>`).join('')}</div>`);
        }
      }
      const cancel = (r.status === 'new' || r.status === 'confirmed')
        ? `<button type="button" class="btn small danger" data-cancel-tr="${r.id}">${r.kind === 'booking' ? 'إلغاء الحجز' : 'إلغاء الطلب'}</button>` : '';
      const li = document.createElement('li');
      li.className = 'booking-item';
      li.innerHTML = `<div class="booking-main">
          <div class="booking-title">${esc(kindLabelMap[r.kind] || 'طلب')} — ${esc(unionLabelMap[r.union] || 'غير محدد')} · ${esc(staff ? staff.name : 'كادر غير معروف')} <span class="badge ${badgeClass}">${esc((statusLabelMap[r.status]) || r.status)}</span></div>
          <div class="booking-text">${esc(r.text)}</div>
          ${cancel}${parts.join('')}
        </div>
        <div class="booking-meta">${new Date(r.ts).toLocaleString('ar-SY')}</div>`;
      listEl.appendChild(li);
    });
  };

  listEl.addEventListener('click', (e) => {
    const cancelBtn = e.target.closest('[data-cancel-tr]');
    if (cancelBtn) {
      if (confirm('هل تريد إلغاء هذا الطلب؟')) {
        const reqId = cancelBtn.getAttribute('data-cancel-tr');
        const reason = prompt('سبب الإلغاء (اختياري) — يساعد الكادر على فهم السبب', '') || '';
        const req = S.findRequestById(reqId);
        const meta = Object.assign({}, req && req.meta, reason ? { cancelReason: reason } : {});
        S.updateRequest(reqId, { status: 'cancelled', meta });
        if (req && req.kind === 'referral' && req.meta && req.meta.originRequestId) {
          const origin = S.findRequestById(req.meta.originRequestId);
          if (origin) {
            const list = (origin.meta && origin.meta.referralResults) || [];
            list.push({
              union: req.union,
              staff: (S.findStaffByPin(req.pin) || {}).name || 'الكادر المحال إليه',
              diagnosis: '—',
              notes: 'ألغى المريض الإحالة' + (reason ? ' — ' + reason : ''),
              at: Date.now(),
              cancelled: true
            });
            S.updateRequest(req.meta.originRequestId, { meta: { ...(origin.meta || {}), referralResults: list } });
          }
        }
        render();
        window.dispatchEvent(new CustomEvent('future:requests-updated'));
      }
      return;
    }
    const payBtn = e.target.closest('[data-pay-tr]');
    if (payBtn) {
      const inv = S.findInvoiceById(payBtn.getAttribute('data-pay-tr'));
      if (inv && confirm(`دفع ${fmtIQD(inv.amount)} دينار عراقي للخدمة؟`)) {
        S.payInvoice(inv.id);
        render();
        window.dispatchEvent(new CustomEvent('future:requests-updated'));
      }
      return;
    }
    const starTr = e.target.closest('[data-star-tr]');
    if (starTr) {
      const reqId = starTr.getAttribute('data-req-tr');
      const req = S.findRequestById(reqId);
      if (!req) return;
      const comment = prompt('أضف ملاحظة مع التقييم (اختياري)', '') || '';
      S.addRating({ requestId: reqId, patientId: session.id, staffPin: req.pin, stars: Number(starTr.getAttribute('data-star-tr')), comment });
      render();
      return;
    }
    const recTr = e.target.closest('[data-receipt-tr]');
    if (recTr) { openInvoiceReceipt(recTr.getAttribute('data-receipt-tr')); }
  });

  window.addEventListener('future:requests-updated', render);
  render();
})();

window.addEventListener('future:requests-updated', () => renderBookings());
if (window.StorageLayer && window.StorageLayer.onLiveChange) {
  window.StorageLayer.onLiveChange(() => window.dispatchEvent(new CustomEvent('future:requests-updated')));
}