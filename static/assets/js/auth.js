document.addEventListener('DOMContentLoaded', () => {
    const registerForm = document.getElementById('registerForm');
    const countryRadios = document.querySelectorAll('input[name="country"]');
    const governorateGroup = document.getElementById('governorateGroup');
    const governorateSelect = document.getElementById('governorateSelect');

    // دالة لإظهار/إخفاء حقل المحافظة
    function toggleGovernorate() {
        const selectedCountry = document.querySelector('input[name="country"]:checked');
        if (selectedCountry && selectedCountry.value === 'iraqi') {
            governorateGroup.style.display = 'flex';
            governorateSelect.setAttribute('required', 'required');
        } else {
            governorateGroup.style.display = 'none';
            governorateSelect.removeAttribute('required');
            governorateSelect.value = '';
        }
    }

    // التحقق من الحالة الأولية عند تحميل الصفحة
    toggleGovernorate();

    // إظهار/إخفاء حقل المحافظة حسب اختيار البلد
    countryRadios.forEach(radio => {
        radio.addEventListener('change', toggleGovernorate);
    });

    // معالجة إرسال النموذج
    if (registerForm) {
        registerForm.addEventListener('submit', (e) => {
            // جمع البيانات - يتم إرسالها إلى الخادم بواسطة Django
            // لا نمنع إرسال النموذج هنا لأن Django يتولى المصادقة والتوجيه
        });
    }

    function showError(message) {
        // إزالة أي رسائل خطأ سابقة
        const existingError = document.querySelector('.error-message');
        if (existingError) {
            existingError.remove();
        }

        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message show';
        errorDiv.textContent = message;
        registerForm.insertBefore(errorDiv, registerForm.firstChild);

        setTimeout(() => {
            errorDiv.remove();
        }, 5000);
    }

    function showSuccess(message) {
        // إزالة أي رسائل نجاح سابقة
        const existingSuccess = document.querySelector('.success-message');
        if (existingSuccess) {
            existingSuccess.remove();
        }

        const successDiv = document.createElement('div');
        successDiv.className = 'success-message show';
        successDiv.textContent = message;
        registerForm.insertBefore(successDiv, registerForm.firstChild);
    }
});

