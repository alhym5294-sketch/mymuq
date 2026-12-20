(function(){
  const session = JSON.parse(localStorage.getItem('sessionPatient') || 'null');
  if (!session) return;

  const S = window.StorageLayer;
  const escapeHtml = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  const getMine = () => (S.get('requests') || []).filter(r => r.patientId === session.id);
  const getPatient = () => (S.get('patients') || []).find(p => p.id === session.id) || {};

  // ---- Stats ----
  const renderStats = () => {
    const mine = getMine();
    const bookings = mine.filter(r => r.kind === 'booking');
    const requests = mine.filter(r => r.kind === 'symptom');
    const completed = mine.filter(r => r.status === 'completed').length;
    const now = Date.now();
    const upcoming = bookings.filter(r => r.meta && r.meta.appointment && !['cancelled','rejected','completed'].includes(r.status)
      && new Date(r.meta.appointment.replace(' ','T')).getTime() > now).length;
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('stBookings', bookings.length);
    set('stRequests', requests.length);
    set('stCompleted', completed);
    set('stUpcoming', upcoming);
    const unpaid = S.getInvoicesByPatient(session.id).filter(i => i.status !== 'paid').reduce((sum,i)=>sum+(Number(i.amount)||0),0);
    set('stFees', unpaid.toLocaleString('en-US'));
  };

  // ---- Notifications (completed items not yet seen) ----
  const notifKey = 'seenCompleted:' + session.id;
  const getSeen = () => { try { return JSON.parse(localStorage.getItem(notifKey)) || []; } catch (e) { return []; } };
  const renderNotifications = () => {
    const card = document.getElementById('notificationsCard');
    const listEl = document.getElementById('notificationsList');
    const countEl = document.getElementById('notifCount');
    if (!card || !listEl) return;
    const seen = getSeen();
    const fresh = getMine().filter(r => r.status === 'completed' && !seen.includes(r.id));
    if (!fresh.length) { card.style.display = 'none'; return; }
    card.style.display = '';
    if (countEl) countEl.textContent = String(fresh.length);
    listEl.innerHTML = fresh.map(r => {
      const staff = S.findStaffByPin(r.pin);
      const label = r.status === 'completed' ? '✅' : '🔔';
      return `<li class="booking-item"><div class="booking-main"><div class="booking-title">${label} اكتمل: ${escapeHtml(r.kind === 'booking' ? 'حجز' : 'طلب')} لدى ${escapeHtml(staff ? staff.name : 'الكادر')}</div><div class="booking-text">${escapeHtml(r.text)}</div></div><div class="booking-meta">${new Date(r.ts).toLocaleString('ar-SY')}</div></li>`;
    }).join('');
    fresh.forEach(r => seen.push(r.id));
    localStorage.setItem(notifKey, JSON.stringify(seen));
  };

  // ---- Calendar ----
  let calDate = new Date();
  const monthNames = ['كانون الثاني','شباط','آذار','نيسان','أيار','حزيران','تموز','آب','أيلول','تشرين الأول','تشرين الثاني','كانون الأول'];
  const dayNames = ['الأحد','الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت'];
  const apptDays = () => {
    const map = {};
    getMine().forEach(r => {
      if (r.kind !== 'booking' || !r.meta || !r.meta.appointment) return;
      if (['cancelled', 'rejected'].includes(r.status)) return;
      const d = r.meta.appointment.split(' ')[0];
      (map[d] = map[d] || []).push(r);
    });
    return map;
  };
  const pad2 = n => String(n).padStart(2, '0');
  const renderCalendar = () => {
    const grid = document.getElementById('calGrid');
    const label = document.getElementById('calMonthLabel');
    if (!grid) return;
    const y = calDate.getFullYear(), m = calDate.getMonth();
    if (label) label.textContent = `${monthNames[m]} ${y}`;
    const first = new Date(y, m, 1).getDay();
    const days = new Date(y, m + 1, 0).getDate();
    const map = apptDays();
    const todayStr = `${new Date().getFullYear()}-${pad2(new Date().getMonth()+1)}-${pad2(new Date().getDate())}`;
    grid.innerHTML = dayNames.map(d => `<div class="cal-dow">${d}</div>`).join('');
    for (let i = 0; i < first; i++) grid.insertAdjacentHTML('beforeend', '<div class="cal-cell empty"></div>');
    for (let d = 1; d <= days; d++) {
      const key = `${y}-${pad2(m+1)}-${pad2(d)}`;
      const items = map[key] || [];
      const cls = ['cal-cell'];
      if (key === todayStr) cls.push('today');
      if (items.length) cls.push('has-appt');
      grid.insertAdjacentHTML('beforeend',
        `<div class="${cls.join(' ')}" data-date="${key}"><span>${d}</span>${items.length ? `<i class="cal-dot">${items.length}</i>` : ''}</div>`);
    }
  };
  const renderDayDetail = (dateStr) => {
    const el = document.getElementById('calDayDetail');
    if (!el) return;
    const items = (apptDays()[dateStr] || []);
    if (!items.length) { el.textContent = 'لا مواعيد في هذا اليوم'; return; }
    el.innerHTML = items.map(r => {
      const staff = S.findStaffByPin(r.pin);
      return `<div class="booking-item"><div class="booking-title">${escapeHtml(r.meta.appointment)} — ${escapeHtml(staff ? staff.name : 'كادر غير معروف')}</div><div class="booking-text">${escapeHtml(r.text)}</div></div>`;
    }).join('');
  };
  const calGrid = document.getElementById('calGrid');
  if (calGrid) {
    calGrid.addEventListener('click', e => {
      const cell = e.target.closest('.cal-cell[data-date]');
      if (cell) renderDayDetail(cell.dataset.date);
    });
  }
  const prev = document.getElementById('calPrev');
  const next = document.getElementById('calNext');
  if (prev) prev.addEventListener('click', () => { calDate = new Date(calDate.getFullYear(), calDate.getMonth() - 1, 1); renderCalendar(); });
  if (next) next.addEventListener('click', () => { calDate = new Date(calDate.getFullYear(), calDate.getMonth() + 1, 1); renderCalendar(); });

  // ---- Export CSV + print report ----
  const exportBtn = document.getElementById('exportRecordsCsv');
  if (exportBtn) {
    exportBtn.addEventListener('click', () => {
      const p = getPatient();
      const rows = (p.records || []).map(r => ({
        name: p.name, idNumber: p.idNumber, date: new Date(r.date).toLocaleString('ar-SY'),
        diagnosis: r.diagnosis, treatment: r.treatment, lab: r.lab, source: r.source
      }));
      S.exportCSV(rows, ['name','idNumber','date','diagnosis','treatment','lab','source']);
    });
  }
  const printUnionLabels = {doctors:'الأطباء',clinics:'المستوصفات',hospitals:'المستشفيات',ambulance:'الإسعاف',labs:'المختبر',radiology:'الأشعة',nursing:'التمريض',physio:'العلاج الطبيعي',pharmacy:'الصيدلية'};
  const printBtn = document.getElementById('printReportBtn');
  if (printBtn) {
    printBtn.addEventListener('click', () => {
      const p = getPatient();
      const recs = (p.records || []).slice().sort((a,b)=> new Date(b.date) - new Date(a.date));
      const invs = S.getInvoicesByPatient(session.id).slice().sort((a,b)=> (b.ts||0)-(a.ts||0));
      const fmt = (n) => Number(n||0).toLocaleString('en-US');
      const paidSum = invs.filter(i=>i.status==='paid').reduce((s,i)=>s+(Number(i.amount)||0),0);
      const dueSum = invs.filter(i=>i.status!=='paid').reduce((s,i)=>s+(Number(i.amount)||0),0);
      const withResults = getMine().filter(r => r.meta && Array.isArray(r.meta.referralResults) && r.meta.referralResults.length);
      const win = window.open('', '_blank');
      if (!win) return;
      win.document.write(`<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>تقرير صحي — ${escapeHtml(p.name)}</title>
        <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
        <style>body{font-family:Cairo,system-ui;padding:32px;color:#111}h1{font-size:22px}h2{font-size:17px;margin-top:28px}table{width:100%;border-collapse:collapse;margin-top:16px}th,td{border:1px solid #ccc;padding:8px;text-align:right}th{background:#f3f4f6}.meta{color:#555;font-size:14px}.sum{display:flex;gap:24px;margin-top:8px;font-size:15px}</style>
        </head><body>
        <h1>منصة المستقبل — تقرير صحي شامل</h1>
        <p class="meta">الاسم: ${escapeHtml(p.name)} — الرقم الوطني: ${escapeHtml(p.idNumber)} — الدولة: ${escapeHtml(p.country || '-')}</p>
        <p class="meta">تاريخ الإصدار: ${new Date().toLocaleString('ar-SY')}</p>
        <table><thead><tr><th>التاريخ</th><th>التشخيص</th><th>العلاج</th><th>الفحوصات</th><th>المصدر</th></tr></thead>
        <tbody>${recs.map(r => `<tr><td>${new Date(r.date).toLocaleString('ar-SY')}</td><td>${escapeHtml(r.diagnosis)}</td><td>${escapeHtml(r.treatment)}</td><td>${escapeHtml(r.lab)}</td><td>${escapeHtml(r.source || '-')}</td></tr>`).join('') || '<tr><td colspan="5">لا توجد سجلات بعد</td></tr>'}</tbody></table>
        <h2>💰 الملخص المالي (${invs.length} فاتورة)</h2>
        <div class="sum"><span>المدفوع: <b>${fmt(paidSum)} د.ع</b></span><span>غير المدفوع: <b>${fmt(dueSum)} د.ع</b></span></div>
        <table><thead><tr><th>التاريخ</th><th>الخدمة</th><th>النقابة</th><th>المبلغ</th><th>الحالة</th></tr></thead>
        <tbody>${invs.map(i => `<tr><td>${new Date(i.ts).toLocaleString('ar-SY')}</td><td>${escapeHtml(i.service)}</td><td>${escapeHtml(printUnionLabels[i.union] || i.union || '-')}</td><td>${fmt(i.amount)} د.ع</td><td>${i.status==='paid'?'مدفوعة':'غير مدفوعة'}</td></tr>`).join('') || '<tr><td colspan="5">لا توجد فواتير</td></tr>'}</tbody></table>
        ${withResults.length ? `<h2>📋 نتائج الإحالات</h2>` + withResults.map(r =>
          `<p class="meta">عن طلب: ${escapeHtml(r.text)}</p><table><thead><tr><th>النقابة</th><th>الكادر</th><th>التشخيص</th><th>التاريخ</th></tr></thead><tbody>` +
          r.meta.referralResults.map(res => `<tr><td>${escapeHtml(printUnionLabels[res.union] || res.union || '-')}</td><td>${escapeHtml(res.staff || '-')}</td><td>${escapeHtml(res.diagnosis || '-')}</td><td>${new Date(res.at).toLocaleString('ar-SY')}</td></tr>`).join('') +
          `</tbody></table>`).join('') : ''}
        <script>window.onload=()=>{window.print();}<\/script></body></html>`);
      win.document.close();
    });
  }

  const refreshAll = () => { renderStats(); renderNotifications(); renderCalendar(); };
  window.addEventListener('future:requests-updated', refreshAll);
  refreshAll();
})();
