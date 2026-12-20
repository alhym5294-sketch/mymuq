const getStaffSession = () => JSON.parse(sessionStorage.getItem('sessionStaff')||'null');
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const authSection = document.getElementById('staffAuth');
const dashSection = document.getElementById('staffDash');
const patientProcessingSection = document.getElementById('patientProcessingSection');
const postProcessingSection = document.getElementById('postProcessingSection');
const viewResultsSection = document.getElementById('viewResultsSection');
const authGrid = document.getElementById('staffAuthGrid');
const isUnionPage = document.body && document.body.dataset && document.body.dataset.page && document.body.dataset.page.startsWith('staff-');

const validateStaffSession = () => {
  const session = getStaffSession();
  if (!session) return null;
  const rec = window.StorageLayer.findStaffByPin(session.pin);
  if (!rec || rec.id !== session.id || rec.active === false) {
    sessionStorage.removeItem('sessionStaff');
    return null;
  }
  return session;
};

const initPage = () => {
  const session = validateStaffSession();
  if (!session) {
    // On union-specific staff pages, require an existing staff session
    if (isUnionPage) {
      // All union staff pages live in the same folder as staff.html
      window.location.href = 'staff.html';
      return;
    }
    // Main staff page: show login and hide dashboard
    if (authGrid) authGrid.style.display = 'grid';
    if (dashSection) dashSection.style.display = 'none';
    return;
  }

  // Authenticated staff: hide auth (if present) and show dashboard
  if (authGrid) authGrid.style.display = 'none';
  if (dashSection) {
    dashSection.style.display = 'grid';
    renderDash();
  }
};

document.addEventListener('DOMContentLoaded', initPage);
const dashFilter = { status: 'all', kind: 'all', q: '' };
const statusGroup = (s) =>
  s === 'new' ? 'new'
  : (s === 'in_progress' || s === 'confirmed') ? 'progress'
  : s === 'completed' ? 'completed'
  : 'closed';

const ensureFilterBar = () => {
  const table = document.querySelector('#requestsTable');
  if (!table) return;
  let bar = document.getElementById('dashFilters');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'dashFilters';
    bar.style.cssText = 'display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px;';
    bar.innerHTML = `
      <select id="dfStatus" class="input" style="max-width:170px;">
        <option value="all">كل الحالات</option>
        <option value="new">جديدة</option>
        <option value="progress">قيد المعالجة</option>
        <option value="completed">مكتملة</option>
        <option value="closed">ملغاة/مرفوضة</option>
      </select>
      <select id="dfKind" class="input" style="max-width:160px;">
        <option value="all">كل الأنواع</option>
        <option value="booking">حجوزات</option>
        <option value="symptom">طلبات أعراض</option>
        <option value="referral">إحالات</option>
      </select>
      <input id="dfSearch" type="search" class="input" placeholder="🔍 بحث باسم المريض أو نص الطلب" style="flex:1;min-width:180px;" />
      <span id="dfCount" style="color:var(--muted);font-size:13px;"></span>`;
    table.parentNode.insertBefore(bar, table);
    bar.querySelector('#dfStatus').addEventListener('change', (e) => { dashFilter.status = e.target.value; renderDash(); });
    bar.querySelector('#dfKind').addEventListener('change', (e) => { dashFilter.kind = e.target.value; renderDash(); });
    bar.querySelector('#dfSearch').addEventListener('input', (e) => { dashFilter.q = e.target.value.trim().toLowerCase(); renderDash(); });
  }
  bar.querySelector('#dfStatus').value = dashFilter.status;
  bar.querySelector('#dfKind').value = dashFilter.kind;
};

