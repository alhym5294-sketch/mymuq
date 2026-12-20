/**
 * Theme Switcher for Dalal Platform
 * Handles theme selection and persistence
 */

(function() {
    'use strict';

    // Default theme
    const DEFAULT_THEME = 'white';
    
    // Available themes
    const THEMES = {
        'dark': { name: 'أسود', icon: '🌙' },
        'white': { name: 'أبيض', icon: '☀️' },
        'purple': { name: 'بنفسجي', icon: '🔮' },
        'dark-blue': { name: 'أزرق غامق', icon: '🔵' }
    };

    // Normalize and retrieve current theme from localStorage
    function normalizeTheme(val) {
        if (!val) return DEFAULT_THEME;
        if (val === 'light') return 'white';
        if (val === 'navy') return 'dark-blue';
        if (val === 'midnight' || val === 'black') return 'dark';
        if (THEMES[val]) return val;
        return DEFAULT_THEME;
    }

    // Get current theme from localStorage or use default
    function getCurrentTheme() {
        const saved = localStorage.getItem('dalal_theme') || 
                      localStorage.getItem('platform-theme') || 
                      localStorage.getItem('theme');
        return normalizeTheme(saved);
    }

    // Save theme to all localStorage keys so all systems remain in sync
    function saveTheme(theme) {
        const norm = normalizeTheme(theme);
        localStorage.setItem('dalal_theme', norm);
        // Sync with Fiers / other modules
        const fiersVal = (norm === 'white') ? 'light' : ((norm === 'dark-blue') ? 'navy' : norm);
        localStorage.setItem('platform-theme', fiersVal);
        localStorage.setItem('theme', (norm === 'white') ? 'light' : norm);
        localStorage.setItem('selectedTheme', (norm === 'white') ? 'blue-light' : norm);
    }

    // Apply theme to document
    function applyTheme(theme) {
        const norm = normalizeTheme(theme);
        document.documentElement.setAttribute('data-theme', norm);
        if (document.body) {
            document.body.setAttribute('data-theme', norm);
        }
        
        // Update active state in dropdown
        document.querySelectorAll('.theme-option, .theme-option-footer').forEach(option => {
            option.classList.remove('active');
            if (option.dataset.theme === norm || (norm === 'white' && option.dataset.theme === 'light') || (norm === 'dark-blue' && option.dataset.theme === 'navy')) {
                option.classList.add('active');
            }
        });

        // Update button icon
        const themeBtn = document.querySelector('.theme-btn');
        if (themeBtn && THEMES[norm]) {
            themeBtn.textContent = THEMES[norm].icon;
        }
    }

    // Initialize theme on page load
    function initTheme() {
        const theme = getCurrentTheme();
        applyTheme(theme);
    }

    // Create theme switcher UI
    function createThemeSwitcher() {
        // Check if already exists
        if (document.querySelector('.theme-switcher')) {
            return;
        }

        const switcher = document.createElement('div');
        switcher.className = 'theme-switcher';
        
        const btn = document.createElement('button');
        btn.className = 'theme-btn';
        btn.textContent = THEMES[getCurrentTheme()].icon;
        btn.setAttribute('aria-label', 'تغيير الثيم');
        btn.setAttribute('title', 'تغيير الثيم');
        
        const dropdown = document.createElement('div');
        dropdown.className = 'theme-dropdown';
        
        const header = document.createElement('div');
        header.className = 'theme-dropdown-header';
        header.textContent = 'اختر الثيم المفضل';
        
        dropdown.appendChild(header);
        
        // Add theme options
        Object.keys(THEMES).forEach(theme => {
            const option = document.createElement('div');
            option.className = 'theme-option';
            option.dataset.theme = theme;
            if (theme === getCurrentTheme()) {
                option.classList.add('active');
            }
            
            const color = document.createElement('div');
            color.className = 'theme-color';
            
            const name = document.createElement('span');
            name.className = 'theme-name';
            name.textContent = THEMES[theme].name;
            
            option.appendChild(color);
            option.appendChild(name);
            
            option.addEventListener('click', () => {
                applyTheme(theme);
                saveTheme(theme);
                dropdown.classList.remove('active');
            });
            
            dropdown.appendChild(option);
        });
        
        // Toggle dropdown on button click
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            dropdown.classList.toggle('active');
        });
        
        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!switcher.contains(e.target)) {
                dropdown.classList.remove('active');
            }
        });
        
        switcher.appendChild(btn);
        switcher.appendChild(dropdown);
        document.body.appendChild(switcher);
    }

    // Initialize on DOM ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            initTheme();
            createThemeSwitcher();
        });
    } else {
        initTheme();
        createThemeSwitcher();
    }

    // Expose theme functions globally for external use
    window.DalalTheme = {
        getCurrentTheme,
        saveTheme,
        applyTheme,
        THEMES
    };

    // Listen to storage events so changes in any tab or iframe sync across all pages instantly
    window.addEventListener('storage', (e) => {
        if (e.key === 'dalal_theme' || e.key === 'platform-theme' || e.key === 'theme') {
            const newTheme = getCurrentTheme();
            applyTheme(newTheme);
        }
    });

    console.log('Theme switcher initialized successfully!');
})();
