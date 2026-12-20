/* إدارة بيانات أولياء الأمور */
const ParentsData = {
  _storageKey: 'school_erp_parents',

  getParents() {
    const data = Utils.storage.get(this._storageKey);
    if (data && data.length > 0) return data;

    // بيانات تجريبية
    const sampleParents = [
      {
        id: 'P-001',
        name: 'محمد علي',
        email: 'mohammed.ali@email.com',
        phone: '0770 123 4567',
        students: ['ST-2024-001', 'ST-2024-002'],
        status: 'active',
        joined: '2024-01-15'
      },
      {
        id: 'P-002',
        name: 'فاطمة الزهراء',
        email: 'fatima.zahra@email.com',
        phone: '0780 234 5678',
        students: ['ST-2024-003'],
        status: 'active',
        joined: '2024-02-20'
      },
      {
        id: 'P-003',
        name: 'عمر كاظم',
        email: 'omar.kadhim@email.com',
        phone: '0750 345 6789',
        students: ['ST-2024-004', 'ST-2024-005', 'ST-2024-006'],
        status: 'active',
        joined: '2024-03-10'
      },
      {
        id: 'P-004',
        name: 'سارة حسن',
        email: 'sara.hassan@email.com',
        phone: '0790 456 7890',
        students: ['ST-2024-007'],
        status: 'inactive',
        joined: '2024-04-05'
      },
      {
        id: 'P-005',
        name: 'أحمد محمد',
        email: 'ahmed.mohammed@email.com',
        phone: '0770 567 8901',
        students: ['ST-2024-008'],
        status: 'active',
        joined: '2024-05-12'
      }
    ];

    Utils.storage.set(this._storageKey, sampleParents);
    return sampleParents;
  },

  saveParents(parents) {
    Utils.storage.set(this._storageKey, parents);
  },

  addParent(parent) {
    const parents = this.getParents();
    const newParent = {
      ...parent,
      id: `P-${String(parents.length + 1).padStart(3, '0')}`,
      joined: new Date().toISOString().split('T')[0],
      status: 'active'
    };
    parents.push(newParent);
    this.saveParents(parents);
    return newParent;
  },

  updateParent(id, updates) {
    const parents = this.getParents();
    const index = parents.findIndex(p => p.id === id);
    if (index !== -1) {
      parents[index] = { ...parents[index], ...updates };
      this.saveParents(parents);
      return parents[index];
    }
    return null;
  },

  deleteParent(id) {
    const parents = this.getParents();
    const filtered = parents.filter(p => p.id !== id);
    this.saveParents(filtered);
    return filtered.length !== parents.length;
  },

  getParentById(id) {
    const parents = this.getParents();
    return parents.find(p => p.id === id);
  },

  searchParents(query) {
    const parents = this.getParents();
    const q = query.toLowerCase();
    return parents.filter(p =>
      p.name.toLowerCase().includes(q) ||
      p.email.toLowerCase().includes(q) ||
      p.phone.includes(q)
    );
  },

  filterParents(filters) {
    let parents = this.getParents();

    if (filters.status) {
      parents = parents.filter(p => p.status === filters.status);
    }

    if (filters.grade) {
      // تحتاج هذه العملية ربطاً مع بيانات الطلاب
      // نتجاوز هذه التصفية حالياً
    }

    return parents;
  },

  getStats() {
    const parents = this.getParents();
    const now = new Date();
    const thisMonth = now.getMonth();
    const thisYear = now.getFullYear();

    return {
      total: parents.length,
      active: parents.filter(p => p.status === 'active').length,
      newThisMonth: parents.filter(p => {
        const joined = new Date(p.joined);
        return joined.getMonth() === thisMonth && joined.getFullYear() === thisYear;
      }).length
    };
  }
};