const renderDash = () => {
  // Filter requests: 
  // 1. Symptom requests: match by staff PIN
  // 2. Booking requests: match by patient-entered PIN (which should match staff's PIN)
  const session = getStaffSession();
  if(!session) return;
  const allRequests = window.StorageLayer.get('requests') || [];
  const requests = allRequests.filter(r => {
    // For symptoms: match by staff PIN
    if(r.kind === 'symptom') return r.pin === session.pin;
    // For bookings: match by patient-entered PIN (should be the staff's PIN)
    if(r.kind === 'booking') return r.pin === session.pin;
    // Referrals sent by another union's staff to this staff's PIN
    if(r.kind === 'referral') return r.pin === session.pin;
    return false;
  });
  
  const tbody = document.querySelector('#requestsTable tbody');
  renderUnionStats();
  renderAvailBar();
  renderUpcomingAppts();
  if (!tbody) return;
  const patientName = (r) => {
    const p = (window.StorageLayer.get('patients')||[]).find(p=>p.id===r.patientId);
    return p ? p.name : '';
  };
  const visible = requests.filter(r => {
    if (dashFilter.status !== 'all' && statusGroup(r.status) !== dashFilter.status) return false;
    if (dashFilter.kind !== 'all' && (r.kind || 'symptom') !== dashFilter.kind) return false;
    if (dashFilter.q && !((patientName(r) + ' ' + r.text).toLowerCase().includes(dashFilter.q))) return false;
    return true;
  });
  ensureFilterBar();
  const countEl = document.querySelector('#dfCount');
  if (countEl) { countEl.setAttribute('data-all', requests.length); countEl.textContent = `عرض ${visible.length} من ${requests.length} طلبًا`; }
  tbody.innerHTML = '';
  if (!visible.length) {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td colspan="6" style="text-align:center;color:var(--muted);padding:18px;">${requests.length ? 'لا توجد نتائج مطابقة للفلتر المحدد' : 'لا توجد طلبات بعد'}</td>`;
    tbody.appendChild(tr);
    return;
  }
  const statusLabelMap = { new:'جديد', in_progress:'قيد الاستقبال', confirmed:'مؤكد', completed:'مكتمل', rejected:'مرفوض', cancelled:'ملغى من المريض' };
  const priorityRank = { urgent:2, high:1 };
  const priorityMap = { urgent:{label:'🚨 طارئة', cls:'new'}, high:{label:'⚡ عالية', cls:'progress'} };
  const openRank = (r) => ['completed','rejected','cancelled'].includes(r.status) ? 0 : 1;
  visible.sort((a,b) => (openRank(b)-openRank(a)) || ((priorityRank[b.meta&&b.meta.priority]||0)-(priorityRank[a.meta&&a.meta.priority]||0)) || (b.ts-a.ts)).forEach(r=>{
    const patient = (window.StorageLayer.get('patients')||[]).find(p=>p.id===r.patientId);
    const tr = document.createElement('tr');
    const badgeClass = r.status==='new'?'new':(r.status==='completed'||r.status==='rejected'||r.status==='cancelled')?(r.status==='completed'?'done':'progress'):'progress';
    const kindLabel = r.kind === 'booking' ? 'حجز' : (r.kind === 'referral' ? 'إحالة' : 'طلب');
    const unionLabel = r.union || '';
    const pr = r.meta && r.meta.priority ? priorityMap[r.meta.priority] : null;
    const priorityBadge = pr ? ` <span class="badge ${pr.cls}" style="font-size:11px;">${pr.label}</span>` : '';
    const appointment = r.meta && r.meta.appointment ? `<div style="font-size:12px;color:var(--muted);">📅 ${esc(r.meta.appointment)}${r.meta.rescheduled && !['completed','cancelled','rejected'].includes(r.status) ? ' <span class="badge progress" style="font-size:11px;">🔁 عُدّل من المريض</span>' : ''}</div>` : '';
    const cancelInfo = r.status === 'cancelled' && r.meta && r.meta.cancelReason
      ? `<div style="font-size:12px;color:var(--muted);">سبب الإلغاء: ${esc(r.meta.cancelReason)}</div>` : '';
    let actions = '';
    if (r.status === 'new') {
      if (r.kind === 'booking') {
        actions = `<button class="btn small primary" data-act="receive" data-id="${r.id}">استقبل طلب</button>
          <button class="btn small info" data-act="confirm-appt" data-id="${r.id}">تأكيد الموعد</button>
          <button class="btn small danger" data-act="reject" data-id="${r.id}">رفض</button>`;
      } else {
        actions = `<button class="btn small primary" data-act="receive" data-id="${r.id}">استقبل طلب</button>`;
      }
    } else if (r.status === 'confirmed') {
      actions = `<button class="btn small primary" data-act="receive" data-id="${r.id}">استقبل طلب</button>`;
    } else if (r.status === 'in_progress') {
      actions = `<button class="btn small primary" data-act="receive" data-id="${r.id}">متابعة الاستقبال</button>`;
    } else {
      actions = '<span style="color:var(--muted);font-size:12px;">-</span>';
    }
    tr.innerHTML = `<td>${new Date(r.ts).toLocaleString('ar-SY')}</td>
      <td>${esc(patient?patient.name:'-')}</td>
      <td>${kindLabel}${unionLabel ? ' - ' + esc(unionLabel) : ''}${priorityBadge}${appointment}${cancelInfo}</td>
      <td>${esc(r.text)}</td>
      <td><span class="badge ${badgeClass}">${statusLabelMap[r.status]||r.status}</span></td>
      <td>${actions}</td>`;
    tbody.appendChild(tr);
  });
};

const staffLogoutBtn = document.getElementById('staffLogout');
if (staffLogoutBtn) {
  staffLogoutBtn.addEventListener('click', ()=>{
    sessionStorage.setItem('sessionStaff','null');
    // Return to main homepage from any staff page (main or union-specific)
    window.location.href='../../index.html';
  });
}

// Unified Login Handler (only on main staff page)
const staffLoginForm = document.getElementById('staffLoginForm');
if (staffLoginForm) {
  staffLoginForm.addEventListener('submit', function(e){
    e.preventDefault();
    const username = document.getElementById('staffUser').value.trim();
    const password = document.getElementById('staffPass').value;
    const pin = document.getElementById('staffPin').value.trim();
    
    const loginResult = window.Auth.staffLogin({username,password});
    if(loginResult === 'inactive'){
      document.getElementById('staffLoginNote').textContent = 'هذا الحساب موقوف من نقابة الكادر — راجع الإدارة';
      return;
    }
    if(loginResult !== true){
      document.getElementById('staffLoginNote').textContent = 'بيانات المستخدم غير صحيحة';
      return;
    }
    
    // Verify PIN matches the staff member's PIN
    const staff = window.StorageLayer.findStaffByUsername(username);
    if(!staff || staff.pin !== pin){
      document.getElementById('staffLoginNote').textContent = 'رمز PIN غير صحيح';
      sessionStorage.setItem('sessionStaff','null');
      return;
    }
    
    // Determine which staff page to redirect to based on union
    const staffMap = {
      doctors: '../../pages/staff/staff-doctors.html',
      pharmacy: '../../pages/staff/staff-pharmacy.html',
      nursing: '../../pages/staff/staff-nursing.html',
      radiology: '../../pages/staff/staff-radiology.html',
      physio: '../../pages/staff/staff-physio.html',
      ambulance: '../../pages/staff/staff-ambulance.html',
      labs: '../../pages/staff/staff-labs.html',
      clinics: '../../pages/staff/staff-clinics.html',
      hospitals: '../../pages/staff/staff-hospitals.html'
    };
    
    const targetPage = staffMap[staff.union] || 'staff.html';
    document.getElementById('staffLoginNote').textContent = 'تم الدخول بنجاح...';
    setTimeout(() => {
      window.location.href = targetPage;
    }, 500);
  });
}

const requestsTable = document.querySelector('#requestsTable');
if (requestsTable) {
  requestsTable.addEventListener('click', function(e){
  const btn = e.target.closest('button[data-id]');
  if(!btn) return;
  const id = btn.getAttribute('data-id');
  const act = btn.getAttribute('data-act');

  if (act === 'receive') {
    handleReceiveRequest(id);
  } else if (act === 'confirm-appt') {
    window.StorageLayer.updateRequest(id, { status: 'confirmed' });
    renderDash();
  } else if (act === 'reject') {
    if (confirm('هل تريد رفض هذا الطلب؟')) {
      window.StorageLayer.updateRequest(id, { status: 'rejected' });
      renderDash();
    }
  }
  });
}

const handleReceiveRequest = async (requestId) => {
  const request = window.StorageLayer.findRequestById(requestId);
  if (!request) {
    alert('الطلب غير موجود.');
    return;
  }

  const patient = window.StorageLayer.findPatientById(request.patientId);
  if (!patient) {
    alert('المريض غير موجود.');
    return;
  }

  // Hide staff dashboard and show patient processing section
  if (request.status === 'new' || request.status === 'confirmed') {
    window.StorageLayer.updateRequest(requestId, { status: 'in_progress' });
    request.status = 'in_progress';
  }
  const statusAr = { new:'جديد', confirmed:'مؤكد', in_progress:'قيد الاستقبال', completed:'مكتمل' }[request.status] || request.status;
  dashSection.style.display = 'none';
  patientProcessingSection.style.display = 'grid';

  // Populate patient details
  const patientDetailsDiv = document.getElementById('patientDetails');
  const loc = request.union === 'ambulance' && request.meta && request.meta.location ? request.meta.location : null;
  const mapsUrl = loc ? `https://www.google.com/maps?q=${loc.lat},${loc.lng}` : '';
  const locHtml = loc ? `
    <p><strong>موقع المريض (GPS):</strong> (${Number(loc.lat).toFixed(5)}, ${Number(loc.lng).toFixed(5)}) — دقة ≈ ${Math.round(loc.accuracy||0)}م</p>
    <p><a class="btn small info" href="${mapsUrl}" target="_blank">فتح في الخرائط</a></p>
  ` : '';
  const pastVisits = (patient.records || []).slice().sort((a, b) => (Number(b.date) || 0) - (Number(a.date) || 0)).slice(0, 4);
  const pastHtml = pastVisits.length ? `
    <p><strong>زيارات سابقة (${(patient.records || []).length}):</strong></p>
    ${pastVisits.map(rv => `<div style="font-size:13px;color:var(--muted);margin-top:3px;">• ${new Date(rv.date).toLocaleDateString('ar-SY')} — ${esc(rv.diagnosis || 'بدون تشخيص')}${rv.source ? ' (' + esc(rv.source) + ')' : ''}</div>`).join('')}` : '';
  patientDetailsDiv.innerHTML = `
    <p><strong>اسم المريض:</strong> ${esc(patient.name)}</p>
    <p><strong>رقم الهوية:</strong> ${esc(patient.idNumber)}</p>
    <p><strong>نوع الطلب:</strong> ${request.kind === 'booking' ? 'حجز' : (request.kind === 'referral' ? 'إحالة' : 'طلب')}</p>
    <p><strong>تفاصيل الطلب:</strong> ${esc(request.text)}</p>
    <p><strong>تاريخ الطلب:</strong> ${new Date(request.ts).toLocaleString('ar-SY')}</p>
    ${locHtml}
    ${pastHtml}
  `;

  const medicationNameEl = document.getElementById('medicationName');
  if (medicationNameEl) {
    const presList = request.processingDetails && request.processingDetails.prescriptions;
    const prescription = request.processingDetails && request.processingDetails.prescription;
    const ordinal = ['الأول','الثاني','الثالث','الرابع','الخامس','السادس','السابع','الثامن','التاسع','العاشر'];
    if (Array.isArray(presList) && presList.length) {
      const lines = presList.map((item,i)=>{
        if (typeof item === 'string') {
          return `<div>الدواء ${ordinal[i]||('#'+(i+1))}: ${esc(item)}</div>`;
        }
        const timesStr = item.times ? Object.entries(item.times).map(([k,v])=>{
          const kLabel = k==='morning'?'صباحاً':k==='noon'?'ظهراً':k==='evening'?'مساءً':'ليلاً';
          return `${kLabel} ${v}`;
        }).join('، ') : '';
        return `<div>الدواء ${ordinal[i]||('#'+(i+1))}: ${esc(item.name)}${timesStr ? ' — أوقات: ' + esc(timesStr) : ''}</div>`;
      }).join('');
      medicationNameEl.innerHTML = `<div>الوصفة الطبية:</div>${lines}<div>الحالة الحالية: ${statusAr}</div>`;
    } else if (prescription) {
      const items = prescription.split(/[,،]\s*/).filter(Boolean);
      if (items.length>1){
        const lines = items.map((n,i)=>`<div>الدواء ${ordinal[i]||('#'+(i+1))}: ${esc(n)}</div>`).join('');
        medicationNameEl.innerHTML = `<div>الوصفة الطبية:</div>${lines}<div>الحالة الحالية: ${statusAr}</div>`;
      } else {
        medicationNameEl.textContent = `الوصفة الطبية: ${prescription} — الحالة الحالية: ${statusAr}`;
      }
    } else if (request.union === 'pharmacy' && request.meta && Array.isArray(request.meta.medications) && request.meta.medications.length) {
      const lines = request.meta.medications.map((n,i)=>`<div>الدواء ${ordinal[i]||('#'+(i+1))}: ${esc(n)}</div>`).join('');
      medicationNameEl.innerHTML = `<div>الأدوية المطلوبة:</div>${lines}<div>الحالة الحالية: ${statusAr}</div>`;
    } else {
      const label = request.kind === 'booking' ? 'تفاصيل الحجز' : 'تفاصيل الحالة';
      medicationNameEl.textContent = `${label}: ${request.text} — الحالة الحالية: ${statusAr}`;
    }
  }

  // Store current request ID for later use in form submission
  patientProcessingSection.dataset.currentRequestId = requestId;

  // Clear previous form data if any
  document.getElementById('patientProcessingForm').reset();
  // Hide PIN fields initially
  document.querySelectorAll('.pin-field').forEach(el => el.style.display = 'none');
};
// Event listeners for checkboxes to show/hide PIN fields
document.querySelectorAll('#patientProcessingForm input[type="checkbox"]').forEach(checkbox => {
  checkbox.addEventListener('change', (event) => {
    const pinFieldId = `pin${event.target.id.replace('to', '')}`;
    const pinField = document.getElementById(pinFieldId);
    if (pinField) {
      pinField.style.display = event.target.checked ? 'block' : 'none';
      if (!event.target.checked) {
        pinField.value = '';
      }
    }

    const notesFieldId = `notes${event.target.id.replace('to', '')}`;
    const notesField = document.getElementById(notesFieldId);
    if (notesField) {
      notesField.style.display = event.target.checked ? 'block' : 'none';
      if (!event.target.checked) {
        notesField.value = '';
      }
    }
  });
});

['Morning','Noon','Evening','Night'].forEach(k=>{
  const cb = document.getElementById(`enable${k}`);
  const timeEl = document.getElementById(`time${k}`);
  if (cb && timeEl) {
    cb.addEventListener('change', ()=>{
      timeEl.style.display = cb.checked ? 'block' : 'none';
      if (!cb.checked) timeEl.value = '';
    });
  }
});

const patientProcessingForm = document.getElementById('patientProcessingForm');
if (patientProcessingForm) {
  patientProcessingForm.addEventListener('submit', function(e) {
  e.preventDefault();

  const requestId = patientProcessingSection.dataset.currentRequestId;
  if (!requestId) {
    alert('خطأ: لم يتم تحديد طلب.');
    return;
  }
  const session = getStaffSession() || { name: 'الكادر', pin: '' };

  const formData = new FormData(this);
  const updates = {
    processingDetails: {}
  };

  // Collect checkbox and PIN data
  document.querySelectorAll('#patientProcessingForm input[type="checkbox"]').forEach(checkbox => {
    const key = checkbox.id;
    updates.processingDetails[key] = checkbox.checked;
    if (checkbox.checked) {
      const pinFieldId = `pin${key.replace('to', '')}`;
      const pinField = document.getElementById(pinFieldId);
      if (pinField) {
        updates.processingDetails[`${key}PIN`] = pinField.value;
      }

      const notesFieldId = `notes${key.replace('to', '')}`;
      const notesField = document.getElementById(notesFieldId);
      if (notesField) {
        updates.processingDetails[`${key}Notes`] = notesField.value;
      }
    }
  });

  if (window.STAFF_UNION === 'pharmacy') {
    const medSchedule = {};
    const dosageEl = document.getElementById('dosage');
    const durationEl = document.getElementById('durationDays');
    const startDateEl = document.getElementById('startDate');
    const freqEl = document.getElementById('frequencyPerDay');
    const instrEl = document.getElementById('instructions');
    const notesEl = document.getElementById('drugNotes');
    if (dosageEl) medSchedule.dosage = dosageEl.value;
    if (durationEl) medSchedule.durationDays = durationEl.value;
    if (startDateEl) medSchedule.startDate = startDateEl.value;
    if (freqEl) medSchedule.frequencyPerDay = freqEl.value;
    if (instrEl) medSchedule.instructions = instrEl.value;
    if (notesEl) medSchedule.notes = notesEl.value;
    const times = {};
    ['Morning','Noon','Evening','Night'].forEach(k=>{
      const enableEl = document.getElementById(`enable${k}`);
      const timeEl = document.getElementById(`time${k}`);
      if (enableEl && enableEl.checked && timeEl && timeEl.value) {
        times[k.toLowerCase()] = timeEl.value;
      }
    });
    medSchedule.times = times;
    updates.processingDetails.medSchedule = medSchedule;
  }

  window.StorageLayer.updateRequest(requestId, updates);

  // Deliver referrals: each checked hand-off becomes a real request for the target union staff
  const originReq = window.StorageLayer.findRequestById(requestId);
  const referralUnionMap = {
    toDispensary:'clinics', toClinic:'clinics', toHospital:'hospitals', toLab:'labs',
    toPharmacy:'pharmacy', toRadiology:'radiology', toPhysiotherapy:'physio', toNursing:'nursing',
    toNurse:'nursing', toPhysio:'physio'
  };
  let referralsSent = 0;
  document.querySelectorAll('#patientProcessingForm input[type="checkbox"]').forEach(checkbox => {
    const union = referralUnionMap[checkbox.id];
    if (!checkbox.checked || !union || !originReq) return;
    const pinField = document.getElementById(`pin${checkbox.id.replace('to','')}`);
    const notesField = document.getElementById(`notes${checkbox.id.replace('to','')}`);
    const pin = pinField ? pinField.value.trim() : '';
    if (!/^\d{6}$/.test(pin)) return;
    const target = window.StorageLayer.findStaffByPin(pin);
    if (!target || target.union !== union) return;
    window.StorageLayer.addRequest({
      patientId: originReq.patientId,
      pin,
      text: `إحالة من ${session.name}: ${originReq.text}` + (notesField && notesField.value.trim() ? ` — ملاحظات: ${notesField.value.trim()}` : ''),
      union,
      kind: 'referral',
      meta: { referredBy: session.pin, originRequestId: requestId }
    });
    referralsSent++;
  });

  patientProcessingSection.style.display = 'none';
  if (window.STAFF_UNION === 'pharmacy') {
    const details = updates.processingDetails;
    const names = pharmacyMedNames(originReq);
    const schedText = medScheduleText(details.medSchedule);
    if (names.length && window.StorageLayer.dispenseMedications) {
      const res = window.StorageLayer.dispenseMedications(names);
      if (res.shortages.length) details.stockShortage = res.shortages.join('، ');
    }
    details.diagnosis = 'صرف دوائي' + (names.length ? ': ' + names.join('، ') : '');
    details.treatmentText = [names.join('، '), schedText].filter(Boolean).join(' — ');
    details.pharmacyNotes = (details.medSchedule && details.medSchedule.notes) || '';
    const invoice = finalizeVisit(requestId, details);
    const invText = invoice ? ` الفاتورة: ${Number(invoice.amount).toLocaleString('en-US')} د.ع` : '';
    const shortText = details.stockShortage ? ` — تعذر صرف: ${details.stockShortage}` : '';
    alert('تم إتمام الصرف وإغلاق الطلب.' + invText + shortText);
    backToDash();
  } else if (!viewResultsSection) {
    alert(referralsSent > 0
      ? `تم إتمام المعالجة الأولية وإرسال ${referralsSent} إحالة.`
      : 'تم إتمام مراحل المعالجة الأولية بنجاح.');
    backToDash();
  } else {
    alert(referralsSent > 0
      ? `تم إتمام المعالجة الأولية وإرسال ${referralsSent} إحالة.`
      : 'تم إتمام مراحل المعالجة الأولية بنجاح.');
    viewResultsSection.style.display = 'grid';
    if (postProcessingSection) {
      postProcessingSection.dataset.currentRequestId = requestId;
    }
    const postProcessingFormEl = document.getElementById('postProcessingForm');
    if (postProcessingFormEl) {
      postProcessingFormEl.reset();
    }
    displayResults(requestId);
  }
  });
}

// Shared visit finalisation: status + patient health record + invoice + referral write-back.
const staffContext = () => getStaffSession() || { name: 'الكادر', pin: '', union: window.STAFF_UNION || '' };

const pharmacyMedNames = (req) => {
  const S = window.StorageLayer;
  if (req.meta && Array.isArray(req.meta.medications) && req.meta.medications.length) return req.meta.medications;
  const origin = req.meta && req.meta.originRequestId ? S.findRequestById(req.meta.originRequestId) : null;
  const pres = origin && origin.processingDetails && origin.processingDetails.prescriptions;
  if (Array.isArray(pres) && pres.length) return pres.map(p => typeof p === 'string' ? p : p.name).filter(Boolean);
  const single = origin && origin.processingDetails && origin.processingDetails.prescription;
  if (single) return String(single).split(/[,،]\s*/).filter(Boolean);
  return [];
};

const medScheduleText = (sched) => {
  if (!sched) return '';
  const parts = [];
  if (sched.dosage) parts.push(`الجرعة ${sched.dosage}`);
  if (sched.durationDays) parts.push(`المدة ${sched.durationDays} يوم`);
  if (sched.frequencyPerDay) parts.push(`${sched.frequencyPerDay} مرات يومياً`);
  if (sched.times && Object.keys(sched.times).length) {
    const labels = { morning: 'صباحاً', noon: 'ظهراً', evening: 'مساءً', night: 'ليلاً' };
    parts.push(Object.entries(sched.times).map(([k, v]) => `${labels[k] || k} ${v}`).join(' / '));
  }
  if (sched.instructions) parts.push(sched.instructions);
  return parts.join(' — ');
};

const finalizeVisit = (requestId, details) => {
  const S = window.StorageLayer;
  const session = staffContext();
  const before = S.findRequestById(requestId);
  if (!before) return null;
  S.updateRequest(requestId, { status: 'completed', processingDetails: details });
  const req = S.findRequestById(requestId);

  const recPatient = (S.get('patients') || []).find(p => p.id === req.patientId);
  if (recPatient) {
    const fromPrescriptions = (details.prescriptions || [])
      .map(p => p.name + (p.times && Object.keys(p.times).length ? ` (${Object.values(p.times).join(' / ')})` : ''))
      .join('، ');
    const treatment = details.treatmentText || fromPrescriptions || details.prescription || details.pharmacyNotes || '';
    S.addPatientRecord(recPatient.id, {
      date: Date.now(),
      diagnosis: details.diagnosis || '',
      treatment,
      lab: details.pharmacyNotes || '',
      source: req.union || session.union || ''
    });
  }

  let invoice = null;
  if (!S.findInvoiceByRequest(requestId)) {
    invoice = S.addInvoice({
      patientId: req.patientId,
      requestId,
      union: window.STAFF_UNION || req.union || session.union,
      staffPin: session.pin,
      service: (req.kind === 'referral' ? 'إحالة مكتملة' : req.kind === 'booking' ? 'كشفة ومتابعة' : 'استشارة وخدمة') + (details.diagnosis ? ' — ' + String(details.diagnosis).slice(0, 60) : '')
    });
    S.updateRequest(requestId, { meta: { ...(req.meta || {}), invoiceId: invoice.id } });
  }

  if (req.kind === 'referral' && req.meta && req.meta.originRequestId) {
    const origin = S.findRequestById(req.meta.originRequestId);
    if (origin) {
      const list = (origin.meta && origin.meta.referralResults) || [];
      list.push({
        union: req.union,
        staff: (S.findStaffByPin(req.pin) || {}).name || session.name,
        diagnosis: details.diagnosis || '',
        notes: details.pharmacyNotes || '',
        at: Date.now()
      });
      S.updateRequest(req.meta.originRequestId, { meta: { ...(origin.meta || {}), referralResults: list } });
    }
  }

  return invoice;
};

const backToDash = () => {
  ['patientProcessingSection', 'postProcessingSection', 'viewResultsSection'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = 'none';
  });
  if (dashSection) {
    dashSection.style.display = 'grid';
    renderDash();
  }
};

