/* بيانات المخزون — المستلزمات والأدوات وكتب المكتبة */
const InventoryData = {
  _list: [],

  init() {
    const stored = Utils.storage.get('inventory_data');
    if (stored && stored.length) {
      this._list = stored;
    } else {
      this._list = this._generateMockData();
      Utils.storage.set('inventory_data', this._list);
    }
  },

  get list() {
    return this._list;
  },

  getById(id) {
    return this._list.find(item => item.id === id);
  },

  add(item) {
    const newItem = {
      id: 'INV-' + Date.now().toString(36).toUpperCase(),
      createdAt: new Date().toISOString(),
      ...item
    };
    this._list.unshift(newItem);
    Utils.storage.set('inventory_data', this._list);
    return newItem;
  },

  update(id, updates) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list[idx] = { ...this._list[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set('inventory_data', this._list);
      return this._list[idx];
    }
    return null;
  },

  delete(id) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list.splice(idx, 1);
      Utils.storage.set('inventory_data', this._list);
      return true;
    }
    return false;
  },

  _generateMockData() {
    return [
      {
        id: 'INV-001',
        name: 'دفاتر A4',
        nameAr: 'دفاتر A4',
        category: 'supplies',
        quantity: 500,
        minStock: 100,
        unitPrice: 1500,
        location: 'مخزن أ',
        supplier: 'شركة اللوازم المكتبية',
        lastRestock: '2024-01-15'
      },
      {
        id: 'INV-002',
        name: 'أقلام (أزرق)',
        nameAr: 'أقلام (أزرق)',
        category: 'supplies',
        quantity: 800,
        minStock: 200,
        unitPrice: 500,
        location: 'مخزن أ',
        supplier: 'شركة اللوازم المكتبية',
        lastRestock: '2024-02-01'
      },
      {
        id: 'INV-003',
        name: 'آلة حاسبة علمية',
        nameAr: 'آلة حاسبة علمية',
        category: 'tools',
        quantity: 25,
        minStock: 10,
        unitPrice: 25000,
        location: 'مختبر العلوم',
        supplier: 'شركة المعدات التقنية',
        lastRestock: '2024-01-20'
      },
      {
        id: 'INV-004',
        name: 'كتاب الرياضيات للصف العاشر',
        nameAr: 'كتاب الرياضيات الصف العاشر',
        category: 'books',
        quantity: 45,
        minStock: 50,
        unitPrice: 15000,
        location: 'المكتبة - رف أ',
        supplier: 'دار النشر التعليمية',
        lastRestock: '2024-09-01'
      },
      {
        id: 'INV-005',
        name: 'كتاب الأدب العربي',
        nameAr: 'كتاب الأدب العربي',
        category: 'books',
        quantity: 38,
        minStock: 40,
        unitPrice: 12000,
        location: 'المكتبة - رف ب',
        supplier: 'دار النشر التعليمية',
        lastRestock: '2024-09-01'
      },
      {
        id: 'INV-006',
        name: 'جهاز عرض',
        nameAr: 'جهاز عرض',
        category: 'equipment',
        quantity: 8,
        minStock: 5,
        unitPrice: 450000,
        location: 'قاعة الصوتيات',
        supplier: 'شركة المعدات التقنية',
        lastRestock: '2023-08-15'
      },
      {
        id: 'INV-007',
        name: 'أقلام السبورة البيضاء',
        nameAr: 'أقلام السبورة البيضاء',
        category: 'supplies',
        quantity: 50,
        minStock: 30,
        unitPrice: 2000,
        location: 'مخزن ب',
        supplier: 'شركة اللوازم المكتبية',
        lastRestock: '2024-01-10'
      },
      {
        id: 'INV-008',
        name: 'طباشير',
        nameAr: 'طباشير',
        category: 'supplies',
        quantity: 5,
        minStock: 50,
        unitPrice: 500,
        location: 'مخزن ب',
        supplier: 'شركة اللوازم المكتبية',
        lastRestock: '2023-12-01'
      },
      {
        id: 'INV-009',
        name: 'مجهر',
        nameAr: 'مجهر',
        category: 'tools',
        quantity: 12,
        minStock: 8,
        unitPrice: 180000,
        location: 'مختبر العلوم',
        supplier: 'شركة معدات المختبرات',
        lastRestock: '2023-07-20'
      },
      {
        id: 'INV-010',
        name: 'معطف مختبر علمي',
        nameAr: 'معطف مختبر علمي',
        category: 'supplies',
        quantity: 30,
        minStock: 25,
        unitPrice: 10000,
        location: 'مختبر العلوم',
        supplier: 'مورد الزي الموحد',
        lastRestock: '2024-01-05'
      },
      {
        id: 'INV-011',
        name: 'قاموس إنجليزي',
        nameAr: 'قاموس إنجليزي',
        category: 'books',
        quantity: 55,
        minStock: 30,
        unitPrice: 8000,
        location: 'المكتبة - رف ج',
        supplier: 'دار النشر التعليمية',
        lastRestock: '2024-09-01'
      },
      {
        id: 'INV-012',
        name: 'كرة سلة',
        nameAr: 'كرة سلة',
        category: 'equipment',
        quantity: 15,
        minStock: 10,
        unitPrice: 15000,
        location: 'غرفة المعدات الرياضية',
        supplier: 'شركة المستلزمات الرياضية',
        lastRestock: '2024-02-15'
      },
      {
        id: 'INV-013',
        name: 'كرة قدم',
        nameAr: 'كرة قدم',
        category: 'equipment',
        quantity: 20,
        minStock: 15,
        unitPrice: 12000,
        location: 'غرفة المعدات الرياضية',
        supplier: 'شركة المستلزمات الرياضية',
        lastRestock: '2024-02-15'
      },
      {
        id: 'INV-014',
        name: 'ورق طابعة',
        nameAr: 'ورق طابعة',
        category: 'supplies',
        quantity: 3,
        minStock: 20,
        unitPrice: 25000,
        location: 'المكتب',
        supplier: 'شركة اللوازم المكتبية',
        lastRestock: '2023-11-20'
      },
      {
        id: 'INV-015',
        name: 'كتاب التاريخ للصف التاسع',
        nameAr: 'كتاب التاريخ الصف التاسع',
        category: 'books',
        quantity: 42,
        minStock: 45,
        unitPrice: 13000,
        location: 'المكتبة - رف أ',
        supplier: 'دار النشر التعليمية',
        lastRestock: '2024-09-01'
      },
      {
        id: 'INV-016',
        name: 'طقم أدوات الفن',
        nameAr: 'طقم أدوات الفن',
        category: 'supplies',
        quantity: 18,
        minStock: 15,
        unitPrice: 35000,
        location: 'غرفة الفنون',
        supplier: 'شركة اللوازم الفنية',
        lastRestock: '2024-01-25'
      },
      {
        id: 'INV-017',
        name: 'فأرة حاسوب',
        nameAr: 'فأرة حاسوب',
        category: 'tools',
        quantity: 40,
        minStock: 30,
        unitPrice: 8000,
        location: 'مختبر الحاسوب',
        supplier: 'شركة المعدات التقنية',
        lastRestock: '2024-01-30'
      },
      {
        id: 'INV-018',
        name: 'لوحة مفاتيح',
        nameAr: 'لوحة مفاتيح',
        category: 'tools',
        quantity: 35,
        minStock: 30,
        unitPrice: 12000,
        location: 'مختبر الحاسوب',
        supplier: 'شركة المعدات التقنية',
        lastRestock: '2024-01-30'
      },
      {
        id: 'INV-019',
        name: 'طقم الإسعافات الأولية',
        nameAr: 'طقم الإسعافات الأولية',
        category: 'supplies',
        quantity: 8,
        minStock: 5,
        unitPrice: 25000,
        location: 'مكتب الممرضة',
        supplier: 'شركة المستلزمات الطبية',
        lastRestock: '2024-01-01'
      },
      {
        id: 'INV-020',
        name: 'كتاب القرآن الكريم',
        nameAr: 'كتاب القرآن الكريم',
        category: 'books',
        quantity: 60,
        minStock: 40,
        unitPrice: 5000,
        location: 'المكتبة - رف د',
        supplier: 'دار الكتب الإسلامية',
        lastRestock: '2024-09-01'
      }
    ];
  },

  getStats() {
    const total = this._list.length;
    const lowStock = this._list.filter(item => item.quantity > 0 && item.quantity <= item.minStock).length;
    const outOfStock = this._list.filter(item => item.quantity === 0).length;
    const totalValue = this._list.reduce((sum, item) => sum + (item.quantity * item.unitPrice), 0);
    return { total, lowStock, outOfStock, totalValue };
  },

  getStockStatus(item) {
    if (item.quantity === 0) return 'out';
    if (item.quantity <= item.minStock) return 'low';
    return 'normal';
  }
};
