// Unified Theme Switcher System
window.ThemeSwitcher = (function(){
  const THEME_KEY = 'platform-theme';
  // Only two themes are available globally: dark (black) and light (white)
  const THEMES = {
    'dark':  { name: '🌙 Black', icon: '🌙', desc: 'Dark high-contrast theme' },
    'light': { name: '☀️ White', icon: '☀️', desc: 'Clean light theme' }
  };
  
  const init = () => {
    // Read legacy keys and migrate values
    let saved = localStorage.getItem(THEME_KEY) || localStorage.getItem('theme') || 'light';
    // Migrate any legacy "black" theme to the standard dark theme
    if(saved === 'black') saved = 'dark';
    if(!THEMES[saved]) saved = 'light';
    setTheme(saved);
    // Persist to unified key
    localStorage.setItem(THEME_KEY, saved);
    createSwitcher();
  };
  
  const setTheme = (theme) => {
    if(!THEMES[theme]) theme = 'light';
    document.documentElement.setAttribute('data-theme', theme);
    document.body.setAttribute('data-theme', theme);
    localStorage.setItem(THEME_KEY, theme);
    updateSwitcher(theme);
  };
  
  const getTheme = () => {
    return document.documentElement.getAttribute('data-theme') || 'dark';
  };
  
  const createSwitcher = () => {
    const existing = document.querySelector('.theme-switcher-container');
    if(existing) existing.remove();
    
    const container = document.createElement('div');
    container.className = 'theme-switcher-container';
    
    const button = document.createElement('button');
    button.className = 'theme-switcher-btn';
    button.innerHTML = '🎨 المظهر';
    button.setAttribute('aria-label', 'Toggle theme menu');
    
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
  
  return {init, setTheme, getTheme};
})();