const todayStr = () => { const d = new Date(); const p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
const staffOnLeave = (s) => !!(s && s.schedule && s.schedule.status === 'off' && (!s.schedule.until || s.schedule.until >= todayStr()));

const renderAvailBar = () => {
  const session = getStaffSession();
  if (!session || !dashSection) return;
  const me = window.StorageLayer.findStaffByPin(session.pin);
  if (!me) return;
  let bar = document.getElementById('availBar');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'availBar';
    bar.style.cssText = 'grid-column:1 / -1;display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:12px 16px;border-radius:12px;background:rgba(128,128,128,.08);border:1px solid rgba(128,128,128,.2);';
    dashSection.insertBefore(bar, dashSection.firstChild);
  }
  const onLeave = staffOnLeave(me);
  bar.innerHTML = `<b style="font-size:14px;">حالة دوامي:</b>
    <span class="badge ${onLeave ? 'new' : 'done'}">${onLeave ? '🏖 في إجازة' + (me.schedule.until ? ' حتى ' + esc(me.schedule.until) : '') : '✅ متاح للاستقبالات'}</span>
    <select id="avStatus" class="input" style="max-width:150px;">
      <option value="available">متاح</option><option value="off">في إجازة</option></select>
    <input id="avUntil" type="date" class="input" style="max-width:170px;" title="تاريخ العودة (اختياري)">
    <button type="button" class="btn small primary" id="avSave">حفظ الحالة</button>
    <button type="button" class="btn small dark" id="dayReportBtn">🖨 تقرير اليوم</button>`;
  bar.querySelector('#avStatus').value = onLeave ? 'off' : 'available';
  bar.querySelector('#avUntil').value = (me.schedule && me.schedule.until) || '';
  bar.querySelector('#avSave').addEventListener('click', () => {
    const status = bar.querySelector('#avStatus').value;
    const until = bar.querySelector('#avUntil').value;
    if (status === 'off' && until && until < todayStr()) { alert('تاريخ العودة يجب ألا يكون في الماضي'); return; }
    window.StorageLayer.updateStaff(me.id, { schedule: { status, until: status === 'off' ? until : '' } });
    renderAvailBar();
  });
  bar.querySelector('#dayReportBtn').addEventListener('click', printDailyReport);
};

