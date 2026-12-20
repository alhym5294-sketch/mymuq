/**
 * Enhanced Footer Interactions
 * Smooth animations and interactive elements for the footer
 */

document.addEventListener('DOMContentLoaded', function() {
    // Footer scroll animation
    const footer = document.querySelector('.footer');
    if (footer) {
        const footerObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                }
            });
        }, {
            threshold: 0.1
        });

        footerObserver.observe(footer);
    }

    // Footer links hover effect enhancement
    const footerLinks = document.querySelectorAll('.footer-links a');
    footerLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateX(8px)';
        });

        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateX(0)';
        });
    });

    // Social media icon animation
    const socialLinks = document.querySelectorAll('.social-link');
    socialLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px) rotate(10deg)';
        });

        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) rotate(0)';
        });
    });

    // Contact card enhancement
    const contactLinks = document.querySelectorAll('.contact-link');
    contactLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-3px) scale(1.02)';
        });

        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });

    // Footer section title animation
    const footerTitles = document.querySelectorAll('.footer-title');
    footerTitles.forEach(title => {
        title.addEventListener('mouseenter', function() {
            const afterElement = window.getComputedStyle(this, '::after');
            this.style.setProperty('--title-width', '60px');
        });

        title.addEventListener('mouseleave', function() {
            this.style.setProperty('--title-width', '40px');
        });
    });

    // Footer button ripple effect
    const footerButtons = document.querySelectorAll('.footer-contact-section .btn');
    footerButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;

            ripple.style.cssText = `
                position: absolute;
                width: ${size}px;
                height: ${size}px;
                left: ${x}px;
                top: ${y}px;
                background: rgba(255, 255, 255, 0.3);
                border-radius: 50%;
                transform: scale(0);
                animation: ripple 0.6s ease-out;
                pointer-events: none;
            `;

            this.appendChild(ripple);

            setTimeout(() => ripple.remove(), 600);
        });
    });

    // Footer logo hover effect
    const footerLogo = document.querySelector('.footer-logo');
    if (footerLogo) {
        footerLogo.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.05)';
        });

        footerLogo.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    }

    // Smooth scroll to top from footer
    const footerBottom = document.querySelector('.footer-bottom');
    if (footerBottom) {
        footerBottom.addEventListener('click', function(e) {
            if (e.target.tagName === 'P') {
                window.scrollTo({
                    top: 0,
                    behavior: 'smooth'
                });
            }
        });
    }

    // Footer accessibility improvements
    const footerInteractiveElements = document.querySelectorAll(
        '.footer-links a, .contact-link, .social-link, .footer-contact-section .btn'
    );

    footerInteractiveElements.forEach(el => {
        el.setAttribute('tabindex', '0');

        el.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' || e.key === ' ') {
                this.click();
            }
        });
    });

    // Performance: Debounce resize events
    let resizeTimeout;
    window.addEventListener('resize', () => {
        if (resizeTimeout) {
            window.cancelAnimationFrame(resizeTimeout);
        }
        resizeTimeout = window.requestAnimationFrame(() => {
            // Resize-related logic here
        });
    });

    // Footer section stagger animation
    const footerSections = document.querySelectorAll(
        '.footer-links-section, .footer-contact-section'
    );

    const sectionObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }, index * 100);
            }
        });
    }, {
        threshold: 0.1
    });

    footerSections.forEach(section => {
        section.style.opacity = '0';
        section.style.transform = 'translateY(20px)';
        section.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        sectionObserver.observe(section);
    });

    // Footer parallax effect (subtle)
    window.addEventListener('scroll', () => {
        const scrollY = window.scrollY;
        const footer = document.querySelector('.footer');
        if (footer) {
            const footerRect = footer.getBoundingClientRect();
            if (footerRect.top < window.innerHeight) {
                const parallax = (window.innerHeight - footerRect.top) * 0.05;
                footer.style.backgroundPositionY = `${parallax}px`;
            }
        }
    });

    // Footer tooltip enhancement
    const tooltipLinks = document.querySelectorAll('.footer-links a[data-tooltip]');
    tooltipLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            const tooltip = this.getAttribute('data-tooltip');
            if (tooltip) {
                const tooltipEl = document.createElement('div');
                tooltipEl.className = 'footer-tooltip';
                tooltipEl.textContent = tooltip;
                tooltipEl.style.cssText = `
                    position: absolute;
                    bottom: 100%;
                    right: 0;
                    background: var(--bg-elevated);
                    color: var(--text);
                    padding: 8px 12px;
                    border-radius: var(--radius);
                    font-size: 0.85rem;
                    white-space: nowrap;
                    border: 1px solid var(--border);
                    z-index: 1000;
                    margin-bottom: 8px;
                    animation: tooltipFadeIn 0.3s ease;
                `;

                this.appendChild(tooltipEl);
            }
        });

        link.addEventListener('mouseleave', function() {
            const tooltip = this.querySelector('.footer-tooltip');
            if (tooltip) {
                tooltip.remove();
            }
        });
    });

    // Add tooltip animation keyframes
    const style = document.createElement('style');
    style.textContent = `
        @keyframes tooltipFadeIn {
            from {
                opacity: 0;
                transform: translateY(-8px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
    `;
    document.head.appendChild(style);

    console.log('Enhanced footer loaded successfully!');
});
