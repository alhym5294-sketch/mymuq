// School Store System JavaScript

// Sample Data
const products = [
    {
        id: 1,
        name: 'كتاب الرياضيات - الصف الأول',
        category: 'books',
        categoryName: 'الكتب المدرسية',
        cost: 15,
        price: 25,
        quantity: 50,
        reorder: 10,
        description: 'كتاب الرياضيات للصف الأول الابتدائي',
        image: ''
    },
    {
        id: 2,
        name: 'زي مدرسي - بنات',
        category: 'uniform',
        categoryName: 'الزي المدرسي',
        cost: 40,
        price: 60,
        quantity: 30,
        reorder: 5,
        description: 'زي مدرسي رسمي للبنات',
        image: ''
    },
    {
        id: 3,
        name: 'قلم حبر أزرق',
        category: 'stationery',
        categoryName: 'الأدوات المكتبية',
        cost: 0.5,
        price: 1,
        quantity: 200,
        reorder: 50,
        description: 'قلم حبر أزرق عالي الجودة',
        image: ''
    },
    {
        id: 4,
        name: 'دفتر 100 ورقة',
        category: 'stationery',
        categoryName: 'الأدوات المكتبية',
        cost: 1,
        price: 2,
        quantity: 150,
        reorder: 30,
        description: 'دفتر 100 ورقة A5',
        image: ''
    },
    {
        id: 5,
        name: 'حقيبة مدرسية',
        category: 'supplies',
        categoryName: 'المستلزمات',
        cost: 20,
        price: 35,
        quantity: 25,
        reorder: 5,
        description: 'حقيبة مدرسية متينة',
        image: ''
    }
];

const sales = [
    {
        id: 1,
        date: '2026-10-29',
        customer: 'أحمد محمد',
        items: [{productId: 1, quantity: 2, price: 25}],
        total: 50,
        paymentMethod: 'cash',
        status: 'completed'
    },
    {
        id: 2,
        date: '2026-10-29',
        customer: 'سارة أحمد',
        items: [{productId: 2, quantity: 1, price: 60}],
        total: 60,
        paymentMethod: 'card',
        status: 'completed'
    }
];

let cart = [];
let currentTab = 'products';
let charts = {};

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    updateStats();
    renderProducts();
    renderSales();
    renderInventory();
    initializeCharts();
    populateProductSelect();
}

// Update Statistics
function updateStats() {
    document.getElementById('totalProducts').textContent = products.length;
    document.getElementById('todaySales').textContent = sales.filter(s => s.date === '2026-10-29').length;
    document.getElementById('totalRevenue').textContent = sales.reduce((sum, s) => sum + s.total, 0);
    document.getElementById('lowStock').textContent = products.filter(p => p.quantity <= p.reorder).length;
}

// Tab Switching
function switchTab(tab) {
    currentTab = tab;
    
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`${tab}Tab`).classList.add('active');
    
    document.querySelectorAll('.tab-content').forEach(content => content.classList.add('hidden'));
    document.getElementById(`${tab}Content`).classList.remove('hidden');
    
    if (tab === 'reports') {
        initializeCharts();
    }
}

// Render Products
function renderProducts() {
    const grid = document.getElementById('productsGrid');
    grid.innerHTML = '';
    
    const filteredProducts = getFilteredProducts();
    
    filteredProducts.forEach(product => {
        const stockStatus = getStockStatus(product);
        const card = document.createElement('div');
        card.className = 'product-card';
        card.innerHTML = `
            <div class="product-image">📦</div>
            <div class="product-info">
                <h4>${Utils.escapeHtml(product.name)}</h4>
                <p>${Utils.escapeHtml(product.categoryName)}</p>
                <p>${Utils.escapeHtml(product.description)}</p>
                <div class="product-price">${product.price} ريال</div>
                <span class="product-stock ${stockStatus}">${getStockLabel(product)}</span>
                <div class="product-actions">
                    <button class="btn-edit" onclick="editProduct(${product.id})">تعديل</button>
                    <button class="btn-delete" onclick="deleteProduct(${product.id})">حذف</button>
                </div>
            </div>
        `;
        grid.appendChild(card);
    });
}