const printDailyReport = () => {
  const session = getStaffSession();
  if (!session) return;
  const S = window.StorageLayer;
  const t0 = new Date(); t0.setHours(0, 0, 0, 0);
  const t1 = new Date(); t1.setHours(23, 59, 59, 999);
  const mine = (S.get('requests') || []).filter(r => r.pin === session.pin);
  const todays = mine.filter(r => r.ts >= t0.getTime() && r.ts <= t1.getTime());
  const appts = mine
    .map(r => ({ r, ts: r.meta && r.meta.appointment ? parseApptTs(r.meta.appointment) : null }))
    .filter(x => x.r.pin === session.pin && x.ts && x.ts >= t0.getTime() && ['new', 'confirmed', 'in_progress'].includes(x.r.status))
    .sort((a, b) => a.ts - b.ts).slice(0, 20);
  const statusAr = { new: 'جديد', confirmed: 'مؤكد', in_progress: 'قيد الاستقبال', completed: 'مكتمل', rejected: 'مرفوض', cancelled: 'ملغى' };
  const kindAr = { booking: 'حجز', referral: 'إحالة', symptom: 'طلب أعراض' };
  const pname = (r) => { const p = (S.get('patients') || []).find(x => x.id === r.patientId); return p ? p.name : '-'; };
  const win = window.open('', '_blank');
  if (!win) return;
  win.document.write(`<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>تقرير اليوم — منصة المستقبل</title>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
    <style>body{font-family:Cairo,system-ui;padding:32px;color:#111}h1{font-size:20px}h2{font-size:16px;margin-top:24px}
    table{width:100%;border-collapse:collapse;margin-top:12px}th,td{border:1px solid #ccc;padding:7px;text-align:right;font-size:13px}th{background:#f3f4f6}
    .meta{color:#555;font-size:14px}.empty{color:#777;font-size:13px;margin-top:8px}</style></head><body>
    <h1>منصة المستقبل — تقرير اليوم (${new Date().toLocaleDateString('ar-IQ', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })})</h1>
    <p class="meta">الكادر: ${esc(session.name)} — PIN: ${esc(session.pin)} — النقابة: ${esc(session.union || '')}</p>
    <h2>📥 طلبات اليوم (${todays.length})</h2>
    ${todays.length ? `<table><thead><tr><th>الوقت</th><th>المريض</th><th>النوع</th><th>النص</th><th>الحالة</th></tr></thead><tbody>${
      todays.sort((a, b) => b.ts - a.ts).map(r => `<tr><td>${new Date(r.ts).toLocaleTimeString('ar-IQ')}</td><td>${esc(pname(r))}</td><td>${esc(kindAr[r.kind] || 'طلب')}</td><td>${esc(r.text)}</td><td>${esc(statusAr[r.status] || r.status)}</td></tr>`).join('')
    }</tbody></table>` : '<p class="empty">لا توجد طلبات اليوم</p>'}
    <h2>📅 المواعيد القادمة (${appts.length})</h2>
    ${appts.length ? `<table><thead><tr><th>الموعد</th><th>المريض</th><th>الحالة</th><th>تفاصيل</th></tr></thead><tbody>${
      appts.map(({ r }) => `<tr><td>${esc(r.meta.appointment)}</td><td>${esc(pname(r))}</td><td>${esc(statusAr[r.status] || r.status)}</td><td>${esc(r.text)}</td></tr>`).join('')
    }</tbody></table>` : '<p class="empty">لا مواعيد قادمة</p>'}
    <script>window.onload=()=>{window.print();}<\/script></body></html>`);
  win.document.close();
};

