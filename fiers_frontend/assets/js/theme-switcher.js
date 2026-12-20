// Unified Theme Switcher System
window.ThemeSwitcher = (function(){
  const THEME_KEY = 'platform-theme';
  // Available themes: أسود، أبيض، بنفسجي، أزرق غامق
  const THEMES = {
    'dark':   { name: '🌙 أسود', icon: '🌙', desc: 'الوضع الداكن / أسود' },
    'light':  { name: '☀️ أبيض', icon: '☀️', desc: 'الوضع الفاتح / أبيض' },
    'purple': { name: '🔮 بنفسجي', icon: '🔮', desc: 'ثيم بنفسجي عصري' },
    'navy':   { name: '🔵 أزرق غامق', icon: '🔵', desc: 'ثيم أزرق بحري غامق' }
  };
  
  const init = () => {
    // Read keys across all modules
    let saved = localStorage.getItem('dalal_theme') || localStorage.getItem(THEME_KEY) || localStorage.getItem('theme') || 'light';
    if(saved === 'white') saved = 'light';
    if(saved === 'dark-blue') saved = 'navy';
    if(saved === 'black' || saved === 'midnight') saved = 'dark';
    if(!THEMES[saved]) saved = 'light';
    setTheme(saved);
    // Persist to unified keys
    localStorage.setItem(THEME_KEY, saved);
    localStorage.setItem('theme', saved);
    localStorage.setItem('dalal_theme', (saved === 'light') ? 'white' : ((saved === 'navy') ? 'dark-blue' : saved));
    createSwitcher();
  };
  
  const setTheme = (theme) => {
    if(!THEMES[theme]) theme = 'light';
    document.documentElement.setAttribute('data-theme', theme);
    document.body.setAttribute('data-theme', theme);
    localStorage.setItem(THEME_KEY, theme);
    localStorage.setItem('theme', theme);
    localStorage.setItem('dalal_theme', (theme === 'light') ? 'white' : ((theme === 'navy') ? 'dark-blue' : theme));
    localStorage.setItem('selectedTheme', (theme === 'light') ? 'blue-light' : theme);
    updateSwitcher(theme);
  };
  
  const getTheme = () => {
    return document.documentElement.getAttribute('data-theme') || 'light';
  };
  
  const createSwitcher = () => {
    const existing = document.querySelector('.theme-switcher-container');
    if(existing) existing.remove();
    
    const container = document.createElement('div');
    container.className = 'theme-switcher-container';
    
    const button = document.createElement('button');
    button.id = 'theme-switcher-btn';
    button.className = 'theme-switcher-btn';
    button.innerHTML = '🎨 اختر الثيم';
    button.setAttribute('aria-label', 'اختر الثيم المفضل');
    
    const menu = document.createElement('div');
    menu.className = 'theme-menu';
    
    Object.entries(THEMES).forEach(([key, theme]) => {
      const item = document.createElement('button');
      item.className = 'theme-menu-item';
      item.dataset.theme = key;
      item.innerHTML = `<span class="theme-icon">${theme.icon}</span><span class="theme-label">${theme.name}</span>`;
      item.title = theme.desc;
      item.onclick = (e) => {
        e.stopPropagation();
        setTheme(key);
        menu.classList.remove('active');
      };
      menu.appendChild(item);
    });
    
    button.addEventListener('click', (e) => {
      e.stopPropagation();
      menu.classList.toggle('active');
    });
    
    document.addEventListener('click', () => {
      menu.classList.remove('active');
    });
    
    container.appendChild(button);
    container.appendChild(menu);
    // Prefer to render inside topbar controls for alignment
    const topbarControls = document.querySelector('.topbar .controls') || document.querySelector('.topbar');
    if(topbarControls){
      container.classList.add('in-topbar');
      topbarControls.appendChild(container);
    } else {
      document.body.appendChild(container);
    }
  };
  
  const updateSwitcher = (theme) => {
    const items = document.querySelectorAll('.theme-menu-item');
    items.forEach(item => {
      item.classList.toggle('active', item.dataset.theme === theme);
    });
  };

  window.addEventListener('storage', (e) => {
    if(e.key === 'platform-theme' || e.key === 'dalal_theme' || e.key === 'theme'){
      let updated = localStorage.getItem('dalal_theme') || localStorage.getItem(THEME_KEY) || localStorage.getItem('theme');
      if(updated === 'white') updated = 'light';
      if(updated === 'dark-blue') updated = 'navy';
      if(THEMES[updated]) setTheme(updated);
    }
  });
  
  return {init, setTheme, getTheme};
})();
