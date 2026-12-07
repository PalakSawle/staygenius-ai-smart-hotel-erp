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
   PUBLIC ROOM BOOKING MODAL (LIVE MYSQL PERSISTENCE VIA POST /book)
   ========================================================================== */
function initBookingModal() {
  const bookingModal = document.getElementById('bookingModal') || document.getElementById('booking-modal');
  if (!bookingModal) return;

  const openButtons = document.querySelectorAll('.btn-book-room, [data-open-modal="booking-modal"], [data-bs-target="#bookingModal"], [data-bs-target="#booking-modal"], #btn-hero-book-room');
  const closeButtons = bookingModal.querySelectorAll('.modal-close-btn, [data-bs-dismiss="modal"]');
  const form = document.getElementById('public-booking-form');
  const alertBox = document.getElementById('booking-form-alert');
  const submitBtn = document.getElementById('btn-submit-public-booking');
  const roomSelect = document.getElementById('booking-room-category');
  const roomIdInput = document.getElementById('booking-room-id');
  const checkInInput = document.getElementById('booking-check-in');
  const checkOutInput = document.getElementById('booking-check-out');

  // Set default date limits: min today, min checkout tomorrow
  function setDefaultBookingDates() {
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(today.getDate() + 1);
    const fmt = d => d.toISOString().split('T')[0];

    if (checkInInput) {
      checkInInput.min = fmt(today);
      if (!checkInInput.value) checkInInput.value = fmt(today);
    }
    if (checkOutInput) {
      checkOutInput.min = fmt(tomorrow);
      if (!checkOutInput.value) checkOutInput.value = fmt(tomorrow);
    }
  }

  // Load real available rooms from MySQL filtered by date range
  async function loadAvailableRoomsForBooking() {
    if (!roomSelect) return;
    const checkIn = checkInInput ? checkInInput.value : '';
    const checkOut = checkOutInput ? checkOutInput.value : '';

    let url = '/api/rooms/available';
    if (checkIn && checkOut && checkOut > checkIn) {
      url += `?check_in=${encodeURIComponent(checkIn)}&check_out=${encodeURIComponent(checkOut)}`;
    }

    try {
      const res = await fetch(url);
      if (!res.ok) return;
      const data = await res.json();
      const rooms = data.rooms || [];
      const noRoomsNotice = document.getElementById('booking-no-rooms-notice');

      const currentVal = roomSelect.value;
      if (rooms.length > 0) {
        roomSelect.disabled = false;
        if (noRoomsNotice) noRoomsNotice.style.display = 'none';
        roomSelect.innerHTML = `
          <option value="" disabled selected>-- Select Available Room --</option>
        ` + rooms.map(r => {
          const label = r.display_label || `Room ${r.number} – ${r.display_category || r.type}`;
          return `<option value="${r.id}" data-room-id="${r.id}" data-category="${r.type}">${label}</option>`;
        }).join('');

        if (currentVal && rooms.some(r => String(r.id) === String(currentVal))) {
          roomSelect.value = currentVal;
        } else {
          roomSelect.selectedIndex = 0;
        }
        const selectedOpt = roomSelect.options[roomSelect.selectedIndex];
        if (roomIdInput) roomIdInput.value = selectedOpt?.value || '';
      } else {
        roomSelect.innerHTML = `<option value="" disabled selected>No Available Rooms</option>`;
        roomSelect.disabled = true;
        if (roomIdInput) roomIdInput.value = '';
        if (noRoomsNotice) {
          noRoomsNotice.style.display = 'block';
          noRoomsNotice.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> <strong>Live Availability Notice:</strong> No rooms are available for the selected stay dates. All rooms are currently occupied, reserved, or under maintenance.`;
        }
      }
    } catch (err) {
      console.warn('Could not load available rooms:', err);
    }
  }

  // Refresh live room counts in modal from MySQL
  async function refreshModalLiveCounts() {
    try {
      const res = await fetch('/api/rooms/status-counts');
      if (!res.ok) return;
      const data = await res.json();
      if (data.status === 'success' && data.counts) {
        const c = data.counts;
        const avEl = document.getElementById('modal-live-avail-cnt');
        const ocEl = document.getElementById('modal-live-occ-cnt');
        const rsEl = document.getElementById('modal-live-res-cnt');
        if (avEl) avEl.textContent = c.available;
        if (ocEl) ocEl.textContent = c.occupied;
        if (rsEl) rsEl.textContent = c.reserved;
      }
    } catch (e) {}
  }

  if (roomSelect) {
    roomSelect.addEventListener('change', () => {
      if (roomIdInput) {
        roomIdInput.value = roomSelect.value || '';
      }
    });
  }

  if (checkInInput) {
    checkInInput.addEventListener('change', () => {
      if (checkOutInput && checkOutInput.value <= checkInInput.value) {
        const cin = new Date(checkInInput.value);
        cin.setDate(cin.getDate() + 1);
        checkOutInput.value = cin.toISOString().split('T')[0];
      }
      loadAvailableRoomsForBooking();
    });
  }

  if (checkOutInput) {
    checkOutInput.addEventListener('change', () => {
      loadAvailableRoomsForBooking();
    });
  }

  function showBookingAlert(msg, isError = true) {
    if (!alertBox) return;
    alertBox.textContent = msg;
    alertBox.style.display = 'block';
    alertBox.style.background = isError ? '#FEF2F2' : '#ECFDF5';
    alertBox.style.color = isError ? '#991B1B' : '#065F46';
    alertBox.style.border = isError ? '1px solid #FECACA' : '1px solid #A7F3D0';
  }

  // Open Modal function supporting both custom overlay and Bootstrap 5
  function showBookingModal() {
    if (alertBox) alertBox.style.display = 'none';
    setDefaultBookingDates();
    loadAvailableRoomsForBooking();
    refreshModalLiveCounts();

    // 1. Activate custom overlay styling
    bookingModal.classList.add('active');

    // 2. Activate via Bootstrap 5 Modal API if available
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
      try {
        const bsModal = bootstrap.Modal.getOrCreateInstance(bookingModal);
        bsModal.show();
      } catch (err) {
        console.warn('Bootstrap modal instance fallback:', err);
      }
    }
  }

  // Close Modal function supporting both custom overlay and Bootstrap 5
  function hideBookingModal() {
    bookingModal.classList.remove('active');
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
      try {
        const bsModal = bootstrap.Modal.getInstance(bookingModal);
        if (bsModal) bsModal.hide();
      } catch (err) {}
    }
  }

  // Bind click on open buttons
  openButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      showBookingModal();
    });
  });

  // Delegated click listener as a safeguard for all booking buttons (including child icons/text)
  document.addEventListener('click', (e) => {
    const trigger = e.target.closest('.btn-book-room, [data-open-modal="booking-modal"], [data-bs-target="#bookingModal"], [data-bs-target="#booking-modal"]');
    if (trigger) {
      e.preventDefault();
      showBookingModal();
    }
  });

  // Bind click on close buttons
  closeButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      hideBookingModal();
    });
  });

  // Close on backdrop click
  bookingModal.addEventListener('click', (e) => {
    if (e.target === bookingModal) {
      hideBookingModal();
    }
  });

  // Sync state if closed via Bootstrap ESC or backdrop event
  bookingModal.addEventListener('hidden.bs.modal', () => {
    bookingModal.classList.remove('active');
  });

  if (form) {
    // Enable Enter-key submission on form inputs with HTML5 validation check
    const formInputs = form.querySelectorAll('input:not([type="hidden"]), select');
    formInputs.forEach(input => {
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          if (!form.checkValidity()) {
            form.reportValidity();
            return;
          }
          if (typeof form.requestSubmit === 'function') {
            form.requestSubmit();
          } else if (submitBtn) {
            submitBtn.click();
          }
        }
      });
    });

    const specialReqArea = document.getElementById('booking-special-requests');
    if (specialReqArea) {
      specialReqArea.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
          e.preventDefault();
          if (typeof form.requestSubmit === 'function') {
            form.requestSubmit();
          } else if (submitBtn) {
            submitBtn.click();
          }
        }
      });
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (alertBox) alertBox.style.display = 'none';

      // Prevent duplicate submissions
      if (submitBtn && submitBtn.disabled) return;

      const guestName = (document.getElementById('booking-guest-name')?.value || '').trim();
      const email = (document.getElementById('booking-guest-email')?.value || '').trim();
      const phone = (document.getElementById('booking-guest-phone')?.value || '').trim();
      const checkIn = checkInInput?.value || '';
      const checkOut = checkOutInput?.value || '';
      const selectedOpt = roomSelect && roomSelect.selectedIndex >= 0 ? roomSelect.options[roomSelect.selectedIndex] : null;
      const roomId = roomSelect?.value || selectedOpt?.dataset?.roomId || roomIdInput?.value || '';
      const roomCategory = selectedOpt?.dataset?.category || 'Standard';
      const specialRequests = (document.getElementById('booking-special-requests')?.value || '').trim();

      if (!guestName || !email || !phone || !checkIn || !checkOut) {
        showBookingAlert('Please complete all required guest name, email, phone, and stay date fields.');
        return;
      }
      if (checkOut <= checkIn) {
        showBookingAlert('Check-out date must be after the check-in date.');
        return;
      }
      if (!roomId || roomSelect?.disabled) {
        showBookingAlert('No rooms are currently available for the selected stay dates. All rooms are occupied or reserved.');
        return;
      }

      const origHtml = submitBtn ? submitBtn.innerHTML : '';
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>Confirming Reservation...</span>';
      }

      try {
        const response = await fetch('/book', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({
            guest_name: guestName,
            email: email,
            phone: phone,
            room_category: roomCategory,
            room_id: roomId || null,
            check_in: checkIn,
            check_out: checkOut,
            special_requests: specialRequests
          })
        });

        const data = await response.json();
        if (!response.ok || data.status !== 'success') {
          throw new Error(data.message || 'Could not complete booking.');
        }

        hideBookingModal();
        form.reset();
        showToast(
          'Reservation Confirmed!',
          data.message || `Booking #${data.booking?.booking_code || ''} confirmed!`,
          'success'
        );
        setTimeout(() => {
          window.location.reload();
        }, 1500);

      } catch (err) {
        showBookingAlert(err.message || 'Booking submission failed. Please verify database connectivity.');
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = origHtml;
        }
      }
    });
  }
}