const parseApptTs = (s) => { const t = new Date(String(s || '').replace(' ', 'T')).getTime(); return isNaN(t) ? null : t; };

const renderUpcomingAppts = () => {
  const session = getStaffSession();
  if (!session || !dashSection) return;
  let panel = document.getElementById('upcomingAppts');
  if (!panel) {
    panel = document.createElement('div');
    panel.id = 'upcomingAppts';
    panel.className = 'card dark';
    panel.style.gridColumn = '1 / -1';
    dashSection.insertBefore(panel, dashSection.firstChild);
  }
  const now = Date.now();
  const all = window.StorageLayer.get('requests') || [];
  const appts = all
    .map(r => ({ r, ts: r.meta && r.meta.appointment ? parseApptTs(r.meta.appointment) : null }))
    .filter(x => x.r.pin === session.pin && x.ts && x.ts >= now - 3600e3
      && ['new', 'confirmed', 'in_progress'].includes(x.r.status))
    .sort((a, b) => a.ts - b.ts)
    .slice(0, 8);
  if (!appts.length) { panel.style.display = 'none'; panel.innerHTML = ''; return; }
  panel.style.display = '';
  const statusMap = { new: ['جديد', 'new'], confirmed: ['مؤكد', 'done'], in_progress: ['قيد الاستقبال', 'progress'] };
  panel.innerHTML = `<h3 style="margin-bottom:12px;">📅 مواعيدك القادمة (${appts.length})</h3>` + appts.map(({ r, ts }) => {
    const p = (window.StorageLayer.get('patients') || []).find(x => x.id === r.patientId);
    const [lbl, cls] = statusMap[r.status] || [r.status, 'progress'];
    const soon = ts - now < 24 * 3600e3;
    return `<div class="booking-item" style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center;">
      <div><b>${esc(r.meta.appointment)}</b>${soon ? ' <span class="badge new" style="font-size:11px;">خلال 24 ساعة</span>':''}
        <div style="color:var(--muted);font-size:13px;">${esc(p ? p.name : 'مريض')} — ${esc(r.text)}</div></div>
      <span class="badge ${cls}">${esc(lbl)}</span></div>`;
  }).join('');
};

