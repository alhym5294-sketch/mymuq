/* ============================================
   PREMIUM PROPERTY DETAIL JAVASCRIPT
   World-class Real Estate Property Details
   ============================================ */

document.addEventListener('DOMContentLoaded', function() {
    initGallery();
    initModals();
    initMap();
    initForms();
});

// ========== GALLERY FUNCTIONALITY ==========
let currentImageIndex = 0;
let images = [];

function initGallery() {
    const mainImg = document.getElementById('premium-gallery-main-img');
    const thumbs = document.querySelectorAll('.premium-gallery-thumb');
    const prevBtn = document.querySelector('.premium-gallery-nav.prev');
    const nextBtn = document.querySelector('.premium-gallery-nav.next');
    
    if (!mainImg) return;
    
    // Collect all images
    thumbs.forEach((thumb, index) => {
        const img = thumb.querySelector('img');
        if (img) {
            images.push(img.src);
        }
        
        thumb.addEventListener('click', () => {
            currentImageIndex = index;
            updateMainImage();
        });
    });
    
    // Navigation
    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            currentImageIndex = (currentImageIndex - 1 + images.length) % images.length;
            updateMainImage();
        });
    }
    
    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            currentImageIndex = (currentImageIndex + 1) % images.length;
            updateMainImage();
        });
    }
    
    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') {
            currentImageIndex = (currentImageIndex - 1 + images.length) % images.length;
            updateMainImage();
        } else if (e.key === 'ArrowRight') {
            currentImageIndex = (currentImageIndex + 1) % images.length;
            updateMainImage();
        }
    });
    
    // Touch swipe support
    let touchStartX = 0;
    let touchEndX = 0;
    
    mainImg.addEventListener('touchstart', (e) => {
        touchStartX = e.changedTouches[0].screenX;
    });
    
    mainImg.addEventListener('touchend', (e) => {
        touchEndX = e.changedTouches[0].screenX;
        handleSwipe();
    });
    
    function handleSwipe() {
        const swipeThreshold = 50;
        const diff = touchStartX - touchEndX;
        
        if (Math.abs(diff) > swipeThreshold) {
            if (diff > 0) {
                // Swipe left - next image
                currentImageIndex = (currentImageIndex + 1) % images.length;
            } else {
                // Swipe right - previous image
                currentImageIndex = (currentImageIndex - 1 + images.length) % images.length;
            }
            updateMainImage();
        }
    }
}

function updateMainImage() {
    const mainImg = document.getElementById('premium-gallery-main-img');
    const thumbs = document.querySelectorAll('.premium-gallery-thumb');
    
    if (mainImg && images[currentImageIndex]) {
        mainImg.src = images[currentImageIndex];
        
        // Update active thumbnail
        thumbs.forEach((thumb, index) => {
            thumb.classList.toggle('active', index === currentImageIndex);
        });
    }
}

function toggleGalleryFullscreen() {
    const gallery = document.querySelector('.premium-gallery');
    if (gallery) {
        if (document.fullscreenElement) {
            document.exitFullscreen();
        } else {
            gallery.requestFullscreen();
        }
    }
}

