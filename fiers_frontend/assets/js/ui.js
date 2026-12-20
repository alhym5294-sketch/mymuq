(function(){
  const applyDir = (lang) => { document.documentElement.setAttribute('dir', lang==='ar'?'rtl':'ltr'); document.documentElement.setAttribute('lang', lang); };
  const getLang = () => localStorage.getItem('lang') || 'ar';
  const setLang = (lang) => { localStorage.setItem('lang', lang); applyDir(lang); translatePage(); };
  const getLayout = () => localStorage.getItem('layout') || 'comfortable';
  const setLayout = (layout) => { localStorage.setItem('layout', layout); document.body.setAttribute('data-layout', layout); };
  const getPageLogo = () => {
    const page = document.body.getAttribute('data-page') || 'global';
    return localStorage.getItem('pageLogo:'+page) || localStorage.getItem('pageLogo:global') || '';
  };
  const setPageLogo = (url) => {
    const page = document.body.getAttribute('data-page') || 'global';
    if(url) localStorage.setItem('pageLogo:'+page, url); else localStorage.removeItem('pageLogo:'+page);
    enhanceBrand();
  };
  const t = {
    index: {
      title: {ar:'منصة المستقبل', en:'Future Platform'},
      subtitle: {ar:'اختر نوع الدخول للبدء في استخدام المنصة', en:'Choose how you want to sign in to the platform'},
      patient: {ar:'المريض', en:'Patient'},
      staff: {ar:'صفحة الكوادر', en:'Staff Portal'},
      unions: {ar:'النقابات', en:'Unions'},
      aboutTitle: {ar:'عن منصة المستقبل', en:'About Future Platform'},
      aboutText: {ar:'نظام عصري لإدارة العلاقة بين المريض والكوادر ومدراء النقابات عبر رمز موحد، مع واجهات متجاوبة وحركات ملساء وتجربة استخدام قوية.', en:'A modern system managing interactions between patients, medical staff, and union admins via unified codes, with responsive UIs, smooth animations, and a strong UX.'}
    },
    register: {register:{ar:'تسجيل حساب جديد',en:'Create Account'}, login:{ar:'تسجيل الدخول',en:'Sign In'}, idNumber:{ar:'الرقم الوطني',en:'National ID'}, firstName:{ar:'الاسم الأول',en:'First Name'}, secondName:{ar:'الاسم الثاني',en:'Second Name'}, thirdName:{ar:'الاسم الثالث',en:'Third Name'}, fourthName:{ar:'الاسم الرابع',en:'Fourth Name'}, country:{ar:'الدولة',en:'Country'}, username:{ar:'اسم المستخدم',en:'Username'}, identifier:{ar:'اسم المستخدم أو الرقم الوطني',en:'Username or National ID'}, password:{ar:'كلمة المرور',en:'Password'}, submitReg:{ar:'إنشاء حساب',en:'Create'}, submitLogin:{ar:'دخول',en:'Sign In'}, toggleToLogin:{ar:'العودة لتسجيل الدخول',en:'Back to Sign In'}, toggleToRegister:{ar:'إنشاء حساب',en:'Create Account'}},
    unions: {title:{ar:'منصة المستقبل | النقابات',en:'Future Platform | Unions'}, loginTitle:{ar:'تسجيل دخول المدير',en:'Union Admin Login'}, note:{ar:'أدخل اسم المستخدم ورمز المدير للدخول إلى نقابتك',en:'Enter username and admin code to access your union'}, user:{ar:'اسم المستخدم',en:'Username'}, code:{ar:'رمز المدير',en:'Admin Code'}, submit:{ar:'دخول',en:'Sign In'}},
    patient: {title:{ar:'منصة المستقبل | المريض',en:'Future Platform | Patient'}, addSymptoms:{ar:'إضافة الأعراض',en:'Add Symptoms'}, pin:{ar:'رقم الكادر السري PIN',en:'Staff PIN'}, symptoms:{ar:'الأعراض',en:'Symptoms'}, send:{ar:'إرسال الطلب',en:'Send Request'}, records:{ar:'السجل الصحي',en:'Health Records'}, sortLabel:{ar:'الفرز حسب التاريخ',en:'Sort by date'}, newest:{ar:'الأحدث أولاً',en:'Newest first'}, oldest:{ar:'الأقدم أولاً',en:'Oldest first'}},
    staff: {title:{ar:'منصة المستقبل | الكادر الطبي',en:'Future Platform | Staff'}, loginTitle:{ar:'تسجيل الدخول للكادر الطبي',en:'Staff Sign In'}, user:{ar:'اسم المستخدم',en:'Username'}, pass:{ar:'كلمة المرور',en:'Password'}, pin:{ar:'الرقم السري PIN',en:'PIN'}, signIn:{ar:'دخول',en:'Sign In'}, create:{ar:'إنشاء حساب',en:'Create Account'}, inbox:{ar:'الطلبات الواردة',en:'Incoming Requests'}, manage:{ar:'إدارة المرضى',en:'Manage Patients'}, idNumber:{ar:'الرقم الوطني',en:'National ID'}, firstName:{ar:'الاسم الأول',en:'First Name'}, secondName:{ar:'الاسم الثاني',en:'Second Name'}, thirdName:{ar:'الاسم الثالث',en:'Third Name'}, fourthName:{ar:'الاسم الرابع',en:'Fourth Name'}, country:{ar:'الدولة',en:'Country'}, username:{ar:'اسم المستخدم',en:'Username'}, add:{ar:'إضافة',en:'Add'}},
  };
  const translatePage = () => {
    const lang = getLang();
    const page = document.body.getAttribute('data-page');
    const dict = t[page];
    if(!dict) return;
    document.querySelectorAll('[data-i18n]').forEach(el=>{
      const key = el.getAttribute('data-i18n');
      const val = dict[key]?.[lang];
      if(typeof val==='string') el.textContent = val;
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el=>{
      const key = el.getAttribute('data-i18n-placeholder');
      const val = dict[key]?.[lang];
      if(typeof val==='string') el.setAttribute('placeholder', val);
    });
  };
  const enhanceBrand = () => {
    const brand = document.querySelector('.topbar .brand, .sidebar .logo');
    if(!brand) return;
    if(!brand.querySelector('.logo-mark')){
      const mark = document.createElement('span');
      mark.className = 'logo-mark';
      brand.prepend(mark);
    }
    const logoUrl = getPageLogo();
    const mark = brand.querySelector('.logo-mark');
    if(mark && logoUrl){ mark.style.backgroundImage = `url('${logoUrl}'), linear-gradient(135deg,var(--green),var(--cyan))`; }
    document.body.setAttribute('data-layout', getLayout());
  };
  const injectControls = () => {
    const topbar = document.querySelector('.topbar');
    if(!topbar) return;
    const controls = document.createElement('div');
    controls.className = 'controls';

    const settingsContainer = document.createElement('div');
    settingsContainer.className = 'settings-container';
    const settingsBtn = document.createElement('button');
    settingsBtn.className = 'control-btn';
    settingsBtn.innerHTML = '⚙️ الإعدادات';
    const settingsMenu = document.createElement('div');
    settingsMenu.className = 'settings-menu';
    settingsMenu.innerHTML = `
      <div class="settings-main">
        <button class="settings-main-btn" id="themeBtn">🎨 المظهر</button>
        <button class="settings-main-btn" id="langBtn">🌐 اللغة</button>
      </div>
      <div class="settings-submenu" id="themeSubmenu" style="display:none;">
        <button class="settings-back-btn">← رجوع</button>
        <div class="settings-title">اختر الثيم المفضل</div>
        <div class="settings-row">
          <button class="settings-item" data-theme="dark" title="أسود">🌙 أسود</button>
          <button class="settings-item" data-theme="light" title="أبيض">☀️ أبيض</button>
          <button class="settings-item" data-theme="purple" title="بنفسجي">🔮 بنفسجي</button>
          <button class="settings-item" data-theme="navy" title="أزرق غامق">🔵 أزرق غامق</button>
        </div>
      </div>
      <div class="settings-submenu" id="langSubmenu" style="display:none;">
        <button class="settings-back-btn">← رجوع</button>
        <div class="settings-title">اختر اللغة</div>
        <div class="settings-row">
          <button class="settings-item" data-lang="ar">🇸🇦 العربية</button>
          <button class="settings-item" data-lang="en">🇬🇧 English</button>
        </div>
      </div>
    `;
    settingsBtn.addEventListener('click', (e)=>{ e.stopPropagation(); settingsMenu.classList.toggle('active'); });
    document.addEventListener('click', ()=> settingsMenu.classList.remove('active'));
    
    // Settings menu navigation
    settingsMenu.addEventListener('click', (e)=>{
      const themeBtn = e.target.closest('#themeBtn');
      const langBtn = e.target.closest('#langBtn');
      const backBtn = e.target.closest('.settings-back-btn');
      const tBtn = e.target.closest('.settings-item');
      
      if(themeBtn){
        settingsMenu.querySelector('.settings-main').style.display = 'none';
        settingsMenu.querySelector('#themeSubmenu').style.display = 'block';
      }
      if(langBtn){
        settingsMenu.querySelector('.settings-main').style.display = 'none';
        settingsMenu.querySelector('#langSubmenu').style.display = 'block';
      }
      if(backBtn){
        settingsMenu.querySelector('.settings-main').style.display = 'block';
        settingsMenu.querySelectorAll('.settings-submenu').forEach(s=> s.style.display = 'none');
      }
      if(tBtn){
        if(tBtn.dataset.theme){ window.ThemeSwitcher.setTheme(tBtn.dataset.theme); }
        if(tBtn.dataset.lang){ setLang(tBtn.dataset.lang); }
      }
    });
    settingsContainer.appendChild(settingsBtn);
    settingsContainer.appendChild(settingsMenu);
    controls.appendChild(settingsContainer);
    topbar.appendChild(controls);
  };

  applyDir(getLang());
  document.addEventListener('DOMContentLoaded', ()=>{ enhanceBrand(); injectControls(); translatePage(); window.ThemeSwitcher.init(); });
})();