(function(){
  const S = window.StorageLayer;
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const host = document.getElementById('phBody');
  if (!host) return;

  const SOURCES = [
    { key:'all',        label:'كل السجلات',    page:null },
    { key:'doctors',    label:'الأطباء',        page:'patient-doctors-diagnoses.html' },
    { key:'clinics',    label:'المستوصفات',     page:'patient-clinic-diagnoses.html' },
    { key:'hospitals',  label:'المستشفيات',     page:'patient-hospital-diagnoses.html' },
    { key:'pharmacy',   label:'الصيدلة',        page:'patient-pharmacy-diagnoses.html' },
    { key:'nursing',    label:'التمريض',        page:'patient-nursing-diagnoses.html' },
    { key:'radiology',  label:'الأشعة',         page:'patient-radiology-diagnoses.html' },
    { key:'physio',     label:'العلاج الطبيعي', page:'patient-physio-diagnoses.html' },
    { key:'ambulance',  label:'الإسعاف',        page:'patient-ambulance-diagnoses.html' },
    { key:'labs',       label:'المختبرات',      page:'patient-labs-diagnoses.html' }
  ];
  const LABEL = {}; SOURCES.forEach(s => { if (s.key !== 'all') LABEL[s.key] = s.label; });
  const PAGE = {}; SOURCES.forEach(s => { if (s.page) PAGE[s.key] = s.page; });

  const session = JSON.parse(localStorage.getItem('sessionPatient') || 'null');
  const state = { source:'all', q:'' };

  if (!session || !session.id) {
    host.innerHTML = `<p style="color:var(--muted);">لم تسجّل الدخول بعد. <a href="../../index.html">الدخول من الصفحة الرئيسية</a> أو <a href="../../register.html">إنشاء حساب</a>.</p>`;
    return;
  }

  const getRecords = () => {
    const p = (S.get('patients') || []).find(x => x.id === session.id);
    return p ? { patient:p, records:(p.records || []).slice().sort((a,b) => (Number(b.date)||0) - (Number(a.date)||0)) } : { patient:p||{}, records:[] };
  };

  const filtered = (records) => records.filter(r => {
    if (state.source !== 'all' && (r.source || '') !== state.source) return false;
    if (state.q) {
      const hay = [r.diagnosis, r.treatment, r.lab, LABEL[r.source] || r.source, new Date(r.date).toLocaleString('ar-SY')]
        .map(v => String(v || '').toLowerCase()).join(' ');
      if (!hay.includes(state.q.toLowerCase())) return false;
    }
    return true;
  });

  const countOf = (key, records) => key === 'all' ? records.length : records.filter(r => (r.source || '') === key).length;

  const render = () => {
    const { patient, records } = getRecords();
    const list = filtered(records);
    const sourcesUsed = new Set(records.map(r => r.source || '')).size;
    const month = new Date(); month.setDate(1);
    const thisMonth = records.filter(r => Number(r.date) >= month.getTime()).length;
    const stats = document.getElementById('phStats');
    if (stats) {
      stats.innerHTML = [
        { v: records.length, l:'إجمالي السجلات' },
        { v: sourcesUsed, l:'تخصصات معالجة' },
        { v: thisMonth, l:'سجلات هذا الشهر' },
        { v: records.length ? new Date(records[0].date).toLocaleDateString('ar-SY') : '—', l:'آخر زيارة' }
      ].map(x => `<div style="flex:1;min-width:130px;text-align:center;padding:12px;border-radius:12px;background:rgba(29,209,161,.06);border:1px solid rgba(29,209,161,.18);">
          <div style="font-size:22px;font-weight:800;color:var(--green);word-break:break-word;">${esc(x.v)}</div>
          <div style="font-size:12px;color:var(--muted);margin-top:4px;">${x.l}</div></div>`).join('');
    }

    const chips = document.getElementById('phFilters');
    if (chips) {
      chips.innerHTML = SOURCES.map(s => {
        const n = countOf(s.key, records);
        const active = state.source === s.key;
        return `<button type="button" class="btn small ${active ? 'primary' : 'secondary'}" data-src="${s.key}" ${n || s.key === 'all' ? '' : 'disabled style="opacity:.45;"'}>${s.label} (${n})</button>`;
      }).join('');
    }

    const linkEl = document.getElementById('phPageLink');
    if (linkEl) {
      const page = PAGE[state.source];
      linkEl.style.display = page ? '' : 'none';
      if (page) linkEl.href = page;
    }

    const body = document.getElementById('phTableBody');
    const empty = document.getElementById('phEmpty');
    if (body) {
      body.innerHTML = list.map(r => `<tr>
        <td style="white-space:nowrap;">${new Date(r.date).toLocaleString('ar-SY')}</td>
        <td><span class="badge done">${esc(LABEL[r.source] || r.source || 'غير محدد')}</span></td>
        <td>${esc(r.diagnosis || '-')}</td>
        <td>${esc(r.treatment || '-')}</td>
        <td>${esc(r.lab || '-')}</td></tr>`).join('');
    }
    if (empty) {
      empty.style.display = list.length ? 'none' : 'block';
      empty.textContent = records.length
        ? 'لا توجد سجلات مطابقة للفلتر أو البحث الحالي.'
        : 'لا توجد سجلات صحية بعد — ستظهر هنا تلقائياً بعد إتمام أول زيارة لدى أي كادر.';
    }
    const countEl = document.getElementById('phCount');
    if (countEl) countEl.textContent = `عرض ${list.length} من ${records.length} سجل — ${patient.name || session.name || ''}`;
    const table = document.getElementById('phTable');
    if (table) table.style.display = list.length ? '' : 'none';
  };

  host.addEventListener('click', (e) => {
    const chip = e.target.closest('button[data-src]');
    if (!chip || chip.disabled) return;
    state.source = chip.dataset.src;
    render();
  });
  const search = document.getElementById('phSearch');
  if (search) search.addEventListener('input', () => { state.q = search.value; render(); });

  const current = () => { const { records } = getRecords(); return filtered(records); };

  const csvBtn = document.getElementById('phCsv');
  if (csvBtn) csvBtn.addEventListener('click', () => {
    const p = (S.get('patients') || []).find(x => x.id === session.id) || {};
    const rows = current().map(r => ({
      name:p.name, idNumber:p.idNumber, date:new Date(r.date).toLocaleString('ar-SY'),
      source: LABEL[r.source] || r.source || '', diagnosis:r.diagnosis, treatment:r.treatment, lab:r.lab
    }));
    if (!rows.length) { alert('لا توجد سجلات للتصدير في هذا العرض'); return; }
    S.exportCSV(rows, ['name','idNumber','date','source','diagnosis','treatment','lab']);
  });

  const printBtn = document.getElementById('phPrint');
  if (printBtn) printBtn.addEventListener('click', () => {
    const p = (S.get('patients') || []).find(x => x.id === session.id) || {};
    const list = current();
    const scopeLabel = state.source === 'all' ? 'كل التخصصات' : (LABEL[state.source] || state.source);
    const win = window.open('', '_blank');
    if (!win) return;
    win.document.write(`<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>ملف صحي — ${esc(p.name || '')}</title>
      <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
      <style>body{font-family:Cairo,system-ui;padding:32px;color:#111}h1{font-size:21px}table{width:100%;border-collapse:collapse;margin-top:16px}th,td{border:1px solid #bbb;padding:8px;text-align:right;font-size:13px}th{background:#f3f4f6}.meta{color:#555;font-size:14px}</style>
      </head><body>
      <h1>منصة المستقبل — الملف الصحي للمريض</h1>
      <p class="meta">الاسم: ${esc(p.name || '-')} — الرقم الوطني: ${esc(p.idNumber || '-')} — النطاق: ${esc(scopeLabel)} (${list.length} سجل)</p>
      <p class="meta">تاريخ الإصدار: ${new Date().toLocaleString('ar-SY')}</p>
      <table><thead><tr><th>التاريخ</th><th>التخصص</th><th>التشخيص</th><th>العلاج</th><th>ملاحظات/فحوصات</th></tr></thead>
      <tbody>${list.map(r => `<tr><td>${new Date(r.date).toLocaleString('ar-SY')}</td><td>${esc(LABEL[r.source] || r.source || '-')}</td><td>${esc(r.diagnosis || '-')}</td><td>${esc(r.treatment || '-')}</td><td>${esc(r.lab || '-')}</td></tr>`).join('') || '<tr><td colspan="5">لا توجد سجلات</td></tr>'}</tbody></table>
      <script>window.onload=()=>{window.print();}<\/script></body></html>`);
    win.document.close();
  });

  if (typeof S.onLiveChange === 'function') S.onLiveChange(() => render());
  window.addEventListener('future:requests-updated', render);
  render();
})();
