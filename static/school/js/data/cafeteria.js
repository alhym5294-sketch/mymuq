/* بيانات المقصف — الوجبات والتغذية والحميات الخاصة */
const CafeteriaData = {
  _list: [],

  init() {
    const stored = Utils.storage.get('cafeteria_data');
    if (stored && stored.length) {
      this._list = stored;
    } else {
      this._list = this._generateMockData();
      Utils.storage.set('cafeteria_data', this._list);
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
      id: 'MEAL-' + Date.now().toString(36).toUpperCase(),
      createdAt: new Date().toISOString(),
      ...item
    };
    this._list.unshift(newItem);
    Utils.storage.set('cafeteria_data', this._list);
    return newItem;
  },

  update(id, updates) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list[idx] = { ...this._list[idx], ...updates, updatedAt: new Date().toISOString() };
      Utils.storage.set('cafeteria_data', this._list);
      return this._list[idx];
    }
    return null;
  },

  delete(id) {
    const idx = this._list.findIndex(item => item.id === id);
    if (idx !== -1) {
      this._list.splice(idx, 1);
      Utils.storage.set('cafeteria_data', this._list);
      return true;
    }
    return false;
  },

  _generateMockData() {
    return [
      {
        id: 'MEAL-001',
        name: 'دجاج مشوي مع أرز',
        nameAr: 'دجاج مشوي مع أرز',
        category: 'lunch',
        calories: 450,
        protein: 35,
        carbs: 45,
        fat: 12,
        specialDiet: 'halal',
        status: 'active',
        description: 'صدر دجاج مشوي مع أرز بسمتي وخضار',
        allergens: ['gluten'],
        ingredients: ['دجاج', 'أرز', 'خضار', 'زيت زيتون']
      },
      {
        id: 'MEAL-002',
        name: 'خضار مقلي',
        nameAr: 'خضار مقلي',
        category: 'lunch',
        calories: 280,
        protein: 12,
        carbs: 35,
        fat: 10,
        specialDiet: 'vegetarian',
        status: 'active',
        description: 'خضار مشكّلة مع التوفو وصلصة الصويا',
        allergens: ['soy'],
        ingredients: ['بروكلي', 'جزر', 'توفو', 'صلصة الصويا']
      },
      {
        id: 'MEAL-003',
        name: 'سلطة فواكه طازجة',
        nameAr: 'سلطة فواكه طازجة',
        category: 'snack',
        calories: 150,
        protein: 2,
        carbs: 35,
        fat: 0,
        specialDiet: 'vegan',
        status: 'active',
        description: 'فواكه طازجة موسمية',
        allergens: [],
        ingredients: ['تفاح', 'موز', 'برتقال', 'عنب']
      },
      {
        id: 'MEAL-004',
        name: 'سمك وخضار',
        nameAr: 'سمك وخضار',
        category: 'lunch',
        calories: 380,
        protein: 30,
        carbs: 20,
        fat: 18,
        specialDiet: 'halal',
        status: 'active',
        description: 'سمك مشوي مع خضار مطهو على البخار',
        allergens: ['fish'],
        ingredients: ['سمك', 'بروكلي', 'جزر', 'ليمون']
      },
      {
        id: 'MEAL-005',
        name: 'شوفان مع فواكه',
        nameAr: 'شوفان مع فواكه',
        category: 'breakfast',
        calories: 250,
        protein: 8,
        carbs: 45,
        fat: 5,
        specialDiet: 'vegetarian',
        status: 'active',
        description: 'شوفان مع التوت الطازج والعسل',
        allergens: ['gluten'],
        ingredients: ['شوفان', 'توت', 'عسل', 'حليب']
      },
      {
        id: 'MEAL-006',
        name: 'معكرونة خالية من الغلوتين',
        nameAr: 'معكرونة خالية من الغلوتين',
        category: 'lunch',
        calories: 320,
        protein: 12,
        carbs: 50,
        fat: 8,
        specialDiet: 'gluten-free',
        status: 'active',
        description: 'معكرونة خالية من الغلوتين مع صلصة الطماطم',
        allergens: [],
        ingredients: ['معكرونة أرز', 'صلصة طماطم', 'أعشاب', 'زيت زيتون']
      },
      {
        id: 'MEAL-007',
        name: 'كباب لحم',
        nameAr: 'كباب لحم',
        category: 'lunch',
        calories: 420,
        protein: 38,
        carbs: 15,
        fat: 22,
        specialDiet: 'halal',
        status: 'active',
        description: 'كباب لحم بقري مشوي مع سلطة',
        allergens: [],
        ingredients: ['لحم بقري', 'بصل', 'بهارات', 'سلطة']
      },
      {
        id: 'MEAL-008',
        name: 'زبادي بالفواكه',
        nameAr: 'زبادي بالفواكه',
        category: 'breakfast',
        calories: 180,
        protein: 10,
        carbs: 25,
        fat: 4,
        specialDiet: 'vegetarian',
        status: 'active',
        description: 'زبادي يوناني مع الجرانولا والفواكه',
        allergens: ['dairy'],
        ingredients: ['زبادي', 'جرانولا', 'توت', 'عسل']
      },
      {
        id: 'MEAL-009',
        name: 'شوربة عدس',
        nameAr: 'شوربة عدس',
        category: 'lunch',
        calories: 200,
        protein: 12,
        carbs: 30,
        fat: 3,
        specialDiet: 'vegan',
        status: 'active',
        description: 'شوربة عدس تقليدية مع الخبز',
        allergens: ['gluten'],
        ingredients: ['عدس', 'بصل', 'ثوم', 'خبز']
      },
      {
        id: 'MEAL-010',
        name: 'رول دجاج',
        nameAr: 'رول دجاج',
        category: 'lunch',
        calories: 380,
        protein: 28,
        carbs: 35,
        fat: 14,
        specialDiet: 'halal',
        status: 'active',
        description: 'رول دجاج مشوي مع الخضار',
        allergens: ['gluten', 'dairy'],
        ingredients: ['دجاج', 'خبز التورتيا', 'خضار', 'جبن']
      },
      {
        id: 'MEAL-011',
        name: 'سلطة مشكلة',
        nameAr: 'سلطة مشكلة',
        category: 'lunch',
        calories: 120,
        protein: 4,
        carbs: 15,
        fat: 6,
        specialDiet: 'vegan',
        status: 'active',
        description: 'سلطة طازجة مشكّلة بصلصة زيت الزيتون',
        allergens: [],
        ingredients: ['خس', 'طماطم', 'خيار', 'زيت زيتون']
      },
      {
        id: 'MEAL-012',
        name: 'أرز وفاصوليا',
        nameAr: 'أرز وفاصوليا',
        category: 'lunch',
        calories: 350,
        protein: 14,
        carbs: 60,
        fat: 5,
        specialDiet: 'vegan',
        status: 'active',
        description: 'أرز مع الفاصوليا السوداء والخضار',
        allergens: [],
        ingredients: ['أرز', 'فاصوليا سوداء', 'بصل', 'فلفل']
      }
    ];
  },

  getStats() {
    return {
      total: this._list.length,
      avgCalories: this._list.length ? Math.round(this._list.reduce((sum, item) => sum + (item.calories || 0), 0) / this._list.length) : 0,
      special: this._list.filter(item => item.specialDiet && item.specialDiet !== 'none').length,
      active: this._list.filter(item => item.status === 'active').length
    };
  },

  getNutritionSummary(mealId) {
    const meal = this.getById(mealId);
    if (!meal) return null;

    return {
      calories: meal.calories,
      protein: meal.protein,
      carbs: meal.carbs,
      fat: meal.fat,
      fiber: meal.fiber || 0,
      sugar: meal.sugar || 0,
      sodium: meal.sodium || 0
    };
  },

  getBySpecialDiet(diet) {
    if (!diet || diet === 'all') return this._list;
    return this._list.filter(item => item.specialDiet === diet);
  },

  getByCategory(category) {
    if (!category || category === 'all') return this._list;
    return this._list.filter(item => item.category === category);
  }
};
