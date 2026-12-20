document.addEventListener('DOMContentLoaded', () => {
  const container = document.querySelector('.container');
  const signInBtn = document.getElementById('sign-in-btn');
  const signUpBtn = document.getElementById('sign-up-btn');
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');

  if (signInBtn && container) {
    signInBtn.addEventListener('click', () => {
      container.classList.remove('sign-up-mode');
      loginForm.style.display = 'block';
      registerForm.style.display = 'none';
    });
  }

  if (signUpBtn && container) {
    signUpBtn.addEventListener('click', () => {
      container.classList.add('sign-up-mode');
      loginForm.style.display = 'none';
      registerForm.style.display = 'block';
    });
  }

  // تسجيل الدخول يتم معالجته من قبل Django backend
  // لا نمنع إرسال النموذج هنا لأن Django يتولى المصادقة والتوجيه
  if (loginForm) {
    const loginUserInput = loginForm.querySelector('input[name="email"]');
    const loginPassInput = loginForm.querySelector('input[name="password"]');

    // تحقق من صحة المدخلات قبل الإرسال
    loginForm.addEventListener('submit', (e) => {
      const email = loginUserInput?.value?.trim() || '';
      const password = loginPassInput?.value || '';

      if (!email || !password) {
        e.preventDefault();
        alert('يرجى إدخال البريد الإلكتروني وكلمة المرور');
        return;
      }
    });
  }

  });


