window.PaymentSystem = (function(){
  const STORAGE_KEY = 'payments';
  
  const createPayment = (payment) => {
    const payments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    
    const newPayment = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      invoiceId: payment.invoiceId,
      patientId: payment.patientId,
      amount: payment.amount,
      method: payment.method || 'cash',
      status: 'pending',
      transactionId: payment.transactionId || null,
      createdAt: Date.now(),
      completedAt: null,
      metadata: payment.metadata || {}
    };
    
    payments.push(newPayment);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payments));
    
    return newPayment;
  };
  
  const processPayment = (paymentId, method, transactionId = null) => {
    const payments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const index = payments.findIndex(p => p.id === paymentId);
    
    if (index === -1) return null;
    
    payments[index] = {
      ...payments[index],
      method,
      transactionId,
      status: 'completed',
      completedAt: Date.now()
    };
    
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payments));
    
    window.StorageLayer.payInvoice(payments[index].invoiceId);
    
    return payments[index];
  };
  
  const getPaymentByInvoice = (invoiceId) => {
    const payments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    return payments.find(p => p.invoiceId === invoiceId) || null;
  };
  
  const getPatientPayments = (patientId) => {
    const payments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    return payments.filter(p => p.patientId === patientId);
  };
  
  const refundPayment = (paymentId, reason = '') => {
    const payments = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const index = payments.findIndex(p => p.id === paymentId);
    
    if (index === -1) return null;
    
    payments[index] = {
      ...payments[index],
      status: 'refunded',
      refundedAt: Date.now(),
      refundReason: reason
    };
    
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payments));
    
    const invoices = JSON.parse(localStorage.getItem('invoices') || '[]');
    const invIndex = invoices.findIndex(i => i.id === payments[index].invoiceId);
    if (invIndex !== -1) {
      invoices[invIndex].status = 'unpaid';
      localStorage.setItem('invoices', JSON.stringify(invoices));
    }
    
    return payments[index];
  };
  
  const renderPaymentMethods = (container, onSelect) => {
    container.innerHTML = `
      <div class="payment-methods">
        <div class="payment-method selected" data-method="cash">
          <div class="method-icon">💵</div>
          <div class="method-name">نقداً</div>
        </div>
        <div class="payment-method" data-method="card">
          <div class="method-icon">💳</div>
          <div class="method-name">بطاقة ائتمان</div>
        </div>
        <div class="payment-method" data-method="transfer">
          <div class="method-icon">🏦</div>
          <div class="method-name">تحويل بنكي</div>
        </div>
        <div class="payment-method" data-method="wallet">
          <div class="method-icon">📱</div>
          <div class="method-name">محفظة إلكترونية</div>
        </div>
      </div>
    `;
    
    const methods = container.querySelectorAll('.payment-method');
    let selectedMethod = 'cash';
    
    methods.forEach(method => {
      method.onclick = () => {
        methods.forEach(m => m.classList.remove('selected'));
        method.classList.add('selected');
        selectedMethod = method.dataset.method;
        onSelect(selectedMethod);
      };
    });
    
    return selectedMethod;
  };
  
  const renderPaymentForm = (container, invoice, onSubmit) => {
    container.innerHTML = '';
    
    const form = document.createElement('div');
    form.className = 'payment-form';
    
    form.innerHTML = `
      <div class="payment-summary">
        <div class="summary-row">
          <span>المبلغ المستحق:</span>
          <span class="amount">${invoice.amount.toLocaleString()} د.ع</span>
        </div>
        <div class="summary-row">
          <span>رقم الفاتورة:</span>
          <span>${invoice.id}</span>
        </div>
      </div>
      <div class="payment-methods-container"></div>
      <div class="payment-details"></div>
      <button class="pay-btn btn primary">إتمام الدفع</button>
    `;
    
    const methodsContainer = form.querySelector('.payment-methods-container');
    const detailsContainer = form.querySelector('.payment-details');
    const payBtn = form.querySelector('.pay-btn');
    
    let selectedMethod = 'cash';
    
    renderPaymentMethods(methodsContainer, (method) => {
      selectedMethod = method;
      renderPaymentDetails(detailsContainer, method);
    });
    
    renderPaymentDetails(detailsContainer, selectedMethod);
    
    payBtn.onclick = () => {
      const payment = createPayment({
        invoiceId: invoice.id,
        patientId: invoice.patientId,
        amount: invoice.amount,
        method: selectedMethod
      });
      
      const processed = processPayment(payment.id, selectedMethod);
      onSubmit(processed);
    };
    
    container.appendChild(form);
  };
  
  const renderPaymentDetails = (container, method) => {
    container.innerHTML = '';
    
    if (method === 'cash') {
      container.innerHTML = `
        <div class="payment-info">
          <p>يرجى دفع المبلغ نقداً في الاستقبال</p>
        </div>
      `;
    } else if (method === 'card') {
      container.innerHTML = `
        <div class="payment-info">
          <div class="form-group">
            <label>رقم البطاقة</label>
            <input type="text" class="card-number" placeholder="**** **** **** ****" maxlength="19" />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>تاريخ الانتهاء</label>
              <input type="text" class="card-expiry" placeholder="MM/YY" maxlength="5" />
            </div>
            <div class="form-group">
              <label>CVV</label>
              <input type="text" class="card-cvv" placeholder="***" maxlength="3" />
            </div>
          </div>
        </div>
      `;
    } else if (method === 'transfer') {
      container.innerHTML = `
        <div class="payment-info">
          <p>يرجى التحويل إلى الحساب التالي:</p>
          <div class="bank-details">
            <div><strong>اسم البنك:</strong> الرافدين</div>
            <div><strong>رقم الحساب:</strong> 1234-5678-9012</div>
            <div><strong>IBAN:</strong> IQ76 RAFD 0000 1234 5678 9012</div>
          </div>
          <div class="form-group">
            <label>رقم الإيصال</label>
            <input type="text" class="receipt-number" placeholder="أدخل رقم الإيصال" />
          </div>
        </div>
      `;
    } else if (method === 'wallet') {
      container.innerHTML = `
        <div class="payment-info">
          <div class="form-group">
            <label>رقم المحفظة</label>
            <input type="text" class="wallet-number" placeholder="07xxxxxxxxx" />
          </div>
        </div>
      `;
    }
  };
  
  return {
    create: createPayment,
    process: processPayment,
    getByInvoice: getPaymentByInvoice,
    getPatientPayments,
    refund: refundPayment,
    renderMethods: renderPaymentMethods,
    renderForm: renderPaymentForm
  };
})();
