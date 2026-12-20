// إدارة الرحلات المدرسية
class TripManagement {
    constructor() {
        this.trips = JSON.parse(localStorage.getItem('trips')) || [];
        this.enrollments = JSON.parse(localStorage.getItem('enrollments')) || [];
        this.vehicles = JSON.parse(localStorage.getItem('vehicles')) || [];
        this.currentTrip = null;
        this.currentEnrollment = null;
        this.currentVehicle = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadInitialData();
        this.renderOverview();
        this.initCharts();
    }

    bindEvents() {
        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                this.switchTab(item.dataset.tab);
            });
        });

        // Trip Modal
        document.getElementById('newTripBtn').addEventListener('click', () => this.openTripModal());
        document.getElementById('closeModal').addEventListener('click', () => this.closeTripModal());
        document.getElementById('cancelBtn').addEventListener('click', () => this.closeTripModal());
        document.getElementById('tripForm').addEventListener('submit', (e) => this.handleTripSubmit(e));

        // Enrollment Modal
        document.getElementById('closeEnrollmentModal').addEventListener('click', () => this.closeEnrollmentModal());
        document.getElementById('cancelEnrollmentBtn').addEventListener('click', () => this.closeEnrollmentModal());
        document.getElementById('enrollmentForm').addEventListener('submit', (e) => this.handleEnrollmentSubmit(e));

        // Vehicle Modal
        document.getElementById('newVehicleBtn').addEventListener('click', () => this.openVehicleModal());
        document.getElementById('closeVehicleModal').addEventListener('click', () => this.closeVehicleModal());
        document.getElementById('cancelVehicleBtn').addEventListener('click', () => this.closeVehicleModal());
        document.getElementById('vehicleForm').addEventListener('submit', (e) => this.handleVehicleSubmit(e));

        // Filters
        document.getElementById('tripSearch').addEventListener('input', () => this.filterTrips());
        document.getElementById('statusFilter').addEventListener('change', () => this.filterTrips());
        document.getElementById('categoryFilter').addEventListener('change', () => this.filterTrips());
        document.getElementById('dateFilter').addEventListener('change', () => this.filterTrips());

        document.getElementById('enrollmentSearch').addEventListener('input', () => this.filterEnrollments());
        document.getElementById('tripFilter').addEventListener('change', () => this.filterEnrollments());
        document.getElementById('paymentFilter').addEventListener('change', () => this.filterEnrollments());

        // Export
        document.getElementById('exportBtn').addEventListener('click', () => this.exportData());

        // Reports
        document.getElementById('generateReportBtn').addEventListener('click', () => this.generateReport());
        document.getElementById('printReportBtn').addEventListener('click', () => this.printReport());
    }

    loadInitialData() {
        // Load sample data if empty
        if (this.trips.length === 0) {
            this.trips = [
                {
                    id: 1,
                    name: 'رحلة المتحف الوطني',
                    category: 'educational',
                    destination: 'المتحف الوطني',
                    date: '2024-03-15',
                    departure_time: '08:00',
                    return_time: '14:00',
                    price: 50,
                    max_participants: 40,
                    min_participants: 20,
                    current_participants: 35,
                    description: 'رحلة تعليمية للمتحف الوطني لاستكشاف التاريخ والثقافة',
                    vehicle: 1,
                    supervisors: 'أحمد محمد، فاطمة علي',
                    notes: 'يجب ارتداء الزي المدرسي',
                    status: 'open',
                    created_at: new Date().toISOString()
                },
                {
                    id: 2,
                    name: 'رحلة الحديقة العامة',
                    category: 'recreational',
                    destination: 'الحديقة العامة',
                    date: '2024-03-20',
                    departure_time: '09:00',
                    return_time: '16:00',
                    price: 30,
                    max_participants: 50,
                    min_participants: 25,
                    current_participants: 45,
                    description: 'رحلة ترفيهية للحديقة العامة مع الأنشطة المختلفة',
                    vehicle: 2,
                    supervisors: 'خالد سعيد، منى حسن',
                    notes: 'إحضار الطعام والماء',
                    status: 'open',
                    created_at: new Date().toISOString()
                }
            ];
            this.saveTrips();
        }

        if (this.vehicles.length === 0) {
            this.vehicles = [
                {
                    id: 1,
                    plate_number: 'ABC-1234',
                    vehicle_type: 'bus',
                    capacity: 45,
                    model: 'مرسيدس',
                    driver_name: 'محمد أحمد',
                    driver_phone: '0501234567',
                    status: 'available',
                    created_at: new Date().toISOString()
                },
                {
                    id: 2,
                    plate_number: 'XYZ-5678',
                    vehicle_type: 'bus',
                    capacity: 50,
                    model: 'فولفو',
                    driver_name: 'أحمد علي',
                    driver_phone: '0509876543',
                    status: 'available',
                    created_at: new Date().toISOString()
                }
            ];
            this.saveVehicles();
        }

        if (this.enrollments.length === 0) {
            this.enrollments = [
                {
                    id: 1,
                    student_id: 1,
                    student_name: 'عمر محمد',
                    trip_id: 1,
                    trip_name: 'رحلة المتحف الوطني',
                    enrollment_date: new Date().toISOString(),
                    payment_status: 'paid',
                    notes: '',
                    status: 'confirmed'
                },
                {
                    id: 2,
                    student_id: 2,
                    student_name: 'سارة أحمد',
                    trip_id: 1,
                    trip_name: 'رحلة المتحف الوطني',
                    enrollment_date: new Date().toISOString(),
                    payment_status: 'paid',
                    notes: '',
                    status: 'confirmed'
                }
            ];
            this.saveEnrollments();
        }

        this.populateVehicleSelect();
        this.populateTripSelect();
        this.populateStudentSelect();
    }

    switchTab(tabName) {
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(`${tabName}-tab`).classList.add('active');

        if (tabName === 'trips') {
            this.renderTrips();
        } else if (tabName === 'enrollments') {
            this.renderEnrollments();
        } else if (tabName === 'vehicles') {
            this.renderVehicles();
        }
    }

    renderOverview() {
        // Update stats
        document.getElementById('totalTrips').textContent = this.trips.length;
        document.getElementById('totalEnrollments').textContent = this.enrollments.length;
        document.getElementById('totalVehicles').textContent = this.vehicles.length;

        const totalRevenue = this.enrollments
            .filter(e => e.payment_status === 'paid')
            .reduce((sum, e) => {
                const trip = this.trips.find(t => t.id === e.trip_id);
                return sum + (trip ? trip.price : 0);
            }, 0);
        document.getElementById('totalRevenue').textContent = totalRevenue.toLocaleString() + ' ر.س';

        // Render upcoming trips
        const upcomingTrips = this.trips
            .filter(t => t.status === 'open' || t.status === 'planned')
            .sort((a, b) => new Date(a.date) - new Date(b.date))
            .slice(0, 5);

        const upcomingTripsContainer = document.getElementById('upcomingTrips');
        upcomingTripsContainer.innerHTML = upcomingTrips.map(trip => `
            <div class="trip-item">
                <div class="trip-info">
                    <h4>${Utils.escapeHtml(trip.name)}</h4>
                    <p>${Utils.escapeHtml(trip.destination)} - ${Utils.escapeHtml(this.formatDate(trip.date))}</p>
                </div>
                <span class="trip-status status-${Utils.escapeHtml(trip.status)}">${Utils.escapeHtml(this.getStatusLabel(trip.status))}</span>
            </div>
        `).join('');
    }

    initCharts() {
        if (typeof Chart === 'undefined') return;
        const statusCanvas = document.getElementById('statusChart');
        const enrollmentCanvas = document.getElementById('enrollmentChart');
        if (!statusCanvas || !enrollmentCanvas) return;
        // Status Chart
        const statusCtx = statusCanvas.getContext('2d');
        const statusData = this.getStatusData();
        new Chart(statusCtx, {
            type: 'doughnut',
            data: {
                labels: statusData.labels,
                datasets: [{
                    data: statusData.values,
                    backgroundColor: ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe']
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });

        // Enrollment Chart
        const enrollmentCtx = enrollmentCanvas.getContext('2d');
        const enrollmentData = this.getEnrollmentData();
        new Chart(enrollmentCtx, {
            type: 'bar',
            data: {
                labels: enrollmentData.labels,
                datasets: [{
                    label: 'عدد التسجيلات',
                    data: enrollmentData.values,
                    backgroundColor: '#667eea'
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    getStatusData() {
        const statusCounts = {};
        this.trips.forEach(trip => {
            statusCounts[trip.status] = (statusCounts[trip.status] || 0) + 1;
        });

        return {
            labels: Object.keys(statusCounts).map(s => this.getStatusLabel(s)),
            values: Object.values(statusCounts)
        };
    }

    getEnrollmentData() {
        const monthlyData = {};
        this.enrollments.forEach(enrollment => {
            const month = new Date(enrollment.enrollment_date).toLocaleDateString('ar-SA', { month: 'long' });
            monthlyData[month] = (monthlyData[month] || 0) + 1;
        });

        return {
            labels: Object.keys(monthlyData),
            values: Object.values(monthlyData)
        };
    }

    getStatusLabel(status) {
        const labels = {
            'planned': 'مخطط',
            'open': 'مفتوح',
            'closed': 'مغلق',
            'completed': 'مكتمل',
            'cancelled': 'ملغي'
        };
        return labels[status] || status;
    }

    getCategoryLabel(category) {
        const labels = {
            'educational': 'تعليمية',
            'recreational': 'ترفيهية',
            'sports': 'رياضية',
            'cultural': 'ثقافية'
        };
        return labels[category] || category;
    }

    formatDate(dateStr) {
        return new Date(dateStr).toLocaleDateString('ar-SA');
    }

    // Trip Methods
    openTripModal(trip = null) {
        this.currentTrip = trip;
        const modal = document.getElementById('tripModal');
        const form = document.getElementById('tripForm');
        const title = document.getElementById('modalTitle');

        if (trip) {
            title.textContent = 'تعديل الرحلة';
            form.name.value = trip.name;
            form.category.value = trip.category;
            form.destination.value = trip.destination;
            form.date.value = trip.date;
            form.departure_time.value = trip.departure_time;
            form.return_time.value = trip.return_time;
            form.price.value = trip.price;
            form.max_participants.value = trip.max_participants;
            form.min_participants.value = trip.min_participants || '';
            form.description.value = trip.description || '';
            form.vehicle.value = trip.vehicle || '';
            form.supervisors.value = trip.supervisors || '';
            form.notes.value = trip.notes || '';
        } else {
            title.textContent = 'رحلة جديدة';
            form.reset();
        }

        modal.classList.add('active');
    }

    closeTripModal() {
        document.getElementById('tripModal').classList.remove('active');
        this.currentTrip = null;
    }

    handleTripSubmit(e) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData(form);

        const tripData = {
            name: formData.get('name'),
            category: formData.get('category'),
            destination: formData.get('destination'),
            date: formData.get('date'),
            departure_time: formData.get('departure_time'),
            return_time: formData.get('return_time'),
            price: parseFloat(formData.get('price')),
            max_participants: parseInt(formData.get('max_participants')),
            min_participants: formData.get('min_participants') ? parseInt(formData.get('min_participants')) : null,
            description: formData.get('description'),
            vehicle: formData.get('vehicle') ? parseInt(formData.get('vehicle')) : null,
            supervisors: formData.get('supervisors'),
            notes: formData.get('notes'),
            status: 'planned',
            current_participants: 0
        };

        if (this.currentTrip) {
            const index = this.trips.findIndex(t => t.id === this.currentTrip.id);
            tripData.id = this.currentTrip.id;
            tripData.current_participants = this.currentTrip.current_participants;
            tripData.status = this.currentTrip.status;
            tripData.created_at = this.currentTrip.created_at;
            this.trips[index] = tripData;
            this.showToast('تم تحديث الرحلة بنجاح', 'success');
        } else {
            tripData.id = Date.now();
            tripData.created_at = new Date().toISOString();
            this.trips.push(tripData);
            this.showToast('تم إضافة الرحلة بنجاح', 'success');
        }

        this.saveTrips();
        this.closeTripModal();
        this.renderTrips();
        this.renderOverview();
    }

    renderTrips() {
        const tbody = document.getElementById('tripsTableBody');
        tbody.innerHTML = this.trips.map(trip => `
            <tr>
                <td>${Utils.escapeHtml(trip.name)}</td>
                <td>${Utils.escapeHtml(this.getCategoryLabel(trip.category))}</td>
                <td>${Utils.escapeHtml(trip.destination)}</td>
                <td>${Utils.escapeHtml(this.formatDate(trip.date))}</td>
                <td>${trip.price} ر.س</td>
                <td>${trip.current_participants}/${trip.max_participants}</td>
                <td><span class="trip-status status-${Utils.escapeHtml(trip.status)}">${Utils.escapeHtml(this.getStatusLabel(trip.status))}</span></td>
                <td>
                    <button class="btn btn-sm btn-success" onclick="tripManagement.openTripModal(tripManagement.trips.find(t => t.id === ${trip.id}))">تعديل</button>
                    <button class="btn btn-sm btn-danger" onclick="tripManagement.deleteTrip(${trip.id})">حذف</button>
                </td>
            </tr>
        `).join('');
    }

    filterTrips() {
        const search = document.getElementById('tripSearch').value.toLowerCase();
        const status = document.getElementById('statusFilter').value;
        const category = document.getElementById('categoryFilter').value;
        const date = document.getElementById('dateFilter').value;

        let filtered = this.trips.filter(trip => {
            const matchSearch = trip.name.toLowerCase().includes(search) ||
                               trip.destination.toLowerCase().includes(search);
            const matchStatus = !status || trip.status === status;
            const matchCategory = !category || trip.category === category;
            const matchDate = !date || trip.date === date;

            return matchSearch && matchStatus && matchCategory && matchDate;
        });

        const tbody = document.getElementById('tripsTableBody');
        tbody.innerHTML = filtered.map(trip => `
            <tr>
                <td>${Utils.escapeHtml(trip.name)}</td>
                <td>${Utils.escapeHtml(this.getCategoryLabel(trip.category))}</td>
                <td>${Utils.escapeHtml(trip.destination)}</td>
                <td>${Utils.escapeHtml(this.formatDate(trip.date))}</td>
                <td>${trip.price} ر.س</td>
                <td>${trip.current_participants}/${trip.max_participants}</td>
                <td><span class="trip-status status-${Utils.escapeHtml(trip.status)}">${Utils.escapeHtml(this.getStatusLabel(trip.status))}</span></td>
                <td>
                    <button class="btn btn-sm btn-success" onclick="tripManagement.openTripModal(tripManagement.trips.find(t => t.id === ${trip.id}))">تعديل</button>
                    <button class="btn btn-sm btn-danger" onclick="tripManagement.deleteTrip(${trip.id})">حذف</button>
                </td>
            </tr>
        `).join('');
    }

    deleteTrip(id) {
        if (confirm('هل أنت متأكد من حذف هذه الرحلة؟')) {
            this.trips = this.trips.filter(t => t.id !== id);
            this.saveTrips();
            this.renderTrips();
            this.renderOverview();
            this.showToast('تم حذف الرحلة بنجاح', 'success');
        }
    }

    // Enrollment Methods
    openEnrollmentModal() {
        document.getElementById('enrollmentModal').classList.add('active');
    }

    closeEnrollmentModal() {
        document.getElementById('enrollmentModal').classList.remove('active');
    }

    handleEnrollmentSubmit(e) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData(form);

        const studentId = parseInt(formData.get('student'));
        const tripId = parseInt(formData.get('trip'));
        const student = document.querySelector(`#studentSelect option[value="${studentId}"]`);
        const trip = this.trips.find(t => t.id === tripId);

        const enrollmentData = {
            id: Date.now(),
            student_id: studentId,
            student_name: student ? student.textContent : '',
            trip_id: tripId,
            trip_name: trip ? trip.name : '',
            enrollment_date: new Date().toISOString(),
            payment_status: formData.get('payment_status'),
            notes: formData.get('notes'),
            status: 'confirmed'
        };

        this.enrollments.push(enrollmentData);

        // Update trip participants
        if (trip) {
            trip.current_participants++;
            this.saveTrips();
        }

        this.saveEnrollments();
        this.closeEnrollmentModal();
        this.renderEnrollments();
        this.renderOverview();
        this.showToast('تم التسجيل بنجاح', 'success');
    }

    renderEnrollments() {
        const tbody = document.getElementById('enrollmentsTableBody');
        tbody.innerHTML = this.enrollments.map(enrollment => `
            <tr>
                <td>${Utils.escapeHtml(enrollment.student_name)}</td>
                <td>${Utils.escapeHtml(enrollment.trip_name)}</td>
                <td>${Utils.escapeHtml(this.formatDate(enrollment.enrollment_date))}</td>
                <td>${enrollment.payment_status === 'paid' ? 'مدفوع' : 'معلق'}</td>
                <td>${enrollment.status === 'confirmed' ? 'مؤكد' : 'غير مؤكد'}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="tripManagement.deleteEnrollment(${enrollment.id})">حذف</button>
                </td>
            </tr>
        `).join('');
    }

    filterEnrollments() {
        const search = document.getElementById('enrollmentSearch').value.toLowerCase();
        const trip = document.getElementById('tripFilter').value;
        const payment = document.getElementById('paymentFilter').value;

        let filtered = this.enrollments.filter(enrollment => {
            const matchSearch = enrollment.student_name.toLowerCase().includes(search) ||
                               enrollment.trip_name.toLowerCase().includes(search);
            const matchTrip = !trip || enrollment.trip_id === parseInt(trip);
            const matchPayment = !payment || enrollment.payment_status === payment;

            return matchSearch && matchTrip && matchPayment;
        });

        const tbody = document.getElementById('enrollmentsTableBody');
        tbody.innerHTML = filtered.map(enrollment => `
            <tr>
                <td>${Utils.escapeHtml(enrollment.student_name)}</td>
                <td>${Utils.escapeHtml(enrollment.trip_name)}</td>
                <td>${Utils.escapeHtml(this.formatDate(enrollment.enrollment_date))}</td>
                <td>${enrollment.payment_status === 'paid' ? 'مدفوع' : 'معلق'}</td>
                <td>${enrollment.status === 'confirmed' ? 'مؤكد' : 'غير مؤكد'}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="tripManagement.deleteEnrollment(${enrollment.id})">حذف</button>
                </td>
            </tr>
        `).join('');
    }

    deleteEnrollment(id) {
        if (confirm('هل أنت متأكد من حذف هذا التسجيل؟')) {
            const enrollment = this.enrollments.find(e => e.id === id);
            if (enrollment) {
                const trip = this.trips.find(t => t.id === enrollment.trip_id);
                if (trip && trip.current_participants > 0) {
                    trip.current_participants--;
                    this.saveTrips();
                }
            }

            this.enrollments = this.enrollments.filter(e => e.id !== id);
            this.saveEnrollments();
            this.renderEnrollments();
            this.renderOverview();
            this.showToast('تم حذف التسجيل بنجاح', 'success');
        }
    }

    // Vehicle Methods
    openVehicleModal(vehicle = null) {
        this.currentVehicle = vehicle;
        const modal = document.getElementById('vehicleModal');
        const form = document.getElementById('vehicleForm');
        const title = document.getElementById('vehicleModalTitle');

        if (vehicle) {
            title.textContent = 'تعديل المركبة';
            form.plate_number.value = vehicle.plate_number;
            form.vehicle_type.value = vehicle.vehicle_type;
            form.capacity.value = vehicle.capacity;
            form.model.value = vehicle.model || '';
            form.driver_name.value = vehicle.driver_name || '';
            form.driver_phone.value = vehicle.driver_phone || '';
            form.status.value = vehicle.status;
        } else {
            title.textContent = 'مركبة جديدة';
            form.reset();
        }

        modal.classList.add('active');
    }

    closeVehicleModal() {
        document.getElementById('vehicleModal').classList.remove('active');
        this.currentVehicle = null;
    }

    handleVehicleSubmit(e) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData(form);

        const vehicleData = {
            plate_number: formData.get('plate_number'),
            vehicle_type: formData.get('vehicle_type'),
            capacity: parseInt(formData.get('capacity')),
            model: formData.get('model'),
            driver_name: formData.get('driver_name'),
            driver_phone: formData.get('driver_phone'),
            status: formData.get('status')
        };

        if (this.currentVehicle) {
            const index = this.vehicles.findIndex(v => v.id === this.currentVehicle.id);
            vehicleData.id = this.currentVehicle.id;
            vehicleData.created_at = this.currentVehicle.created_at;
            this.vehicles[index] = vehicleData;
            this.showToast('تم تحديث المركبة بنجاح', 'success');
        } else {
            vehicleData.id = Date.now();
            vehicleData.created_at = new Date().toISOString();
            this.vehicles.push(vehicleData);
            this.showToast('تم إضافة المركبة بنجاح', 'success');
        }

        this.saveVehicles();
        this.closeVehicleModal();
        this.renderVehicles();
        this.populateVehicleSelect();
    }

    renderVehicles() {
        const grid = document.getElementById('vehiclesGrid');
        grid.innerHTML = this.vehicles.map(vehicle => `
            <div class="vehicle-card">
                <div class="vehicle-header">
                    <h4>${Utils.escapeHtml(vehicle.plate_number)}</h4>
                    <span class="trip-status status-${Utils.escapeHtml(vehicle.status)}">${Utils.escapeHtml(this.getVehicleStatusLabel(vehicle.status))}</span>
                </div>
                <div class="vehicle-info">
                    <p><strong>النوع:</strong> ${Utils.escapeHtml(this.getVehicleTypeLabel(vehicle.vehicle_type))}</p>
                    <p><strong>السعة:</strong> ${vehicle.capacity} راكب</p>
                    <p><strong>الموديل:</strong> ${Utils.escapeHtml(vehicle.model || '-')}</p>
                    <p><strong>السائق:</strong> ${Utils.escapeHtml(vehicle.driver_name || '-')}</p>
                    <p><strong>رقم السائق:</strong> ${Utils.escapeHtml(vehicle.driver_phone || '-')}</p>
                </div>
                <div class="vehicle-actions">
                    <button class="btn btn-sm btn-success" onclick="tripManagement.openVehicleModal(tripManagement.vehicles.find(v => v.id === ${vehicle.id}))">تعديل</button>
                    <button class="btn btn-sm btn-danger" onclick="tripManagement.deleteVehicle(${vehicle.id})">حذف</button>
                </div>
            </div>
        `).join('');
    }

    getVehicleStatusLabel(status) {
        const labels = {
            'available': 'متاحة',
            'busy': 'مشغولة',
            'maintenance': 'صيانة',
            'unavailable': 'غير متاحة'
        };
        return labels[status] || status;
    }

    getVehicleTypeLabel(type) {
        const labels = {
            'bus': 'حافلة',
            'minibus': 'ميني باص',
            'van': 'شاحنة صغيرة',
            'car': 'سيارة'
        };
        return labels[type] || type;
    }

    deleteVehicle(id) {
        if (confirm('هل أنت متأكد من حذف هذه المركبة؟')) {
            this.vehicles = this.vehicles.filter(v => v.id !== id);
            this.saveVehicles();
            this.renderVehicles();
            this.populateVehicleSelect();
            this.showToast('تم حذف المركبة بنجاح', 'success');
        }
    }

    // Helper Methods
    populateVehicleSelect() {
        const select = document.getElementById('vehicleSelect');
        select.innerHTML = '<option value="">اختر مركبة</option>' +
            this.vehicles.map(v => `<option value="${Utils.escapeHtml(v.id)}">${Utils.escapeHtml(v.plate_number)} - ${Utils.escapeHtml(this.getVehicleTypeLabel(v.vehicle_type))}</option>`).join('');
    }

    populateTripSelect() {
        const select = document.getElementById('tripFilter');
        select.innerHTML = '<option value="">كل الرحلات</option>' +
            this.trips.map(t => `<option value="${Utils.escapeHtml(t.id)}">${Utils.escapeHtml(t.name)}</option>`).join('');

        const tripSelect = document.getElementById('tripSelect');
        tripSelect.innerHTML = '<option value="">اختر رحلة</option>' +
            this.trips.filter(t => t.status === 'open').map(t => `<option value="${Utils.escapeHtml(t.id)}">${Utils.escapeHtml(t.name)}</option>`).join('');
    }

    populateStudentSelect() {
        const select = document.getElementById('studentSelect');
        select.innerHTML = '<option value="">اختر طالب</option>' +
            `
            <option value="1">عمر محمد</option>
            <option value="2">سارة أحمد</option>
            <option value="3">خالد سعيد</option>
            <option value="4">منى حسن</option>
            <option value="5">يوسف علي</option>
            `.trim();
    }

    saveTrips() {
        localStorage.setItem('trips', JSON.stringify(this.trips));
    }

    saveEnrollments() {
        localStorage.setItem('enrollments', JSON.stringify(this.enrollments));
    }

    saveVehicles() {
        localStorage.setItem('vehicles', JSON.stringify(this.vehicles));
    }

    exportData() {
        const data = {
            trips: this.trips,
            enrollments: this.enrollments,
            vehicles: this.vehicles
        };

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'trip-management-data.json';
        a.click();
        URL.revokeObjectURL(url);

        this.showToast('تم تصدير البيانات بنجاح', 'success');
    }

    generateReport() {
        const reportType = document.getElementById('reportType').value;
        const startDate = document.getElementById('reportStartDate').value;
        const endDate = document.getElementById('reportEndDate').value;

        let reportContent = '';

        if (reportType === 'trips') {
            reportContent = `
                <h3>تقرير الرحلات</h3>
                <p>الفترة: ${Utils.escapeHtml(startDate || 'من البداية')} إلى ${Utils.escapeHtml(endDate || 'الآن')}</p>
                <table>
                    <thead>
                        <tr>
                            <th>اسم الرحلة</th>
                            <th>الفئة</th>
                            <th>التاريخ</th>
                            <th>المسجلين</th>
                            <th>الحالة</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.trips.map(t => `
                            <tr>
                                <td>${Utils.escapeHtml(t.name)}</td>
                                <td>${Utils.escapeHtml(this.getCategoryLabel(t.category))}</td>
                                <td>${Utils.escapeHtml(this.formatDate(t.date))}</td>
                                <td>${t.current_participants}/${t.max_participants}</td>
                                <td>${Utils.escapeHtml(this.getStatusLabel(t.status))}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } else if (reportType === 'enrollments') {
            reportContent = `
                <h3>تقرير التسجيلات</h3>
                <p>الفترة: ${Utils.escapeHtml(startDate || 'من البداية')} إلى ${Utils.escapeHtml(endDate || 'الآن')}</p>
                <table>
                    <thead>
                        <tr>
                            <th>الطالب</th>
                            <th>الرحلة</th>
                            <th>تاريخ التسجيل</th>
                            <th>الدفع</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.enrollments.map(e => `
                            <tr>
                                <td>${Utils.escapeHtml(e.student_name)}</td>
                                <td>${Utils.escapeHtml(e.trip_name)}</td>
                                <td>${Utils.escapeHtml(this.formatDate(e.enrollment_date))}</td>
                                <td>${e.payment_status === 'paid' ? 'مدفوع' : 'معلق'}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } else if (reportType === 'revenue') {
            const totalRevenue = this.enrollments
                .filter(e => e.payment_status === 'paid')
                .reduce((sum, e) => {
                    const trip = this.trips.find(t => t.id === e.trip_id);
                    return sum + (trip ? trip.price : 0);
                }, 0);

            reportContent = `
                <h3>تقرير الإيرادات</h3>
                <p>الفترة: ${Utils.escapeHtml(startDate || 'من البداية')} إلى ${Utils.escapeHtml(endDate || 'الآن')}</p>
                <div class="stat-card">
                    <div class="stat-info">
                        <h3>إجمالي الإيرادات</h3>
                        <p class="stat-value">${totalRevenue.toLocaleString()} ر.س</p>
                    </div>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>الرحلة</th>
                            <th>عدد المسجلين المدفوعين</th>
                            <th>الإيراد</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.trips.map(t => {
                            const paidEnrollments = this.enrollments.filter(e => e.trip_id === t.id && e.payment_status === 'paid');
                            const revenue = paidEnrollments.length * t.price;
                            return `
                                <tr>
                                    <td>${Utils.escapeHtml(t.name)}</td>
                                    <td>${paidEnrollments.length}</td>
                                    <td>${revenue.toLocaleString()} ر.س</td>
                                </tr>
                            `;
                        }).join('')}
                    </tbody>
                </table>
            `;
        } else if (reportType === 'vehicles') {
            reportContent = `
                <h3>تقرير المركبات</h3>
                <table>
                    <thead>
                        <tr>
                            <th>رقم اللوحة</th>
                            <th>النوع</th>
                            <th>السعة</th>
                            <th>السائق</th>
                            <th>الحالة</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${this.vehicles.map(v => `
                            <tr>
                                <td>${Utils.escapeHtml(v.plate_number)}</td>
                                <td>${Utils.escapeHtml(this.getVehicleTypeLabel(v.vehicle_type))}</td>
                                <td>${v.capacity}</td>
                                <td>${Utils.escapeHtml(v.driver_name || '-')}</td>
                                <td>${Utils.escapeHtml(this.getVehicleStatusLabel(v.status))}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        }

        document.getElementById('reportContent').innerHTML = reportContent;
    }

    printReport() {
        const reportContent = document.getElementById('reportContent').innerHTML;
        const printWindow = window.open('', '_blank');
        printWindow.document.write(`
            <html dir="rtl">
            <head>
                <title>تقرير الرحلات المدرسية</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 20px; }
                    table { width: 100%; border-collapse: collapse; margin-top: 20px; }
                    th, td { border: 1px solid #ddd; padding: 10px; text-align: right; }
                    th { background: #667eea; color: white; }
                    h3 { color: #333; }
                </style>
            </head>
            <body>
                ${reportContent}
            </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.print();
    }

    showToast(message, type = 'success') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 3000);
    }
}

// Initialize
let tripManagement;
document.addEventListener('DOMContentLoaded', () => {
    tripManagement = new TripManagement();
});
