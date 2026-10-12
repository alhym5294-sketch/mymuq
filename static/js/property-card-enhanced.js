/**
 * Enhanced Property Card Interactions
 * تحسينات تفاعلية لبطاقات العقارات
 */

class PropertyCardEnhancer {
  constructor() {
    this.cards = document.querySelectorAll('.property-card.enhanced-card');
    this.init();
  }

  init() {
    this.setupImageLoading();
    this.setupQuickView();
    this.setupFavoriteToggle();
    this.setupCompareToggle();
    this.setupCardHover();
    this.setupLazyLoading();
  }

  // Image Loading with Placeholder
  setupImageLoading() {
    this.cards.forEach(card => {
      const img = card.querySelector('.property-card-image img');
      if (img) {
        if (img.complete) {
          img.classList.add('loaded');
        } else {
          img.addEventListener('load', () => {
            img.classList.add('loaded');
          });
        }
      }
    });
  }

  // Quick View Modal
  setupQuickView() {
    const quickViewBtns = document.querySelectorAll('.btn-quick-view');
    
    quickViewBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        
        const propertyId = btn.dataset.propertyId;
        this.showQuickView(propertyId);
      });
    });
  }

  showQuickView(propertyId) {
    // Create modal
    const modal = document.createElement('div');
    modal.className = 'quick-view-modal';
    modal.innerHTML = `
      <div class="modal-backdrop"></div>
      <div class="modal-content">
        <button class="modal-close">&times;</button>
        <div class="modal-body">
          <div class="loading-spinner">
            <div class="spinner"></div>
            <p>جاري التحميل...</p>
          </div>
        </div>
      </div>
    `;

    document.body.appendChild(modal);

    // Load property data
    fetch(`/api/property/${propertyId}/quick-view/`)
      .then(response => response.json())
      .then(data => {
        if (data.success) {
          this.renderQuickViewContent(modal, data.property);
        } else {
          this.showError(modal, data.error || 'حدث خطأ أثناء التحميل');
        }
      })
      .catch(error => {
        this.showError(modal, 'حدث خطأ في الاتصال');
      });

    // Close modal
    const closeBtn = modal.querySelector('.modal-close');
    const backdrop = modal.querySelector('.modal-backdrop');

    const closeModal = () => {
      modal.classList.add('closing');
      setTimeout(() => modal.remove(), 300);
    };

    closeBtn.addEventListener('click', closeModal);
    backdrop.addEventListener('click', closeModal);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeModal();
    });
  }

  renderQuickViewContent(modal, property) {
    const modalBody = modal.querySelector('.modal-body');
    modalBody.innerHTML = `
      <div class="quick-view-content">
        <div class="quick-view-images">
          ${property.images.length > 0 ? `
            <img src="${property.images[0].url}" alt="${property.title}" class="main-image">
            ${property.images.length > 1 ? `
              <div class="image-thumbnails">
                ${property.images.slice(1, 4).map(img => `
                  <img src="${img.url}" alt="${property.title}" class="thumbnail">
                `).join('')}
              </div>
            ` : ''}
          ` : `
            <div class="no-images">
              <span>🏠</span>
              <p>لا توجد صور</p>
            </div>
          `}
        </div>
        <div class="quick-view-details">
          <h2>${property.title}</h2>
          <div class="quick-view-location">
            <span>📍</span>
            <span>${property.location}</span>
          </div>
          <div class="quick-view-price">
            <span class="price-value">${property.price_formatted}</span>
            <span class="price-currency">د.ع</span>
          </div>
          <div class="quick-view-meta">
            <div class="meta-item">
              <span>📐</span>
              <span>${property.area} م²</span>
            </div>
            ${property.bedrooms ? `
              <div class="meta-item">
                <span>🛏</span>
                <span>${property.bedrooms} غرفة</span>
              </div>
            ` : ''}
            ${property.bathrooms ? `
              <div class="meta-item">
                <span>🚿</span>
                <span>${property.bathrooms} حمام</span>
              </div>
            ` : ''}
          </div>
          <div class="quick-view-description">
            <p>${property.description.substring(0, 200)}...</p>
          </div>
          <div class="quick-view-actions">
            <a href="${property.url}" class="btn btn-primary">عرض التفاصيل</a>
            <button class="btn btn-secondary btn-favorite" data-property-id="${property.id}">
              <span>❤️</span>
              <span>مفضلة</span>
            </button>
          </div>
        </div>
      </div>
    `;
  }

  showError(modal, message) {
    const modalBody = modal.querySelector('.modal-body');
    modalBody.innerHTML = `
      <div class="error-message">
        <span>❌</span>
        <p>${message}</p>
      </div>
    `;
  }

  // Favorite Toggle
  setupFavoriteToggle() {
    const favoriteBtns = document.querySelectorAll('.btn-favorite');
    
    favoriteBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        
        const propertyId = btn.dataset.favId;
        const isActive = btn.classList.contains('active');
        
        if (isActive) {
          this.removeFromFavorites(propertyId, btn);
        } else {
          this.addToFavorites(propertyId, btn);
        }
      });
    });
  }

  addToFavorites(propertyId, btn) {
    const propertyData = {
      id: btn.dataset.favId,
      url: btn.dataset.favUrl,
      title: btn.dataset.favTitle
    };

    // Get existing favorites
    let favorites = JSON.parse(localStorage.getItem('favorites') || '[]');
    
    // Check if already exists
    if (!favorites.find(f => f.id === propertyId)) {
      favorites.push(propertyData);
      localStorage.setItem('favorites', JSON.stringify(favorites));
      
      btn.classList.add('active');
      this.showToast('تمت الإضافة إلى المفضلة', 'success');
    }
  }

  removeFromFavorites(propertyId, btn) {
    let favorites = JSON.parse(localStorage.getItem('favorites') || '[]');
    favorites = favorites.filter(f => f.id !== propertyId);
    localStorage.setItem('favorites', JSON.stringify(favorites));
    
    btn.classList.remove('active');
    this.showToast('تمت الإزالة من المفضلة', 'info');
  }

  // Compare Toggle
  setupCompareToggle() {
    const compareBtns = document.querySelectorAll('.btn-compare-add');
    
    compareBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        
        const propertyData = {
          id: btn.dataset.compareId,
          url: btn.dataset.compareUrl,
          title: btn.dataset.compareTitle,
          price: btn.dataset.comparePrice,
          area: btn.dataset.compareArea,
          city: btn.dataset.compareCity,
          type: btn.dataset.compareType
        };

        this.addToCompare(propertyData, btn);
      });
    });
  }

  addToCompare(propertyData, btn) {
    let compareList = JSON.parse(localStorage.getItem('compareList') || '[]');
    
    if (compareList.length >= 4) {
      this.showToast('يمكنك مقارنة 4 عقارات كحد أقصى', 'warning');
      return;
    }
    
    if (!compareList.find(p => p.id === propertyData.id)) {
      compareList.push(propertyData);
      localStorage.setItem('compareList', JSON.stringify(compareList));
      
      btn.classList.add('active');
      this.showToast('تمت الإضافة للمقارنة', 'success');
      this.updateCompareCount();
    }
  }

  updateCompareCount() {
    const compareList = JSON.parse(localStorage.getItem('compareList') || '[]');
    const countBadge = document.querySelector('.compare-count-badge');
    
    if (countBadge) {
      countBadge.textContent = compareList.length;
      countBadge.style.display = compareList.length > 0 ? 'flex' : 'none';
    }
  }

  // Card Hover Effects
  setupCardHover() {
    this.cards.forEach(card => {
      card.addEventListener('mouseenter', () => {
        card.classList.add('hovered');
      });
      
      card.addEventListener('mouseleave', () => {
        card.classList.remove('hovered');
      });
    });
  }

  // Lazy Loading for Images
  setupLazyLoading() {
    if ('IntersectionObserver' in window) {
      const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            const img = entry.target;
            const src = img.dataset.src;
            
            if (src) {
              img.src = src;
              img.classList.add('loaded');
              observer.unobserve(img);
            }
          }
        });
      });

      document.querySelectorAll('img[data-src]').forEach(img => {
        imageObserver.observe(img);
      });
    }
  }

  // Toast Notification
  showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
      <span class="toast-icon">${this.getToastIcon(type)}</span>
      <span class="toast-message">${message}</span>
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
      toast.classList.add('show');
    }, 10);
    
    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  getToastIcon(type) {
    const icons = {
      success: '✅',
      error: '❌',
      warning: '⚠️',
      info: 'ℹ️'
    };
    return icons[type] || 'ℹ️';
  }
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  window.propertyCardEnhancer = new PropertyCardEnhancer();
});