const renderUnionStats = () => {
  const session = staffContext();
  const mine = (window.StorageLayer.get('requests') || []).filter(r => r.pin === session.pin);
  const counts = {
    new: mine.filter(r => r.status === 'new').length,
    progress: mine.filter(r => r.status === 'in_progress' || r.status === 'confirmed').length,
    completed: mine.filter(r => r.status === 'completed').length
  };
  document.querySelectorAll('[style*="font-size: 32px"]').forEach(numEl => {
    const labelEl = numEl.nextElementSibling;
    const label = labelEl ? labelEl.textContent : '';
    if (/جديدة/.test(label)) numEl.textContent = counts.new;
    else if (/قيد/.test(label)) numEl.textContent = counts.progress;
    else if (/مكتملة/.test(label)) numEl.textContent = counts.completed;
  });
};

const displayResults = (requestId) => {
  const resultsDisplayDiv = document.getElementById('resultsDisplay');
  if (!resultsDisplayDiv) return;
  const req = window.StorageLayer.findRequestById(requestId);
  const results = (req && req.meta && Array.isArray(req.meta.referralResults)) ? req.meta.referralResults : [];
  const unionLabelMap = {clinics:'المستوصف', hospitals:'المستشفى', labs:'المختبر', pharmacy:'الصيدلية', radiology:'الأشعة', physio:'العلاج الطبيعي', nursing:'التمريض', ambulance:'الإسعاف', doctors:'الأطباء'};
  if (!results.length) {
    resultsDisplayDiv.innerHTML = `
      <h3>نتائج النقابات المُحال إليها</h3>
      <p>لم تصل نتائج بعد. ستظهر هنا فور إتمام الكوادر المحال إليها للمعالجة، ويمكنك المتابعة للتشخيص في أي وقت.</p>`;
    return;
  }
  resultsDisplayDiv.innerHTML = `<h3>نتائج النقابات المُحال إليها</h3>` + results.map(res => `
    <div class="panel" style="margin-top:10px;text-align:right;">
      <div style="font-weight:700;">${esc(unionLabelMap[res.union] || res.union)} — ${esc(res.staff || '')}${res.cancelled ? ' <span class="badge new" style="font-size:11px;">✖ أُلغيت من المريض</span>' : ''}</div>
      <div style="color:var(--text);margin-top:6px;">التشخيص: ${esc(res.diagnosis || '-')}</div>
      <div style="color:var(--muted);font-size:13px;">ملاحظات: ${esc(res.notes || '-')}</div>
      <div style="color:var(--muted);font-size:12px;margin-top:4px;">${new Date(res.at).toLocaleString('ar-SY')}</div>
    </div>`).join('');
};

