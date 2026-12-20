(function () {
  const themeIds = ["tox-blue", "noir", "blood-moon", "arctic-teal"];
  const themeMeta = {
    "tox-blue": {
      mode: "light",
      group: "primary",
      label: "White",
      description: "Primary bright workspace",
      accent: "#0ea5e9"
    },
    noir: {
      mode: "dark",
      group: "primary",
      label: "Classic Black",
      description: "A refined black workspace for focused daily work",
      accent: "#f8fafc"
    },
    "blood-moon": {
      mode: "dark",
      group: "secondary-dark",
      label: "Blood Moon",
      description: "A refined charcoal workspace with thin ruby accents",
      accent: "#c2415d"
    },
    "arctic-teal": {
      mode: "light",
      group: "secondary-light",
      label: "Arctic Teal",
      description: "Clean paper-white workspace with a focused teal accent",
      accent: "#0f766e"
    }
  };
  const legacyThemeMap = {
    coffee: "noir",
    "neon-blue": "noir",
    "teal-slate": "tox-blue",
    "tox-pro": "tox-blue"
  };
  const loginClasses = [
    "login-light-theme",
    "login-dark-theme",
    "login-coffee-theme",
    "login-neon-theme",
    "login-teal-theme",
    "login-matte-theme",
    "login-summer-theme",
    "login-emerald-theme",
    "login-graphite-theme",
    "login-ruby-theme",
    "login-amethyst-theme",
    "login-violet-theme",
    "login-blood-moon-theme"
  ];

  function readJson(key) {
    try {
      return JSON.parse(localStorage.getItem(key)) || {};
    } catch (error) {
      return {};
    }
  }

  function normalizeTheme(theme, fallback = "tox-blue") {
    const mapped = legacyThemeMap[theme] || theme;
    return themeIds.includes(mapped) ? mapped : fallback;
  }

  function getThemeMeta(theme) {
    const normalized = normalizeTheme(theme);
    return themeMeta[normalized] || themeMeta["tox-blue"];
  }

  function resolveInitialTheme() {
    const settings = readJson("tox-business-settings-v2");
    const state = readJson("tox-business-state-v4");
    return normalizeTheme(settings.theme, normalizeTheme(state.theme));
  }

  function applyTheme(theme, root = document.documentElement) {
    const normalized = normalizeTheme(theme);
    const meta = getThemeMeta(normalized);
    root.dataset.theme = normalized;
    root.dataset.themeMode = meta.mode;
    root.dataset.themeGroup = meta.group;
    root.classList.remove(...loginClasses);
    root.classList.toggle("login-light-theme", meta.mode === "light");
    root.classList.toggle("login-dark-theme", meta.mode === "dark");
    root.classList.toggle("login-blood-moon-theme", normalized === "blood-moon");
    return normalized;
  }

  function cycleTheme() {
    const currentTheme = document.documentElement.dataset.theme || resolveInitialTheme();
    // Keep the shortcut useful without requiring the Settings page.
    const shortcutThemes = ["tox-blue", "noir", "blood-moon", "arctic-teal"];
    const currentIndex = shortcutThemes.indexOf(normalizeTheme(currentTheme));
    const nextTheme = shortcutThemes[(currentIndex + 1) % shortcutThemes.length];
    
    applyTheme(nextTheme);
    
    // Save to localStorage
    const settings = readJson("tox-business-settings-v2");
    settings.theme = nextTheme;
    localStorage.setItem("tox-business-settings-v2", JSON.stringify(settings));
    
    return nextTheme;
  }

  window.ToxThemes = {
    all: themeIds.slice(),
    metadata: themeIds.reduce((map, theme) => {
      map[theme] = { ...themeMeta[theme] };
      return map;
    }, {}),
    normalize: normalizeTheme,
    meta: getThemeMeta,
    apply: applyTheme,
    resolveInitialTheme,
    cycle: cycleTheme
  };

  applyTheme(resolveInitialTheme());
})();
