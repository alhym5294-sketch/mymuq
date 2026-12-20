window.PharmacySystem = (function(){
  const STORAGE_KEY = 'pharmacy';
  
  const getPharmacyData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { medications: [], prescriptions: [], inventoryAlerts: [] };
  };
  
  const savePharmacyData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const addMedication = (medication) => {
    const data = getPharmacyData();
    
    const newMedication = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      name: medication.name,
      genericName: medication.genericName || '',
      brandName: medication.brandName || '',
      category: medication.category || 'general',
      dosage: medication.dosage || '',
      form: medication.form || 'tablet',
      quantity: medication.quantity || 0,
      minQuantity: medication.minQuantity || 10,
      unit: medication.unit || 'pcs',
      price: medication.price || 0,
      expiryDate: medication.expiryDate || null,
      manufacturer: medication.manufacturer || '',
      batchNumber: medication.batchNumber || '',
      storage: medication.storage || 'room',
      requiresPrescription: medication.requiresPrescription || false,
      activeIngredient: medication.activeIngredient || '',
      sideEffects: medication.sideEffects || [],
      contraindications: medication.contraindications || [],
      interactions: medication.interactions || [],
      notes: medication.notes || '',
      createdAt: Date.now(),
      updatedAt: Date.now()
    };
    
    data.medications.push(newMedication);
    savePharmacyData(data);
    
    // Check for low stock
    if (newMedication.quantity <= newMedication.minQuantity) {
      createInventoryAlert(newMedication.id, 'low_stock');
    }
    
    return newMedication;
  };
  
  const updateMedication = (medicationId, updates) => {
    const data = getPharmacyData();
    const index = data.medications.findIndex(m => m.id === medicationId);
    
    if (index === -1) return null;
    
    data.medications[index] = {
      ...data.medications[index],
      ...updates,
      updatedAt: Date.now()
    };
    
    savePharmacyData(data);
    
    // Check for low stock
    if (data.medications[index].quantity <= data.medications[index].minQuantity) {
      createInventoryAlert(medicationId, 'low_stock');
    }
    
    return data.medications[index];
  };
  
  const deleteMedication = (medicationId) => {
    const data = getPharmacyData();
    data.medications = data.medications.filter(m => m.id !== medicationId);
    savePharmacyData(data);
  };
  
  const getMedications = (filters = {}) => {
    const data = getPharmacyData();
    let medications = data.medications;
    
    if (filters.category) {
      medications = medications.filter(m => m.category === filters.category);
    }
    
    if (filters.requiresPrescription !== undefined) {
      medications = medications.filter(m => m.requiresPrescription === filters.requiresPrescription);
    }
    
    if (filters.lowStock) {
      medications = medications.filter(m => m.quantity <= m.minQuantity);
    }
    
    if (filters.expiringSoon) {
      const soon = new Date();
      soon.setDate(soon.getDate() + 30);
      medications = medications.filter(m => {
        if (!m.expiryDate) return false;
        return new Date(m.expiryDate) <= soon;
      });
    }
    
    return medications.sort((a, b) => a.name.localeCompare(b.name));
  };
  
  const getMedicationById = (medicationId) => {
    const data = getPharmacyData();
    return data.medications.find(m => m.id === medicationId) || null;
  };
  
  const searchMedications = (query) => {
    const medications = getMedications();
    const lowerQuery = query.toLowerCase();
    
    return medications.filter(m => 
      m.name.toLowerCase().includes(lowerQuery) ||
      m.genericName.toLowerCase().includes(lowerQuery) ||
      m.brandName.toLowerCase().includes(lowerQuery) ||
      m.activeIngredient.toLowerCase().includes(lowerQuery)
    );
  };
  
  const dispenseMedication = (medicationId, quantity, patientId, staffId) => {
    const data = getPharmacyData();
    const medication = data.medications.find(m => m.id === medicationId);
    
    if (!medication) {
      throw new Error('الدواء غير موجود');
    }
    
    if (medication.quantity < quantity) {
      throw new Error('الكمية المطلوبة تتجاوز المخزون المتاح');
    }
    
    medication.quantity -= quantity;
    medication.updatedAt = Date.now();
    
    savePharmacyData(data);
    
    // Check for low stock after dispensing
    if (medication.quantity <= medication.minQuantity) {
      createInventoryAlert(medicationId, 'low_stock');
    }
    
    return medication;
  };
  
  const restockMedication = (medicationId, quantity, batchNumber = null) => {
    const data = getPharmacyData();
    const medication = data.medications.find(m => m.id === medicationId);
    
    if (!medication) {
      throw new Error('الدواء غير موجود');
    }
    
    medication.quantity += quantity;
    medication.updatedAt = Date.now();
    if (batchNumber) {
      medication.batchNumber = batchNumber;
    }
    
    savePharmacyData(data);
    
    return medication;
  };
  
  const createPrescription = (prescription) => {
    const data = getPharmacyData();
    
    const newPrescription = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: prescription.patientId,
      patientName: prescription.patientName || '',
      staffId: prescription.staffId,
      staffName: prescription.staffName || '',
      medications: prescription.medications || [],
      diagnosis: prescription.diagnosis || '',
      notes: prescription.notes || '',
      status: 'pending',
      createdAt: Date.now,
      dispensedAt: null,
      dispensedBy: null
    };
    
    data.prescriptions.push(newPrescription);
    savePharmacyData(data);
    
    return newPrescription;
  };
  
  const dispensePrescription = (prescriptionId, staffId) => {
    const data = getPharmacyData();
    const prescription = data.prescriptions.find(p => p.id === prescriptionId);
    
    if (!prescription) {
      throw new Error('الوصفة غير موجودة');
    }
    
    // Dispense each medication
    for (const med of prescription.medications) {
      try {
        dispenseMedication(med.medicationId, med.quantity, prescription.patientId, staffId);
      } catch (error) {
        throw new Error(`فشل في صرف ${med.name}: ${error.message}`);
      }
    }
    
    prescription.status = 'dispensed';
    prescription.dispensedAt = Date.now();
    prescription.dispensedBy = staffId;
    
    savePharmacyData(data);
    
    return prescription;
  };
  
  const getPrescriptions = (patientId = null) => {
    const data = getPharmacyData();
    let prescriptions = data.prescriptions;
    
    if (patientId) {
      prescriptions = prescriptions.filter(p => p.patientId === patientId);
    }
    
    return prescriptions.sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const createInventoryAlert = (medicationId, type, message = '') => {
    const data = getPharmacyData();
    
    const existingAlert = data.inventoryAlerts.find(
      a => a.medicationId === medicationId && a.type === type && !a.resolved
    );
    
    if (existingAlert) return existingAlert;
    
    const alert = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      medicationId,
      type,
      message,
      resolved: false,
      resolvedAt: null,
      createdAt: Date.now()
    };
    
    data.inventoryAlerts.push(alert);
    savePharmacyData(data);
    
    // Notify
    window.NotificationSystem.add({
      type: 'inventory',
      title: '⚠️ تنبيه المخزون',
      message: message || 'تنبيه مخزون',
      priority: 'high',
      link: null
    });
    
    return alert;
  };
  
  const resolveInventoryAlert = (alertId) => {
    const data = getPharmacyData();
    const alert = data.inventoryAlerts.find(a => a.id === alertId);
    
    if (alert) {
      alert.resolved = true;
      alert.resolvedAt = Date.now();
      savePharmacyData(data);
    }
    
    return alert;
  };
  
  const getInventoryAlerts = (resolved = false) => {
    const data = getPharmacyData();
    return data.inventoryAlerts.filter(a => a.resolved === resolved)
      .sort((a, b) => b.createdAt - a.createdAt);
  };
  
  const checkExpiringMedications = () => {
    const medications = getMedications();
    const soon = new Date();
    soon.setDate(soon.getDate() + 30);
    
    medications.forEach(med => {
      if (med.expiryDate && new Date(med.expiryDate) <= soon) {
        const existingAlert = getInventoryAlerts().find(
          a => a.medicationId === med.id && a.type === 'expiring' && !a.resolved
        );
        
        if (!existingAlert) {
          createInventoryAlert(med.id, 'expiring', `${med.name} سينتهي صلاحيته قريباً`);
        }
      }
    });
  };
  
  const checkDrugInteractions = (medicationIds) => {
    const medications = medicationIds.map(id => getMedicationById(id)).filter(Boolean);
    const interactions = [];
    
    for (let i = 0; i < medications.length; i++) {
      for (let j = i + 1; j < medications.length; j++) {
        const med1 = medications[i];
        const med2 = medications[j];
        
        if (med1.interactions && med1.interactions.includes(med2.activeIngredient)) {
          interactions.push({
            medication1: med1.name,
            medication2: med2.name,
            severity: 'high',
            description: 'تفاعل دوائي محتمل'
          });
        }
      }
    }
    
    return interactions;
  };
  
  const renderMedicationList = (container, medications, onMedicationClick = null) => {
    container.innerHTML = '';
    
    if (!medications || medications.length === 0) {
      container.innerHTML = '<div class="no-medications">لا توجد أدوية</div>';
      return;
    }
    
    const list = document.createElement('div');
    list.className = 'medication-list';
    
    medications.forEach(med => {
      const item = document.createElement('div');
      item.className = 'medication-item';
      
      const isLowStock = med.quantity <= med.minQuantity;
      const isExpiring = med.expiryDate && new Date(med.expiryDate) <= new Date(Date.now() + 30 * 24 * 60 * 60 * 1000);
      
      item.innerHTML = `
        <div class="medication-info">
          <div class="medication-name">${med.name}</div>
          <div class="medication-details">
            <span class="medication-generic">${med.genericName || ''}</span>
            <span class="medication-category">${med.category}</span>
          </div>
          <div class="medication-stock ${isLowStock ? 'low' : ''}">
            <span class="stock-label">المخزون:</span>
            <span class="stock-quantity">${med.quantity} ${med.unit}</span>
            ${isLowStock ? '<span class="stock-alert">⚠️ منخفض</span>' : ''}
          </div>
          ${med.expiryDate ? `
            <div class="medication-expiry ${isExpiring ? 'expiring' : ''}">
              <span class="expiry-label">الصلاحية:</span>
              <span class="expiry-date">${new Date(med.expiryDate).toLocaleDateString('ar-IQ')}</span>
              ${isExpiring ? '<span class="expiry-alert">⚠️ قريباً</span>' : ''}
            </div>
          ` : ''}
        </div>
        <div class="medication-actions">
          <button class="med-btn edit">✏️</button>
          <button class="med-btn delete">🗑️</button>
        </div>
      `;
      
      item.onclick = (e) => {
        if (!e.target.closest('.medication-actions')) {
          if (onMedicationClick) onMedicationClick(med);
        }
      };
      
      item.querySelector('.edit').onclick = () => {
        // Handle edit
      };
      
      item.querySelector('.delete').onclick = () => {
        if (confirm('هل تريد حذف هذا الدواء؟')) {
          deleteMedication(med.id);
          renderMedicationList(container, medications.filter(m => m.id !== med.id), onMedicationClick);
        }
      };
      
      list.appendChild(item);
    });
    
    container.appendChild(list);
  };
  
  const renderMedicationForm = (container, onSubmit) => {
    container.innerHTML = '';
    
    const form = document.createElement('div');
    form.className = 'medication-form';
    
    form.innerHTML = `
      <div class="form-group">
        <label>اسم الدواء *</label>
        <input type="text" class="med-name" placeholder="اسم الدواء التجاري" />
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>الاسم العلمي</label>
          <input type="text" class="med-generic" placeholder="الاسم العلمي" />
        </div>
        <div class="form-group">
          <label>الشركة</label>
          <input type="text" class="med-brand" placeholder="الشركة المصنعة" />
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>الفئة</label>
          <select class="med-category">
            <option value="general">عام</option>
            <option value="antibiotic">مضاد حيوي</option>
            <option value="painkiller">مسكن</option>
            <option value="cardiovascular">قلب وأوعية</option>
            <option value="diabetes">سكري</option>
            <option value="respiratory">تنفس</option>
            <option value="vitamin">فيتامينات</option>
          </select>
        </div>
        <div class="form-group">
          <label>الشكل الدوائي</label>
          <select class="med-form">
            <option value="tablet">أقراص</option>
            <option value="capsule">كبسولات</option>
            <option value="syrup">شراب</option>
            <option value="injection">حقن</option>
            <option value="drops">قطرات</option>
            <option value="cream">كريم</option>
          </select>
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>الكمية *</label>
          <input type="number" class="med-quantity" placeholder="الكمية" />
        </div>
        <div class="form-group">
          <label>الحد الأدنى</label>
          <input type="number" class="med-min" placeholder="الحد الأدنى" value="10" />
        </div>
        <div class="form-group">
          <label>الوحدة</label>
          <select class="med-unit">
            <option value="pcs">قطعة</option>
            <option value="box">علبة</option>
            <option value="bottle">زجاجة</option>
            <option value="vial">أمبولة</option>
          </select>
        </div>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>السعر</label>
          <input type="number" class="med-price" placeholder="السعر" />
        </div>
        <div class="form-group">
          <label>تاريخ الصلاحية</label>
          <input type="date" class="med-expiry" />
        </div>
      </div>
      <div class="form-group">
        <label>المادة الفعالة</label>
        <input type="text" class="med-ingredient" placeholder="المادة الفعالة" />
      </div>
      <div class="form-group">
        <label>رقم الباتش</label>
        <input type="text" class="med-batch" placeholder="رقم الباتش" />
      </div>
      <div class="form-group">
        <label>ملاحظات</label>
        <textarea class="med-notes" placeholder="ملاحظات إضافية" rows="2"></textarea>
      </div>
      <div class="form-group">
        <label>
          <input type="checkbox" class="med-prescription" />
          يتطلب وصفة طبية
        </label>
      </div>
      <button class="btn primary add-medication">إضافة الدواء</button>
    `;
    
    form.querySelector('.add-medication').onclick = () => {
      const medication = addMedication({
        name: form.querySelector('.med-name').value,
        genericName: form.querySelector('.med-generic').value,
        brandName: form.querySelector('.med-brand').value,
        category: form.querySelector('.med-category').value,
        form: form.querySelector('.med-form').value,
        quantity: parseInt(form.querySelector('.med-quantity').value) || 0,
        minQuantity: parseInt(form.querySelector('.med-min').value) || 10,
        unit: form.querySelector('.med-unit').value,
        price: parseFloat(form.querySelector('.med-price').value) || 0,
        expiryDate: form.querySelector('.med-expiry').value || null,
        activeIngredient: form.querySelector('.med-ingredient').value,
        batchNumber: form.querySelector('.med-batch').value,
        notes: form.querySelector('.med-notes').value,
        requiresPrescription: form.querySelector('.med-prescription').checked
      });
      
      if (onSubmit) onSubmit(medication);
    };
    
    container.appendChild(form);
  };
  
  // Check for expiring medications daily
  setInterval(checkExpiringMedications, 24 * 60 * 60 * 1000);
  
  return {
    addMedication,
    updateMedication,
    deleteMedication,
    getMedications,
    getMedicationById,
    searchMedications,
    dispenseMedication,
    restockMedication,
    createPrescription,
    dispensePrescription,
    getPrescriptions,
    createInventoryAlert,
    resolveInventoryAlert,
    getInventoryAlerts,
    checkExpiringMedications,
    checkDrugInteractions,
    renderList: renderMedicationList,
    renderForm: renderMedicationForm
  };
})();