// Event listeners for viewResultsSection buttons
const proceedToDiagnosisBtn = document.getElementById('proceedToDiagnosis');
if (proceedToDiagnosisBtn) {
  proceedToDiagnosisBtn.addEventListener('click', () => {
    viewResultsSection.style.display = 'none';
    if (postProcessingSection) {
      postProcessingSection.style.display = 'grid';
      const postProcessingFormEl = document.getElementById('postProcessingForm');
      if (postProcessingFormEl) {
        postProcessingFormEl.reset();
      }
      const cont = document.getElementById('prescriptionsContainer');
      const btn = document.getElementById('addPrescription');
      if (cont) {
        const addRow = (idx) => {
          const row = document.createElement('div');
          row.className = 'prescription-row';
          const nameInput = document.createElement('input');
          nameInput.type = 'text';
          nameInput.className = 'prescription-item';
          nameInput.placeholder = 'اسم الدواء ' + idx;
          const timesGrid = document.createElement('div');
          timesGrid.className = 'grid two';
          const slots = [
            {label:'وقت صباحاً', slot:'morning'},
            {label:'وقت ظهراً', slot:'noon'},
            {label:'وقت مساءً', slot:'evening'},
            {label:'وقت ليلاً', slot:'night'}
          ];
          slots.forEach(s=>{
            const field = document.createElement('div');
            field.className = 'field';
            const lab = document.createElement('label');
            lab.textContent = s.label;
            const time = document.createElement('input');
            time.type = 'time';
            time.className = 'presc-time';
            time.dataset.slot = s.slot;
            field.appendChild(lab);
            field.appendChild(time);
            timesGrid.appendChild(field);
          });
          row.appendChild(nameInput);
          row.appendChild(timesGrid);
          cont.appendChild(row);
        };
        if (cont.children.length === 0) addRow(1);
        if (btn) {
          btn.onclick = () => {
            const idx = cont.querySelectorAll('.prescription-row').length + 1;
            addRow(idx);
          };
        }
      }
    } else if (dashSection) {
      dashSection.style.display = 'grid';
      renderDash();
    }
  });
}

