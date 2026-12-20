window.ReferralSystem = (function(){
  const STORAGE_KEY = 'referrals';
  
  const getReferrals = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveReferrals = (referrals) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(referrals));
  };
  
  const createReferral = (referral) => {
    const referrals = getReferrals();
    
    const newReferral = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: referral.patientId,
      patientName: referral.patientName || '',
      fromStaffId: referral.fromStaffId,
      fromStaffName: referral.fromStaffName || '',
      fromSpecialization: referral.fromSpecialization || '',
      toStaffId: referral.toStaffId,
      toStaffName: referral.toStaffName || '',
      toSpecialization: referral.toSpecialization || '',
      toFacility: referral.toFacility || '',
      reason: referral.reason || '',
      diagnosis: referral.diagnosis || '',
      notes: referral.notes || '',
      urgency: referral.urgency || 'normal',
      status: 'pending',
      documents: referral.documents || [],
      createdAt: Date.now(),
      acceptedAt: null,
      completedAt: null,
      rejectedAt: null,
      rejectionReason: null
    };
    
    referrals.push(newReferral);
    saveReferrals(referrals);
    
    // Notify receiving staff
    window.NotificationSystem.add({
      type: 'referral',
      title: '📋 إحالة جديدة',
      message: `إحالة من ${referral.fromStaffName} - ${referral.reason}`,
      userId: referral.toStaffId,
      priority: referral.urgency === 'urgent' ? 'high' : 'normal',
      link: null
    });
    
    return newReferral;
  };
  
  const getPatientReferrals = (patientId) => {
    const referrals = getReferrals();
    return referrals.filter(r => r.patientId === patientId)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const getStaffReferrals = (staffId, type = 'all') => {
    const referrals = getReferrals();
    
    if (type === 'sent') {
      return referrals.filter(r => r.fromStaffId === staffId)
        .sort((a, b) => b.createdAt - a.createdAt);
    } else if (type === 'received') {
      return referrals.filter(r => r.toStaffId === staffId)
        .sort((a, b) => b.createdAt - a.createdAt);
    }
    
    return referrals.filter(r => r.fromStaffId === staffId || r.toStaffId === staffId)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const acceptReferral = (referralId) => {
    const referrals = getReferrals();
    const index = referrals.findIndex(r => r.id === referralId);
    
    if (index === -1) return null;
    
    referrals[index] = {
      ...referrals[index],
      status: 'accepted',
      acceptedAt: Date.now()
    };
    
    saveReferrals(referrals);
    
    // Notify referring staff
    window.NotificationSystem.add({
      type: 'referral',
      title: '✓ تم قبول الإحالة',
      message: `تم قبول إحالتك من قبل ${referrals[index].toStaffName}`,
      userId: referrals[index].fromStaffId,
      priority: 'normal',
      link: null
    });
    
    return referrals[index];
  };
  
  const rejectReferral = (referralId, reason) => {
    const referrals = getReferrals();
    const index = referrals.findIndex(r => r.id === referralId);
    
    if (index === -1) return null;
    
    referrals[index] = {
      ...referrals[index],
      status: 'rejected',
      rejectedAt: Date.now(),
      rejectionReason: reason
    };
    
    saveReferrals(referrals);
    
    // Notify referring staff
    window.NotificationSystem.add({
      type: 'referral',
      title: '✗ تم رفض الإحالة',
      message: `تم رفض إحالتك: ${reason}`,
      userId: referrals[index].fromStaffId,
      priority: 'high',
      link: null
    });
    
    return referrals[index];
  };
  
  const completeReferral = (referralId, notes = '') => {
    const referrals = getReferrals();
    const index = referrals.findIndex(r => r.id === referralId);
    
    if (index === -1) return null;
    
    referrals[index] = {
      ...referrals[index],
      status: 'completed',
      completedAt: Date.now(),
      completionNotes: notes
    };
    
    saveReferrals(referrals);
    
    // Notify referring staff
    window.NotificationSystem.add({
      type: 'referral',
      title: '✓ تم إكمال الإحالة',
      message: `تم إكمال إحالتك بنجاح`,
      userId: referrals[index].fromStaffId,
      priority: 'normal',
      link: null
    });
    
    return referrals[index];
  };
  
  const deleteReferral = (referralId) => {
    const referrals = getReferrals();
    const filtered = referrals.filter(r => r.id !== referralId);
    saveReferrals(filtered);
  };
  
  const renderReferralForm = (container, fromStaff, onSubmit) => {
    container.innerHTML = '';
    
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    
    const form = document.createElement('div');
    form.className = 'referral-form';
    
    form.innerHTML = `
      <div class="form-group">
        <label>المريض</label>
        <select class="referral-patient">
          <option value="">اختر المريض</option>
          ${patients.map(p => `<option value="${p.id}">${p.name}</option>`).join('')}
        </select>
      </div>
      <div class="form-group">
        <label>إلى الطبيب/التخصص</label>
        <select class="referral-to-staff">
          <option value="">اختر الطبيب المستقبل</option>
          ${staff.filter(s => s.id !== fromStaff.id).map(s => 
            `<option value="${s.id}" data-name="${s.name}" data-specialization="${s.specialization || ''}" data-facility="${s.facilityName || ''}">
              ${s.name} - ${s.specialization || s.union}
            </option>`
          ).join('')}
        </select>
      </div>
      <div class="form-group">
        <label>سبب الإحالة</label>
        <textarea class="referral-reason" placeholder="سبب الإحالة..." rows="3"></textarea>
      </div>
      <div class="form-group">
        <label>التشخيص الحالي</label>
        <input type="text" class="referral-diagnosis" placeholder="التشخيص الحالي" />
      </div>
      <div class="form-group">
        <label>ملاحظات إضافية</label>
        <textarea class="referral-notes" placeholder="أي ملاحظات إضافية..." rows="2"></textarea>
      </div>
      <div class="form-group">
        <label>درجة الاستعجال</label>
        <select class="referral-urgency">
          <option value="normal">عادي</option>
          <option value="urgent">عاجل</option>
          <option value="emergency">طوارئ</option>
        </select>
      </div>
      <button class="btn primary create-referral">إرسال الإحالة</button>
    `;
    
    const toStaffSelect = form.querySelector('.referral-to-staff');
    
    form.querySelector('.create-referral').onclick = () => {
      const patientId = form.querySelector('.referral-patient').value;
      const toStaffId = form.querySelector('.referral-to-staff').value;
      const selectedOption = toStaffSelect.options[toStaffSelect.selectedIndex];
      
      if (!patientId || !toStaffId) {
        alert('يرجى اختيار المريض والطبيب المستقبل');
        return;
      }
      
      const patient = patients.find(p => p.id === patientId);
      
      const referral = createReferral({
        patientId,
        patientName: patient?.name || '',
        fromStaffId: fromStaff.id,
        fromStaffName: fromStaff.name,
        fromSpecialization: fromStaff.specialization || '',
        toStaffId,
        toStaffName: selectedOption.dataset.name,
        toSpecialization: selectedOption.dataset.specialization,
        toFacility: selectedOption.dataset.facility,
        reason: form.querySelector('.referral-reason').value,
        diagnosis: form.querySelector('.referral-diagnosis').value,
        notes: form.querySelector('.referral-notes').value,
        urgency: form.querySelector('.referral-urgency').value
      });
      
      if (onSubmit) onSubmit(referral);
    };
    
    container.appendChild(form);
  };
  
  const renderReferralCard = (container, referral, onAction = null) => {
    container.innerHTML = '';
    
    const card = document.createElement('div');
    card.className = `referral-card status-${referral.status} urgency-${referral.urgency}`;
    
    const date = new Date(referral.createdAt).toLocaleDateString('ar-IQ', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
    
    const statusLabels = {
      pending: 'قيد الانتظار',
      accepted: 'مقبولة',
      rejected: 'مرفوضة',
      completed: 'مكتملة'
    };
    
    const urgencyLabels = {
      normal: 'عادي',
      urgent: 'عاجل',
      emergency: 'طوارئ'
    };
    
    card.innerHTML = `
      <div class="referral-header">
        <div class="referral-id">#${referral.id.slice(-6)}</div>
        <div class="referral-date">${date}</div>
        <div class="referral-status status-${referral.status}">${statusLabels[referral.status]}</div>
        <div class="referral-urgency urgency-${referral.urgency}">${urgencyLabels[referral.urgency]}</div>
      </div>
      <div class="referral-body">
        <div class="referral-patient">
          <strong>المريض:</strong> ${referral.patientName}
        </div>
        <div class="referral-from">
          <strong>من:</strong> ${referral.fromStaffName} (${referral.fromSpecialization})
        </div>
        <div class="referral-to">
          <strong>إلى:</strong> ${referral.toStaffName} (${referral.toSpecialization})
        </div>
        ${referral.toFacility ? `<div class="referral-facility"><strong>المنشأة:</strong> ${referral.toFacility}</div>` : ''}
        <div class="referral-reason">
          <strong>السبب:</strong> ${referral.reason}
        </div>
        ${referral.diagnosis ? `<div class="referral-diagnosis"><strong>التشخيص:</strong> ${referral.diagnosis}</div>` : ''}
        ${referral.notes ? `<div class="referral-notes"><strong>ملاحظات:</strong> ${referral.notes}</div>` : ''}
        ${referral.rejectionReason ? `<div class="referral-rejection"><strong>سبب الرفض:</strong> ${referral.rejectionReason}</div>` : ''}
      </div>
      ${referral.status === 'pending' ? `
        <div class="referral-actions">
          <button class="btn primary accept-referral">قبول</button>
          <button class="btn dark reject-referral">رفض</button>
        </div>
      ` : ''}
      ${referral.status === 'accepted' ? `
        <div class="referral-actions">
          <button class="btn primary complete-referral">إكمال</button>
        </div>
      ` : ''}
    `;
    
    if (referral.status === 'pending') {
      card.querySelector('.accept-referral').onclick = () => {
        if (onAction) onAction('accept', referral.id);
      };
      
      card.querySelector('.reject-referral').onclick = () => {
        const reason = prompt('سبب الرفض:');
        if (reason) {
          if (onAction) onAction('reject', referral.id, reason);
        }
      };
    }
    
    if (referral.status === 'accepted') {
      card.querySelector('.complete-referral').onclick = () => {
        const notes = prompt('ملاحظات الإكمال:');
        if (onAction) onAction('complete', referral.id, notes);
      };
    }
    
    container.appendChild(card);
  };
  
  const renderReferralList = (container, referrals, onAction = null) => {
    container.innerHTML = '';
    
    if (!referrals || referrals.length === 0) {
      container.innerHTML = '<div class="no-referrals">لا توجد إحالات</div>';
      return;
    }
    
    const list = document.createElement('div');
    list.className = 'referral-list';
    
    referrals.forEach(referral => {
      const item = document.createElement('div');
      item.className = 'referral-item';
      
      const date = new Date(referral.createdAt).toLocaleDateString('ar-IQ', {
        month: 'short',
        day: 'numeric'
      });
      
      const statusLabels = {
        pending: 'قيد الانتظار',
        accepted: 'مقبولة',
        rejected: 'مرفوضة',
        completed: 'مكتملة'
      };
      
      item.innerHTML = `
        <div class="referral-summary">
          <div class="referral-patient">${referral.patientName}</div>
          <div class="referral-route">${referral.fromStaffName} → ${referral.toStaffName}</div>
          <div class="referral-meta">
            <span class="referral-date">${date}</span>
            <span class="referral-status status-${referral.status}">${statusLabels[referral.status]}</span>
          </div>
        </div>
      `;
      
      item.onclick = () => {
        window.ReferralSystem.renderCard(container, referral, onAction);
      };
      
      list.appendChild(item);
    });
    
    container.appendChild(list);
  };
  
  return {
    create: createReferral,
    getPatientReferrals,
    getStaffReferrals,
    accept: acceptReferral,
    reject: rejectReferral,
    complete: completeReferral,
    delete: deleteReferral,
    renderForm: renderReferralForm,
    renderCard: renderReferralCard,
    renderList: renderReferralList
  };
})();
