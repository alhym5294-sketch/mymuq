/* إدارة بيانات السجلات الطبية */
const MedicalData = {
  _storageKey: 'school_erp_medical',

  getRecords() {
    const data = Utils.storage.get(this._storageKey);
    if (data && data.length > 0) return data;

    const sampleRecords = [
      {
        id: 'MED-001',
        studentId: 'ST-2024-001',
        studentName: 'أحمد علي',
        bloodType: 'A+',
        allergies: [
          { name: 'حبوب اللقاح', severity: 'mild' }
        ],
        conditions: [],
        vaccinations: [
          { name: 'لقاح السل', date: '2020-01-15', nextDose: null },
          { name: 'لقاح شلل الأطفال', date: '2020-03-20', nextDose: '2020-09-20' }
        ],
        visits: [],
        familyDoctor: 'الدكتور بسام الراوي',
        doctorPhone: '0770 555 1212',
        insurance: 'نعم',
        policyNumber: 'INS-12345',
        provider: 'شركة التأمين العراقية'
      },
      {
        id: 'MED-002',
        studentId: 'ST-2024-002',
        studentName: 'فاطمة الزهراء',
        bloodType: 'O+',
        allergies: [],
        conditions: [
          { name: 'الربو', medication: 'بخاخ' }
        ],
        vaccinations: [
          { name: 'لقاح السل', date: '2020-02-10', nextDose: null }
        ],
        visits: [
          { type: 'checkup', date: '2024-09-15', doctor: 'الدكتورة ليلى حسن', diagnosis: 'الربو تحت السيطرة', treatment: 'الاستمرار في استخدام البخاخ' }
        ],
        familyDoctor: 'الدكتورة ليلى حسن',
        doctorPhone: '0780 345 6789',
        insurance: 'نعم',
        policyNumber: 'INS-67890',
        provider: 'شركة التأمين الوطنية'
      }
    ];

    Utils.storage.set(this._storageKey, sampleRecords);
    return sampleRecords;
  },

  saveRecords(records) {
    Utils.storage.set(this._storageKey, records);
  },

  addRecord(record) {
    const records = this.getRecords();
    const newRecord = {
      ...record,
      id: `MED-${String(records.length + 1).padStart(3, '0')}`
    };
    records.push(newRecord);
    this.saveRecords(records);
    return newRecord;
  },

  updateRecord(id, updates) {
    const records = this.getRecords();
    const index = records.findIndex(r => r.id === id);
    if (index !== -1) {
      records[index] = { ...records[index], ...updates };
      this.saveRecords(records);
      return records[index];
    }
    return null;
  },

  deleteRecord(id) {
    const records = this.getRecords();
    const filtered = records.filter(r => r.id !== id);
    this.saveRecords(filtered);
    return filtered.length !== records.length;
  },

  getStats() {
    const records = this.getRecords();
    return {
      total: records.length,
      vaccinations: records.reduce((sum, r) => sum + (r.vaccinations?.length || 0), 0),
      allergies: records.reduce((sum, r) => sum + (r.allergies?.length || 0), 0),
      visits: records.reduce((sum, r) => sum + (r.visits?.length || 0), 0)
    };
  }
};
