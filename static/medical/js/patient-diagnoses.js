(function(){
  const file = (location.pathname.split('/').pop() || '').toLowerCase();
  const map = {
    'patient-doctors-diagnoses.html':'doctors',
    'patient-clinic-diagnoses.html':'clinics',
    'patient-hospital-diagnoses.html':'hospitals',
    'patient-pharmacy-diagnoses.html':'pharmacy',
    'patient-nursing-diagnoses.html':'nursing',
    'patient-radiology-diagnoses.html':'radiology',
    'patient-physio-diagnoses.html':'physio',
    'patient-ambulance-diagnoses.html':'ambulance',
    'patient-labs-diagnoses.html':'labs'
  };
  const source = map[file];
  const host = document.getElementById('diagnosesContent');
  if (!source || !host) return;

  const session = JSON.parse(localStorage.getItem('sessionPatient') || 'null');
  if (!session || !session.id) {
    host.innerHTML = '<p>يرجى تسجيل الدخول أولاً من <a href="../../index.html">الصفحة الرئيسية</a>.</p>';
    return;
  }

  const S = window.StorageLayer;
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const LABEL = {doctors:'الأطباء',clinics:'المستوصفات',hospitals:'المستشفيات',pharmacy:'الصيدلة',nursing:'التمريض',radiology:'الأشعة',physio:'العلاج الطبيعي',ambulance:'الإسعاف',labs:'المختبرات'};
  const KIND = {booking:'حجز',symptom:'طلب أعراض',referral:'إحالة'};
  const STATUS = {new:'جديد',in_progress:'قيد الاستقبال',confirmed:'مؤكد',completed:'مكتمل',rejected:'مرفوض',cancelled:'ملغى'};
  const fmt = (n) => Number(n || 0).toLocaleString('en-US');

  const intro = host.previousElementSibling;
  if (intro && intro.tagName === 'P') intro.remove();

  const state = { q:'' };

  const data = () => {
    const patient = (S.get('patients') || []).find(p => p.id === session.id) || {};
    const records = (patient.records || [])
      .filter(r => (r.source || '') === source)
      .sort((a, b) => (Number(b.date) || 0) - (Number(a.date) || 0));
    const staffPins = new Set((S.get('staff') || []).filter(s => s.union === source).map(s => s.pin));
    const visits = (S.get('requests') || [])
      .filter(r => r.patientId === session.id && (r.union === source || staffPins.has(r.pin)))
      .sort((a, b) => (b.ts || 0) - (a.ts || 0));
    return { patient, records, visits };
  };

  const matches = (values) => {
    if (!state.q) return true;
    return values.map(v => String(v || '').toLowerCase()).join(' ').includes(state.q.toLowerCase());
  };

  const render = () => {
    const { patient, records, visits } = data();
    const recRows = records.filter(r => matches([r.diagnosis, r.treatment, r.lab, new Date(r.date).toLocaleString('ar-SY')]));
    const visitRows = visits.filter(r => matches([r.text, r.diagnosis, KIND[r.kind], STATUS[r.status],
      (r.processingDetails && r.processingDetails.diagnosis), (r.processingDetails && r.processingDetails.treatmentText)]));

    host.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:14px;">
         <p style="flex:1;min-width:180px;margin:0;color:var(--muted);font-size:13px;">
            ${records.length ? `${records.length} سجل — آخر تحديث: ${new Date(records[0].date).toLocaleString('ar-SY')}` : `${visits.length} طلب/زيارة لهذا التخصص`}
            ${patient.name ? ` — ${esc(patient.name)}` : ''}
         </p>
         <input type="search" id="dgSearch" class="input" placeholder="🔍 بحث" value="${esc(state.q)}" style="flex:2;min-width:170px;padding:9px 12px;border-radius:10px;border:1px solid rgba(120,160,255,.25);background:transparent;color:var(--text);" />
         <button type="button" class="btn small primary" id="dgCsv">⬇️ CSV</button>
         <button type="button" class="btn small info" id="dgPrint">🖨️ طباعة</button>
         <a href="patient-health.html" class="btn small dark">الملف الكامل</a>
       </div>

       <h3 style="margin:6px 0 10px;">📋 سجل ${LABEL[source] || source}</h3>
       ${recRows.length ? `<table class="table"><thead><tr><th>التاريخ</th><th>التشخيص</th><th>العلاج</th><th>ملاحظات/فحوصات</th></tr></thead>
         <tbody>${recRows.map(r => `<tr><td style="white-space:nowrap;">${new Date(r.date).toLocaleString('ar-SY')}</td><td>${esc(r.diagnosis || '-')}</td><td>${esc(r.treatment || '-')}</td><td>${esc(r.lab || '-')}</td></tr>`).join('')}</tbody></table>`
         : `<p style="color:var(--muted);">${records.length ? 'لا نتائج مطابقة للبحث ضمن ' + records.length + ' سجل.' : 'لا توجد سجلات في هذا التخصص بعد — ستظهر هنا تلقائياً بعد كل زيارة مكتملة.'}</p>`}

       <h3 style="margin:20px 0 10px;">🧾 طلباتك وزياراتك لدى ${LABEL[source] || source}</h3>
       ${visitRows.length ? `<table class="table"><thead><tr><th>التاريخ</th><th>النوع</th><th>الطلب</th><th>الحالة</th><th>التشخيص/المعالجة</th><th>الفاتورة</th></tr></thead>
         <tbody>${visitRows.map(r => {
            const d = r.processingDetails || {};
            const outcome = [d.diagnosis, d.treatmentText || d.prescription].filter(Boolean).join(' — ');
            const inv = S.findInvoiceByRequest(r.id);
            const invoice = inv ? `${fmt(inv.amount)} د.ع <span class="badge ${inv.status === 'paid' ? 'done' : 'new'}">${inv.status === 'paid' ? 'مدفوعة' : 'غير مدفوعة'}</span>` : '—';
            const badge = r.status === 'completed' ? 'done' : (r.status === 'rejected' || r.status === 'cancelled') ? 'new' : 'progress';
            return `<tr><td style="white-space:nowrap;">${new Date(r.ts).toLocaleString('ar-SY')}</td>
              <td>${KIND[r.kind] || 'طلب'}${r.kind === 'referral' && r.meta && r.meta.referredBy ? ' ↩️' : ''}</td>
              <td>${esc(r.text)}</td>
              <td><span class="badge ${badge}">${STATUS[r.status] || r.status}</span></td>
              <td>${esc(outcome || (r.status === 'completed' ? '-' : 'لم يكتمل بعد'))}</td>
              <td>${invoice}</td></tr>`;
         }).join('')}</tbody></table>`
         : `<p style="color:var(--muted);">${visits.length ? 'لا نتائج مطابقة للبحث ضمن ' + visits.length + ' طلب.' : `لم ترسل أي طلب إلى ${LABEL[source] || source} بعد.`}</p>`}`;

    const search = document.getElementById('dgSearch');
    if (search) {
      search.addEventListener('input', (e) => {
        state.q = e.target.value;
        const pos = e.target.selectionStart;
        render();
        const again = document.getElementById('dgSearch');
        if (again) { again.focus(); try { again.setSelectionRange(pos, pos); } catch (err) {} }
      });
    }
    const csv = document.getElementById('dgCsv');
    if (csv) csv.addEventListener('click', () => {
      const rows = recRows.map(r => ({ date:new Date(r.date).toLocaleString('ar-SY'), source:LABEL[source] || source,
        diagnosis:r.diagnosis, treatment:r.treatment, lab:r.lab }));
      if (!rows.length) { alert('لا توجد سجلات للتصدير في هذا التخصص'); return; }
      S.exportCSV(rows, ['date','source','diagnosis','treatment','lab']);
    });
    const print = document.getElementById('dgPrint');
    if (print) print.addEventListener('click', () => {
      const win = window.open('', '_blank');
      if (!win) return;
      win.document.write(`<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>سجل ${esc(LABEL[source] || source)} — ${esc(patient.name || '')}</title>
        <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
        <style>body{font-family:Cairo,system-ui;padding:32px;color:#111}h1{font-size:20px}table{width:100%;border-collapse:collapse;margin-top:14px}th,td{border:1px solid #bbb;padding:8px;text-align:right;font-size:13px}th{background:#f3f4f6}.meta{color:#555;font-size:14px}</style>
        </head><body><h1>منصة المستقبل — سجل ${esc(LABEL[source] || source)}</h1>
        <p class="meta">المريض: ${esc(patient.name || '-')} — الرقم الوطني: ${esc(patient.idNumber || '-')} — ${recRows.length} سجل، ${visitRows.length} طلب</p>
        <p class="meta">تاريخ الإصدار: ${new Date().toLocaleString('ar-SY')}</p>
        <table><thead><tr><th>التاريخ</th><th>التشخيص</th><th>العلاج</th><th>ملاحظات/فحوصات</th></tr></thead>
        <tbody>${recRows.map(r => `<tr><td>${new Date(r.date).toLocaleString('ar-SY')}</td><td>${esc(r.diagnosis || '-')}</td><td>${esc(r.treatment || '-')}</td><td>${esc(r.lab || '-')}</td></tr>`).join('') || '<tr><td colspan="4">لا توجد سجلات</td></tr>'}</tbody></table>
        <script>window.onload=()=>{window.print();}<\/script></body></html>`);
      win.document.close();
    });
  };

  if (typeof S.onLiveChange === 'function') S.onLiveChange(render);
  window.addEventListener('future:requests-updated', render);
  render();
})();