// Quick View Modal Styles
const quickViewStyles = `
.quick-view-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.modal-backdrop {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(5px);
}

.modal-content {
  position: relative;
  background: var(--card-bg);
  border-radius: 16px;
  max-width: 900px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: modalSlideIn 0.3s ease;
}

@keyframes modalSlideIn {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.modal-close {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 40px;
  height: 40px;
  border: none;
  background: rgba(255, 255, 255, 0.1);
  color: white;
  font-size: 24px;
  cursor: pointer;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
  z-index: 10;
}

.modal-close:hover {
  background: rgba(255, 255, 255, 0.2);
  transform: rotate(90deg);
}

.modal-body {
  padding: 0;
  max-height: 90vh;
  overflow-y: auto;
}

.loading-spinner {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px;
  gap: 16px;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.quick-view-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0;
}

.quick-view-images {
  background: var(--bg-alt);
  padding: 20px;
}

.main-image {
  width: 100%;
  height: 300px;
  object-fit: cover;
  border-radius: 12px;
  margin-bottom: 12px;
}

.image-thumbnails {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.thumbnail {
  width: 100%;
  height: 80px;
  object-fit: cover;
  border-radius: 8px;
  cursor: pointer;
  transition: transform 0.3s ease;
}

.thumbnail:hover {
  transform: scale(1.05);
}

.quick-view-details {
  padding: 30px;
}

.quick-view-details h2 {
  font-size: 1.5rem;
  font-weight: 700;
  margin: 0 0 12px 0;
  color: var(--text);
}

.quick-view-location {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-muted);
  margin-bottom: 16px;
}

.quick-view-price {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 20px;
}

.quick-view-price .price-value {
  font-size: 2rem;
  font-weight: 800;
  color: var(--primary);
}

.quick-view-meta {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border);
}

.quick-view-description {
  color: var(--text-muted);
  margin-bottom: 24px;
  line-height: 1.6;
}

.quick-view-actions {
  display: flex;
  gap: 12px;
}

.toast {
  position: fixed;
  bottom: 30px;
  right: 30px;
  padding: 16px 24px;
  border-radius: 12px;
  background: var(--card-bg);
  color: var(--text);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
  display: flex;
  align-items: center;
  gap: 12px;
  font-weight: 500;
  transform: translateX(100%);
  opacity: 0;
  transition: all 0.3s ease;
  z-index: 10000;
}

.toast.show {
  transform: translateX(0);
  opacity: 1;
}

.toast-success {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  color: white;
}

.toast-error {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
  color: white;
}

.toast-warning {
  background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
  color: white;
}

.toast-info {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
}

@media (max-width: 768px) {
  .quick-view-content {
    grid-template-columns: 1fr;
  }
  
  .quick-view-details {
    padding: 20px;
  }
  
  .modal-content {
    max-height: 95vh;
  }
}
`;

// Inject styles
const styleSheet = document.createElement('style');
styleSheet.textContent = quickViewStyles;
document.head.appendChild(styleSheet);