const cancelViewResultsBtn = document.getElementById('cancelViewResults');
if (cancelViewResultsBtn) {
  cancelViewResultsBtn.addEventListener('click', () => {
    viewResultsSection.style.display = 'none';
    if (dashSection) {
      dashSection.style.display = 'grid';
      renderDash();
    }
  });
}

// Event listener for "إلغاء" button
const cancelProcessingBtn = document.getElementById('cancelProcessing');
if (cancelProcessingBtn) {
  cancelProcessingBtn.addEventListener('click', () => {
    patientProcessingSection.style.display = 'none';
    if (dashSection) {
      dashSection.style.display = 'grid';
      renderDash();
    }
  });
}

const postProcessingForm = document.getElementById('postProcessingForm');
if (postProcessingForm) {
  postProcessingForm.addEventListener('submit', function(e) {
  e.preventDefault();

  const requestId = postProcessingSection.dataset.currentRequestId;
  if (!requestId) {
    alert('خطأ: لم يتم تحديد طلب للمعالجة اللاحقة.');
    return;
  }

  const updates = {
    status: 'completed',
    processingDetails: {
      pharmacyNotes: document.getElementById('pharmacyNotes').value,
      diagnosis: document.getElementById('diagnosis').value
    }
  };

  const prescriptionEl = document.getElementById('prescription');
  if (prescriptionEl) {
    updates.processingDetails.prescription = prescriptionEl.value;
  }
  const presCont = document.getElementById('prescriptionsContainer');
  if (presCont) {
    const rows = Array.from(presCont.querySelectorAll('.prescription-row'));
    const pres = [];
    let error = '';
    rows.forEach((row)=>{
      const nameEl = row.querySelector('.prescription-item');
      const name = nameEl ? nameEl.value.trim() : '';
      const timeEls = Array.from(row.querySelectorAll('.presc-time'));
      const times = {};
      timeEls.forEach(t=>{ if (t.value) times[t.dataset.slot] = t.value; });
      if (name && Object.keys(times).length === 0) error = 'يرجى تحديد وقت واحد على الأقل لكل دواء';
      if (!name && Object.keys(times).length > 0) error = 'يرجى إدخال اسم الدواء عند تحديد الأوقات';
      if (name) pres.push({ name, times });
    });
    if (error) { alert(error); return; }
    if (pres.length) updates.processingDetails.prescriptions = pres;
  }

  // Pharmacy: deduct prescribed drugs from stock and warn about shortages
  if (window.STAFF_UNION === 'pharmacy') {
    const names = (updates.processingDetails.prescriptions || []).map(p => p.name);
    const bookingReq = window.StorageLayer.findRequestById(requestId);
    const booked = bookingReq && bookingReq.meta && Array.isArray(bookingReq.meta.medications) ? bookingReq.meta.medications : [];
    const all = names.concat(booked);
    if (all.length) {
      const res = window.StorageLayer.dispenseMedications(all);
      if (res.shortages.length) {
        updates.processingDetails.stockShortage = res.shortages.join('، ');
        alert('تنبيه مخزون — تعذر صرف: ' + res.shortages.join(' ، '));
      }
    }
  }

  const invoice = finalizeVisit(requestId, updates.processingDetails);
  const stockNote = updates.processingDetails.stockShortage ? ' — تعذر صرف: ' + updates.processingDetails.stockShortage : '';
  alert('تم إتمام التشخيص والملاحظات الإضافية بنجاح.' + (invoice ? ` الفاتورة: ${Number(invoice.amount).toLocaleString('en-US')} د.ع` : '') + stockNote);

  backToDash();
  });
}

const cancelPostProcessingBtn = document.getElementById('cancelPostProcessing');
if (cancelPostProcessingBtn) {
  cancelPostProcessingBtn.addEventListener('click', () => {
    postProcessingSection.style.display = 'none';
    if (dashSection) {
      dashSection.style.display = 'grid';
      renderDash();
    }
  });
}

const addPatientForm = document.getElementById('addPatientForm');
if (addPatientForm) {
  addPatientForm.addEventListener('submit', function(e){
  e.preventDefault();
  const idNumber = document.getElementById('apIdNumber').value.trim();
  const firstName = document.getElementById('apFirst').value.trim();
  const secondName = document.getElementById('apSecond').value.trim();
  const thirdName = document.getElementById('apThird').value.trim();
  const fourthName = document.getElementById('apFourth').value.trim();
  const country = document.getElementById('apCountry').value;
  const username = document.getElementById('apUser').value.trim();
  const password = document.getElementById('apPass').value;
  const existId = window.StorageLayer.findPatientByIdNumber(idNumber);
  if(existId){ document.getElementById('apNote').textContent = 'المريض موجود بهذا الرقم الوطني'; return; }
  const existUser = window.StorageLayer.findPatientByUsername(username);
  if(existUser){ document.getElementById('apNote').textContent = 'اسم المستخدم مستخدم مسبقًا'; return; }
  window.StorageLayer.addPatient({idNumber, firstName, secondName, thirdName, fourthName, country, username, password, records:[]});
  document.getElementById('apNote').textContent = 'تمت إضافة المريض';
  this.reset();
  });
}

if (window.StorageLayer && window.StorageLayer.onLiveChange) {
  window.StorageLayer.onLiveChange(() => {
    if (dashSection && dashSection.style.display !== 'none' && document.getElementById('requestsTable')) renderDash();
  });
}