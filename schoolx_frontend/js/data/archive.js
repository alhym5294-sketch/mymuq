/* بيانات الأرشيف — المستندات والسجلات الوظيفية والوسائط */
const ArchiveData = {
  _list: [],

  init() {
    const stored = Utils.storage.get('archive_data');
    if (stored && stored.length) {
      this._list = stored;
    } else {
      this._list = this._generateMockData();
      Utils.storage.set('archive_data', this._list);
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
      id: 'ARC-' + Date.now().toString(36).toUpperCase(),
      createdAt: new Date().toISOString(),
      ...item
    };
    this._list.unshift(newItem);
    Utils.storage.set('archive_data', this._list);
    return newItem;
  },

  update(id, updates) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list[idx] = { ...this._list[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set('archive_data', this._list);
      return this._list[idx];
    }
    return null;
  },

  delete(id) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list.splice(idx, 1);
      Utils.storage.set('archive_data', this._list);
      return true;
    }
    return false;
  },

  _generateMockData() {
    return [
      {
        id: 'ARC-001',
        fileName: 'التقرير_السنوي_للمدرسة_2024.pdf',
        category: 'documents',
        fileType: 'pdf',
        fileSize: '2.5 ميغابايت',
        uploadedBy: 'أحمد حسن',
        uploadDate: '2024-01-15',
        year: '2024',
        description: 'التقرير السنوي للمدرسة للعام الدراسي 2023-2024'
      },
      {
        id: 'ARC-002',
        fileName: 'عقد_التوظيف_سارة_محمد.pdf',
        category: 'employment',
        fileType: 'pdf',
        fileSize: '450 كيلوبايت',
        uploadedBy: 'أحمد حسن',
        uploadDate: '2024-02-10',
        year: '2024',
        description: 'عقد توظيف سارة محمد - مدرسة الرياضيات'
      },
      {
        id: 'ARC-003',
        fileName: 'فيديو_اليوم_الرياضي_2024.mp4',
        category: 'videos',
        fileType: 'mp4',
        fileSize: '156 ميغابايت',
        uploadedBy: 'علي كاظم',
        uploadDate: '2024-03-20',
        year: '2024',
        description: 'تسجيل مصوّر لفعالية اليوم الرياضي السنوي'
      },
      {
        id: 'ARC-004',
        fileName: 'صور_حفل_التخرج.zip',
        category: 'images',
        fileType: 'zip',
        fileSize: '45 ميغابايت',
        uploadedBy: 'فاطمة الزهراء',
        uploadDate: '2024-06-15',
        year: '2024',
        description: 'صور من حفل التخرج لعام 2024'
      },
      {
        id: 'ARC-005',
        fileName: 'محضر_اجتماع_الملاك_التدريسي_كانون_الثاني.pdf',
        category: 'documents',
        fileType: 'pdf',
        fileSize: '320 كيلوبايت',
        uploadedBy: 'أحمد حسن',
        uploadDate: '2024-01-05',
        year: '2024',
        description: 'محضر اجتماع الملاك التدريسي لشهر كانون الثاني'
      },
      {
        id: 'ARC-006',
        fileName: 'سيرة_الذات_عمر_خالد.pdf',
        category: 'employment',
        fileType: 'pdf',
        fileSize: '890 كيلوبايت',
        uploadedBy: 'أحمد حسن',
        uploadDate: '2023-09-12',
        year: '2023',
        description: 'السيرة الذاتية والمؤهلات لعمر خالد - مدرس الفيزياء'
      },
      {
        id: 'ARC-007',
        fileName: 'صور_معرض_العلوم.zip',
        category: 'images',
        fileType: 'zip',
        fileSize: '32 ميغابايت',
        uploadedBy: 'ليلى حسن',
        uploadDate: '2023-11-25',
        year: '2023',
        description: 'صور من معرض العلوم السنوي'
      },
      {
        id: 'ARC-008',
        fileName: 'تسجيل_اجتماع_مجلس_الأباء_والمعلمين.mp4',
        category: 'videos',
        fileType: 'mp4',
        fileSize: '89 ميغابايت',
        uploadedBy: 'علي كاظم',
        uploadDate: '2023-10-10',
        year: '2023',
        description: 'تسجيل جلسة اجتماع مجلس الآباء والمعلمين'
      },
      {
        id: 'ARC-009',
        fileName: 'البيان_المالي_الربع_ثاني_2024.xlsx',
        category: 'documents',
        fileType: 'xlsx',
        fileSize: '1.2 ميغابايت',
        uploadedBy: 'حسن مهدي',
        uploadDate: '2024-07-01',
        year: '2024',
        description: 'البيان المالي الربعي للربع الثاني من عام 2024'
      },
      {
        id: 'ARC-010',
        fileName: 'دليل_استقبال_المدرسين_الجدد.pdf',
        category: 'employment',
        fileType: 'pdf',
        fileSize: '3.4 ميغابايت',
        uploadedBy: 'أحمد حسن',
        uploadDate: '2024-08-15',
        year: '2024',
        description: 'دليل التهيئة للملاك التدريسي الجديد'
      },
      {
        id: 'ARC-011',
        fileName: 'صور_معرض_الفن_الطلابي.zip',
        category: 'images',
        fileType: 'zip',
        fileSize: '28 ميغابايت',
        uploadedBy: 'فاطمة الزهراء',
        uploadDate: '2024-05-20',
        year: '2024',
        description: 'صور من معرض الفن الطلابي'
      },
      {
        id: 'ARC-012',
        fileName: 'تسجيل_المسرحية_المدرسية.mp4',
        category: 'videos',
        fileType: 'mp4',
        fileSize: '210 ميغابايت',
        uploadedBy: 'علي كاظم',
        uploadDate: '2024-04-18',
        year: '2024',
        description: 'تسجيل مصوّر للعرض المسرحي المدرسي السنوي'
      }
    ];
  },

  getStats() {
    return {
      total: this._list.length,
      documents: this._list.filter(item => item.category === 'documents').length,
      employment: this._list.filter(item => item.category === 'employment').length,
      media: this._list.filter(item => item.category === 'images' || item.category === 'videos').length,
      storage: this._calculateStorage()
    };
  },

  _calculateStorage() {
    const sizes = this._list.map(item => {
      const match = item.fileSize.match(/([\d.,]+)\s*(كيلوبايت|ميغابايت|غيغابايت)/);
      if (match) {
        const value = parseFloat(match[1].replace(',', '.'));
        if (match[2] === 'كيلوبايت') return value / 1024;
        if (match[2] === 'ميغابايت') return value;
        return value * 1024;
      }
      return 0;
    });
    const totalInMB = sizes.reduce((sum, size) => sum + size, 0);
    return totalInMB.toFixed(1);
  }
};
