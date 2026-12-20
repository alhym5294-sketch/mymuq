window.DataManagement = (function(){
  const searchPatients = (query) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    if (!query) return patients;
    
    const lowerQuery = query.toLowerCase();
    return patients.filter(p => 
      p.name.toLowerCase().includes(lowerQuery) ||
      p.idNumber.includes(query) ||
      p.username.toLowerCase().includes(lowerQuery)
    );
  };
  
  const searchStaff = (query, union = null) => {
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    let filtered = union ? staff.filter(s => s.union === union) : staff;
    
    if (!query) return filtered;
    
    const lowerQuery = query.toLowerCase();
    return filtered.filter(s => 
      s.name.toLowerCase().includes(lowerQuery) ||
      s.pin.includes(query) ||
      s.idNumber.includes(query) ||
      s.username.toLowerCase().includes(lowerQuery) ||
      s.specialization?.toLowerCase().includes(lowerQuery)
    );
  };
  
  const searchRequests = (query, filters = {}) => {
    const requests = JSON.parse(localStorage.getItem('requests') || '[]');
    let filtered = requests;
    
    if (filters.status) {
      filtered = filtered.filter(r => r.status === filters.status);
    }
    
    if (filters.union) {
      filtered = filtered.filter(r => r.union === filters.union);
    }
    
    if (filters.patientId) {
      filtered = filtered.filter(r => r.patientId === filters.patientId);
    }
    
    if (filters.startDate) {
      filtered = filtered.filter(r => new Date(r.ts) >= new Date(filters.startDate));
    }
    
    if (filters.endDate) {
      filtered = filtered.filter(r => new Date(r.ts) <= new Date(filters.endDate));
    }
    
    if (!query) return filtered;
    
    const lowerQuery = query.toLowerCase();
    return filtered.filter(r => 
      r.text?.toLowerCase().includes(lowerQuery) ||
      r.pin?.includes(query)
    );
  };
  
  const filterPatients = (filters) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    return patients.filter(p => {
      if (filters.country && p.country !== filters.country) return false;
      if (filters.hasRecords && (!p.records || p.records.length === 0)) return false;
      return true;
    });
  };
  
  const filterStaff = (filters) => {
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    return staff.filter(s => {
      if (filters.union && s.union !== filters.union) return false;
      if (filters.active !== undefined && s.active !== filters.active) return false;
      if (filters.gender && s.gender !== filters.gender) return false;
      if (filters.minExperience && s.yearsExperience < filters.minExperience) return false;
      return true;
    });
  };
  
  const sortData = (data, field, direction = 'asc') => {
    return [...data].sort((a, b) => {
      let valA = a[field];
      let valB = b[field];
      
      if (typeof valA === 'string') valA = valA.toLowerCase();
      if (typeof valB === 'string') valB = valB.toLowerCase();
      
      if (valA < valB) return direction === 'asc' ? -1 : 1;
      if (valA > valB) return direction === 'asc' ? 1 : -1;
      return 0;
    });
  };
  
  const exportToCSV = (data, filename, headers) => {
    if (!data || data.length === 0) {
      alert('لا توجد بيانات للتصدير');
      return;
    }
    
    const csvContent = '\uFEFF' + 
      headers.join(',') + '\n' +
      data.map(row => 
        headers.map(header => {
          const value = row[header] ?? '';
          const strValue = String(value);
          return `"${strValue.replace(/"/g, '""')}"`;
        }).join(',')
      ).join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}-${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };
  
  const exportPatients = (filters = {}) => {
    const patients = filterPatients(filters);
    const headers = ['id', 'name', 'idNumber', 'username', 'country', 'records'];
    exportToCSV(patients, 'patients', headers);
  };
  
  const exportStaff = (filters = {}) => {
    const staff = filterStaff(filters);
    const headers = ['id', 'name', 'pin', 'union', 'specialization', 'yearsExperience', 'active'];
    exportToCSV(staff, 'staff', headers);
  };
  
  const exportRequests = (filters = {}) => {
    const requests = searchRequests('', filters);
    const headers = ['id', 'patientId', 'pin', 'status', 'union', 'text', 'ts'];
    exportToCSV(requests, 'requests', headers);
  };
  
  const exportInvoices = (filters = {}) => {
    const invoices = JSON.parse(localStorage.getItem('invoices') || '[]');
    let filtered = invoices;
    
    if (filters.status) {
      filtered = filtered.filter(i => i.status === filters.status);
    }
    
    if (filters.union) {
      filtered = filtered.filter(i => i.union === filters.union);
    }
    
    const headers = ['id', 'patientId', 'union', 'amount', 'status', 'ts'];
    exportToCSV(filtered, 'invoices', headers);
  };
  
  const renderSearchBar = (container, onSearch, placeholder = 'بحث...') => {
    container.innerHTML = `
      <div class="search-bar">
        <input type="text" class="search-input" placeholder="${placeholder}" />
        <button class="search-btn">🔍</button>
      </div>
    `;
    
    const input = container.querySelector('.search-input');
    const btn = container.querySelector('.search-btn');
    
    const performSearch = () => {
      onSearch(input.value);
    };
    
    input.oninput = () => performSearch();
    btn.onclick = () => performSearch();
    input.onkeypress = (e) => {
      if (e.key === 'Enter') performSearch();
    };
  };
  
  const renderFilterPanel = (container, filters, onFilterChange) => {
    container.innerHTML = '';
    
    const panel = document.createElement('div');
    panel.className = 'filter-panel';
    
    Object.entries(filters).forEach(([key, config]) => {
      const wrapper = document.createElement('div');
      wrapper.className = 'filter-item';
      
      const label = document.createElement('label');
      label.textContent = config.label;
      label.className = 'filter-label';
      
      let input;
      if (config.type === 'select') {
        input = document.createElement('select');
        input.className = 'filter-select';
        config.options.forEach(opt => {
          const option = document.createElement('option');
          option.value = opt.value;
          option.textContent = opt.label;
          input.appendChild(option);
        });
      } else if (config.type === 'date') {
        input = document.createElement('input');
        input.type = 'date';
        input.className = 'filter-date';
      } else if (config.type === 'number') {
        input = document.createElement('input');
        input.type = 'number';
        input.className = 'filter-number';
        if (config.min !== undefined) input.min = config.min;
        if (config.max !== undefined) input.max = config.max;
      } else {
        input = document.createElement('input');
        input.type = 'text';
        input.className = 'filter-text';
      }
      
      input.onchange = () => {
        const value = config.type === 'number' ? Number(input.value) : input.value;
        onFilterChange(key, value);
      };
      
      wrapper.appendChild(label);
      wrapper.appendChild(input);
      panel.appendChild(wrapper);
    });
    
    container.appendChild(panel);
  };
  
  const renderDataTable = (container, data, columns, onRowClick = null) => {
    container.innerHTML = '';
    
    if (!data || data.length === 0) {
      container.innerHTML = '<div class="no-data">لا توجد بيانات</div>';
      return;
    }
    
    const table = document.createElement('div');
    table.className = 'data-table';
    
    const header = document.createElement('div');
    header.className = 'table-header';
    columns.forEach(col => {
      const th = document.createElement('div');
      th.className = 'table-cell header';
      th.textContent = col.label;
      if (col.sortable) {
        th.style.cursor = 'pointer';
        th.onclick = () => {
          const direction = col.sortDirection === 'asc' ? 'desc' : 'asc';
          col.sortDirection = direction;
          const sorted = sortData(data, col.key, direction);
          renderDataTable(container, sorted, columns, onRowClick);
        };
      }
      header.appendChild(th);
    });
    table.appendChild(header);
    
    data.forEach(row => {
      const rowDiv = document.createElement('div');
      rowDiv.className = 'table-row';
      if (onRowClick) {
        rowDiv.style.cursor = 'pointer';
        rowDiv.onclick = () => onRowClick(row);
      }
      
      columns.forEach(col => {
        const cell = document.createElement('div');
        cell.className = 'table-cell';
        const value = row[col.key];
        
        if (col.render) {
          cell.innerHTML = col.render(value, row);
        } else {
          cell.textContent = value ?? '';
        }
        
        rowDiv.appendChild(cell);
      });
      
      table.appendChild(rowDiv);
    });
    
    container.appendChild(table);
  };
  
  const renderPagination = (container, data, itemsPerPage, onPageChange) => {
    container.innerHTML = '';
    
    const totalPages = Math.ceil(data.length / itemsPerPage);
    if (totalPages <= 1) return;
    
    const pagination = document.createElement('div');
    pagination.className = 'pagination';
    
    const prevBtn = document.createElement('button');
    prevBtn.className = 'page-btn';
    prevBtn.textContent = '← السابق';
    prevBtn.disabled = true;
    
    const nextBtn = document.createElement('button');
    nextBtn.className = 'page-btn';
    nextBtn.textContent = 'التالي →';
    
    const pageInfo = document.createElement('div');
    pageInfo.className = 'page-info';
    pageInfo.textContent = `صفحة 1 من ${totalPages}`;
    
    let currentPage = 1;
    
    const updateButtons = () => {
      prevBtn.disabled = currentPage === 1;
      nextBtn.disabled = currentPage === totalPages;
      pageInfo.textContent = `صفحة ${currentPage} من ${totalPages}`;
    };
    
    prevBtn.onclick = () => {
      if (currentPage > 1) {
        currentPage--;
        updateButtons();
        onPageChange(currentPage);
      }
    };
    
    nextBtn.onclick = () => {
      if (currentPage < totalPages) {
        currentPage++;
        updateButtons();
        onPageChange(currentPage);
      }
    };
    
    pagination.appendChild(prevBtn);
    pagination.appendChild(pageInfo);
    pagination.appendChild(nextBtn);
    container.appendChild(pagination);
  };
  
  return {
    searchPatients,
    searchStaff,
    searchRequests,
    filterPatients,
    filterStaff,
    sortData,
    exportPatients,
    exportStaff,
    exportRequests,
    exportInvoices,
    renderSearchBar,
    renderFilterPanel,
    renderDataTable,
    renderPagination
  };
})();
