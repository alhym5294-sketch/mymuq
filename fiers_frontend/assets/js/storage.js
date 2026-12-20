window.StorageLayer = (function(){
  const get = (key) => JSON.parse(localStorage.getItem(key) || 'null');
  const set = (key, val) => localStorage.setItem(key, JSON.stringify(val));
  const uid = () => Math.random().toString(36).slice(2,10);
  const fmtNum = (n) => Number(n||0).toLocaleString('en-US');
  const genPIN = () => String(Math.floor(100000 + Math.random()*900000));
  const genUser = (name) => name ? name.trim().split(' ')[0].toLowerCase() + '_' + Math.random().toString(36).slice(2,5) : 'user_' + Math.random().toString(36).slice(2,5);
  const seed = () => {
    if(!get('patients')) set('patients', []);
    if(!get('staff')) set('staff', []);
    if(!get('admins')) set('admins', []);
    if(!get('requests')) set('requests', []);
    if(!get('invoices')) set('invoices', []);
    if(!get('ratings')) set('ratings', []);
    if(!get('medications')) set('medications', []);
    if(!get('sessionPatient')) set('sessionPatient', null);
    if(!get('sessionStaff')) set('sessionStaff', null);
    if(!get('sessionAdmin')) set('sessionAdmin', null);
    const admins = get('admins') || [];
    const defaults = [
      {name:'مدير النظام الطبي', username:'admin', password:'admin123', union:'all', code:'SYS-ADMIN-0001'},
      {name:'مدير نقابة الأطباء', username:'admin_doctors', union:'doctors', code:'DOC-742913'},
      {name:'مدير نقابة الصيدلة', username:'admin_pharmacy', union:'pharmacy', code:'PHA-615204'},
      {name:'مدير نقابة التمريض', username:'admin_nursing', union:'nursing', code:'NUR-308771'},
      {name:'مدير نقابة الأشعة', username:'admin_radiology', union:'radiology', code:'RAD-996482'},
      {name:'مدير نقابة العلاج الطبيعي', username:'admin_physio', union:'physio', code:'PHY-224593'},
      {name:'مدير نقابة الإسعاف', username:'admin_ambulance', union:'ambulance', code:'AMB-531740'},
      {name:'مدير نقابة التحليلات', username:'admin_labs', union:'labs', code:'LAB-870159'},
      {name:'مدير نقابة المستوصفات', username:'admin_clinics', union:'clinics', code:'CLN-246810'},
      {name:'مدير نقابة المستشفيات', username:'admin_hospitals', union:'hospitals', code:'HSP-135792'}
    ];
    defaults.forEach(d => {
      const exists = admins.find(a => a.username === d.username);
      if(!exists){ addAdmin(d); }
    });
  };
  const findPatientByIdNumber = (idNumber) => {
    const arr = get('patients') || [];
    return arr.find(p => p.idNumber === idNumber) || null;
  };
  const findPatientByUsername = (username) => {
    const arr = get('patients') || [];
    return arr.find(p => p.username === username) || null;
  };
  const findPatientById = (id) => {
    const arr = get('patients') || [];
    return arr.find(p => p.id === id) || null;
  };
  const addPatient = (obj) => {
    const arr = get('patients') || [];
    const nameParts = [obj.firstName, obj.secondName, obj.thirdName, obj.fourthName].filter(Boolean);
    const fullName = nameParts.join(' ').trim();
    const p = {
      id: uid(),
      idNumber: obj.idNumber,
      firstName: obj.firstName || '',
      secondName: obj.secondName || '',
      thirdName: obj.thirdName || '',
      fourthName: obj.fourthName || '',
      country: obj.country || '',
      username: obj.username,
      password: obj.password,
      name: fullName || obj.name || '',
      records: obj.records || []
    };
    arr.push(p);
    set('patients', arr);
    return p;
  };
  const addStaff = (st) => {
    const arr = get('staff') || [];
    const username = st.username || genUser(st.name);
    const password = st.password || uid();
    const pin = st.pin || genPIN();
    const yearsExperience = typeof st.yearsExperience === 'number'
      ? st.yearsExperience
      : parseFloat(st.yearsExperience) || 0;
    const s = {
      id: uid(),
      union: st.union,
      name: st.name,
      gender: st.gender || '',
      age: st.age || null,
      idNumber: st.idNumber || '',
      phone: st.phone || '',
      email: st.email || '',
      address: st.address || '',
      jobTitle: st.jobTitle || '',
      department: st.department || '',
      appointmentDate: st.appointmentDate || '',
      education: st.education || '',
      specialization: st.specialization || '',
      yearsExperience,
      notes: st.notes || '',
      facilityName: st.facilityName || '',
      staffType: st.staffType || '',
      careType: st.careType || '',
      linkedPatientPin: st.linkedPatientPin || '',
      username,
      password,
      pin,
      role: st.role || null,
      active: st.active ?? true
    };
    arr.push(s);
    set('staff', arr);
    return s;
  };
  const findAdminByUsername = (username) => {
    const arr = get('admins') || [];
    return arr.find(a=>a.username===username) || null;
  };
  const findStaffByPin = (pin) => {
    const arr = get('staff') || [];
    return arr.find(s=>s.pin===pin) || null;
  };
  const findStaffByUsername = (username) => {
    const arr = get('staff') || [];
    return arr.find(s=>s.username===username) || null;
  };
  const addAdmin = (obj) => {
    const arr = get('admins') || [];
    const a = {id:uid(), name:obj.name, username:obj.username, password:obj.password||null, code:obj.code, union:obj.union};
    arr.push(a);
    set('admins', arr);
    return a;
  };
  const updateStaff = (id, patch) => {
    const arr = get('staff') || [];
    const idx = arr.findIndex(x=>x.id===id);
    if(idx>-1){ arr[idx] = {...arr[idx], ...patch}; set('staff', arr); return arr[idx]; }
    return null;
  };
  const deleteStaff = (id) => {
    const arr = get('staff') || [];
    const out = arr.filter(x=>x.id!==id);
    set('staff', out);
  };
  const addRequest = (req) => {
    const arr = get('requests') || [];
    const r = {
      id: uid(),
      patientId: req.patientId,
      pin: req.pin,
      text: req.text,
      status: 'new',
      ts: Date.now(),
      union: req.union || null,
      kind: req.kind || 'symptom',
      meta: req.meta || null
    };
    arr.push(r);
    set('requests', arr);
    return r;
  };
  const findRequestById = (id) => {
    const arr = get('requests') || [];
    return arr.find(r => r.id === id) || null;
  };
  const updateRequest = (id, patch) => {
    const arr = get('requests') || [];
    const idx = arr.findIndex(x=>x.id===id);
    if(idx>-1){ arr[idx] = {...arr[idx], ...patch}; set('requests', arr); return arr[idx]; }
    return null;
  };
  const addPatientRecord = (patientId, record) => {
    const arr = get('patients') || [];
    const idx = arr.findIndex(p => p.id === patientId);
    if (idx === -1) return null;
    if (!Array.isArray(arr[idx].records)) arr[idx].records = [];
    const r = { date: record.date || Date.now(), diagnosis: record.diagnosis || '', treatment: record.treatment || '', lab: record.lab || '', source: record.source || '' };
    arr[idx].records.push(r);
    set('patients', arr);
    return r;
  };
  const UNION_FEES = { doctors:25000, clinics:15000, hospitals:60000, ambulance:20000, labs:12000, radiology:18000, nursing:10000, physio:15000, pharmacy:8000 };
  const addInvoice = (inv) => {
    const arr = get('invoices') || [];
    const r = {
      id: uid(),
      patientId: inv.patientId,
      requestId: inv.requestId || null,
      union: inv.union || null,
      staffPin: inv.staffPin || null,
      service: inv.service || 'خدمة طبية',
      amount: typeof inv.amount === 'number' ? inv.amount : (UNION_FEES[inv.union] || 15000),
      status: 'unpaid',
      ts: Date.now()
    };
    arr.push(r);
    set('invoices', arr);
    return r;
  };
  const findInvoiceByRequest = (requestId) => (get('invoices') || []).find(i => i.requestId === requestId) || null;
  const findInvoiceById = (id) => (get('invoices') || []).find(i => i.id === id) || null;
  const payInvoice = (id) => {
    const arr = get('invoices') || [];
    const idx = arr.findIndex(i => i.id === id);
    if (idx === -1) return null;
    arr[idx] = { ...arr[idx], status:'paid', paidAt: Date.now() };
    set('invoices', arr);
    return arr[idx];
  };
  const getInvoicesByPatient = (patientId) => (get('invoices') || []).filter(i => i.patientId === patientId);
  const getInvoicesByUnion = (union) => union === 'all' || !union ? (get('invoices') || []) : (get('invoices') || []).filter(i => i.union === union);
  const addRating = (rt) => {
    const arr = get('ratings') || [];
    const exists = arr.find(x => x.requestId === rt.requestId && x.patientId === rt.patientId);
    if (exists) return exists;
    const r = { id: uid(), requestId: rt.requestId, patientId: rt.patientId, staffPin: rt.staffPin, stars: Math.min(5, Math.max(1, Number(rt.stars)||1)), comment: rt.comment || '', ts: Date.now() };
    arr.push(r);
    set('ratings', arr);
    return r;
  };
  const getRatingsByRequest = (requestId) => (get('ratings') || []).filter(x => x.requestId === requestId);
  const getRatingsByPin = (pin) => (get('ratings') || []).filter(x => x.staffPin === pin);
  const avgRatingByPin = (pin) => {
    const list = getRatingsByPin(pin);
    if (!list.length) return null;
    return list.reduce((s,r)=>s+r.stars, 0) / list.length;
  };
  const getMedications = () => get('medications') || [];
  const addMedication = (m) => {
    const arr = get('medications') || [];
    const name = String(m.name||'').trim();
    if (!name) return null;
    const exists = arr.find(x => x.name.toLowerCase() === name.toLowerCase());
    if (exists) return exists;
    const med = { id: uid(), name, qty: Math.max(0, Number(m.qty)||0), min: Number(m.min)||10, ts: Date.now() };
    arr.push(med);
    set('medications', arr);
    return med;
  };
  const updateMedication = (id, patch) => {
    const arr = get('medications') || [];
    const idx = arr.findIndex(x => x.id === id);
    if (idx === -1) return null;
    if (patch.qty !== undefined) patch = { ...patch, qty: Math.max(0, Number(patch.qty)||0) };
    arr[idx] = { ...arr[idx], ...patch };
    set('medications', arr);
    return arr[idx];
  };
  const deleteMedication = (id) => { set('medications', (get('medications')||[]).filter(x=>x.id!==id)); };
  const dispenseMedications = (names) => {
    const arr = get('medications') || [];
    const shortages = [];
    const uniq = [...new Map(names.filter(Boolean).map(n => { const k = String(n).trim().toLowerCase(); return [k, String(n).trim()]; })).entries()];
    uniq.forEach(([key, name]) => {
      const med = arr.find(x => x.name.toLowerCase() === key);
      if (!med) { shortages.push(name + ' (غير مسجل في المخزون)'); return; }
      if (med.qty < 1) { shortages.push(name + ' (رصيد نفد)'); return; }
      med.qty -= 1;
    });
    set('medications', arr);
    return { shortages };
  };
  const BACKUP_KEYS = ['patients','staff','admins','requests','invoices','ratings','medications','sessionPatient','sessionStaff','sessionAdmin','lang','layout','theme'];
  const downloadBackup = () => {
    const data = {};
    BACKUP_KEYS.forEach(k => { if (localStorage.getItem(k) !== null) data[k] = localStorage.getItem(k); });
    const blob = new Blob([JSON.stringify({ app:'future-platform', version:1, exportedAt:new Date().toISOString(), data }, null, 2)], {type:'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'future-platform-backup.json'; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const restoreBackup = (jsonText) => {
    let parsed;
    try { parsed = JSON.parse(jsonText); } catch (e) { return { ok:false, error:'ملف JSON غير صالح' }; }
    if (!parsed || parsed.app !== 'future-platform') {
      return { ok:false, error:'الملف ليس نسخة احتياطية صادرة من منصة المستقبل' };
    }
    const data = parsed.data;
    if (!data || typeof data !== 'object' || !('patients' in data) || !('staff' in data)) {
      return { ok:false, error:'الملف لا يطابق صيغة نسخ المنصة' };
    }
    const keys = Object.keys(data).filter(k => BACKUP_KEYS.includes(k));
    if (!keys.length) return { ok:false, error:'لا تحتوي النسخة على أي مجموعة معروفة' };
    keys.forEach(k => localStorage.setItem(k, String(data[k])));
    seed();
    return { ok:true, count:keys.length, skipped:Object.keys(data).length - keys.length };
  };
  const exportCSV = (rows, headers) => {
    const csv = '\uFEFF' + [headers.join(',')].concat(rows.map(r=>headers.map(h=>`"${String(r[h]??'').replace(/"/g,'\"')}"`).join(','))).join('\n');
    const blob = new Blob([csv], {type:'text/csv;charset=utf-8;'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'export.csv'; a.click();
    setTimeout(()=>URL.revokeObjectURL(url), 1000);
  };
  const renderRequestStats = (union) => {
    const host = document.querySelector('.stats');
    if(!host) return;
    const staffAll = get('staff') || [];
    const scoped = union ? staffAll.filter(s => s.union === union) : staffAll;
    const pins = new Set(scoped.map(s => s.pin));
    const reqs = (get('requests') || []).filter(r => pins.has(r.pin));
    const counts = { new:0, in_progress:0, confirmed:0, completed:0 };
    reqs.forEach(r => { if(counts[r.status] !== undefined) counts[r.status]++; });
    let band = document.getElementById('reqStatsBand');
    if(!band){
      band = document.createElement('div');
      band.className = 'stat-card';
      band.id = 'reqStatsBand';
      band.style.minWidth = '260px';
      host.appendChild(band);
    }
    band.innerHTML = `<div class="stat-value">${reqs.length}</div><div class="stat-label">طلبات الكوادر</div>` +
      `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">` +
      `<span class="badge new">جديد ${counts.new}</span>` +
      `<span class="badge progress">قيد المعالجة ${counts.in_progress + counts.confirmed}</span>` +
      `<span class="badge done">مكتمل ${counts.completed}</span></div>`;
  };
  const renderFinanceStats = (union) => {
    const host = document.querySelector('.stats');
    if(!host) return;
    const invs = union && union !== 'all' ? (get('invoices')||[]).filter(i => i.union === union) : (get('invoices')||[]);
    const paid = invs.filter(i => i.status === 'paid');
    const pending = invs.filter(i => i.status !== 'paid');
    const fmt = (n) => Number(n||0).toLocaleString('en-US');
    const paidSum = paid.reduce((s,i)=>s+(Number(i.amount)||0),0);
    const pendSum = pending.reduce((s,i)=>s+(Number(i.amount)||0),0);
    let band = document.getElementById('finStatsBand');
    if(!band){
      band = document.createElement('div');
      band.className = 'stat-card';
      band.id = 'finStatsBand';
      band.style.minWidth = '260px';
      host.appendChild(band);
    }
    band.innerHTML = `<div class="stat-value">${fmt(paidSum)}</div><div class="stat-label">إيراد مدفوع (د.ع)</div>` +
      `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">` +
      `<span class="badge done">مدفوعة ${paid.length}</span>` +
      `<span class="badge new">غير مدفوعة ${pending.length} — ${fmt(pendSum)} د.ع</span></div>` +
      monthlyRevenueChart(invs);
  };
  const monthlyRevenueChart = (invs) => {
    const now = new Date();
    const months = [];
    for (let i = 5; i >= 0; i--) {
      const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
      months.push({ y: d.getFullYear(), m: d.getMonth(), label: d.toLocaleDateString('ar-IQ', { month: 'short' }), paid: 0, unpaid: 0 });
    }
    (invs || []).forEach(inv => {
      const d = new Date(inv.ts || 0);
      const slot = months.find(x => x.y === d.getFullYear() && x.m === d.getMonth());
      if (!slot) return;
      const amt = Number(inv.amount) || 0;
      if (inv.status === 'paid') slot.paid += amt; else slot.unpaid += amt;
    });
    const max = Math.max(...months.map(x => x.paid + x.unpaid), 1);
    const bars = months.map(x => {
      const hP = Math.round((x.paid / max) * 54);
      const hU = Math.round((x.unpaid / max) * 54);
      return `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;" title="${x.label} — مدفوع ${fmtNum(x.paid)} / غير مدفوع ${fmtNum(x.unpaid)}">
        <div style="display:flex;flex-direction:column;justify-content:flex-end;height:60px;width:100%;max-width:34px;">
          <div style="width:100%;background:#94a3b8;border-radius:0;height:${hU}px;"></div>
          <div style="width:100%;background:#22c55e;border-radius:4px 4px 0 0;height:${hP}px;"></div>
        </div>
        <div style="font-size:10px;color:var(--muted);">${x.label}</div></div>`;
    }).join('');
    return `<div style="margin-top:12px;"><div style="font-size:12px;color:var(--muted);margin-bottom:6px;">إيراد آخر 6 أشهر (د.ع)</div>
      <div style="display:flex;align-items:flex-end;gap:6px;">${bars}</div>
      <div style="display:flex;gap:12px;font-size:11px;color:var(--muted);margin-top:6px;">
        <span>■ مدفوع</span><span style="color:#94a3b8;">■ غير مدفوع</span></div></div>`;
  };
  const renderRatingsPanel = (union) => {
    const host = document.querySelector('.stats');
    if (!host) return;
    const e = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    let panel = document.getElementById('ratingsPanel');
    if (panel) panel.remove();
    panel = document.createElement('div');
    panel.className = 'stat-card';
    panel.id = 'ratingsPanel';
    panel.style.minWidth = '260px';
    const staffAll = get('staff') || [];
    const scoped = union && union !== 'all' ? staffAll.filter(s => s.union === union) : staffAll;
    const pins = new Set(scoped.map(s => s.pin));
    const nameByPin = {}; scoped.forEach(s => { nameByPin[s.pin] = s.name; });
    const list = (get('ratings') || []).filter(r => pins.has(r.staffPin));
    const avgAll = list.length ? list.reduce((s, r) => s + r.stars, 0) / list.length : null;
    const starStr = (n) => '★'.repeat(n) + '☆'.repeat(5 - n);
    const perStaff = {};
    list.forEach(r => { (perStaff[r.staffPin] = perStaff[r.staffPin] || []).push(r.stars); });
    const top = Object.entries(perStaff)
      .map(([pin, arr]) => ({ name: nameByPin[pin] || 'كادر محذوف', avg: arr.reduce((a, b) => a + b, 0) / arr.length, n: arr.length }))
      .sort((a, b) => b.avg - a.avg || b.n - a.n).slice(0, 3);
    const recent = list.slice().sort((a, b) => b.ts - a.ts).filter(r => r.comment && r.comment.trim()).slice(0, 4);
    panel.innerHTML = `<div class="stat-value">${avgAll !== null ? avgAll.toFixed(1) : '—'}</div>
      <div class="stat-label">متوسط تقييم المرضى (${list.length} تقييم)</div>` +
      (top.length ? `<div style="margin-top:8px;font-size:12px;">الأعلى تقييماً:<br>${top.map(t => `• ${e(t.name)} — ⭐ ${t.avg.toFixed(1)} (${t.n})`).join('<br>')}</div>` : '') +
      (recent.length ? `<div style="margin-top:8px;font-size:12px;border-top:1px solid rgba(128,128,128,.3);padding-top:8px;">أحدث التعليقات:${recent.map(r =>
        `<div style="margin-top:6px;color:var(--muted);">${starStr(r.stars)} ${e(r.comment).slice(0, 90)}<br><span style="font-size:11px;">— ${e(nameByPin[r.staffPin] || 'كادر')}، ${new Date(r.ts).toLocaleDateString('ar-IQ')}</span></div>`).join('')}</div>` : '');
    let anchor = host.querySelector('#ratingsAnchor');
    if (!anchor) {
      anchor = document.createElement('div');
      anchor.id = 'ratingsAnchor';
      anchor.style.display = 'contents';
      host.appendChild(anchor);
    }
    anchor.after(panel);
  };
  const LIVE_KEYS = new Set(['requests','invoices','ratings','medications','patients','staff']);
  let liveTimer = null;
  window.addEventListener('storage', (e) => {
    if (!LIVE_KEYS.has(e.key)) return;
    clearTimeout(liveTimer);
    liveTimer = setTimeout(() => window.dispatchEvent(new CustomEvent('future:storage-sync', { detail: { key: e.key } })), 250);
  });
  const onLiveChange = (cb) => window.addEventListener('future:storage-sync', cb);

  const UNION_ORDER = ['doctors','clinics','hospitals','ambulance','labs','radiology','nursing','physio','pharmacy'];
  const UNION_LABEL = {doctors:'الأطباء',clinics:'المستوصفات',hospitals:'المستشفيات',ambulance:'الإسعاف',labs:'التحليلات',radiology:'الأشعة',nursing:'التمريض',physio:'العلاج الطبيعي',pharmacy:'الصيدلة'};
  const escAttr = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const renderUnionCompareChart = (union) => {
    const host = document.querySelector('.stats');
    if (!host) return;
    const invs = get('invoices') || [];
    const reqs = get('requests') || [];
    const staffAll = get('staff') || [];
    let items = [];
    if (!union || union === 'all') {
      items = UNION_ORDER.map(u => {
        const uInvs = invs.filter(i => i.union === u);
        const pins = new Set(staffAll.filter(s => s.union === u).map(s => s.pin));
        return { label: UNION_LABEL[u], paid: uInvs.filter(i=>i.status==='paid').reduce((s,i)=>s+(Number(i.amount)||0),0), count: reqs.filter(r => pins.has(r.pin)).length };
      });
    } else {
      const scoped = staffAll.filter(s => s.union === union);
      items = scoped.map(s => {
        const sInvs = invs.filter(i => i.staffPin === s.pin);
        return { label: (s.name || s.pin).split(' ').slice(0,2).join(' '), paid: sInvs.filter(i=>i.status==='paid').reduce((x,i)=>x+(Number(i.amount)||0),0), count: reqs.filter(r => r.pin === s.pin).length };
      }).filter(x => x.count > 0 || x.paid > 0).sort((a,b)=>b.paid-a.paid).slice(0,6);
    }
    let band = document.getElementById('unionCompareBand');
    if (!band) {
      band = document.createElement('div');
      band.className = 'stat-card';
      band.id = 'unionCompareBand';
      band.style.minWidth = '300px';
      host.appendChild(band);
    }
    if (!items.length) { band.style.display = 'none'; return; }
    band.style.display = '';
    const max = Math.max(...items.map(x => x.paid), 1);
    band.innerHTML = `<div class="stat-label" style="margin-bottom:8px;">مقارنة ${union && union!=='all' ? 'الكوادر' : 'النقابات'} — إيراد مدفوع (د.ع)</div>` +
      `<div style="display:flex;align-items:flex-end;gap:6px;height:78px;">` +
      items.map(x => `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;" title="${escAttr(x.label)} — ${fmtNum(x.paid)} د.ع / ${x.count} طلب">
        <div style="font-size:10px;color:var(--muted);">${fmtNum(x.paid)}</div>
        <div style="width:100%;max-width:40px;background:linear-gradient(180deg,#22d3ee,#22c55e);border-radius:4px 4px 0 0;height:${Math.max(3, Math.round((x.paid/max)*44))}px;"></div>
        <div style="font-size:10px;color:var(--muted);white-space:nowrap;overflow:hidden;max-width:60px;text-overflow:ellipsis;">${escAttr(x.label)}</div>
      </div>`).join('') + `</div>`;
  };

  const ADMIN_REQ_STATUS = { new:'جديد', in_progress:'قيد المعالجة', confirmed:'مؤكد', completed:'مكتمل', rejected:'مرفوض', cancelled:'ملغى' };
  const adminReqFilters = { status:'', kind:'', q:'', from:'', to:'' };
  const fillAdminReqTable = (union) => {
    const tbody = document.querySelector('#adminReqTable tbody');
    if (!tbody) return;
    const staffAll = get('staff') || [];
    const pins = new Map(staffAll.map(s => [s.pin, s]));
    const patients = get('patients') || [];
    let reqs = (get('requests') || []).slice();
    if (union) reqs = reqs.filter(r => pins.has(r.pin) && pins.get(r.pin).union === union);
    const f = adminReqFilters;
    if (f.status) reqs = reqs.filter(r => r.status === f.status);
    if (f.kind) reqs = reqs.filter(r => r.kind === f.kind);
    if (f.from) reqs = reqs.filter(r => r.ts >= new Date(f.from + 'T00:00:00').getTime());
    if (f.to) reqs = reqs.filter(r => r.ts <= new Date(f.to + 'T23:59:59').getTime());
    if (f.q.trim()) {
      const q = f.q.trim().toLowerCase();
      reqs = reqs.filter(r => {
        const p = patients.find(x => x.id === r.patientId);
        const st = pins.get(r.pin);
        return [p && p.name, st && st.name, r.text, r.pin, r.meta && r.meta.symptom].some(v => (v||'').toString().toLowerCase().includes(q));
      });
    }
    reqs.sort((a,b)=>b.ts-a.ts);
    const top = reqs.slice(0, 60);
    tbody.innerHTML = top.map(r => {
      const p = patients.find(x => x.id === r.patientId);
      const st = pins.get(r.pin);
      const inv = findInvoiceByRequest(r.id);
      const pr = r.meta && r.meta.priority === 'urgent' ? '🚨' : (r.meta && r.meta.priority === 'high' ? '⚡' : '—');
      const statusBadge = r.status==='completed'?'done':(r.status==='rejected'||r.status==='cancelled')?'new':'progress';
      return `<tr><td style="font-size:12px;white-space:nowrap;">${new Date(r.ts).toLocaleString('ar-SY')}</td>
        <td>${escAttr(p ? p.name : (r.patientName || '-'))}</td>
        <td>${r.kind==='booking'?'حجز':r.kind==='referral'?'إحالة':'أعراض'}</td>
        <td>${escAttr(UNION_LABEL[r.union] || (st ? UNION_LABEL[st.union] : '') || r.union || '-')}</td>
        <td>${escAttr(st ? st.name : 'PIN ' + (r.pin||'-'))}</td>
        <td>${pr}</td>
        <td><span class="badge ${statusBadge}">${ADMIN_REQ_STATUS[r.status]||r.status}</span></td>
        <td>${inv ? `${fmtNum(inv.amount)} د.ع ${inv.status==='paid'?'<span class="badge done">مدفوعة</span>':'<span class="badge new">غير مدفوعة</span>'}` : '—'}</td></tr>`;
    }).join('') || '<tr><td colspan="8" style="text-align:center;color:var(--muted);">لا توجد نتائج مطابقة</td></tr>';
    const countEl = document.getElementById('arqCount');
    if (countEl) countEl.textContent = `${reqs.length} طلب مطابق${reqs.length>60 ? ' (يعرض أحدث 60)' : ''}`;
  };
  const renderAdminRequests = (union) => {
    const statsHost = document.querySelector('.stats');
    if (!statsHost || !statsHost.parentNode) return;
    let card = document.getElementById('adminReqCard');
    if (!card) {
      card = document.createElement('section');
      card.className = 'card';
      card.id = 'adminReqCard';
      statsHost.parentNode.insertBefore(card, statsHost.nextSibling);
      card.innerHTML = `<div class="card-header"><h2 class="card-title">📋 سجل الطلبات الحي</h2></div>
        <div class="card-content">
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
            <select id="arqStatus" class="input" style="max-width:150px;"><option value="">كل الحالات</option>${Object.entries(ADMIN_REQ_STATUS).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select>
            <select id="arqKind" class="input" style="max-width:140px;"><option value="">كل الأنواع</option><option value="symptom">طلب أعراض</option><option value="booking">حجز</option><option value="referral">إحالة</option></select>
            <input id="arqFrom" type="date" class="input" style="max-width:160px" title="من تاريخ">
            <input id="arqTo" type="date" class="input" style="max-width:160px" title="إلى تاريخ">
            <input id="arqQ" type="search" class="input" style="flex:1;min-width:160px" placeholder="بحث باسم المريض أو النص أو PIN">
          </div>
          <div style="overflow-x:auto;"><table class="table" id="adminReqTable"><thead><tr>
            <th>الوقت</th><th>المريض</th><th>النوع</th><th>النقابة</th><th>الكادر</th><th>الأولوية</th><th>الحالة</th><th>الفاتورة</th>
          </tr></thead><tbody></tbody></table></div>
          <div id="arqCount" style="font-size:12px;color:var(--muted);margin-top:8px;"></div>
        </div>`;
      const scope = () => card.dataset.union === 'all' ? null : card.dataset.union;
      card.querySelector('#arqStatus').addEventListener('change', (e)=>{ adminReqFilters.status = e.target.value; fillAdminReqTable(scope()); });
      card.querySelector('#arqKind').addEventListener('change', (e)=>{ adminReqFilters.kind = e.target.value; fillAdminReqTable(scope()); });
      card.querySelector('#arqFrom').addEventListener('change', (e)=>{ adminReqFilters.from = e.target.value; fillAdminReqTable(scope()); });
      card.querySelector('#arqTo').addEventListener('change', (e)=>{ adminReqFilters.to = e.target.value; fillAdminReqTable(scope()); });
      card.querySelector('#arqQ').addEventListener('input', (e)=>{ adminReqFilters.q = e.target.value; fillAdminReqTable(scope()); });
    }
    card.dataset.union = union || 'all';
    fillAdminReqTable(card.dataset.union === 'all' ? null : card.dataset.union);
  };

  seed();
  return {get,set,uid,genPIN,genUser,UNION_FEES,findPatientByIdNumber,findPatientByUsername,findPatientById,addPatient,addPatientRecord,addStaff,updateStaff,deleteStaff,addRequest,updateRequest,exportCSV,downloadBackup,restoreBackup,renderRequestStats,renderFinanceStats,renderRatingsPanel,findAdminByUsername,addAdmin,findStaffByPin,findStaffByUsername,findRequestById,addInvoice,findInvoiceByRequest,findInvoiceById,payInvoice,getInvoicesByPatient,getInvoicesByUnion,addRating,getRatingsByRequest,getRatingsByPin,avgRatingByPin,getMedications,addMedication,updateMedication,deleteMedication,dispenseMedications,BACKUP_KEYS,onLiveChange,renderUnionCompareChart,renderAdminRequests};
})();