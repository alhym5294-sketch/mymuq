/* طبقة الاتصال بالخادم — المصادقة والجلسة والصلاحيات تأتي من جانغو لا من المتصفح */

const ApiError = class extends Error {
  constructor(status, data) {
    const detail = data && (data.detail || data.title);
    super(typeof detail === 'string' ? detail : Api.genericError(status));
    this.status = status;
    this.data = data || {};
    this.fieldErrors = (data && typeof data === 'object' && !Array.isArray(data)) ? data : {};
  }
};

const Api = {
  ONLINE: window.location.protocol !== 'file:',
  TIMEOUT_MS: 20000,

  genericError(status) {
    if (status === 403) return I18n.t('auth.noAccess');
    if (status === 401) return I18n.t('auth.sessionExpired');
    if (status === 404) return I18n.t('common.notFound');
    return I18n.t('common.requestFailed');
  },

  csrfToken() {
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : '';
  },

  /* نقطة عامة تهيّئ cookie الرمز — الصفحات تُقدَّم كملفات HTML بلا قوالب جانغو */
  async ensureCsrf() {
    if (this.csrfToken()) return this.csrfToken();
    await this.raw('/api/auth/csrf/', { method: 'GET' });
    return this.csrfToken();
  },

  url(path, params) {
    const clean = new URL(path, window.location.origin);
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value === undefined || value === null || value === '') return;
        clean.searchParams.set(key, value);
      });
    }
    return clean.pathname + clean.search;
  },

  async raw(path, { method = 'GET', body = null, headers = {}, signal = null } = {}) {
    // MUQANO يقدّم API المدارس تحت /schoolx/api — المسارات القديمة تبدأ بـ /api/
    if (typeof path === 'string' && path.startsWith('/api/')) {
      path = '/schoolx' + path;
    }
    const unsafe = !['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase());
    const finalHeaders = { 'Accept': 'application/json', ...headers };
    if (body !== undefined && body !== null) {
      finalHeaders['Content-Type'] = 'application/json';
    }
    if (unsafe) {
      finalHeaders['X-CSRFToken'] = await this.ensureCsrf();
    }
    const response = await fetch(path, {
      method,
      headers: finalHeaders,
      credentials: 'same-origin',
      cache: 'no-store',
      body: body === null || body === undefined ? null : JSON.stringify(body),
      signal: signal || AbortSignal.timeout(this.TIMEOUT_MS)
    });
    let data = null;
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (error) {
        data = { detail: text.slice(0, 200) };
      }
    }
    return { ok: response.ok, status: response.status, data };
  },

  async request(path, options = {}) {
    if (!this.ONLINE) throw new ApiError(0, { detail: I18n.t('auth.serverRequired') });
    const { ok, status, data } = await this.raw(this.url(path, options.params), options);
    if (!ok) throw new ApiError(status, data);
    return data;
  },

  get(path, params) {
    return this.request(path, { params });
  },

  post(path, body, params) {
    return this.request(path, { method: 'POST', body, params });
  },

  patch(path, body) {
    return this.request(path, { method: 'PATCH', body });
  },

  put(path, body) {
    return this.request(path, { method: 'PUT', body });
  },

  del(path) {
    return this.request(path, { method: 'DELETE' });
  },

  /* يجتاز صفحات النتيجة كاملة عند الحاجة (قوائم الطلاب والمعلمين) */
  async getAll(path, params = {}, limit = 500) {
    const results = [];
    let next = this.url(path, { ...params, page: 1 });
    while (next && results.length < limit) {
      const page = await this.request(next);
      results.push(...(page.results !== undefined ? page.results : page));
      next = page.next ? new URL(page.next, window.location.origin).pathname +
        new URL(page.next, window.location.origin).search : null;
      if (page.results === undefined) break;
    }
    return results;
  }
};

const Session = {
  data: null,
  _loading: null,

  async load(force = false) {
    if (this.data && !force) return this.data;
    if (!Api.ONLINE) return null;
    this._loading = Api.get('/api/auth/session/').catch(() => null);
    this.data = await this._loading;
    this._loading = null;
    return this.data;
  },

  isAuthenticated() {
    return !!(this.data && this.data.user);
  },

  /* الصلاحيات تُقرأ من الخادم؛ العرض لا يمنح حقاً ولا يسلبه */
  can(code) {
    if (!this.data) return false;
    if (this.data.user && this.data.user.isSuperuser) return true;
    if (!code) return true;
    const codes = this.data.permissions || [];
    if (Array.isArray(code)) return code.some((c) => codes.includes(c));
    return codes.includes(code);
  },

  canAny(codes) {
    return !codes || codes.length === 0 || this.can(codes);
  },

  user() {
    return (this.data && this.data.user) || {};
  },

  school() {
    return (this.data && this.data.activeSchool) || null;
  },

  memberships() {
    return (this.data && this.data.memberships) || [];
  },

  initials() {
    const name = this.user().fullName || this.user().email || '';
    return name.trim().split(/\s+/).slice(0, 2).map((part) => part.slice(0, 2)).join(' ');
  },

  async login(email, password) {
    this.data = await Api.post('/api/auth/login/', { email, password });
    return this.data;
  },

  async logout() {
    await Api.post('/api/auth/logout/', {});
    this.data = null;
  },

  async switchSchool(schoolId) {
    this.data = await Api.post('/api/auth/school/', { school_id: schoolId });
    return this.data;
  },

  async goToLogin() {
    Router.navigate(Config.ROUTES.login);
  }
};
