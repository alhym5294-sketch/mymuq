/**
 * IRAQ GYM - Mobile Gestures
 * Touch gestures for mobile interface (swipe, pull-to-refresh, etc.)
 */

class MobileGestures {
    constructor() {
        this.touchStartX = 0;
        this.touchStartY = 0;
        this.touchEndX = 0;
        this.touchEndY = 0;
        this.minSwipeDistance = 50;
        this.maxSwipeTime = 300;
        this.touchStartTime = 0;
        
        this.pullToRefreshEnabled = false;
        this.pullThreshold = 100;
        this.isPulling = false;
        this.pullDistance = 0;
        
        this.init();
    }

    init() {
        // Add touch event listeners to document
        document.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        document.addEventListener('touchmove', this.handleTouchMove.bind(this), { passive: false });
        document.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
        document.addEventListener('touchcancel', this.handleTouchCancel.bind(this), { passive: true });
    }

    handleTouchStart(event) {
        this.touchStartX = event.changedTouches[0].screenX;
        this.touchStartY = event.changedTouches[0].screenY;
        this.touchStartTime = Date.now();
        
        // Check if pull-to-refresh should be enabled
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        this.pullToRefreshEnabled = scrollTop === 0;
    }

    handleTouchMove(event) {
        this.touchEndX = event.changedTouches[0].screenX;
        this.touchEndY = event.changedTouches[0].screenY;
        
        // Handle pull-to-refresh
        if (this.pullToRefreshEnabled && this.touchEndY > this.touchStartY) {
            this.pullDistance = this.touchEndY - this.touchStartY;
            
            if (this.pullDistance > 10) {
                event.preventDefault();
                this.isPulling = true;
                this.updatePullIndicator(this.pullDistance);
            }
        }
    }

    handleTouchEnd(event) {
        this.touchEndX = event.changedTouches[0].screenX;
        this.touchEndY = event.changedTouches[0].screenY;
        const touchEndTime = Date.now();
        const touchDuration = touchEndTime - this.touchStartTime;
        
        // Handle pull-to-refresh
        if (this.isPulling) {
            if (this.pullDistance > this.pullThreshold) {
                this.triggerRefresh();
            }
            this.resetPullIndicator();
            this.isPulling = false;
            this.pullDistance = 0;
            return;
        }
        
        // Handle swipe gestures
        if (touchDuration <= this.maxSwipeTime) {
            this.handleSwipe();
        }
    }

    handleTouchCancel() {
        this.resetPullIndicator();
        this.isPulling = false;
        this.pullDistance = 0;
    }

    handleSwipe() {
        const deltaX = this.touchEndX - this.touchStartX;
        const deltaY = this.touchEndY - this.touchStartY;
        
        if (Math.abs(deltaX) < this.minSwipeDistance && Math.abs(deltaY) < this.minSwipeDistance) {
            return; // Not a valid swipe
        }
        
        // Determine swipe direction
        if (Math.abs(deltaX) > Math.abs(deltaY)) {
            // Horizontal swipe
            if (deltaX > 0) {
                this.onSwipeRight();
            } else {
                this.onSwipeLeft();
            }
        } else {
            // Vertical swipe
            if (deltaY > 0) {
                this.onSwipeDown();
            } else {
                this.onSwipeUp();
            }
        }
    }

    onSwipeLeft() {
        console.log('[Gestures] Swipe Left');
        // Navigate to next page or show next item
        this.triggerCustomEvent('swipeLeft');
    }

    onSwipeRight() {
        console.log('[Gestures] Swipe Right');
        // Navigate to previous page or show previous item
        this.triggerCustomEvent('swipeRight');
    }

    onSwipeUp() {
        console.log('[Gestures] Swipe Up');
        // Show more content or scroll down
        this.triggerCustomEvent('swipeUp');
    }

    onSwipeDown() {
        console.log('[Gestures] Swipe Down');
        // Show less content or scroll up
        this.triggerCustomEvent('swipeDown');
    }

    updatePullIndicator(distance) {
        const indicator = document.querySelector('.pull-to-refresh');
        if (indicator) {
            const progress = Math.min(distance / this.pullThreshold, 1);
            indicator.style.top = `${-60 + distance}px`;
            indicator.style.opacity = progress;
            
            if (distance > this.pullThreshold) {
                indicator.innerHTML = '🔄 Release to refresh';
            } else {
                indicator.innerHTML = '⬇️ Pull to refresh';
            }
        }
    }

    resetPullIndicator() {
        const indicator = document.querySelector('.pull-to-refresh');
        if (indicator) {
            indicator.style.top = '-60px';
            indicator.style.opacity = '0';
            indicator.innerHTML = '⬇️ Pull to refresh';
        }
    }

    triggerRefresh() {
        console.log('[Gestures] Triggering refresh');
        this.triggerCustomEvent('pullToRefresh');
        window.location.reload();
    }

    triggerCustomEvent(eventName) {
        const event = new CustomEvent(eventName, {
            detail: {
                startX: this.touchStartX,
                startY: this.touchStartY,
                endX: this.touchEndX,
                endY: this.touchEndY
            }
        });
        document.dispatchEvent(event);
    }
}

/**
 * Swipe Actions for List Items
 */
class SwipeActions {
    constructor(element, options = {}) {
        this.element = element;
        this.onLeftAction = options.onLeftAction;
        this.onRightAction = options.onRightAction;
        this.threshold = options.threshold || 100;
        this.currentX = 0;
        this.startX = 0;
        this.isDragging = false;
        
        this.init();
    }