// Render Sales
function renderSales() {
    const tbody = document.getElementById('salesTableBody');
    tbody.innerHTML = '';
    
    sales.forEach(sale => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>#${sale.id}</td>
            <td>${Utils.escapeHtml(sale.date)}</td>
            <td>${Utils.escapeHtml(sale.customer)}</td>
            <td>${sale.items.length} منتج</td>
            <td>${sale.total} ريال</td>
            <td>${Utils.escapeHtml(getPaymentMethodLabel(sale.paymentMethod))}</td>
            <td><span class="status-badge ${Utils.escapeHtml(sale.status)}">${Utils.escapeHtml(getStatusLabel(sale.status))}</span></td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="viewSaleDetails(${sale.id})">عرض</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Render Inventory
function renderInventory() {
    const tbody = document.getElementById('inventoryTableBody');
    tbody.innerHTML = '';
    
    products.forEach(product => {
        const profit = product.price - product.cost;
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${Utils.escapeHtml(product.name)}</td>
            <td>${Utils.escapeHtml(product.categoryName)}</td>
            <td>${product.quantity}</td>
            <td>${product.cost} ريال</td>
            <td>${product.price} ريال</td>
            <td>${profit} ريال</td>
            <td><span class="product-stock ${getStockStatus(product)}">${getStockLabel(product)}</span></td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="restockProduct(${product.id})">تزويد</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Initialize Charts
function initializeCharts() {
    Object.values(charts).forEach(chart => chart.destroy());
    charts = {};
    
    // Monthly Sales Chart
    const monthlySalesCtx = document.getElementById('monthlySalesChart').getContext('2d');
    charts.monthlySales = new Chart(monthlySalesCtx, {
        type: 'line',
        data: {
            labels: ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو'],
            datasets: [{
                label: 'المبيعات',
                data: [12000, 15000, 13000, 17000, 19000, 21000],
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } }
        }
    });
    
    // Category Sales Chart
    const categorySalesCtx = document.getElementById('categorySalesChart').getContext('2d');
    charts.categorySales = new Chart(categorySalesCtx, {
        type: 'doughnut',
        data: {
            labels: ['الكتب', 'الزي', 'المستلزمات', 'الأدوات المكتبية'],
            datasets: [{
                data: [35, 25, 20, 20],
                backgroundColor: ['#667eea', '#43e97b', '#f093fb', '#ffd93d']
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'bottom' } }
        }
    });
    
    // Top Products Chart
    const topProductsCtx = document.getElementById('topProductsChart').getContext('2d');
    charts.topProducts = new Chart(topProductsCtx, {
        type: 'bar',
        data: {
            labels: products.slice(0, 5).map(p => p.name),
            datasets: [{
                label: 'المبيعات',
                data: [50, 30, 200, 150, 25],
                backgroundColor: 'rgba(102, 126, 234, 0.8)',
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            indexAxis: 'y',
            plugins: { legend: { display: false } }
        }
    });
    
    // Daily Revenue Chart
    const dailyRevenueCtx = document.getElementById('dailyRevenueChart').getContext('2d');
    charts.dailyRevenue = new Chart(dailyRevenueCtx, {
        type: 'line',
        data: {
            labels: ['السبت', 'الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة'],
            datasets: [{
                label: 'الإيرادات',
                data: [5000, 6000, 4500, 7000, 5500, 8000, 3000],
                borderColor: '#43e97b',
                backgroundColor: 'rgba(67, 233, 123, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } }
        }
    });
}

// Helper Functions
function getFilteredProducts() {
    const categoryFilter = document.getElementById('categoryFilter').value;
    const statusFilter = document.getElementById('statusFilter').value;
    const searchFilter = document.getElementById('searchFilter').value.toLowerCase();
    
    return products.filter(product => {
        if (categoryFilter && product.category !== categoryFilter) return false;
        if (statusFilter) {
            const status = getStockStatus(product);
            if (statusFilter === 'available' && status !== 'available') return false;
            if (statusFilter === 'low' && status !== 'low') return false;
            if (statusFilter === 'out' && status !== 'out') return false;
        }
        if (searchFilter && !product.name.toLowerCase().includes(searchFilter)) return false;
        return true;
    });
}

function getStockStatus(product) {
    if (product.quantity === 0) return 'out';
    if (product.quantity <= product.reorder) return 'low';
    return 'available';
}

function getStockLabel(product) {
    const status = getStockStatus(product);
    if (status === 'out') return 'نفذ';
    if (status === 'low') return 'منخفض';
    return `متاح (${product.quantity})`;
}

function getPaymentMethodLabel(method) {
    const labels = { 'cash': 'نقداً', 'card': 'بطاقة', 'credit': 'دائن' };
    return labels[method] || method;
}

function getStatusLabel(status) {
    const labels = { 'completed': 'مكتمل', 'pending': 'قيد الانتظار', 'cancelled': 'ملغي' };
    return labels[status] || status;
}

function filterProducts() {
    renderProducts();
}

// Modal Functions
function openProductModal() {
    document.getElementById('productModal').classList.add('active');
}

function closeProductModal() {
    document.getElementById('productModal').classList.remove('active');
    document.getElementById('productForm').reset();
}

function openSaleModal() {
    document.getElementById('saleModal').classList.add('active');
    cart = [];
    updateCartDisplay();
}

function closeSaleModal() {
    document.getElementById('saleModal').classList.remove('active');
    cart = [];
}

function populateProductSelect() {
    const select = document.getElementById('saleProduct');
    select.innerHTML = '<option value="">اختر المنتج</option>';
    
    products.filter(p => p.quantity > 0).forEach(product => {
        const option = document.createElement('option');
        option.value = product.id;
        option.textContent = `${product.name} - ${product.price} ريال`;
        select.appendChild(option);
    });
}

function updateSaleDetails() {
    const productId = parseInt(document.getElementById('saleProduct').value);
    const product = products.find(p => p.id === productId);
    
    if (product) {
        document.getElementById('salePrice').value = product.price;
    }
}

function addToCart() {
    const productId = parseInt(document.getElementById('saleProduct').value);
    const quantity = parseInt(document.getElementById('saleQuantity').value);
    const product = products.find(p => p.id === productId);
    
    if (!product) {
        showToast('اختر منتج');
        return;
    }
    
    if (quantity > product.quantity) {
        showToast('الكمية غير متوفرة');
        return;
    }
    
    const existingItem = cart.find(item => item.productId === productId);
    if (existingItem) {
        existingItem.quantity += quantity;
    } else {
        cart.push({
            productId,
            name: product.name,
            price: product.price,
            quantity
        });
    }
    
    updateCartDisplay();
    document.getElementById('saleProduct').value = '';
    document.getElementById('saleQuantity').value = 1;
    document.getElementById('salePrice').value = '';
}

function updateCartDisplay() {
    const cartItems = document.getElementById('cartItems');
    cartItems.innerHTML = '';
    
    cart.forEach((item, index) => {
        const itemDiv = document.createElement('div');
        itemDiv.className = 'cart-item';
        itemDiv.innerHTML = `
            <div class="cart-item-info">
                <strong>${Utils.escapeHtml(item.name)}</strong>
                <span class="cart-item-quantity">x${item.quantity}</span>
                <span>${item.price * item.quantity} ريال</span>
            </div>
            <button class="cart-item-remove" onclick="removeFromCart(${index})">✕</button>
        `;
        cartItems.appendChild(itemDiv);
    });
    
    const total = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    document.getElementById('cartTotal').textContent = total + ' ريال';
}

function removeFromCart(index) {
    cart.splice(index, 1);
    updateCartDisplay();
}

function completeSale() {
    if (cart.length === 0) {
        showToast('السلة فارغة');
        return;
    }
    
    const customer = document.getElementById('customerName').value || 'عميل نقدي';
    const paymentMethod = document.getElementById('paymentMethod').value;
    const total = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    
    // Update product quantities
    cart.forEach(item => {
        const product = products.find(p => p.id === item.productId);
        if (product) {
            product.quantity -= item.quantity;
        }
    });
    
    const newSale = {
        id: sales.length + 1,
        date: new Date().toISOString().split('T')[0],
        customer,
        items: cart,
        total,
        paymentMethod,
        status: 'completed'
    };
    
    sales.push(newSale);
    
    updateStats();
    renderProducts();
    renderSales();
    renderInventory();
    
    closeSaleModal();
    showToast('تم إتمام البيع بنجاح');
}

function submitProduct(event) {
    event.preventDefault();
    
    const newProduct = {
        id: products.length + 1,
        name: document.getElementById('productName').value,
        category: document.getElementById('productCategory').value,
        categoryName: document.getElementById('productCategory').options[document.getElementById('productCategory').selectedIndex].text,
        cost: parseFloat(document.getElementById('productCost').value),
        price: parseFloat(document.getElementById('productPrice').value),
        quantity: parseInt(document.getElementById('productQuantity').value),
        reorder: parseInt(document.getElementById('productReorder').value) || 10,
        description: document.getElementById('productDescription').value,
        image: document.getElementById('productImage').value
    };
    
    products.push(newProduct);
    
    updateStats();
    renderProducts();
    renderInventory();
    populateProductSelect();
    
    closeProductModal();
    showToast('تم إضافة المنتج بنجاح');
}

function editProduct(productId) {
    const product = products.find(p => p.id === productId);
    if (product) {
        document.getElementById('productName').value = product.name;
        document.getElementById('productCategory').value = product.category;
        document.getElementById('productCost').value = product.cost;
        document.getElementById('productPrice').value = product.price;
        document.getElementById('productQuantity').value = product.quantity;
        document.getElementById('productReorder').value = product.reorder;
        document.getElementById('productDescription').value = product.description;
        document.getElementById('productImage').value = product.image;
        
        // Remove and re-add (simplified)
        products.splice(products.indexOf(product), 1);
        
        openProductModal();
    }
}

function deleteProduct(productId) {
    if (confirm('هل أنت متأكد من حذف هذا المنتج؟')) {
        const index = products.findIndex(p => p.id === productId);
        if (index > -1) {
            products.splice(index, 1);
            updateStats();
            renderProducts();
            renderInventory();
            populateProductSelect();
            showToast('تم حذف المنتج');
        }
    }
}

function restockProduct(productId) {
    const product = products.find(p => p.id === productId);
    if (product) {
        const quantity = prompt('أدخل الكمية المراد إضافتها:', '10');
        if (quantity && !isNaN(quantity)) {
            product.quantity += parseInt(quantity);
            updateStats();
            renderProducts();
            renderInventory();
            showToast('تم تزويد المخزون');
        }
    }
}

function viewSaleDetails(saleId) {
    const sale = sales.find(s => s.id === saleId);
    if (sale) {
        showToast(`فاتورة #${sale.id}: ${sale.total} ريال`);
    }
}

function exportReport() {
    const csvContent = "data:text/csv;charset=utf-8," 
        + "رقم البيع,التاريخ,العميل,الإجمالي,طريقة الدفع,الحالة\n"
        + sales.map(s => 
            [s.id, s.date, s.customer, s.total, getPaymentMethodLabel(s.paymentMethod), getStatusLabel(s.status)]
                .map(c => Utils.csvCell(c)).join(",")
        ).join("\n");
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "sales_report.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showToast('تم تصدير التقرير بنجاح');
}

// Toast Notification
function showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        left: 50%;
        transform: translateX(-50%);
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem 2rem;
        border-radius: 8px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        z-index: 10000;
        animation: slideUp 0.3s ease;
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideDown 0.3s ease';
        setTimeout(() => document.body.removeChild(toast), 300);
    }, 3000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideUp {
        from { transform: translateX(-50%) translateY(100px); opacity: 0; }
        to { transform: translateX(-50%) translateY(0); opacity: 1; }
    }
    @keyframes slideDown {
        from { transform: translateX(-50%) translateY(0); opacity: 1; }
        to { transform: translateX(-50%) translateY(100px); opacity: 0; }
    }
`;
document.head.appendChild(style);
