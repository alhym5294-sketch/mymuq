window.BillingSystem = (function(){
  const STORAGE_KEY = 'billing';
  
  const getBillingData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { invoices: [], payments: [], refunds: [] };
  };
  
  const saveBillingData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createInvoice = (invoice) => {
    const data = getBillingData();
    
    const newInvoice = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: invoice.patientId,
      patientName: invoice.patientName || '',
      items: invoice.items || [],
      subtotal: invoice.subtotal || 0,
      tax: invoice.tax || 0,
      discount: invoice.discount || 0,
      total: invoice.total || 0,
      status: 'unpaid',
      dueDate: invoice.dueDate || null,
      issuedAt: Date.now(),
      paidAt: null
    };
    
    data.invoices.push(newInvoice);
    saveBillingData(data);
    
    return newInvoice;
  };
  
  const recordPayment = (payment) => {
    const data = getBillingData();
    
    const newPayment = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      invoiceId: payment.invoiceId,
      amount: payment.amount || 0,
      method: payment.method || 'cash',
      date: payment.date || new Date().toISOString().split('T')[0],
      recordedBy: payment.recordedBy || '',
      createdAt: Date.now()
    };
    
    data.payments.push(newPayment);
    saveBillingData(data);
    
    return newPayment;
  };
  
  const getPatientInvoices = (patientId) => {
    const data = getBillingData();
    return data.invoices.filter(i => i.patientId === patientId)
      .sort((a, b) => b.issuedAt - a.issuedAt);
  };
  
  return {
    createInvoice,
    recordPayment,
    getPatientInvoices
  };
})();
