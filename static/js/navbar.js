/**
 * Dalal navbar interactivity — mobile menu, dropdowns, country & language pickers.
 * Restored after base.html cleanup; kept in a static file for caching.
 */
(function () {
  'use strict';

  var COUNTRIES = {"iq": "🇮🇶 العراق", "sa": "🇸🇦 السعودية", "ae": "🇦🇪 الإمارات", "kw": "🇰🇼 الكويت", "jo": "🇯🇴 الأردن", "eg": "🇪🇬 مصر", "bh": "🇧🇭 البحرين", "qa": "🇶🇦 قطر", "om": "🇴🇲 عمان", "ye": "🇾🇪 اليمن", "sy": "🇸🇾 سوريا", "lb": "🇱🇧 لبنان", "ps": "🇵🇸 فلسطين", "tn": "🇹🇳 تونس", "dz": "🇩🇿 الجزائر", "ma": "🇲🇦 المغرب", "ly": "🇱🇾 ليبيا", "sd": "🇸🇩 السودان", "so": "🇸🇴 الصومال", "dj": "🇩🇯 جيبوتي", "mr": "🇲🇷 موريتانيا", "tr": "🇹🇷 تركيا", "ir": "🇮🇷 إيران", "pk": "🇵🇰 باكستان", "af": "🇦🇫 أفغانستان", "in": "🇮🇳 الهند", "bd": "🇧🇩 بنغلاديش", "lk": "🇱🇰 سريلانكا", "np": "🇳🇵 نيبال", "mm": "🇲🇲 ميانمار", "th": "🇹🇭 تايلاند", "vn": "🇻🇳 فيتنام", "kh": "🇰🇭 كمبوديا", "la": "🇱🇦 لاوس", "my": "🇲🇾 ماليزيا", "sg": "🇸🇬 سنغافورة", "id": "🇮🇩 إندونيسيا", "ph": "🇵🇭 الفلبين", "br": "🇧🇷 البرازيل", "ar": "🇦🇷 الأرجنتين", "cl": "🇨🇱 تشيلي", "co": "🇨🇴 كولومبيا", "pe": "🇵🇪 بيرو", "ve": "🇻🇪 فنزويلا", "mx": "🇲🇽 المكسيك", "us": "🇺🇸 الولايات المتحدة", "ca": "🇨🇦 كندا", "gb": "🇬🇧 المملكة المتحدة", "fr": "🇫🇷 فرنسا", "de": "🇩🇪 ألمانيا", "it": "🇮🇹 إيطاليا", "es": "🇪🇸 إسبانيا", "pt": "🇵🇹 البرتغال", "nl": "🇳🇱 هولندا", "be": "🇧🇪 بلجيكا", "ch": "🇨🇭 سويسرا", "at": "🇦🇹 النمسا", "se": "🇸🇪 السويد", "no": "🇳🇴 النرويج", "dk": "🇩🇰 الدنمارك", "fi": "🇫🇮 فنلندا", "pl": "🇵🇱 بولندا", "cz": "🇨🇿 التشيك", "hu": "🇭🇺 المجر", "gr": "🇬🇷 اليونان", "ru": "🇷🇺 روسيا", "ua": "🇺🇦 أوكرانيا", "cn": "🇨🇳 الصين", "jp": "🇯🇵 اليابان", "kr": "🇰🇷 كوريا الجنوبية", "kp": "🇰🇵 كوريا الشمالية", "au": "🇦🇺 أستراليا", "nz": "🇳🇿 نيوزيلندا", "za": "🇿🇦 جنوب أفريقيا", "ng": "🇳🇬 نيجيريا", "ke": "🇰🇪 كينيا", "et": "🇪🇹 إثيوبيا", "gh": "🇬🇭 غانا"};
  var LANGUAGES = {"ar": "🇮🇶 العربية", "en": "🇬🇧 English", "ku": "🇹🇯 کوردی"};

  function setCountry(code) {
    var label = COUNTRIES[code];
    if (!label) return;
    try { localStorage.setItem('selected_country', code); } catch (e) {}
    // Persist server-side so "داخل/خارج بلدك" views follow the choice
    try {
      document.cookie = 'preferred_country=' + encodeURIComponent(code) +
        '; path=/; max-age=31536000; SameSite=Lax';
    } catch (e) {}
    var el = document.getElementById('current-country');
    if (el) el.textContent = label;
    closeDropdowns();
    // Reload so server-side country-aware sections refresh immediately
    setTimeout(function () { window.location.reload(); }, 150);
  }

  function setLanguage(code) {
    var label = LANGUAGES[code];
    if (!label) return;
    try { localStorage.setItem('selected_language', code); } catch (e) {}
    var el = document.getElementById('current-lang');
    if (el) el.textContent = label;
    closeDropdowns();
  }

  function closeDropdowns() {
    document.querySelectorAll('.dropdown.active').forEach(function (d) {
      d.classList.remove('active');
    });
  }

  function init() {
    // Restore persisted selections
    try {
      var c = localStorage.getItem('selected_country');
      if (c && COUNTRIES[c]) {
        var el = document.getElementById('current-country');
        if (el) el.textContent = COUNTRIES[c];
      }
      var l = localStorage.getItem('selected_language');
      if (l && LANGUAGES[l]) {
        var el2 = document.getElementById('current-lang');
        if (el2) el2.textContent = LANGUAGES[l];
      }
    } catch (e) {}

    // Mobile menu toggle with overlay
    var toggle = document.getElementById('mobile-menu-toggle');
    var links = document.getElementById('nav-links');
    var overlay = document.getElementById('nav-overlay');
    if (toggle && links && overlay) {
      toggle.addEventListener('click', function () {
        var isActive = toggle.classList.contains('active');
        toggle.classList.toggle('active');
        links.classList.toggle('mobile-active');
        overlay.classList.toggle('active');
        toggle.setAttribute('aria-expanded', !isActive);
        document.body.style.overflow = isActive ? '' : 'hidden';
      });

      // Close menu when clicking overlay
      overlay.addEventListener('click', function () {
        toggle.classList.remove('active');
        links.classList.remove('mobile-active');
        overlay.classList.remove('active');
        toggle.setAttribute('aria-expanded', 'false');
        document.body.style.overflow = '';
      });
    }

    // Dropdown toggles (services / country / language)
    document.querySelectorAll('.dropdown-toggle').forEach(function (t) {
      t.addEventListener('click', function (e) {
        e.preventDefault();
        var dd = t.closest('.dropdown');
        if (!dd) return;
        var wasActive = dd.classList.contains('active');
        closeDropdowns();
        if (!wasActive) dd.classList.add('active');
      });
    });

    // Close dropdowns on outside click / Escape
    document.addEventListener('click', function (e) {
      if (!e.target.closest('.dropdown')) closeDropdowns();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        closeDropdowns();
        if (toggle && links) { toggle.classList.remove('active'); links.classList.remove('active'); }
      }
    });
  }

  window.setCountry = setCountry;
  window.setLanguage = setLanguage;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
