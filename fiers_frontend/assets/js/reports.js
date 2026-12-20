window.ReportSystem = (function(){
  const STORAGE_KEY = 'reports';
  
  const generateRequestReport = (union, startDate, endDate) => {
    const requests = JSON.parse(localStorage.getItem('requests') || '[]');
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    
    const filtered = requests.filter(r => {
      const date = new Date(r.ts);
      const start = startDate ? new Date(startDate) : new Date(0);
      const end = endDate ? new Date(endDate) : new Date();
      return date >= start && date <= end && (!union || r.union === union);
    });
    
    const statusCounts = {
      new: filtered.filter(r => r.status === 'new').length,
      in_progress: filtered.filter(r => r.status === 'in_progress').length,
      confirmed: filtered.filter(r => r.status === 'confirmed').length,
      completed: filtered.filter(r => r.status === 'completed').length,
      cancelled: filtered.filter(r => r.status === 'cancelled').length
    };
    
    const unionCounts = {};
    filtered.forEach(r => {
      unionCounts[r.union] = (unionCounts[r.union] || 0) + 1;
    });
    
    const topStaff = {};
    filtered.forEach(r => {
      topStaff[r.pin] = (topStaff[r.pin] || 0) + 1;
    });
    
    const topStaffList = Object.entries(topStaff)
      .map(([pin, count]) => {
        const s = staff.find(st => st.pin === pin);
        return { name: s?.name || 'غير معروف', count, pin };
      })
      .sort((a, b) => b.count - a.count)
      .slice(0, 10);
    
    return {
      type: 'requests',
      period: { start: startDate, end: endDate },
      union,
      total: filtered.length,
      statusCounts,
      unionCounts,
      topStaff: topStaffList,
      generatedAt: Date.now()
    };
  };
  
  const generateFinancialReport = (union, startDate, endDate) => {
    const invoices = JSON.parse(localStorage.getItem('invoices') || '[]');
    
    const filtered = invoices.filter(i => {
      const date = new Date(i.ts);
      const start = startDate ? new Date(startDate) : new Date(0);
      const end = endDate ? new Date(endDate) : new Date();
      return date >= start && date <= end && (!union || i.union === union);
    });
    
    const paid = filtered.filter(i => i.status === 'paid');
    const unpaid = filtered.filter(i => i.status !== 'paid');
    
    const totalRevenue = paid.reduce((sum, i) => sum + (i.amount || 0), 0);
    const pendingRevenue = unpaid.reduce((sum, i) => sum + (i.amount || 0), 0);
    
    const unionRevenue = {};
    filtered.forEach(i => {
      if (!unionRevenue[i.union]) {
        unionRevenue[i.union] = { paid: 0, unpaid: 0, total: 0 };
      }
      if (i.status === 'paid') {
        unionRevenue[i.union].paid += i.amount || 0;
      } else {
        unionRevenue[i.union].unpaid += i.amount || 0;
      }
      unionRevenue[i.union].total += i.amount || 0;
    });
    
    const monthlyData = {};
    filtered.forEach(i => {
      const date = new Date(i.ts);
      const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
      if (!monthlyData[key]) {
        monthlyData[key] = { paid: 0, unpaid: 0, count: 0 };
      }
      if (i.status === 'paid') {
        monthlyData[key].paid += i.amount || 0;
      } else {
        monthlyData[key].unpaid += i.amount || 0;
      }
      monthlyData[key].count++;
    });
    
    return {
      type: 'financial',
      period: { start: startDate, end: endDate },
      union,
      totalInvoices: filtered.length,
      paidInvoices: paid.length,
      unpaidInvoices: unpaid.length,
      totalRevenue,
      pendingRevenue,
      unionRevenue,
      monthlyData,
      generatedAt: Date.now()
    };
  };
  
  const generateStaffReport = (union) => {
    const staff = JSON.parse(localStorage.getItem('staff') || '[]');
    const requests = JSON.parse(localStorage.getItem('requests') || '[]');
    const ratings = JSON.parse(localStorage.getItem('ratings') || '[]');
    
    const filtered = union ? staff.filter(s => s.union === union) : staff;
    
    const staffWithStats = filtered.map(s => {
      const staffRequests = requests.filter(r => r.pin === s.pin);
      const staffRatings = ratings.filter(r => r.staffPin === s.pin);
      const avgRating = staffRatings.length 
        ? staffRatings.reduce((sum, r) => sum + r.stars, 0) / staffRatings.length 
        : null;
      
      return {
        ...s,
        totalRequests: staffRequests.length,
        completedRequests: staffRequests.filter(r => r.status === 'completed').length,
        averageRating: avgRating,
        ratingCount: staffRatings.length
      };
    });
    
    const totalStaff = staffWithStats.length;
    const activeStaff = staffWithStats.filter(s => s.active).length;
    const totalRequests = staffWithStats.reduce((sum, s) => sum + s.totalRequests, 0);
    const avgRating = staffWithStats
      .filter(s => s.averageRating !== null)
      .reduce((sum, s) => sum + s.averageRating, 0) / 
      (staffWithStats.filter(s => s.averageRating !== null).length || 1);
    
    return {
      type: 'staff',
      union,
      totalStaff,
      activeStaff,
      totalRequests,
      averageRating: avgRating,
      staff: staffWithStats,
      generatedAt: Date.now()
    };
  };
  
  const generatePatientReport = (startDate, endDate) => {
    const patients = JSON.parse(localStorage.getItem('patients') || '[]');
    const requests = JSON.parse(localStorage.getItem('requests') || '[]');
    
    const filteredRequests = requests.filter(r => {
      const date = new Date(r.ts);
      const start = startDate ? new Date(startDate) : new Date(0);
      const end = endDate ? new Date(endDate) : new Date();
      return date >= start && date <= end;
    });
    
    const patientActivity = {};
    filteredRequests.forEach(r => {
      if (!patientActivity[r.patientId]) {
        patientActivity[r.patientId] = { count: 0, unions: new Set() };
      }
      patientActivity[r.patientId].count++;
      if (r.union) patientActivity[r.patientId].unions.add(r.union);
    });
    
    const activePatients = Object.keys(patientActivity).length;
    const totalRequests = filteredRequests.length;
    
    const unionPatientCounts = {};
    filteredRequests.forEach(r => {
      if (r.union) {
        unionPatientCounts[r.union] = (unionPatientCounts[r.union] || 0) + 1;
      }
    });
    
    return {
      type: 'patients',
      period: { start: startDate, end: endDate },
      totalPatients: patients.length,
      activePatients,
      totalRequests,
      unionPatientCounts,
      generatedAt: Date.now()
    };
  };
  
  const renderReportDashboard = (container, reportType, filters = {}) => {
    container.innerHTML = '';
    
    let report;
    switch (reportType) {
      case 'requests':
        report = generateRequestReport(filters.union, filters.startDate, filters.endDate);
        break;
      case 'financial':
        report = generateFinancialReport(filters.union, filters.startDate, filters.endDate);
        break;
      case 'staff':
        report = generateStaffReport(filters.union);
        break;
      case 'patients':
        report = generatePatientReport(filters.startDate, filters.endDate);
        break;
      default:
        container.innerHTML = '<div class="error">نوع التقرير غير صالح</div>';
        return;
    }
    
    const dashboard = document.createElement('div');
    dashboard.className = 'report-dashboard';
    
    const summary = document.createElement('div');
    summary.className = 'report-summary';
    
    if (reportType === 'requests') {
      summary.innerHTML = `
        <div class="stat-card">
          <div class="stat-value">${report.total}</div>
          <div class="stat-label">إجمالي الطلبات</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.statusCounts.new}</div>
          <div class="stat-label">جديد</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.statusCounts.in_progress + report.statusCounts.confirmed}</div>
          <div class="stat-label">قيد المعالجة</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.statusCounts.completed}</div>
          <div class="stat-label">مكتمل</div>
        </div>
      `;
    } else if (reportType === 'financial') {
      summary.innerHTML = `
        <div class="stat-card">
          <div class="stat-value">${report.totalRevenue.toLocaleString()}</div>
          <div class="stat-label">إجمالي الإيرادات (د.ع)</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.paidInvoices}</div>
          <div class="stat-label">فواتير مدفوعة</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.pendingRevenue.toLocaleString()}</div>
          <div class="stat-label">إيرادات معلقة (د.ع)</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.unpaidInvoices}</div>
          <div class="stat-label">فواتير غير مدفوعة</div>
        </div>
      `;
    } else if (reportType === 'staff') {
      summary.innerHTML = `
        <div class="stat-card">
          <div class="stat-value">${report.totalStaff}</div>
          <div class="stat-label">إجمالي الكوادر</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.activeStaff}</div>
          <div class="stat-label">كوادر نشطة</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.totalRequests}</div>
          <div class="stat-label">إجمالي الطلبات</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.averageRating.toFixed(1)}</div>
          <div class="stat-label">متوسط التقييم</div>
        </div>
      `;
    } else if (reportType === 'patients') {
      summary.innerHTML = `
        <div class="stat-card">
          <div class="stat-value">${report.totalPatients}</div>
          <div class="stat-label">إجمالي المرضى</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.activePatients}</div>
          <div class="stat-label">مرضى نشطون</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">${report.totalRequests}</div>
          <div class="stat-label">إجمالي الطلبات</div>
        </div>
      `;
    }
    
    dashboard.appendChild(summary);
    
    const chartContainer = document.createElement('div');
    chartContainer.className = 'chart-container';
    chartContainer.innerHTML = renderChart(report);
    dashboard.appendChild(chartContainer);
    
    const exportBtn = document.createElement('button');
    exportBtn.className = 'btn primary';
    exportBtn.textContent = '📥 تصدير التقرير';
    exportBtn.onclick = () => exportReport(report);
    dashboard.appendChild(exportBtn);
    
    container.appendChild(dashboard);
  };
  
  const renderChart = (report) => {
    if (report.type === 'requests') {
      const max = Math.max(...Object.values(report.statusCounts), 1);
      return `
        <h3>توزيع حالات الطلبات</h3>
        <div class="bar-chart">
          ${Object.entries(report.statusCounts).map(([status, count]) => `
            <div class="bar-item">
              <div class="bar-label">${status}</div>
              <div class="bar">
                <div class="bar-fill" style="width: ${(count / max) * 100}%"></div>
              </div>
              <div class="bar-value">${count}</div>
            </div>
          `).join('')}
        </div>
      `;
    } else if (report.type === 'financial') {
      const months = Object.entries(report.monthlyData).slice(-6);
      const max = Math.max(...months.map(([, data]) => data.paid + data.unpaid), 1);
      return `
        <h3>الإيرادات الشهرية (آخر 6 أشهر)</h3>
        <div class="bar-chart">
          ${months.map(([month, data]) => `
            <div class="bar-item">
              <div class="bar-label">${month}</div>
              <div class="bar">
                <div class="bar-fill paid" style="width: ${(data.paid / max) * 100}%"></div>
                <div class="bar-fill unpaid" style="width: ${(data.unpaid / max) * 100}%"></div>
              </div>
              <div class="bar-value">${(data.paid + data.unpaid).toLocaleString()}</div>
            </div>
          `).join('')}
        </div>
        <div class="chart-legend">
          <span class="legend-item"><span class="legend-color paid"></span> مدفوع</span>
          <span class="legend-item"><span class="legend-color unpaid"></span> غير مدفوع</span>
        </div>
      `;
    } else if (report.type === 'staff') {
      const topStaff = report.staff.slice(0, 10);
      const max = Math.max(...topStaff.map(s => s.totalRequests), 1);
      return `
        <h3>أكثر الكوادر نشاطاً</h3>
        <div class="bar-chart">
          ${topStaff.map(s => `
            <div class="bar-item">
              <div class="bar-label">${s.name.slice(0, 15)}</div>
              <div class="bar">
                <div class="bar-fill" style="width: ${(s.totalRequests / max) * 100}%"></div>
              </div>
              <div class="bar-value">${s.totalRequests}</div>
            </div>
          `).join('')}
        </div>
      `;
    }
    return '';
  };
  
  const exportReport = (report) => {
    const csvContent = generateCSV(report);
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `report-${report.type}-${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };
  
  const generateCSV = (report) => {
    if (report.type === 'requests') {
      let csv = 'الحالة,العدد\n';
      Object.entries(report.statusCounts).forEach(([status, count]) => {
        csv += `${status},${count}\n`;
      });
      return csv;
    } else if (report.type === 'financial') {
      let csv = 'الشهر,المدفوع,غير المدفوع,الإجمالي\n';
      Object.entries(report.monthlyData).forEach(([month, data]) => {
        csv += `${month},${data.paid},${data.unpaid},${data.paid + data.unpaid}\n`;
      });
      return csv;
    } else if (report.type === 'staff') {
      let csv = 'الاسم,طلبات,مكتمل,تقييم\n';
      report.staff.forEach(s => {
        csv += `${s.name},${s.totalRequests},${s.completedRequests},${s.averageRating || 'N/A'}\n`;
      });
      return csv;
    }
    return '';
  };
  
  return {
    generateRequestReport,
    generateFinancialReport,
    generateStaffReport,
    generatePatientReport,
    renderDashboard: renderReportDashboard,
    export: exportReport
  };
})();
