/**
 * StayGenius AI - Main Frontend Utility & Landing Page Scripts
 * Phase 1: Global Utilities, Toast Notifications, Navigation & Contact Validation
 */

document.addEventListener('DOMContentLoaded', () => {
  initNavbar();
  initContactForm();
  initBookingModal();
});

/* ==========================================================================
   NAVIGATION & SCROLL EFFECTS
   ========================================================================== */
function initNavbar() {
  const header = document.querySelector('.site-header');
  const mobileToggle = document.querySelector('.mobile-nav-toggle');
  const navLinks = document.querySelector('.nav-links');

  // Sticky header background on scroll
  if (header) {
    window.addEventListener('scroll', () => {
      if (window.scrollY > 40) {
        header.classList.add('scrolled');
      } else {
        header.classList.remove('scrolled');
      }
    });
  }

  // Mobile menu toggle
  if (mobileToggle && navLinks) {
    mobileToggle.addEventListener('click', () => {
      navLinks.classList.toggle('open');
      const icon = mobileToggle.querySelector('i');
      if (icon) {
        if (navLinks.classList.contains('open')) {
          icon.classList.remove('fa-bars');
          icon.classList.add('fa-xmark');
        } else {
          icon.classList.remove('fa-xmark');
          icon.classList.add('fa-bars');
        }
      }
    });

    // Close menu when clicking any nav link
    navLinks.querySelectorAll('a').forEach(link => {
      link.addEventListener('click', () => {
        navLinks.classList.remove('open');
        const icon = mobileToggle.querySelector('i');
        if (icon) {
          icon.classList.remove('fa-xmark');
          icon.classList.add('fa-bars');
        }
      });
    });
  }
}

/* ==========================================================================
   GLOBAL TOAST NOTIFICATION SYSTEM
   ========================================================================== */
function showToast(title, message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;

  // Icon mapping
  let iconClass = 'fa-circle-info';
  if (type === 'success') iconClass = 'fa-circle-check';
  if (type === 'error') iconClass = 'fa-circle-exclamation';
  if (type === 'warning') iconClass = 'fa-triangle-exclamation';

  toast.innerHTML = `
    <div class="toast-icon">
      <i class="fa-solid ${iconClass}"></i>
    </div>
    <div class="toast-content">
      <div class="toast-title">${title}</div>
      <div class="toast-message">${message}</div>
    </div>
    <button class="toast-close" aria-label="Close Toast">
      <i class="fa-solid fa-xmark"></i>
    </button>
  `;

  // Close button handler
  const closeBtn = toast.querySelector('.toast-close');
  closeBtn.addEventListener('click', () => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(50px)';
    setTimeout(() => toast.remove(), 300);
  });

  container.appendChild(toast);

  // Auto remove after 4.5 seconds
  setTimeout(() => {
    if (toast.parentElement) {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(50px)';
      setTimeout(() => toast.remove(), 300);
    }
  }, 4500);
}

// Make showToast accessible globally
window.showToast = showToast;

/* ==========================================================================
   CONTACT FORM VALIDATION
   ========================================================================== */
function initContactForm() {
  const contactForm = document.getElementById('contact-form');
  if (!contactForm) return;

  contactForm.addEventListener('submit', (e) => {
    e.preventDefault();

    const nameInput = document.getElementById('contact-name');
    const emailInput = document.getElementById('contact-email');
    const subjectInput = document.getElementById('contact-subject');
    const messageInput = document.getElementById('contact-message');

    let isValid = true;

    // Reset previous feedback
    document.querySelectorAll('.form-feedback').forEach(el => el.classList.remove('error'));

    // Validate Name
    if (!nameInput.value.trim() || nameInput.value.trim().length < 2) {
      showError(nameInput, 'Please enter your full name (at least 2 characters).');
      isValid = false;
    }

    // Validate Email
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailInput.value.trim() || !emailRegex.test(emailInput.value.trim())) {
      showError(emailInput, 'Please provide a valid corporate or personal email address.');
      isValid = false;
    }

    // Validate Message
    if (!messageInput.value.trim() || messageInput.value.trim().length < 10) {
      showError(messageInput, 'Your message must be at least 10 characters long.');
      isValid = false;
    }

    if (isValid) {
      const submitBtn = contactForm.querySelector('button[type="submit"]');
      const originalText = submitBtn.innerHTML;

      submitBtn.disabled = true;
      submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Sending message...';

      // Simulate sending inquiry
      setTimeout(() => {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
        contactForm.reset();

        showToast(
          'Inquiry Submitted!',
          'Thank you for contacting StayGenius AI. Our hotel team will reach out within 24 hours.',
          'success'
        );
      }, 1200);
    }
  });

  function showError(inputElement, msg) {
    const parent = inputElement.closest('.form-group');
    if (!parent) return;
    let feedback = parent.querySelector('.form-feedback');
    if (!feedback) {
      feedback = document.createElement('div');
      feedback.className = 'form-feedback error';
      parent.appendChild(feedback);
    }
    feedback.textContent = msg;
    feedback.classList.add('error');
    inputElement.focus();
  }
}

/* ==========================================================================
   PUBLIC ROOM INQUIRY / BOOKING MODAL
   ========================================================================== */
function initBookingModal() {
  const openButtons = document.querySelectorAll('.btn-book-room, [data-open-modal="booking-modal"]');
  const bookingModal = document.getElementById('booking-modal');
  if (!bookingModal) return;

  const closeBtn = bookingModal.querySelector('.modal-close-btn');
  const form = document.getElementById('public-booking-form');

  openButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      bookingModal.classList.add('active');
    });
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', () => {
      bookingModal.classList.remove('active');
    });
  }

  bookingModal.addEventListener('click', (e) => {
    if (e.target === bookingModal) {
      bookingModal.classList.remove('active');
    }
  });

  if (form) {
    const checkInInput = form.elements.namedItem('check_in');
    const checkOutInput = form.elements.namedItem('check_out');
    const today = new Date();
    const localToday = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    if (checkInInput) checkInInput.min = localToday;
    if (checkOutInput) checkOutInput.min = localToday;
    if (checkInInput && checkOutInput) {
      checkInInput.addEventListener('change', () => {
        checkOutInput.min = checkInInput.value || localToday;
        if (checkOutInput.value && checkOutInput.value <= checkInInput.value) checkOutInput.value = '';
      });
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const submitButton = form.querySelector('button[type="submit"]');
      if (submitButton) { submitButton.disabled = true; submitButton.textContent = 'Submitting...'; }
      const formData = new FormData(form);
      const payload = Object.fromEntries(formData.entries());
      try {
        const response = await fetch('/api/bookings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (!response.ok || result.status !== 'success') throw new Error(result.message || 'Unable to submit booking request.');
        bookingModal.classList.remove('active');
        showToast('Request Submitted!', `Your request ${result.booking.booking_code} is saved as Pending. The front desk will verify availability.`, 'success');
        form.reset();
        if (checkInInput) checkInInput.min = localToday;
        if (checkOutInput) checkOutInput.min = localToday;
      } catch (error) {
        showToast('Booking Not Submitted', error.message || 'Please try again.', 'error');
      } finally {
        if (submitButton) { submitButton.disabled = false; submitButton.textContent = 'Confirm Booking Request'; }
      }
    });
  }
}
