// Interactive Animations System
window.InteractiveAnimations = (function(){
  
  const init = () => {
    setupScrollAnimations();
    setupHoverAnimations();
    setupMouseTrackingAnimations();
  };
  
  // Scroll-triggered animations
  const setupScrollAnimations = () => {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if(entry.isIntersecting){
          entry.target.classList.add('animate-in');
          observer.unobserve(entry.target);
        }
      });
    }, {threshold: 0.1});
    
    document.querySelectorAll('[data-animate]').forEach(el => {
      observer.observe(el);
    });
  };
  
  // Enhanced hover animations
  const setupHoverAnimations = () => {
    document.querySelectorAll('.card, .btn, .stat-card').forEach(el => {
      el.addEventListener('mouseenter', function(){
        this.style.transform = 'translateY(-2px)';
        this.style.boxShadow = '0 14px 36px rgba(0,0,0,0.22)';
      });
      
      el.addEventListener('mouseleave', function(){
        this.style.transform = 'translateY(0) scale(1)';
        this.style.boxShadow = '';
      });
    });
  };
  
  // Mouse tracking for interactive elements
  const setupMouseTrackingAnimations = () => {
    document.addEventListener('mousemove', (e) => {
      const x = (e.clientX / window.innerWidth) * 100;
      const y = (e.clientY / window.innerHeight) * 100;
      
      document.querySelectorAll('[data-track]').forEach(el => {
        const intensity = el.dataset.track || 5;
        const moveX = (x - 50) * intensity / 100;
        const moveY = (y - 50) * intensity / 100;
        el.style.transform = `translate(${moveX}px, ${moveY}px)`;
      });
    });
  };
  
  // Parallax effect
  const setupParallaxEffect = () => {
    window.addEventListener('scroll', () => {
      const scrolled = window.pageYOffset;
      document.querySelectorAll('[data-parallax]').forEach(el => {
        const speed = el.dataset.parallax || 0.5;
        el.style.transform = `translateY(${scrolled * speed}px)`;
      });
    });
  };
  
  // Ripple effect on click
  const setupRippleEffect = () => {
    document.querySelectorAll('.btn, .card').forEach(el => {
      el.addEventListener('click', function(e){
        const ripple = document.createElement('span');
        const rect = this.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = e.clientX - rect.left - size / 2;
        const y = e.clientY - rect.top - size / 2;
        
        ripple.style.width = ripple.style.height = size + 'px';
        ripple.style.left = x + 'px';
        ripple.style.top = y + 'px';
        ripple.classList.add('ripple');
        
        this.appendChild(ripple);
        setTimeout(() => ripple.remove(), 600);
      });
    });
  };
  
  // Stagger animations for lists
  const setupStaggerAnimations = () => {
    document.querySelectorAll('[data-stagger]').forEach(container => {
      const children = container.children;
      Array.from(children).forEach((child, index) => {
        child.style.animationDelay = (index * 0.1) + 's';
        child.classList.add('stagger-item');
      });
    });
  };
  
  // Initialize all animations
  const setupAllAnimations = () => {
    init();
    setupParallaxEffect();
    setupRippleEffect();
    setupStaggerAnimations();
  };
  
  return {
    init: setupAllAnimations,
    setupScrollAnimations,
    setupHoverAnimations,
    setupMouseTrackingAnimations,
    setupParallaxEffect,
    setupRippleEffect,
    setupStaggerAnimations
  };
})();

// Initialize on page load
if(document.readyState === 'loading'){
  document.addEventListener('DOMContentLoaded', () => {
    window.InteractiveAnimations.init();
  });
} else {
  window.InteractiveAnimations.init();
}
