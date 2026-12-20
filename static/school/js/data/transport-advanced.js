/* بيانات النقل المتقدمة — بيانات تجريبية مع تتبع حيّ */

const TransportAdvancedData = {
  routes: [
    {
      id: 1,
      name: 'الخط 1 - الكرادة',
      busId: 1,
      busNumber: 'BUS-001',
      driverId: 1,
      driverName: 'أحمد محمد',
      students: 45,
      capacity: 50,
      stops: ['الموقف الأول - الكرادة', 'الموقف الثاني - الجادرية', 'الموقف الثالث - المدرسة'],
      status: 'active',
      startTime: '07:00',
      endTime: '08:00',
      currentLocation: 'الموقف الثاني - الجادرية'
    },
    {
      id: 2,
      name: 'الخط 2 - المنصور',
      busId: 2,
      busNumber: 'BUS-002',
      driverId: 2,
      driverName: 'عمر علي',
      students: 38,
      capacity: 50,
      stops: ['الموقف الأول - المنصور', 'الموقف الثاني - اليرموك', 'الموقف الثالث - المدرسة'],
      status: 'active',
      startTime: '07:15',
      endTime: '08:15',
      currentLocation: 'في الطريق إلى الموقف الثاني'
    },
    {
      id: 3,
      name: 'الخط 3 - مدينة الصدر',
      busId: 3,
      busNumber: 'BUS-003',
      driverId: 3,
      driverName: 'ياسين حسن',
      students: 42,
      capacity: 50,
      stops: ['الموقف الأول - مدينة الصدر', 'الموقف الثاني - الحبيبية', 'الموقف الثالث - المدرسة'],
      status: 'active',
      startTime: '07:30',
      endTime: '08:30',
      currentLocation: 'عند المدرسة'
    },
    {
      id: 4,
      name: 'الخط 4 - الكاظمية',
      busId: 4,
      busNumber: 'BUS-004',
      driverId: 4,
      driverName: 'كريم جواد',
      students: 35,
      capacity: 50,
      stops: ['الموقف الأول - الكاظمية', 'الموقف الثاني - الغزالية', 'الموقف الثالث - المدرسة'],
      status: 'inactive',
      startTime: '07:00',
      endTime: '08:00',
      currentLocation: 'الكراج'
    }
  ],

  buses: [
    {
      id: 1,
      busNumber: 'BUS-001',
      plateNumber: '١٢٣٤٥ - بغداد',
      capacity: 50,
      model: 'تويوتا كوستر 2023',
      year: 2023,
      status: 'active',
      lastMaintenance: '2024-10-15',
      nextMaintenance: '2025-01-15',
      gpsEnabled: true,
      fuelType: 'ديزل'
    },
    {
      id: 2,
      busNumber: 'BUS-002',
      plateNumber: '٦٧٨٩٠ - البصرة',
      capacity: 50,
      model: 'تويوتا كوستر 2022',
      year: 2022,
      status: 'active',
      lastMaintenance: '2024-10-20',
      nextMaintenance: '2025-01-20',
      gpsEnabled: true,
      fuelType: 'ديزل'
    },
    {
      id: 3,
      busNumber: 'BUS-003',
      plateNumber: '١١٢٢٣ - بابل',
      capacity: 50,
      model: 'هيونداي كونتي 2023',
      year: 2023,
      status: 'active',
      lastMaintenance: '2024-10-10',
      nextMaintenance: '2025-01-10',
      gpsEnabled: true,
      fuelType: 'ديزل'
    },
    {
      id: 4,
      busNumber: 'BUS-004',
      plateNumber: '٤٤٥٥٦ - نينوى',
      capacity: 50,
      model: 'تويوتا كوستر 2021',
      year: 2021,
      status: 'maintenance',
      lastMaintenance: '2024-09-01',
      nextMaintenance: '2024-11-01',
      gpsEnabled: true,
      fuelType: 'ديزل'
    }
  ],

  drivers: [
    {
      id: 1,
      name: 'أحمد محمد',
      phone: '0770 123 4567',
      license: 'DRV-2024-001',
      licenseExpiry: '2025-12-31',
      assignedBusId: 1,
      assignedBus: 'BUS-001',
      status: 'active',
      experience: 5
    },
    {
      id: 2,
      name: 'عمر علي',
      phone: '0770 234 5678',
      license: 'DRV-2024-002',
      licenseExpiry: '2025-06-30',
      assignedBusId: 2,
      assignedBus: 'BUS-002',
      status: 'active',
      experience: 3
    },
    {
      id: 3,
      name: 'ياسين حسن',
      phone: '0770 345 6789',
      license: 'DRV-2024-003',
      licenseExpiry: '2025-12-31',
      assignedBusId: 3,
      assignedBus: 'BUS-003',
      status: 'active',
      experience: 7
    },
    {
      id: 4,
      name: 'كريم جواد',
      phone: '0770 456 7890',
      license: 'DRV-2024-004',
      licenseExpiry: '2025-09-30',
      assignedBusId: 4,
      assignedBus: 'BUS-004',
      status: 'on-leave',
      experience: 4
    }
  ],

  alerts: [
    {
      id: 1,
      busId: 1,
      busNumber: 'BUS-001',
      type: 'arrival',
      stop: 'الموقف الثاني - الجادرية',
      time: '07:45',
      status: 'sent',
      recipients: 45
    },
    {
      id: 2,
      busId: 2,
      busNumber: 'BUS-002',
      type: 'departure',
      stop: 'المدرسة',
      time: '14:30',
      status: 'pending',
      recipients: 38
    },
    {
      id: 3,
      busId: 3,
      busNumber: 'BUS-003',
      type: 'arrival',
      stop: 'المدرسة',
      time: '08:25',
      status: 'sent',
      recipients: 42
    }
  ],

  getRoutes() {
    return this.routes;
  },

  getBuses() {
    return this.buses;
  },

  getDrivers() {
    return this.drivers;
  },

  getAlerts() {
    return this.alerts;
  },

  getActiveBuses() {
    return this.buses.filter(b => b.status === 'active');
  },

  getBusesOnRoute() {
    return this.routes.filter(r => r.status === 'active' && r.currentLocation !== 'الكراج');
  },

  createRoute(routeData) {
    const newRoute = {
      id: this.routes.length + 1,
      ...routeData,
      students: 0,
      status: 'active'
    };
    this.routes.push(newRoute);
    return newRoute;
  },

  createBus(busData) {
    const newBus = {
      id: this.buses.length + 1,
      ...busData,
      status: 'active',
      gpsEnabled: true
    };
    this.buses.push(newBus);
    return newBus;
  },

  createDriver(driverData) {
    const newDriver = {
      id: this.drivers.length + 1,
      ...driverData,
      status: 'active'
    };
    this.drivers.push(newDriver);
    return newDriver;
  },

  updateRouteStatus(id, status) {
    const route = this.routes.find(r => r.id === id);
    if (route) {
      route.status = status;
      return route;
    }
    return null;
  },

  getStats() {
    const totalRoutes = this.routes.length;
    const activeBuses = this.buses.filter(b => b.status === 'active').length;
    const totalStudents = this.routes.reduce((sum, r) => sum + r.students, 0);
    const onRoute = this.getBusesOnRoute().length;

    return {
      routes: totalRoutes,
      active: activeBuses,
      students: totalStudents,
      onroute: onRoute
    };
  }
};