    init() {
        this.element.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        this.element.addEventListener('touchmove', this.handleTouchMove.bind(this), { passive: false });
        this.element.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
    }

    handleTouchStart(event) {
        this.startX = event.touches[0].clientX;
        this.isDragging = true;
    }

    handleTouchMove(event) {
        if (!this.isDragging) return;
        
        this.currentX = event.touches[0].clientX - this.startX;
        
        // Limit swipe distance
        if (Math.abs(this.currentX) > this.threshold * 2) {
            this.currentX = this.currentX > 0 ? this.threshold * 2 : -this.threshold * 2;
        }
        
        // Apply transform
        this.element.style.transform = `translateX(${this.currentX}px)`;
        
        // Show/hide actions based on direction
        this.updateActionsVisibility();
    }

    handleTouchEnd() {
        if (!this.isDragging) return;
        this.isDragging = false;
        
        // Check if threshold was crossed
        if (Math.abs(this.currentX) > this.threshold) {
            if (this.currentX > 0 && this.onRightAction) {
                this.onRightAction();
            } else if (this.currentX < 0 && this.onLeftAction) {
                this.onLeftAction();
            }
        }
        
        // Reset position
        this.currentX = 0;
        this.element.style.transform = 'translateX(0)';
        this.updateActionsVisibility();
    }

    updateActionsVisibility() {
        const leftAction = this.element.querySelector('.swipe-action-left');
        const rightAction = this.element.querySelector('.swipe-action-right');
        
        if (leftAction) {
            leftAction.style.opacity = this.currentX < -this.threshold / 2 ? '1' : '0';
        }
        
        if (rightAction) {
            rightAction.style.opacity = this.currentX > this.threshold / 2 ? '1' : '0';
        }
    }
}

/**
 * Long Press Gesture
 */
class LongPress {
    constructor(element, callback, duration = 500) {
        this.element = element;
        this.callback = callback;
        this.duration = duration;
        this.timer = null;
        
        this.init();
    }

    init() {
        this.element.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        this.element.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
        this.element.addEventListener('touchmove', this.handleTouchMove.bind(this), { passive: true });
    }

    handleTouchStart(event) {
        this.timer = setTimeout(() => {
            this.callback(event);
        }, this.duration);
    }

    handleTouchEnd() {
        if (this.timer) {
            clearTimeout(this.timer);
            this.timer = null;
        }
    }

    handleTouchMove() {
        if (this.timer) {
            clearTimeout(this.timer);
            this.timer = null;
        }
    }
}

/**
 * Pinch to Zoom
 */
class PinchZoom {
    constructor(element, options = {}) {
        this.element = element;
        this.minScale = options.minScale || 1;
        this.maxScale = options.maxScale || 3;
        this.currentScale = 1;
        this.startDistance = 0;
        
        this.init();
    }

    init() {
        this.element.addEventListener('touchstart', this.handleTouchStart.bind(this), { passive: true });
        this.element.addEventListener('touchmove', this.handleTouchMove.bind(this), { passive: false });
        this.element.addEventListener('touchend', this.handleTouchEnd.bind(this), { passive: true });
    }

    handleTouchStart(event) {
        if (event.touches.length === 2) {
            this.startDistance = this.getDistance(event.touches);
        }
    }

    handleTouchMove(event) {
        if (event.touches.length === 2) {
            event.preventDefault();
            
            const currentDistance = this.getDistance(event.touches);
            const scale = currentDistance / this.startDistance;
            
            this.currentScale = Math.min(Math.max(this.currentScale * scale, this.minScale), this.maxScale);
            
            this.element.style.transform = `scale(${this.currentScale})`;
            this.startDistance = currentDistance;
        }
    }

    handleTouchEnd() {
        if (this.currentScale !== 1) {
            // Reset after a delay
            setTimeout(() => {
                this.currentScale = 1;
                this.element.style.transform = 'scale(1)';
            }, 300);
        }
    }

    getDistance(touches) {
        const dx = touches[0].clientX - touches[1].clientX;
        const dy = touches[0].clientY - touches[1].clientY;
        return Math.sqrt(dx * dx + dy * dy);
    }
}

/**
 * Initialize all gestures
 */
document.addEventListener('DOMContentLoaded', () => {
    // Initialize main gesture handler
    window.mobileGestures = new MobileGestures();
    
    // Initialize swipe actions for list items
    document.querySelectorAll('.swipe-item').forEach(item => {
        new SwipeActions(item, {
            onLeftAction: () => {
                console.log('[Swipe] Left action triggered');
                item.classList.add('swiped-left');
            },
            onRightAction: () => {
                console.log('[Swipe] Right action triggered');
                item.classList.add('swiped-right');
            }
        });
    });
    
    // Initialize long press for specific elements
    document.querySelectorAll('.long-press').forEach(item => {
        new LongPress(item, () => {
            console.log('[LongPress] Triggered');
            item.classList.add('long-pressed');
        });
    });
    
    // Initialize pinch zoom for images
    document.querySelectorAll('.pinch-zoom').forEach(item => {
        new PinchZoom(item);
    });
});

// Export for use in other scripts
window.MobileGestures = MobileGestures;
window.SwipeActions = SwipeActions;
window.LongPress = LongPress;
window.PinchZoom = PinchZoom;