function showAllImages() {
    // Implement fullscreen gallery view
    const modal = document.createElement('div');
    modal.className = 'premium-modal active';
    modal.innerHTML = `
        <div class="premium-modal-content" style="max-width: 90vw; max-height: 90vh;">
            <div class="premium-modal-header">
                <h3 class="premium-modal-title">جميع الصور</h3>
                <button type="button" class="premium-modal-close" onclick="this.closest('.premium-modal').remove()">×</button>
            </div>
            <div class="premium-modal-body" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px;">
                ${images.map((img, index) => `
                    <img src="${img}" alt="صورة ${index + 1}" style="width: 100%; height: 150px; object-fit: cover; border-radius: 8px; cursor: pointer;" onclick="window.open('${img}', '_blank')">
                `).join('')}
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

// ========== MODAL FUNCTIONALITY ==========
function initModals() {
    // Close modals on escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeAllModals();
        }
    });
    
    // Close modals on backdrop click
    document.querySelectorAll('.premium-modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.remove('active');
            }
        });
    });
}

function closeAllModals() {
    document.querySelectorAll('.premium-modal').forEach(modal => {
        modal.classList.remove('active');
    });
}

// Offer Modal
function toggleOfferModal(propertyId) {
    const modal = document.getElementById('premium-offer-modal');
    if (modal) {
        modal.classList.toggle('active');
    }
}

function closeOfferModal() {
    const modal = document.getElementById('premium-offer-modal');
    if (modal) {
        modal.classList.remove('active');
    }
}

function submitOffer() {
    const form = document.getElementById('premium-offer-form');
    if (form) {
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);
        
        // Send to API
        fetch('/api/offers/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                alert('تم إرسال العرض بنجاح!');
                closeOfferModal();
                form.reset();
            } else {
                alert('حدث خطأ: ' + (result.error || 'يرجى المحاولة مرة أخرى'));
            }
        })
        .catch(error => {
            alert('حدث خطأ في الاتصال');
            console.error(error);
        });
    }
}

// Appointment Modal
function toggleAppointmentModal(propertyId) {
    const modal = document.getElementById('premium-appointment-modal');
    if (modal) {
        modal.classList.toggle('active');
    }
}

function closeAppointmentModal() {
    const modal = document.getElementById('premium-appointment-modal');
    if (modal) {
        modal.classList.remove('active');
    }
}

function submitAppointment() {
    const form = document.getElementById('premium-appointment-form');
    if (form) {
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);
        
        // Send to API
        fetch('/api/appointments/create/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                alert('تم حجز الموعد بنجاح!');
                closeAppointmentModal();
                form.reset();
            } else {
                alert('حدث خطأ: ' + (result.error || 'يرجى المحاولة مرة أخرى'));
            }
        })
        .catch(error => {
            alert('حدث خطأ في الاتصال');
            console.error(error);
        });
    }
}

// Negotiation Modal
function toggleNegotiationModal(propertyId) {
    const modal = document.getElementById('premium-negotiation-modal');
    if (modal) {
        modal.classList.toggle('active');
    }
}

function closeNegotiationModal() {
    const modal = document.getElementById('premium-negotiation-modal');
    if (modal) {
        modal.classList.remove('active');
    }
}

function submitNegotiation() {
    const form = document.getElementById('premium-negotiation-form');
    if (form) {
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);
        
        // Send to API
        fetch('/api/negotiations/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                alert('تم بدء التفاوض بنجاح!');
                closeNegotiationModal();
                form.reset();
            } else {
                alert('حدث خطأ: ' + (result.error || 'يرجى المحاولة مرة أخرى'));
            }
        })
        .catch(error => {
            alert('حدث خطأ في الاتصال');
            console.error(error);
        });
    }
}

// ========== MAP FUNCTIONALITY ==========
function initMap() {
    const mapContainer = document.getElementById('premium-property-map');
    if (!mapContainer) return;
    
    // Check if latitude and longitude are available from dataset
    const lat = parseFloat(mapContainer.dataset.lat);
    const lng = parseFloat(mapContainer.dataset.lng);
    
    if (isNaN(lat) || isNaN(lng)) {
        console.log('Map coordinates not available');
        return;
    }
    
    console.log('Initializing map with coordinates:', lat, lng);
    
    // Initialize Leaflet map (if available)
    if (typeof L !== 'undefined') {
        try {
            const map = L.map('premium-property-map').setView([lat, lng], 15);
            
            L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
                attribution: '© OpenStreetMap contributors © CartoDB'
            }).addTo(map);
            
            L.marker([lat, lng]).addTo(map);
            console.log('Map initialized successfully');
        } catch (error) {
            console.error('Error initializing map:', error);
        }
    } else {
        console.log('Leaflet library not available');
    }
}

// ========== FORM FUNCTIONALITY ==========
function initForms() {
    // Add form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', (e) => {
            const requiredFields = form.querySelectorAll('[required]');
            let isValid = true;
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.style.borderColor = '#EF4444';
                } else {
                    field.style.borderColor = '';
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                alert('يرجى ملء جميع الحقول المطلوبة');
            }
        });
    });
}

// ========== DESCRIPTION TOGGLE ==========
function toggleDescription() {
    const description = document.getElementById('premium-description');
    const toggle = document.querySelector('.premium-description-toggle');
    
    if (description && toggle) {
        description.classList.toggle('premium-description-collapsed');
        const isCollapsed = description.classList.contains('premium-description-collapsed');
        toggle.querySelector('span:first-child').textContent = isCollapsed ? 'عرض المزيد' : 'عرض أقل';
        toggle.querySelector('span:last-child').textContent = isCollapsed ? '↓' : '↑';
    }
}

// ========== UTILITY FUNCTIONS ==========
function getCsrfToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
}

// ========== IMAGE ERROR HANDLING ==========
document.addEventListener('error', function(e) {
    if (e.target.tagName === 'IMG') {
        e.target.src = '/static/img/placeholder-property.svg';
    }
}, true);
