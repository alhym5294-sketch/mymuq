window.LaboratorySystem = (function(){
  const STORAGE_KEY = 'laboratory';
  
  const getLabData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { tests: [], results: [], prices: [] };
  };
  
  const saveLabData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createLabTest = (test) => {
    const data = getLabData();
    
    const newTest = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      name: test.name,
      code: test.code || '',
      category: test.category || 'general',
      description: test.description || '',
      sampleType: test.sampleType || 'blood',
      preparation: test.preparation || '',
      normalRange: test.normalRange || {},
      price: test.price || 0,
      duration: test.duration || 24,
      requiresFasting: test.requiresFasting || false,
      notes: test.notes || '',
      createdAt: Date.now()
    };
    
    data.tests.push(newTest);
    saveLabData(data);
    
    return newTest;
  };
  
  const getLabTests = (category = null) => {
    const data = getLabData();
    let tests = data.tests;
    
    if (category) {
      tests = tests.filter(t => t.category === category);
    }
    
    return tests.sort((a, b) => a.name.localeCompare(b.name));
  };
  
  const searchLabTests = (query) => {
    const tests = getLabTests();
    const lowerQuery = query.toLowerCase();
    return tests.filter(t => 
      t.name.toLowerCase().includes(lowerQuery) ||
      t.code.toLowerCase().includes(lowerQuery)
    );
  };
  
  const requestLabTest = (request) => {
    const data = getLabData();
    
    const newRequest = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: request.patientId,
      patientName: request.patientName || '',
      requestedBy: request.requestedBy || '',
      requestedByName: request.requestedByName || '',
      tests: request.tests || [],
      urgency: request.urgency || 'normal',
      notes: request.notes || '',
      status: 'pending',
      requestedAt: Date.now(),
      scheduledAt: null,
      collectedAt: null,
      processedAt: null,
      results: []
    };
    
    data.results.push(newRequest);
    saveLabData(data);
    
    return newRequest;
  };
  
  const getPatientLabRequests = (patientId) => {
    const data = getLabData();
    return data.results.filter(r => r.patientId === patientId)
      .sort((a, b) => b.requestedAt - a.requestedAt);
  };
  
  const processLabResult = (requestId, results) => {
    const data = getLabData();
    const index = data.results.findIndex(r => r.id === requestId);
    
    if (index === -1) return null;
    
    data.results[index] = {
      ...data.results[index],
      results: results,
      status: 'completed',
      processedAt: Date.now()
    };
    
    saveLabData(data);
    
    // Notify patient
    window.NotificationSystem.add({
      type: 'lab',
      title: '🔬 نتائج المختبر جاهزة',
      message: 'نتائج فحوصاتك جاهزة',
      userId: data.results[index].patientId,
      priority: 'normal',
      link: null
    });
    
    return data.results[index];
  };
  
  const renderLabTestForm = (container, onSubmit) => {
    container.innerHTML = '';
    
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const tests = getLabTests();
    
    const form = document.createElement('div');
    form.className = 'lab-test-form';
    
    form.innerHTML = `
      <div class="form-group">
        <label>المريض *</label>
        <select class="lab-patient">
          <option value="">اختر المريض</option>
          ${patients.map(p => `<option value="${p.id}" data-name="${p.name}">${p.name}</option>`).join('')}
        </select>
      </div>
      <div class="form-group">
        <label>الفحوصات المطلوبة</label>
        <div class="tests-list">
          ${tests.map(t => `
            <label class="test-checkbox">
              <input type="checkbox" value="${t.id}" data-name="${t.name}" data-price="${t.price}" />
              ${t.name} - ${t.price.toLocaleString()} د.ع
            </label>
          `).join('')}
        </div>
      </div>
      <div class="form-group">
        <label>درجة الاستعجال</label>
        <select class="lab-urgency">
          <option value="normal">عادي</option>
          <option value="urgent">عاجل</option>
          <option value="emergency">طوارئ</option>
        </select>
      </div>
      <div class="form-group">
        <label>ملاحظات</label>
        <textarea class="lab-notes" placeholder="أي ملاحظات..." rows="2"></textarea>
      </div>
      <div class="total-price">
        <strong>الإجمالي:</strong> <span class="price-value">0</span> د.ع
      </div>
      <button class="btn primary submit-lab">إرسال الفحوصات</button>
    `;
    
    const testCheckboxes = form.querySelectorAll('.test-checkbox input');
    const priceValue = form.querySelector('.price-value');
    
    testCheckboxes.forEach(cb => {
      cb.onchange = () => {
        let total = 0;
        testCheckboxes.forEach(c => {
          if (c.checked) {
            total += parseFloat(c.dataset.price) || 0;
          }
        });
        priceValue.textContent = total.toLocaleString();
      };
    });
    
    form.querySelector('.submit-lab').onclick = () => {
      const patientId = form.querySelector('.lab-patient').value;
      const selectedOption = form.querySelector('.lab-patient').options[form.querySelector('.lab-patient').selectedIndex];
      
      if (!patientId) {
        alert('يرجى اختيار المريض');
        return;
      }
      
      const selectedTests = [];
      testCheckboxes.forEach(cb => {
        if (cb.checked) {
          selectedTests.push({
            testId: cb.value,
            name: cb.dataset.name,
            price: parseFloat(cb.dataset.price)
          });
        }
      });
      
      if (selectedTests.length === 0) {
        alert('يرجى اختيار فحص واحد على الأقل');
        return;
      }
      
      const request = requestLabTest({
        patientId,
        patientName: selectedOption.dataset.name,
        requestedBy: 'staff',
        requestedByName: 'الكادر',
        tests: selectedTests,
        urgency: form.querySelector('.lab-urgency').value,
        notes: form.querySelector('.lab-notes').value
      });
      
      if (onSubmit) onSubmit(request);
    };
    
    container.appendChild(form);
  };
  
  const renderLabResults = (container, requestId) => {
    container.innerHTML = '';
    
    const data = getLabData();
    const request = data.results.find(r => r.id === requestId);
    
    if (!request) {
      container.innerHTML = '<div class="no-results">لا توجد نتائج</div>';
      return;
    }
    
    const card = document.createElement('div');
    card.className = 'lab-results-card';
    
    const date = new Date(request.processedAt).toLocaleDateString('ar-IQ');
    
    card.innerHTML = `
      <div class="results-header">
        <div class="results-title">نتائج الفحوصات</div>
        <div class="results-date">${date}</div>
      </div>
      <div class="results-body">
        <div class="patient-info">
          <strong>المريض:</strong> ${request.patientName}
        </div>
        <div class="tests-results">
          ${request.results.map(result => `
            <div class="test-result">
              <div class="test-name">${result.name}</div>
              <div class="test-value">${result.value} ${result.unit || ''}</div>
              <div class="test-reference">
                <strong>النطاق الطبيعي:</strong> ${result.normalRange || 'غير محدد'}
              </div>
              <div class="test-status ${result.isAbnormal ? 'abnormal' : 'normal'}">
                ${result.isAbnormal ? '⚠️ غير طبيعي' : '✓ طبيعي'}
              </div>
              ${result.notes ? `<div class="test-notes">${result.notes}</div>` : ''}
            </div>
          `).join('')}
        </div>
      </div>
    `;
    
    container.appendChild(card);
  };
  
  return {
    createTest: createLabTest,
    getTests: getLabTests,
    searchTests: searchLabTests,
    requestTest: requestLabTest,
    getPatientRequests: getPatientLabRequests,
    processResult: processLabResult,
    renderForm: renderLabTestForm,
    renderResults: renderLabResults
  };
})();
