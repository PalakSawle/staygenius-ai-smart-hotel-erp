/**
 * StayGenius AI - Login Authentication Logic
 * Phase 1: Prototype Demo Authentication & Validation
 * Demo Credentials:
 *   Email: admin@staygenius.com
 *   Password: Admin@123
 */

document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('login-form');
  const emailInput = document.getElementById('login-email');
  const passwordInput = document.getElementById('login-password');
  const togglePasswordBtn = document.getElementById('toggle-password-btn');
  const rememberCheckbox = document.getElementById('remember-me');
  const autofillBtn = document.getElementById('btn-autofill-demo');
  const alertBox = document.getElementById('login-alert');
  const forgotPasswordLink = document.getElementById('forgot-password-link');
  const forgotModal = document.getElementById('forgot-password-modal');
  const closeForgotModalBtn = document.getElementById('close-forgot-modal');

  // Hardcoded Demo Credentials for Frontend Prototype
  const DEMO_EMAIL = 'admin@staygenius.com';
  const DEMO_PASSWORD = 'Admin@123';

  // Load remembered email if present
  const savedEmail = localStorage.getItem('staygenius_remember_email');
  if (savedEmail && emailInput) {
    emailInput.value = savedEmail;
    if (rememberCheckbox) rememberCheckbox.checked = true;
  }

  // 1. Password Visibility Toggle
  if (togglePasswordBtn && passwordInput) {
    togglePasswordBtn.addEventListener('click', () => {
      const isPassword = passwordInput.getAttribute('type') === 'password';
      passwordInput.setAttribute('type', isPassword ? 'text' : 'password');

      const icon = togglePasswordBtn.querySelector('i');
      if (icon) {
        if (isPassword) {
          icon.classList.remove('fa-eye');
          icon.classList.add('fa-eye-slash');
        } else {
          icon.classList.remove('fa-eye-slash');
          icon.classList.add('fa-eye');
        }
      }
    });
  }

  // 2. 1-Click Auto-Fill Demo Credentials
  if (autofillBtn) {
    autofillBtn.addEventListener('click', () => {
      if (emailInput) emailInput.value = DEMO_EMAIL;
      if (passwordInput) passwordInput.value = DEMO_PASSWORD;
      hideAlert();

      // Pulse visual effect
      autofillBtn.classList.add('pulsing');
      setTimeout(() => autofillBtn.classList.remove('pulsing'), 600);

      if (window.showToast) {
        window.showToast('Demo Credentials Loaded', 'Ready to sign in as Hotel Administrator.', 'info');
      }
    });
  }

  // 3. Login Form Submit Handler
  if (loginForm) {
    loginForm.addEventListener('submit', (e) => {
      e.preventDefault();
      hideAlert();

      const emailVal = emailInput.value.trim();
      const passwordVal = passwordInput.value.trim();

      // Frontend Validations
      if (!emailVal) {
        showAlert('Please enter your administrator email address.', 'danger');
        emailInput.focus();
        return;
      }

      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(emailVal)) {
        showAlert('Please enter a valid email format (e.g., admin@staygenius.com).', 'danger');
        emailInput.focus();
        return;
      }

      if (!passwordVal) {
        showAlert('Please enter your account password.', 'danger');
        passwordInput.focus();
        return;
      }

      // Show Loading State
      const submitBtn = document.getElementById('login-submit-btn');
      if (submitBtn) submitBtn.classList.add('loading');

      // Check Demo Credentials
      setTimeout(() => {
        if (emailVal.toLowerCase() === DEMO_EMAIL.toLowerCase() && passwordVal === DEMO_PASSWORD) {
          // Success
          if (rememberCheckbox && rememberCheckbox.checked) {
            localStorage.setItem('staygenius_remember_email', emailVal);
          } else {
            localStorage.removeItem('staygenius_remember_email');
          }

          // Set session auth flag for prototype
          sessionStorage.setItem('staygenius_admin_auth', 'true');
          sessionStorage.setItem('staygenius_admin_user', JSON.stringify({
            name: 'Admin User',
            email: DEMO_EMAIL,
            role: 'General Manager & ERP Admin'
          }));

          showAlert('Authentication successful! Redirecting to ERP Dashboard...', 'success');

          if (window.showToast) {
            window.showToast('Welcome Back', 'Redirecting to StayGenius Hotel ERP...', 'success');
          }

          setTimeout(() => {
            window.location.href = '/dashboard';
          }, 800);
        } else {
          // Invalid
          if (submitBtn) submitBtn.classList.remove('loading');
          showAlert('Invalid credentials. Use demo: <strong>admin@staygenius.com</strong> / <strong>Admin@123</strong>', 'danger');
          passwordInput.value = '';
          passwordInput.focus();
        }
      }, 700);
    });
  }

  // 4. Forgot Password Modal
  if (forgotPasswordLink && forgotModal) {
    forgotPasswordLink.addEventListener('click', (e) => {
      e.preventDefault();
      forgotModal.classList.add('active');
    });
  }

  if (closeForgotModalBtn && forgotModal) {
    closeForgotModalBtn.addEventListener('click', () => {
      forgotModal.classList.remove('active');
    });
  }

  const forgotForm = document.getElementById('forgot-password-form');
  if (forgotForm) {
    forgotForm.addEventListener('submit', (e) => {
      e.preventDefault();
      forgotModal.classList.remove('active');
      if (window.showToast) {
        window.showToast(
          'Password Reset Simulation',
          'Demo password is: Admin@123. In Phase 2, a secure SMTP verification link will be delivered.',
          'info'
        );
      }
    });
  }

  // Helper Alert functions
  function showAlert(message, type = 'danger') {
    if (!alertBox) return;
    alertBox.className = `alert-box alert-${type} active`;
    alertBox.innerHTML = `
      <i class="fa-solid ${type === 'success' ? 'fa-circle-check' : 'fa-circle-exclamation'}"></i>
      <span>${message}</span>
    `;
  }

  function hideAlert() {
    if (!alertBox) return;
    alertBox.className = 'alert-box';
    alertBox.innerHTML = '';
  }
});
