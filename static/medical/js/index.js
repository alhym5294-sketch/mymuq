document.addEventListener('DOMContentLoaded', () => {
  const session = JSON.parse(localStorage.getItem('sessionPatient') || 'null');
  if (session && session.id) {
    const banner = document.getElementById('sessionBanner');
    const text = document.getElementById('sessionBannerText');
    const go = document.getElementById('sessionBannerGo');
    const out = document.getElementById('sessionBannerOut');
    if (banner && text && go && out) {
      text.textContent = `أهلاً ${session.name || session.username} — أنت مسجّل الدخول كمريض`;
      go.href = 'pages/patients/patient.html';
      out.addEventListener('click', () => {
        localStorage.setItem('sessionPatient', 'null');
        banner.remove();
      });
      banner.style.display = '';
    }
  }

  const S = window.StorageLayer;
  const note = document.getElementById('backupNote');
  const exportBtn = document.getElementById('exportAllBtn');
  const importInput = document.getElementById('importFile');
  const preview = document.getElementById('restorePreview');
  const autoBtn = document.getElementById('restoreAutoBtn');
  const KEYS = S.BACKUP_KEYS || [];
  const COUNTED = ['patients', 'staff', 'requests', 'invoices', 'ratings', 'medications'];
  const AUTO_KEY = 'autoBackup:beforeRestore';
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const setNote = (msg) => { if (note) note.textContent = msg; };
  const countOf = (raw) => { try { const v = JSON.parse(raw); return Array.isArray(v) ? v.length : 0; } catch (e) { return 0; } };

  const snapshotCurrent = () => {
    const data = {};
    KEYS.forEach(k => { const v = localStorage.getItem(k); if (v !== null) data[k] = v; });
    if (!Object.keys(data).length) return false;
    localStorage.setItem(AUTO_KEY, JSON.stringify({ app: 'future-platform-auto', at: Date.now(), data }));
    return true;
  };
  const showAutoBtn = () => {
    if (autoBtn && localStorage.getItem(AUTO_KEY)) autoBtn.style.display = '';
  };

  if (exportBtn) {
    exportBtn.addEventListener('click', () => {
      S.downloadBackup();
      setNote('✅ تم تنزيل الملف');
    });
  }

  if (importInput) {
    let pending = null;
    const closePreview = () => { pending = null; if (preview) { preview.style.display = 'none'; preview.innerHTML = ''; } };
    importInput.addEventListener('change', () => {
      const file = importInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        importInput.value = '';
        const text = reader.result;
        let parsed = null;
        try { parsed = JSON.parse(text); } catch (e) { /* handled below */ }
        if (!parsed || parsed.app !== 'future-platform' || !parsed.data || typeof parsed.data !== 'object') {
          closePreview();
          setNote('❌ الملف ليس نسخة احتياطية صالحة من منصة المستقبل');
          return;
        }
        const rows = COUNTED.map(k => `<tr><td style="padding:4px 10px;">${k}</td><td style="padding:4px 10px;text-align:center;">${countOf(parsed.data[k])}</td></tr>`).join('');
        pending = text;
        if (preview) {
          preview.style.display = '';
          preview.innerHTML = `<strong>📄 مراجعة النسخة قبل الاستيراد</strong>
            <div style="color:var(--muted);font-size:13px;margin:6px 0;">ملف: ${esc(file.name)} — صُدّرت في ${esc(parsed.exportedAt || 'غير معروف')}</div>
            <table style="border-collapse:collapse;font-size:13px;margin-bottom:10px;"><tbody>${rows}</tbody></table>
            <div style="color:#b91c1c;font-size:13px;margin-bottom:10px;">⚠️ سيتم استبدال بيانات المنصة الحالية بهذه النسخة. تُحفظ نسخة تلقائية من البيانات الحالية قبل الاستبدال.</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" class="btn small danger" id="confirmRestoreBtn">تأكيد الاستيراد</button>
              <button type="button" class="btn small dark" id="cancelRestoreBtn">إلغاء</button>
            </div>`;
          const confirmBtn = document.getElementById('confirmRestoreBtn');
          const cancelBtn = document.getElementById('cancelRestoreBtn');
          if (cancelBtn) cancelBtn.addEventListener('click', () => { closePreview(); setNote('تم إلغاء الاستيراد — لم تتغير البيانات'); });
          if (confirmBtn) confirmBtn.addEventListener('click', () => {
            if (!pending) return;
            snapshotCurrent();
            const res = S.restoreBackup(pending);
            closePreview();
            setNote(res.ok ? `✅ تم استيراد ${res.count} مجموعة${res.skipped ? ` (تم تجاهل ${res.skipped} مفتاح غير معروف)` : ''}` : '❌ ' + res.error);
            showAutoBtn();
          });
        }
      };
      reader.readAsText(file);
    });
  }

  if (autoBtn) {
    autoBtn.addEventListener('click', () => {
      let snap = null;
      try { snap = JSON.parse(localStorage.getItem(AUTO_KEY)); } catch (e) { snap = null; }
      if (!snap || !snap.data) { setNote('❌ لا توجد نسخة تلقائية محفوظة'); return; }
      if (!confirm('رجوع لكل بيانات المنصة إلى ما كانت عليه قبل آخر استيراد؟')) return;
      const current = {};
      KEYS.forEach(k => { const v = localStorage.getItem(k); if (v !== null) current[k] = v; });
      localStorage.setItem(AUTO_KEY, JSON.stringify({ app: 'future-platform-auto', at: Date.now(), data: current }));
      Object.keys(snap.data).forEach(k => localStorage.setItem(k, String(snap.data[k])));
      KEYS.forEach(k => { if (!(k in snap.data)) localStorage.removeItem(k); });
      S.seed && S.seed();
      setNote(`✅ تم الرجوع إلى نسخة ${new Date(snap.at).toLocaleString('ar-SY')}`);
    });
  }

  showAutoBtn();
});
