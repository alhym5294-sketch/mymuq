window.NutritionSystem = (function(){
  const STORAGE_KEY = 'nutrition';
  
  const getNutritionData = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : { plans: [], meals: [], foodDatabase: [], dailyLogs: [] };
  };
  
  const saveNutritionData = (data) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  };
  
  const createNutritionPlan = (plan) => {
    const data = getNutritionData();
    
    const newPlan = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: plan.patientId,
      patientName: plan.patientName || '',
      nutritionistId: plan.nutritionistId,
      nutritionistName: plan.nutritionistName || '',
      goal: plan.goal || 'maintain',
      targetCalories: plan.targetCalories || 2000,
      macroTargets: plan.macroTargets || {
        protein: 150,
        carbs: 250,
        fat: 65
      },
      restrictions: plan.restrictions || [],
      preferences: plan.preferences || [],
      allergies: plan.allergies || [],
      startDate: plan.startDate || new Date().toISOString().split('T')[0],
      endDate: plan.endDate || null,
      notes: plan.notes || '',
      status: 'active',
      createdAt: Date.now()
    };
    
    data.plans.push(newPlan);
    saveNutritionData(data);
    
    return newPlan;
  };
  
  const getPatientPlan = (patientId) => {
    const data = getNutritionData();
    return data.plans.find(p => p.patientId === patientId && p.status === 'active') || null;
  };
  
  const addFoodToDatabase = (food) => {
    const data = getNutritionData();
    
    const newFood = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      name: food.name,
      category: food.category || 'general',
      servingSize: food.servingSize || 100,
      servingUnit: food.servingUnit || 'g',
      calories: food.calories || 0,
      protein: food.protein || 0,
      carbs: food.carbs || 0,
      fat: food.fat || 0,
      fiber: food.fiber || 0,
      sugar: food.sugar || 0,
      sodium: food.sodium || 0,
      vitamins: food.vitamins || {},
      minerals: food.minerals || {},
      createdAt: Date.now()
    };
    
    data.foodDatabase.push(newFood);
    saveNutritionData(data);
    
    return newFood;
  };
  
  const searchFood = (query) => {
    const data = getNutritionData();
    const lowerQuery = query.toLowerCase();
    return data.foodDatabase.filter(f => 
      f.name.toLowerCase().includes(lowerQuery) ||
      f.category.toLowerCase().includes(lowerQuery)
    );
  };
  
  const createMeal = (meal) => {
    const data = getNutritionData();
    
    const newMeal = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: meal.patientId,
      planId: meal.planId,
      type: meal.type || 'breakfast',
      date: meal.date || new Date().toISOString().split('T')[0],
      foods: meal.foods || [],
      totalCalories: 0,
      totalProtein: 0,
      totalCarbs: 0,
      totalFat: 0,
      notes: meal.notes || '',
      createdAt: Date.now()
    };
    
    // Calculate totals
    newMeal.foods.forEach(food => {
      newMeal.totalCalories += food.calories || 0;
      newMeal.totalProtein += food.protein || 0;
      newMeal.totalCarbs += food.carbs || 0;
      newMeal.totalFat += food.fat || 0;
    });
    
    data.meals.push(newMeal);
    saveNutritionData(data);
    
    return newMeal;
  };
  
  const getDailyMeals = (patientId, date) => {
    const data = getNutritionData();
    return data.meals.filter(m => m.patientId === patientId && m.date === date);
  };
  
  const calculateDailyNutrition = (patientId, date) => {
    const meals = getDailyMeals(patientId, date);
    
    const totals = {
      calories: 0,
      protein: 0,
      carbs: 0,
      fat: 0,
      fiber: 0,
      sugar: 0
    };
    
    meals.forEach(meal => {
      totals.calories += meal.totalCalories;
      totals.protein += meal.totalProtein;
      totals.carbs += meal.totalCarbs;
      totals.fat += meal.totalFat;
    });
    
    return totals;
  };
  
  const logDailyIntake = (log) => {
    const data = getNutritionData();
    
    const newLog = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      patientId: log.patientId,
      date: log.date || new Date().toISOString().split('T')[0],
      waterIntake: log.waterIntake || 0,
      mood: log.mood || null,
      energyLevel: log.energyLevel || null,
      notes: log.notes || '',
      createdAt: Date.now()
    };
    
    data.dailyLogs.push(newLog);
    saveNutritionData(data);
    
    return newLog;
  };
  
  const getNutritionProgress = (patientId, startDate, endDate) => {
    const data = getNutritionData();
    const logs = data.dailyLogs.filter(l => 
      l.patientId === patientId &&
      (!startDate || l.date >= startDate) &&
      (!endDate || l.date <= endDate)
    );
    
    return logs.sort((a, b) => b.date - a.date);
  };
  
  const renderNutritionDashboard = (container, patientId, date) => {
    container.innerHTML = '';
    
    const plan = getPatientPlan(patientId);
    const dailyNutrition = calculateDailyNutrition(patientId, date);
    
    const dashboard = document.createElement('div');
    dashboard.className = 'nutrition-dashboard';
    
    if (plan) {
      const calorieProgress = (dailyNutrition.calories / plan.targetCalories) * 100;
      const proteinProgress = (dailyNutrition.protein / plan.macroTargets.protein) * 100;
      const carbsProgress = (dailyNutrition.carbs / plan.macroTargets.carbs) * 100;
      const fatProgress = (dailyNutrition.fat / plan.macroTargets.fat) * 100;
      
      dashboard.innerHTML = `
        <div class="nutrition-stats">
          <div class="nutri-card">
            <div class="nutri-value">${dailyNutrition.calories}</div>
            <div class="nutri-label">سعرات (هدف: ${plan.targetCalories})</div>
            <div class="nutri-progress">
              <div class="progress-bar" style="width: ${Math.min(calorieProgress, 100)}%"></div>
            </div>
          </div>
          <div class="nutri-card">
            <div class="nutri-value">${dailyNutrition.protein}g</div>
            <div class="nutri-label">بروتين (هدف: ${plan.macroTargets.protein}g)</div>
            <div class="nutri-progress">
              <div class="progress-bar protein" style="width: ${Math.min(proteinProgress, 100)}%"></div>
            </div>
          </div>
          <div class="nutri-card">
            <div class="nutri-value">${dailyNutrition.carbs}g</div>
            <div class="nutri-label">كربوهيدرات (هدف: ${plan.macroTargets.carbs}g)</div>
            <div class="nutri-progress">
              <div class="progress-bar carbs" style="width: ${Math.min(carbsProgress, 100)}%"></div>
            </div>
          </div>
          <div class="nutri-card">
            <div class="nutri-value">${dailyNutrition.fat}g</div>
            <div class="nutri-label">دهون (هدف: ${plan.macroTargets.fat}g)</div>
            <div class="nutri-progress">
              <div class="progress-bar fat" style="width: ${Math.min(fatProgress, 100)}%"></div>
            </div>
          </div>
        </div>
      `;
    } else {
      dashboard.innerHTML = '<div class="no-plan">لا توجد خطة غذائية</div>';
    }
    
    container.appendChild(dashboard);
  };
  
  return {
    createPlan,
    getPatientPlan,
    addFood,
    searchFood,
    createMeal,
    getDailyMeals,
    calculateDailyNutrition,
    logDailyIntake,
    getNutritionProgress,
    renderDashboard: renderNutritionDashboard
  };
})();
