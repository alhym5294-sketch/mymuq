window.RatingsSystem = (function(){
  const addRating = (rating) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    
    const existing = ratings.find(r => 
      r.requestId === rating.requestId && 
      r.patientId === rating.patientId
    );
    
    if (existing) {
      return updateRating(existing.id, rating);
    }
    
    const newRating = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      requestId: rating.requestId,
      patientId: rating.patientId,
      staffPin: rating.staffPin,
      stars: Math.min(5, Math.max(1, Number(rating.stars) || 1)),
      comment: rating.comment || '',
      categories: rating.categories || {},
      timestamp: Date.now(),
      verified: false
    };
    
    ratings.push(newRating);
    localStorage.setItem('ratings', JSON.stringify(ratings));
    
    return newRating;
  };
  
  const updateRating = (ratingId, updates) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    const index = ratings.findIndex(r => r.id === ratingId);
    
    if (index === -1) return null;
    
    ratings[index] = {
      ...ratings[index],
      ...updates,
      updatedAt: Date.now()
    };
    
    localStorage.setItem('ratings', JSON.stringify(ratings));
    return ratings[index];
  };
  
  const deleteRating = (ratingId) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    const filtered = ratings.filter(r => r.id !== ratingId);
    localStorage.setItem('ratings', JSON.stringify(filtered));
  };
  
  const getStaffRatings = (staffPin) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    return ratings.filter(r => r.staffPin === staffPin);
  };
  
  const getPatientRatings = (patientId) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    return ratings.filter(r => r.patientId === patientId);
  };
  
  const getRequestRating = (requestId) => {
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    return ratings.find(r => r.requestId === requestId) || null;
  };
  
  const calculateAverageRating = (staffPin) => {
    const ratings = getStaffRatings(staffPin);
    if (!ratings.length) return null;
    
    return ratings.reduce((sum, r) => sum + r.stars, 0) / ratings.length;
  };
  
  const calculateRatingDistribution = (staffPin) => {
    const ratings = getStaffRatings(staffPin);
    const distribution = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
    
    ratings.forEach(r => {
      distribution[r.stars] = (distribution[r.stars] || 0) + 1;
    });
    
    return distribution;
  };
  
  const calculateCategoryRatings = (staffPin) => {
    const ratings = getStaffRatings(staffPin);
    const categoryTotals = {};
    const categoryCounts = {};
    
    ratings.forEach(r => {
      if (r.categories) {
        Object.entries(r.categories).forEach(([category, value]) => {
          categoryTotals[category] = (categoryTotals[category] || 0) + value;
          categoryCounts[category] = (categoryCounts[category] || 0) + 1;
        });
      }
    });
    
    const averages = {};
    Object.keys(categoryTotals).forEach(category => {
      averages[category] = categoryTotals[category] / categoryCounts[category];
    });
    
    return averages;
  };
  
  const getTopRatedStaff = (union, limit = 10) => {
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    
    const filtered = union ? staff.filter(s => s.union === union) : staff;
    
    const staffWithRatings = filtered.map(s => {
      const staffRatings = ratings.filter(r => r.staffPin === s.pin);
      const avgRating = staffRatings.length 
        ? staffRatings.reduce((sum, r) => sum + r.stars, 0) / staffRatings.length 
        : null;
      
      return {
        ...s,
        averageRating: avgRating,
        ratingCount: staffRatings.length
      };
    });
    
    return staffWithRatings
      .filter(s => s.averageRating !== null)
      .sort((a, b) => b.averageRating - a.averageRating || b.ratingCount - a.ratingCount)
      .slice(0, limit);
  };
  
  const renderRatingForm = (container, onSubmit) => {
    container.innerHTML = `
      <div class="rating-form">
        <div class="rating-stars" data-rating="0">
          <span class="star" data-value="1">★</span>
          <span class="star" data-value="2">★</span>
          <span class="star" data-value="3">★</span>
          <span class="star" data-value="4">★</span>
          <span class="star" data-value="5">★</span>
        </div>
        <div class="rating-categories">
          <div class="category-item">
            <label>الاحترافية</label>
            <select class="category-select" data-category="professionalism">
              <option value="5">ممتاز</option>
              <option value="4">جيد جداً</option>
              <option value="3">جيد</option>
              <option value="2">مقبول</option>
              <option value="1">ضعيف</option>
            </select>
          </div>
          <div class="category-item">
            <label>التواصل</label>
            <select class="category-select" data-category="communication">
              <option value="5">ممتاز</option>
              <option value="4">جيد جداً</option>
              <option value="3">جيد</option>
              <option value="2">مقبول</option>
              <option value="1">ضعيف</option>
            </select>
          </div>
          <div class="category-item">
            <label>النظافة</label>
            <select class="category-select" data-category="cleanliness">
              <option value="5">ممتاز</option>
              <option value="4">جيد جداً</option>
              <option value="3">جيد</option>
              <option value="2">مقبول</option>
              <option value="1">ضعيف</option>
            </select>
          </div>
        </div>
        <textarea class="rating-comment" placeholder="أضف تعليقك (اختياري)"></textarea>
        <button class="submit-rating btn primary">إرسال التقييم</button>
      </div>
    `;
    
    const starsContainer = container.querySelector('.rating-stars');
    const stars = container.querySelectorAll('.star');
    let selectedRating = 0;
    
    stars.forEach(star => {
      star.addEventListener('mouseenter', () => {
        const value = parseInt(star.dataset.value);
        stars.forEach(s => {
          const sValue = parseInt(s.dataset.value);
          s.style.color = sValue <= value ? '#f59e0b' : '#e5e7eb';
        });
      });
      
      star.addEventListener('mouseleave', () => {
        stars.forEach(s => {
          const sValue = parseInt(s.dataset.value);
          s.style.color = sValue <= selectedRating ? '#f59e0b' : '#e5e7eb';
        });
      });
      
      star.addEventListener('click', () => {
        selectedRating = parseInt(star.dataset.value);
        starsContainer.dataset.rating = selectedRating;
        stars.forEach(s => {
          const sValue = parseInt(s.dataset.value);
          s.style.color = sValue <= selectedRating ? '#f59e0b' : '#e5e7eb';
        });
      });
    });
    
    container.querySelector('.submit-rating').addEventListener('click', () => {
      const categories = {};
      container.querySelectorAll('.category-select').forEach(select => {
        categories[select.dataset.category] = parseInt(select.value);
      });
      
      const comment = container.querySelector('.rating-comment').value;
      
      onSubmit({
        stars: selectedRating,
        categories,
        comment
      });
    });
  };
  
  const renderRatingDisplay = (container, staffPin) => {
    container.innerHTML = '';
    
    const avgRating = calculateAverageRating(staffPin);
    const distribution = calculateRatingDistribution(staffPin);
    const ratings = getStaffRatings(staffPin);
    
    if (!avgRating) {
      container.innerHTML = '<div class="no-ratings">لا توجد تقييمات بعد</div>';
      return;
    }
    
    const display = document.createElement('div');
    display.className = 'rating-display';
    
    display.innerHTML = `
      <div class="rating-overview">
        <div class="rating-average">${avgRating.toFixed(1)}</div>
        <div class="rating-stars-display">
          ${'★'.repeat(Math.round(avgRating))}${'☆'.repeat(5 - Math.round(avgRating))}
        </div>
        <div class="rating-count">${ratings.length} تقييم</div>
      </div>
      <div class="rating-distribution">
        ${[5, 4, 3, 2, 1].map(star => `
          <div class="distribution-row">
            <div class="star-label">${star} ★</div>
            <div class="distribution-bar">
              <div class="bar-fill" style="width: ${(distribution[star] / ratings.length) * 100}%"></div>
            </div>
            <div class="count-label">${distribution[star]}</div>
          </div>
        `).join('')}
      </div>
    `;
    
    container.appendChild(display);
  };
  
  const renderRecentReviews = (container, staffPin, limit = 5) => {
    container.innerHTML = '';
    
    const ratings = getStaffRatings(staffPin)
      .sort((a, b) => b.timestamp - a.timestamp)
      .slice(0, limit);
    
    if (ratings.length === 0) {
      container.innerHTML = '<div class="no-reviews">لا توجد مراجعات</div>';
      return;
    }
    
    ratings.forEach(rating => {
      const review = document.createElement('div');
      review.className = 'review-card';
      
      const date = new Date(rating.timestamp).toLocaleDateString('ar-IQ', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
      
      review.innerHTML = `
        <div class="review-header">
          <div class="review-stars">${'★'.repeat(rating.stars)}${'☆'.repeat(5 - rating.stars)}</div>
          <div class="review-date">${date}</div>
        </div>
        ${rating.comment ? `<div class="review-comment">${rating.comment}</div>` : ''}
      `;
      
      container.appendChild(review);
    });
  };
  
  return {
    add: addRating,
    update: updateRating,
    delete: deleteRating,
    getStaffRatings,
    getPatientRatings,
    getRequestRating,
    calculateAverage: calculateAverageRating,
    calculateDistribution: calculateRatingDistribution,
    calculateCategoryRatings,
    getTopRated: getTopRatedStaff,
    renderForm: renderRatingForm,
    renderDisplay: renderRatingDisplay,
    renderReviews: renderRecentReviews
  };
})();
