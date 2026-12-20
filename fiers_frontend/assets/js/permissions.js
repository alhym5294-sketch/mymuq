window.PermissionsSystem = (function(){
  const STORAGE_KEY = 'permissions';
  const ROLES = {
    SUPER_ADMIN: 'super_admin',
    UNION_ADMIN: 'union_admin',
    STAFF: 'staff',
    PATIENT: 'patient'
  };
  
  const PERMISSIONS = {
    patients: {
      view: 'patients.view',
      create: 'patients.create',
      edit: 'patients.edit',
      delete: 'patients.delete',
      view_records: 'patients.view_records',
      edit_records: 'patients.edit_records'
    },
    staff: {
      view: 'staff.view',
      create: 'staff.create',
      edit: 'staff.edit',
      delete: 'staff.delete',
      manage: 'staff.manage'
    },
    requests: {
      view: 'requests.view',
      create: 'requests.create',
      edit: 'requests.edit',
      delete: 'requests.delete',
      assign: 'requests.assign'
    },
    invoices: {
      view: 'invoices.view',
      create: 'invoices.create',
      edit: 'invoices.edit',
      delete: 'invoices.delete',
      refund: 'invoices.refund'
    },
    reports: {
      view: 'reports.view',
      export: 'reports.export',
      advanced: 'reports.advanced'
    },
    settings: {
      view: 'settings.view',
      edit: 'settings.edit',
      manage_users: 'settings.manage_users'
    },
    communications: {
      send: 'communications.send',
      view_all: 'communications.view_all'
    }
  };
  
  const ROLE_PERMISSIONS = {
    [ROLES.SUPER_ADMIN]: Object.values(PERMISSIONS).flat(),
    [ROLES.UNION_ADMIN]: [
      ...PERMISSIONS.patients,
      ...PERMISSIONS.staff,
      ...PERMISSIONS.requests,
      ...PERMISSIONS.invoices,
      ...PERMISSIONS.reports.view,
      ...PERMISSIONS.reports.export
    ],
    [ROLES.STAFF]: [
      PERMISSIONS.patients.view,
      PERMISSIONS.patients.view_records,
      PERMISSIONS.requests.view,
      PERMISSIONS.requests.edit,
      PERMISSIONS.invoices.view,
      PERMISSIONS.communications.send
    ],
    [ROLES.PATIENT]: [
      PERMISSIONS.patients.view_records,
      PERMISSIONS.requests.create,
      PERMISSIONS.requests.view,
      PERMISSIONS.invoices.view,
      PERMISSIONS.communications.send
    ]
  };
  
  const getUserRole = (userId, userType) => {
    if (userType === 'admin') return ROLES.UNION_ADMIN;
    if (userType === 'staff') return ROLES.STAFF;
    if (userType === 'patient') return ROLES.PATIENT;
    return ROLES.PATIENT;
  };
  
  const hasPermission = (userId, userType, permission) => {
    const role = getUserRole(userId, userType);
    const rolePermissions = ROLE_PERMISSIONS[role] || [];
    return rolePermissions.includes(permission);
  };
  
  const hasAnyPermission = (userId, userType, permissions) => {
    return permissions.some(perm => hasPermission(userId, userType, perm));
  };
  
  const hasAllPermissions = (userId, userType, permissions) => {
    return permissions.every(perm => hasPermission(userId, userType, perm));
  };
  
  const assignCustomPermissions = (userId, permissions) => {
    const customPerms = JSON.parse(localStorage.getItem('custom_permissions') || '{}');
    customPerms[userId] = permissions;
    localStorage.setItem('custom_permissions', JSON.stringify(customPerms));
  };
  
  const getCustomPermissions = (userId) => {
    const customPerms = JSON.parse(localStorage.getItem('custom_permissions') || '{}');
    return customPerms[userId] || [];
  };
  
  const removeCustomPermissions = (userId) => {
    const customPerms = JSON.parse(localStorage.getItem('custom_permissions') || '{}');
    delete customPerms[userId];
    localStorage.setItem('custom_permissions', JSON.stringify(customPerms));
  };
  
  const checkPermission = (userId, userType, permission) => {
    const customPerms = getCustomPermissions(userId);
    if (customPerms.length > 0) {
      return customPerms.includes(permission);
    }
    return hasPermission(userId, userType, permission);
  };
  
  const renderPermissionGuard = (element, userId, userType, requiredPermissions) => {
    const hasAccess = Array.isArray(requiredPermissions)
      ? hasAnyPermission(userId, userType, requiredPermissions)
      : checkPermission(userId, userType, requiredPermissions);
    
    if (!hasAccess) {
      element.style.display = 'none';
      return false;
    }
    
    return true;
  };
  
  const renderPermissionBadge = (container, userId, userType) => {
    container.innerHTML = '';
    
    const role = getUserRole(userId, userType);
    const badge = document.createElement('span');
    badge.className = 'permission-badge';
    
    const roleLabels = {
      [ROLES.SUPER_ADMIN]: 'مسؤول النظام',
      [ROLES.UNION_ADMIN]: 'مدير النقابة',
      [ROLES.STAFF]: 'كادر طبي',
      [ROLES.PATIENT]: 'مريض'
    };
    
    badge.textContent = roleLabels[role] || role;
    container.appendChild(badge);
  };
  
  const renderPermissionMatrix = (container, userId, userType) => {
    container.innerHTML = '';
    
    const role = getUserRole(userId, userType);
    const rolePermissions = ROLE_PERMISSIONS[role] || [];
    
    const matrix = document.createElement('div');
    matrix.className = 'permission-matrix';
    
    Object.entries(PERMISSIONS).forEach(([category, perms]) => {
      const categoryDiv = document.createElement('div');
      categoryDiv.className = 'permission-category';
      
      const categoryTitle = document.createElement('div');
      categoryTitle.className = 'category-title';
      categoryTitle.textContent = category;
      categoryDiv.appendChild(categoryTitle);
      
      const permsList = document.createElement('div');
      permsList.className = 'permissions-list';
      
      perms.forEach(perm => {
        const permItem = document.createElement('div');
        permItem.className = 'permission-item';
        
        const hasIt = rolePermissions.includes(perm);
        
        permItem.innerHTML = `
          <span class="perm-name">${perm}</span>
          <span class="perm-status ${hasIt ? 'granted' : 'denied'}">
            ${hasIt ? '✓' : '✗'}
          </span>
        `;
        
        permsList.appendChild(permItem);
      });
      
      categoryDiv.appendChild(permsList);
      matrix.appendChild(categoryDiv);
    });
    
    container.appendChild(matrix);
  };
  
  const renderPermissionEditor = (container, userId, onSave) => {
    container.innerHTML = '';
    
    const customPerms = getCustomPermissions(userId);
    
    const editor = document.createElement('div');
    editor.className = 'permission-editor';
    
    Object.entries(PERMISSIONS).forEach(([category, perms]) => {
      const categoryDiv = document.createElement('div');
      categoryDiv.className = 'editor-category';
      
      const categoryTitle = document.createElement('div');
      categoryTitle.className = 'category-title';
      categoryTitle.textContent = category;
      categoryDiv.appendChild(categoryTitle);
      
      const permsList = document.createElement('div');
      permsList.className = 'editor-permissions-list';
      
      perms.forEach(perm => {
        const permItem = document.createElement('label');
        permItem.className = 'editor-permission-item';
        
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.className = 'perm-checkbox';
        checkbox.value = perm;
        checkbox.checked = customPerms.includes(perm);
        
        const label = document.createElement('span');
        label.textContent = perm;
        
        permItem.appendChild(checkbox);
        permItem.appendChild(label);
        permsList.appendChild(permItem);
      });
      
      categoryDiv.appendChild(permsList);
      editor.appendChild(categoryDiv);
    });
    
    const saveBtn = document.createElement('button');
    saveBtn.className = 'btn primary';
    saveBtn.textContent = 'حفظ الأذونات';
    saveBtn.onclick = () => {
      const checkboxes = editor.querySelectorAll('.perm-checkbox:checked');
      const selectedPerms = Array.from(checkboxes).map(cb => cb.value);
      assignCustomPermissions(userId, selectedPerms);
      onSave(selectedPerms);
    };
    
    editor.appendChild(saveBtn);
    container.appendChild(editor);
  };
  
  const createAuditLog = (action, userId, userType, details = {}) => {
    const auditLogs = JSON.parse(localStorage.getItem('audit_logs') || '[]');
    
    const log = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      action,
      userId,
      userType,
      timestamp: Date.now(),
      details,
      ipAddress: 'local'
    };
    
    auditLogs.push(log);
    
    const maxLogs = 1000;
    if (auditLogs.length > maxLogs) {
      auditLogs.splice(0, auditLogs.length - maxLogs);
    }
    
    localStorage.setItem('audit_logs', JSON.stringify(auditLogs));
  };
  
  const getAuditLogs = (filters = {}) => {
    const auditLogs = JSON.parse(localStorage.getItem('audit_logs') || '[]');
    let filtered = auditLogs;
    
    if (filters.userId) {
      filtered = filtered.filter(log => log.userId === filters.userId);
    }
    
    if (filters.action) {
      filtered = filtered.filter(log => log.action === filters.action);
    }
    
    if (filters.startDate) {
      filtered = filtered.filter(log => new Date(log.timestamp) >= new Date(filters.startDate));
    }
    
    if (filters.endDate) {
      filtered = filtered.filter(log => new Date(log.timestamp) <= new Date(filters.endDate));
    }
    
    return filtered.sort((a, b) => b.timestamp - a.timestamp);
  };
  
  return {
    ROLES,
    PERMISSIONS,
    getUserRole,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    assignCustomPermissions,
    getCustomPermissions,
    removeCustomPermissions,
    checkPermission,
    renderGuard: renderPermissionGuard,
    renderBadge: renderPermissionBadge,
    renderMatrix: renderPermissionMatrix,
    renderEditor: renderPermissionEditor,
    createAuditLog,
    getAuditLogs
  };
})();
