/**
 * StayGenius AI - Hotel ERP Executive Dashboard Controller
 * Real-Time MySQL Database Integration (Zero Hardcoded/Demo Records)
 *
 * Core Capabilities:
 * 1. Real-time MySQL Database connectivity monitor with health check API.
 * 2. 8 Live KPI statistics directly calculated from MySQL records:
 *    - Total Rooms, Available Rooms, Occupied Rooms, Reserved Rooms,
 *      Total Bookings, Today's Check-ins, Today's Check-outs, Total Revenue.
 * 3. Graceful handling of disconnected database with explicit error states (no fake numbers).
 * 4. Personalized Welcome section with logged-in admin identity and dynamic greeting.
 * 5. Functional "Refresh Live Data" button with loading spinner & sync timestamp.
 * 6. "Add New Room" modal with full validation, direct MySQL persistence, and auto-refresh.
 * 7. Real-Time Chart.js Visualizations (Weekly Trends & Live Room Occupancy Ratios).
 * 8. Live Front-Desk Bookings log fetched from MySQL database.
 */

// Global Chart.js Instances
let weeklyChartInstance = null;
let occupancyChartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
  initDashboardAdminProfile();
  initSidebarAndNav();
  initLiveClock();
  initNotificationDropdown();
  initChartJS();
  initTableSearch();
  initRefreshButton();
  initRetryConnectionButton();
  initAddRoomModal();
  initDashboardPricingButton();
  initBookingFilters();

  // Primary data load: Check MySQL database connection and fetch live statistics
  fetchDashboardStatistics();
});

/* ==========================================================================
   1. ADMIN PROFILE & PERSONALIZED WELCOME SECTION
   ========================================================================== */
async function initDashboardAdminProfile() {
  // Check session storage first (set during login)
  let adminUser = null;
  const storedUserJson = sessionStorage.getItem('staygenius_admin_user');
  if (storedUserJson) {
    try {
      adminUser = JSON.parse(storedUserJson);
    } catch (e) {
      adminUser = null;
    }
  }

  // If not in session storage, fetch from backend auth API
  if (!adminUser) {
    try {
      const res = await fetch('/api/auth/current-user');
      if (res.ok) {
        const payload = await res.json();
        if (payload.status === 'success') {
          adminUser = payload.user;
        }
      }
    } catch (err) {
      console.warn('Could not retrieve current user profile:', err);
    }
  }

  // Fallback default admin profile
  const adminName = adminUser?.name || 'Admin User';
  const adminRole = adminUser?.role || 'Hotel General Manager & ERP Admin';
  const initials = getInitials(adminName);

  // Compute dynamic greeting based on time of day
  const hour = new Date().getHours();
  let timeGreeting = 'Good evening';
  if (hour < 12) {
    timeGreeting = 'Good morning';
  } else if (hour < 17) {
    timeGreeting = 'Good afternoon';
  }

  // Update Welcome Section elements
  const welcomeGreetingText = document.getElementById('welcome-greeting-text');
  if (welcomeGreetingText) {
    welcomeGreetingText.textContent = `${timeGreeting}, ${adminName}.`;
  }

  // Update Top Navbar Profile Chip
  const topAdminName = document.getElementById('top-admin-name');
  const topAdminRole = document.getElementById('top-admin-role');
  const topAvatarInitials = document.getElementById('top-avatar-initials');
  if (topAdminName) topAdminName.textContent = adminName;
  if (topAdminRole) topAdminRole.textContent = adminRole;
  if (topAvatarInitials) topAvatarInitials.textContent = initials;

  // Update Sidebar User Box
  const sidebarUserName = document.getElementById('sidebar-user-name');
  const sidebarUserRole = document.getElementById('sidebar-user-role');
  const sidebarAvatarInitials = document.getElementById('sidebar-avatar-initials');
  if (sidebarUserName) sidebarUserName.textContent = adminName;
  if (sidebarUserRole) sidebarUserRole.textContent = adminRole;
  if (sidebarAvatarInitials) sidebarAvatarInitials.textContent = initials;

  // Setup Logout Handlers
  const logoutButtons = document.querySelectorAll('.btn-logout, .btn-sidebar-logout');
  logoutButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const confirmLogout = confirm('Are you sure you want to sign out of StayGenius Hotel ERP?');
      if (confirmLogout) {
        sessionStorage.removeItem('staygenius_admin_auth');
        sessionStorage.removeItem('staygenius_admin_user');
        window.location.href = '/login';
      }
    });
  });
}

/* ==========================================================================
   2. LIVE DATE DISPLAY
   ========================================================================== */
function initLiveClock() {
  const dateElement = document.getElementById('current-date-text');
  const welcomeDate = document.getElementById('welcome-live-date');

  function updateDate() {
    const now = new Date();
    const optionsShort = { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' };
    const optionsLong = { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' };

    if (dateElement) dateElement.textContent = now.toLocaleDateString('en-US', optionsShort);
    if (welcomeDate) welcomeDate.textContent = now.toLocaleDateString('en-US', optionsLong);
  }

  updateDate();
}

/* ==========================================================================
   3. SIDEBAR NAVIGATION & MOBILE RESPONSIVENESS
   ========================================================================== */
function initSidebarAndNav() {
  const sidebar = document.getElementById('admin-sidebar');
  const toggleBtn = document.getElementById('menu-toggle-btn');
  const closeBtn = document.getElementById('sidebar-close-btn');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }

  if (closeBtn && sidebar) {
    closeBtn.addEventListener('click', () => {
      sidebar.classList.remove('open');
    });
  }

  document.addEventListener('click', (e) => {
    if (sidebar && sidebar.classList.contains('open')) {
      if (!sidebar.contains(e.target) && (!toggleBtn || !toggleBtn.contains(e.target))) {
        sidebar.classList.remove('open');
      }
    }
  });
}

/* ==========================================================================
   4. BOOTSTRAP 5 NOTIFICATION DROPDOWN (LIVE MYSQL ALERTS)
   ========================================================================== */
function initNotificationDropdown() {
  const markReadBtn = document.getElementById('btn-mark-all-read');
  const notifBadge = document.getElementById('notification-badge-count');

  if (markReadBtn) {
    markReadBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (notifBadge) {
        notifBadge.textContent = '0';
        notifBadge.style.display = 'none';
      }
      if (window.showToast) {
        window.showToast('Notifications Cleared', 'All system and booking alerts marked as read.', 'info');
      }
    });
  }
}

async function fetchDashboardNotifications() {
  const listBody = document.getElementById('notif-list-body');
  const badge = document.getElementById('notification-badge-count');
  if (!listBody) return;

  try {
    const res = await fetch('/api/notifications');
    const payload = await res.json();
    if (!res.ok || payload.status !== 'success') {
      throw new Error(payload.message || 'Notifications offline');
    }

    const items = payload.notifications || [];
    if (badge) {
      badge.textContent = String(items.length);
      badge.style.display = items.length > 0 ? 'flex' : 'none';
    }

    if (items.length === 0) {
      listBody.innerHTML = `
        <div class="text-center py-4 text-muted small">
          <i class="fa-regular fa-bell-slash d-block fs-5 mb-1"></i>
          No recent alerts in MySQL.
        </div>
      `;
      return;
    }

    listBody.innerHTML = items.map(n => {
      const iconCls = n.type === 'checkin'
        ? 'fa-solid fa-user-check'
        : (n.type === 'revenue' ? 'fa-solid fa-calendar-check' : 'fa-solid fa-server');
      const wrapCls = n.type === 'checkin' ? 'checkin' : (n.type === 'revenue' ? 'revenue' : 'alert');
      return `
        <div class="notif-item d-flex align-items-start gap-3 px-3 py-3 border-bottom" style="white-space: normal;">
          <div class="notif-icon ${wrapCls}" style="flex-shrink: 0;">
            <i class="${iconCls}"></i>
          </div>
          <div class="notif-text" style="min-width: 0; flex: 1;">
            <p class="mb-1" style="font-size: 0.81rem; line-height: 1.35; color: var(--text-dark); word-break: break-word;">
              <strong style="color: var(--primary-navy);">${escapeHtml(n.title)}</strong><br>
              ${escapeHtml(n.message)}
            </p>
            <span style="font-size: 0.72rem; color: var(--text-muted);">
              <i class="fa-regular fa-clock me-1"></i>${escapeHtml(n.time)}
            </span>
          </div>
        </div>
      `;
    }).join('');
  } catch (err) {
    listBody.innerHTML = `
      <div class="text-center py-4 text-danger small px-3">
        <i class="fa-solid fa-triangle-exclamation d-block fs-5 mb-1"></i>
        Unable to load MySQL alerts.
      </div>
    `;
  }
}

/* ==========================================================================
   5. REFRESH LIVE DATA BUTTON
   ========================================================================== */
function initRefreshButton() {
  const refreshBtn = document.getElementById('btn-refresh-stats');
  if (!refreshBtn) return;

  refreshBtn.addEventListener('click', (e) => {
    e.preventDefault();
    const icon = refreshBtn.querySelector('i');
    if (icon) icon.classList.add('fa-spin');
    refreshBtn.disabled = true;

    fetchDashboardStatistics((success, message) => {
      if (icon) icon.classList.remove('fa-spin');
      refreshBtn.disabled = false;

      if (window.showToast) {
        if (success) {
          window.showToast('Data Synchronized', 'Fetched real-time hotel records from MySQL database.', 'success');
        } else {
          window.showToast('Synchronization Failed', message || 'Unable to connect to MySQL database.', 'danger');
        }
      }
    });
  });
}

function initRetryConnectionButton() {
  const retryBtn = document.getElementById('btn-retry-db-connection');
  if (!retryBtn) return;

  retryBtn.addEventListener('click', (e) => {
    e.preventDefault();
    const icon = retryBtn.querySelector('i');
    if (icon) icon.classList.add('fa-spin');
    retryBtn.disabled = true;

    fetchDashboardStatistics((success) => {
      if (icon) icon.classList.remove('fa-spin');
      retryBtn.disabled = false;
    });
  });
}

/* ==========================================================================
   6. REAL-TIME DATABASE SYNCHRONIZATION & METRICS CONTROLLER
   ========================================================================== */
async function fetchDashboardStatistics(callback) {
  const statCards = document.querySelectorAll('.stat-card');
  const dbStatusPill = document.getElementById('db-status-pill');
  const dbConnectionLabel = document.getElementById('db-connection-label');
  const dbServerName = document.getElementById('db-server-name');
  const dbSyncTime = document.getElementById('db-sync-time');
  const dbAlertBanner = document.getElementById('db-connection-alert');
  const dbErrorDetails = document.getElementById('db-error-details');

  // Set Visual Loading State on Metric Cards
  statCards.forEach(card => card.classList.add('loading'));

  try {
    // 1. Verify Database Health Status
    const dbStatusRes = await fetch('/api/db/status');
    const dbStatusData = await dbStatusRes.json().catch(() => ({ connected: false }));

    if (!dbStatusRes.ok || !dbStatusData.connected) {
      const errorMsg = dbStatusData.error || 'Connection to MySQL database server failed.';
      handleDatabaseDisconnected(errorMsg);
      if (callback) callback(false, errorMsg);
      return;
    }

    // 2. Update Database Connection Status to Connected
    if (dbStatusPill) {
      dbStatusPill.classList.remove('disconnected');
      dbStatusPill.classList.add('connected');
    }
    const engine = dbStatusData.details?.engine || 'MySQL';
    const database = dbStatusData.details?.database || 'staygenius_db';
    if (dbConnectionLabel) {
      dbConnectionLabel.textContent = `${engine} Connected (${database})`;
    }
    if (dbServerName) {
      const host = dbStatusData.details?.host || 'localhost';
      const port = dbStatusData.details?.port || '3306';
      dbServerName.textContent = `${engine} (${host}:${port})`;
    }
    if (dbAlertBanner) {
      dbAlertBanner.style.display = 'none';
    }

    // 3. Fetch Real-time Dashboard Summary from MySQL
    const summaryRes = await fetch('/api/stats/summary');
    if (!summaryRes.ok) {
      const errorPayload = await summaryRes.json().catch(() => ({}));
      throw new Error(errorPayload.message || 'Database summary query failed.');
    }

    const summaryPayload = await summaryRes.json();
    const stats = summaryPayload.stats;

    if (!stats) {
      throw new Error('Invalid statistics payload received from database.');
    }

    // 4. Update the 8 Real-Time Statistic Cards
    updateStatCard('stat-total-rooms', stats.total_rooms, 'subtext-total-rooms', 'Registered in MySQL Inventory');
    updateStatCard('stat-available-rooms', stats.available_rooms, 'subtext-available-rooms', 'Ready for Immediate Check-in');
    updateStatCard('stat-occupied-rooms', stats.occupied_rooms, 'subtext-occupied-rooms', 'Currently Checked-in Guests');
    updateStatCard('stat-reserved-rooms', stats.reserved_rooms, 'subtext-reserved-rooms', 'Confirmed Advance Bookings');
    updateStatCard('stat-total-bookings', stats.total_bookings, 'subtext-total-bookings', 'Cumulative Database Bookings');
    updateStatCard('stat-checkins', stats.today_checkins, 'subtext-today-checkins', 'Scheduled Arrivals Today');
    updateStatCard('stat-checkouts', stats.today_checkouts, 'subtext-today-checkouts', 'Departures Queued Today');
    
    // Revenue formatted in INR
    const revEl = document.getElementById('stat-revenue');
    const revSub = document.getElementById('subtext-revenue');
    if (revEl) {
      revEl.textContent = stats.total_revenue_formatted || `₹${Math.round(stats.total_revenue).toLocaleString('en-IN')}`;
    }
    if (revSub) {
      revSub.innerHTML = '<i class="fa-solid fa-arrow-trend-up"></i> Completed Transaction Volume';
    }



    // 5. Update Synchronization Timestamp
    const nowFormatted = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    if (dbSyncTime) {
      dbSyncTime.textContent = stats.last_synced || nowFormatted;
    }

    // 6. Update Occupancy Widget & Progress Bars
    if (stats.occupancy_breakdown) {
      updateOccupancyBreakdown(stats.occupancy_breakdown);
    }

    // 7. Update Weekly Bookings Chart with Real Records
    await fetchWeeklyBookingsTrend();

    // 8. Fetch Real Recent Bookings Table
    await fetchRecentBookingsTable();

    // 9. Fetch Phase 2 AI Dynamic Pricing Live Snapshot
    await fetchDashboardDynamicPricing();

    // 10. Fetch Live System & Booking Notifications
    await fetchDashboardNotifications();

    if (callback) callback(true);

  } catch (error) {
    console.error('Database Integration Exception:', error);
    handleDatabaseDisconnected(error.message);
    if (callback) callback(false, error.message);
  } finally {
    statCards.forEach(card => card.classList.remove('loading'));
  }
}

/**
 * Updates an individual stat card with verified database values
 */
function updateStatCard(valueElementId, value, subtextId, verifiedLabel) {
  const el = document.getElementById(valueElementId);
  const sub = document.getElementById(subtextId);

  if (el) {
    el.textContent = value !== undefined && value !== null ? value : 0;
  }
  if (sub && verifiedLabel) {
    sub.innerHTML = `<i class="fa-solid fa-circle-check text-success"></i> ${verifiedLabel}`;
  }
}

/**
 * Handles Disconnected Database state strictly according to requirements:
 * Displays connection error instead of displaying fake statistics.
 */
function handleDatabaseDisconnected(errorMessage) {
  const dbStatusPill = document.getElementById('db-status-pill');
  const dbConnectionLabel = document.getElementById('db-connection-label');
  const dbAlertBanner = document.getElementById('db-connection-alert');
  const dbErrorDetails = document.getElementById('db-error-details');
  const dbSyncTime = document.getElementById('db-sync-time');

  // Update Status Pill
  if (dbStatusPill) {
    dbStatusPill.classList.remove('connected');
    dbStatusPill.classList.add('disconnected');
  }
  if (dbConnectionLabel) {
    dbConnectionLabel.textContent = 'MySQL Disconnected';
  }
  if (dbSyncTime) {
    dbSyncTime.textContent = 'Unavailable (Offline)';
  }

  // Reveal Connection Alert Banner with exact error
  if (dbAlertBanner) {
    dbAlertBanner.style.display = 'flex';
  }
  if (dbErrorDetails) {
    dbErrorDetails.innerHTML = `
      Unable to connect to MySQL database at <code>localhost:3306</code>.<br>
      <span style="font-size:0.8rem; color:#771D1D; font-family: monospace;">Details: ${escapeHtml(errorMessage || 'Connection refused')}</span>
    `;
  }

  // Set all 8 Stat Cards to "--" and label as Disconnected (No fake values)
  const statIds = [
    { val: 'stat-total-rooms', sub: 'subtext-total-rooms' },
    { val: 'stat-available-rooms', sub: 'subtext-available-rooms' },
    { val: 'stat-occupied-rooms', sub: 'subtext-occupied-rooms' },
    { val: 'stat-reserved-rooms', sub: 'subtext-reserved-rooms' },
    { val: 'stat-total-bookings', sub: 'subtext-total-bookings' },
    { val: 'stat-checkins', sub: 'subtext-today-checkins' },
    { val: 'stat-checkouts', sub: 'subtext-today-checkouts' },
    { val: 'stat-revenue', sub: 'subtext-revenue' }
  ];

  statIds.forEach(item => {
    const el = document.getElementById(item.val);
    const sub = document.getElementById(item.sub);
    if (el) el.textContent = '--';
    if (sub) {
      sub.innerHTML = '<span style="color:#DC2626;"><i class="fa-solid fa-triangle-exclamation"></i> Database Disconnected</span>';
    }
  });

  // Empty out occupancy progress bars
  const pOccupied = document.getElementById('progress-occupied');
  const pAvailable = document.getElementById('progress-available');
  const pReserved = document.getElementById('progress-reserved');
  const pMaintenance = document.getElementById('progress-maintenance');
  if (pOccupied) pOccupied.style.width = '0%';
  if (pAvailable) pAvailable.style.width = '0%';
  if (pReserved) pReserved.style.width = '0%';
  if (pMaintenance) pMaintenance.style.width = '0%';

  const pOccupiedLbl = document.getElementById('progress-occupied-label');
  const pAvailableLbl = document.getElementById('progress-available-label');
  const pReservedLbl = document.getElementById('progress-reserved-label');
  const pMaintenanceLbl = document.getElementById('progress-maintenance-label');
  if (pOccupiedLbl) pOccupiedLbl.textContent = '-- Rooms (0%)';
  if (pAvailableLbl) pAvailableLbl.textContent = '-- Rooms (0%)';
  if (pReservedLbl) pReservedLbl.textContent = '-- Rooms (0%)';
  if (pMaintenanceLbl) pMaintenanceLbl.textContent = '-- Rooms (0%)';

  // Render Disconnected Notice in Recent Bookings Table
  const tbody = document.getElementById('bookings-table-tbody');
  if (tbody) {
    tbody.innerHTML = `
      <tr>
        <td colspan="10" style="text-align: center; padding: 36px 20px; color: #991B1B;">
          <i class="fa-solid fa-database" style="font-size: 2rem; margin-bottom: 10px; display: block; opacity: 0.6;"></i>
          <strong>MySQL Database Disconnected</strong>
          <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 4px;">
            Cannot retrieve live booking logs without an active MySQL connection.
          </div>
        </td>
      </tr>
    `;
  }

  // Reset Donut Chart
  if (occupancyChartInstance) {
    occupancyChartInstance.data.labels = ['Database Disconnected'];
    occupancyChartInstance.data.datasets[0].data = [1];
    occupancyChartInstance.data.datasets[0].backgroundColor = ['#E2E8F0'];
    occupancyChartInstance.update();
  }

  // Reset Weekly Chart
  if (weeklyChartInstance) {
    weeklyChartInstance.data.datasets[0].data = [0, 0, 0, 0, 0, 0, 0];
    weeklyChartInstance.data.datasets[1].data = [0, 0, 0, 0, 0, 0, 0];
    weeklyChartInstance.update();
  }

  // Reset AI Dynamic Pricing Snapshot
  const dashPricingTbody = document.getElementById('dashboard-pricing-tbody');
  if (dashPricingTbody) {
    dashPricingTbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; padding: 24px; color: #991B1B;">
          <i class="fa-solid fa-database"></i> MySQL Disconnected — AI Dynamic Pricing requires live database access.
        </td>
      </tr>
    `;
  }
  ['dash-ai-avg-surge', 'dash-ai-daily-lift', 'dash-ai-occupancy'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.textContent = '--';
  });
}

/* ==========================================================================
   PHASE 2: DASHBOARD AI DYNAMIC PRICING SNAPSHOT
   ========================================================================== */
function initDashboardPricingButton() {
  const btn = document.getElementById('btn-dashboard-recalc-pricing');
  if (!btn) return;

  btn.addEventListener('click', async () => {
    const icon = btn.querySelector('i');
    const label = btn.querySelector('span');
    btn.disabled = true;
    if (icon) icon.className = 'fa-solid fa-spinner fa-spin';
    if (label) label.textContent = 'Calculating...';

    try {
      const res = await fetch('/api/pricing/recalculate', { method: 'POST' });
      const payload = await res.json();
      if (!res.ok || payload.status !== 'success') {
        throw new Error(payload.message || 'Recalculation failed');
      }
      renderDashboardPricingSnapshot(payload.pricing);
      if (window.showToast) {
        window.showToast('AI Dynamic Pricing Updated', payload.message, 'success');
      }
    } catch (err) {
      if (window.showToast) {
        window.showToast('AI Pricing Error', err.message, 'danger');
      }
    } finally {
      btn.disabled = false;
      if (icon) icon.className = 'fa-solid fa-bolt';
      if (label) label.textContent = 'Run AI Pricing Model';
    }
  });
}

async function fetchDashboardDynamicPricing() {
  try {
    const res = await fetch('/api/pricing/overview');
    if (!res.ok) return;
    const payload = await res.json();
    if (payload.status === 'success' && payload.pricing) {
      renderDashboardPricingSnapshot(payload.pricing);
    }
  } catch (err) {
    console.warn('Could not load dashboard dynamic pricing:', err);
  }
}

function renderDashboardPricingSnapshot(pricing) {
  const surgeEl = document.getElementById('dash-ai-avg-surge');
  const liftEl = document.getElementById('dash-ai-daily-lift');
  const occEl = document.getElementById('dash-ai-occupancy');
  const modelEl = document.getElementById('dash-ai-model');
  const tbody = document.getElementById('dashboard-pricing-tbody');

  const avgSurge = Number(pricing.avg_surge_pct || 0);
  if (surgeEl) surgeEl.textContent = `${avgSurge >= 0 ? '+' : ''}${avgSurge}%`;
  if (liftEl) liftEl.textContent = pricing.projected_daily_lift_formatted || '₹0';
  if (occEl) occEl.textContent = `${pricing.occupancy_rate_pct || 0}%`;
  if (modelEl) modelEl.textContent = `LinearRegression (R² ${pricing.model_r2 || 0})`;

  if (!tbody) return;
  const rooms = (pricing.rooms || [])
    .slice()
    .sort((a, b) => b.surge_pct - a.surge_pct)
    .slice(0, 8);

  if (rooms.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; padding: 24px; color: var(--text-muted);">
          No rooms registered in MySQL yet. Add rooms to calculate live AI dynamic rates.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = rooms.map(r => {
    const surge = Number(r.surge_pct || 0);
    const delta = Number(r.price_delta || 0);
    const surgeClass = surge >= 15 ? 'surge-high' : (surge > 0 ? 'surge-up' : (surge < 0 ? 'surge-down' : 'surge-neutral'));
    const statusBadge = r.status === 'Available' ? 'badge-success' : (r.status === 'Occupied' ? 'badge-blue' : (r.status === 'Reserved' ? 'badge-gold' : 'badge-pipeline'));
    return `
      <tr>
        <td><span class="room-number-pill">Room ${escapeHtml(r.number)}</span></td>
        <td><strong>${escapeHtml(r.type)}</strong></td>
        <td><span class="badge ${statusBadge}">${escapeHtml(r.status)}</span></td>
        <td style="color: var(--text-muted);">₹${Math.round(r.base_price).toLocaleString('en-IN')}</td>
        <td><span class="demand-value-badge">${Number(r.demand_score).toFixed(2)}x</span></td>
        <td><strong style="color: var(--primary-navy);">₹${Math.round(r.current_price).toLocaleString('en-IN')}</strong></td>
        <td>
          <span class="surge-pill ${surgeClass}">
            ${surge >= 0 ? '+' : ''}${surge}% (${delta >= 0 ? '+' : '-'}₹${Math.round(Math.abs(delta)).toLocaleString('en-IN')})
          </span>
        </td>
      </tr>
    `;
  }).join('');
}

/* ==========================================================================
   7. OCCUPANCY BREAKDOWN & DONUT CHART UPDATE
   ========================================================================== */
function updateOccupancyBreakdown(data) {
  const occupCount = data.occupied || 0;
  const availCount = data.available || 0;
  const resCount = data.reserved || 0;
  const maintCount = data.maintenance || 0;

  const occupPct = Math.round(data.occupied_percentage || 0);
  const availPct = Math.round(data.available_percentage || 0);
  const resPct = Math.round(data.reserved_percentage || 0);
  const maintPct = Math.round(data.maintenance_percentage || 0);

  // Update Progress Bars
  const occupBar = document.getElementById('progress-occupied');
  const availBar = document.getElementById('progress-available');
  const resBar = document.getElementById('progress-reserved');
  const maintBar = document.getElementById('progress-maintenance');

  if (occupBar) occupBar.style.width = `${occupPct}%`;
  if (availBar) availBar.style.width = `${availPct}%`;
  if (resBar) resBar.style.width = `${resPct}%`;
  if (maintBar) maintBar.style.width = `${maintPct}%`;

  // Update Labels
  const occupLbl = document.getElementById('progress-occupied-label');
  const availLbl = document.getElementById('progress-available-label');
  const resLbl = document.getElementById('progress-reserved-label');
  const maintLbl = document.getElementById('progress-maintenance-label');

  if (occupLbl) occupLbl.textContent = `${occupCount} Rooms (${occupPct}%)`;
  if (availLbl) availLbl.textContent = `${availCount} Rooms (${availPct}%)`;
  if (resLbl) resLbl.textContent = `${resCount} Rooms (${resPct}%)`;
  if (maintLbl) maintLbl.textContent = `${maintCount} Rooms (${maintPct}%)`;

  // Update Donut Chart
  if (occupancyChartInstance) {
    occupancyChartInstance.data.labels = [
      `Occupied (${occupCount})`,
      `Available (${availCount})`,
      `Reserved (${resCount})`,
      `Maintenance (${maintCount})`
    ];
    occupancyChartInstance.data.datasets[0].data = [occupCount, availCount, resCount, maintCount];
    occupancyChartInstance.data.datasets[0].backgroundColor = [
      '#2563EB', // Royal Blue
      '#10B981', // Emerald Green
      '#D6A85F', // Warm Gold
      '#F59E0B'  // Warm Amber
    ];
    occupancyChartInstance.update();
  }
}

/* ==========================================================================
   8. WEEKLY BOOKINGS TREND (CHART.JS)
   ========================================================================== */
async function fetchWeeklyBookingsTrend() {
  if (!weeklyChartInstance) return;

  try {
    const res = await fetch('/api/stats/weekly-bookings');
    if (!res.ok) return;

    const payload = await res.json();
    if (payload.status === 'success' && payload.data) {
      const data = payload.data;
      if (data.labels && data.confirmed_bookings) {
        weeklyChartInstance.data.labels = data.labels;
        weeklyChartInstance.data.datasets[0].data = data.confirmed_bookings;
        weeklyChartInstance.data.datasets[1].data = data.checkins_completed;
        weeklyChartInstance.update();
      }
    }
  } catch (err) {
    console.warn('Weekly bookings chart query failed:', err);
  }
}

/* ==========================================================================
   9. RECENT BOOKINGS TABLE (MYSQL PERSISTENCE)
   ========================================================================== */
async function fetchRecentBookingsTable() {
  const tbody = document.getElementById('bookings-table-tbody');
  if (!tbody) return;

  const statusFilter = document.getElementById('filter-booking-status')?.value || 'All';

  const params = new URLSearchParams({ limit: '50' });
  if (statusFilter !== 'All') params.append('status', statusFilter);

  try {
    const res = await fetch(`/api/bookings?${params.toString()}`);
    if (!res.ok) throw new Error('HTTP ' + res.status);

    const payload = await res.json();
    const bookings = payload.bookings || [];

    if (bookings.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7">
            <div class="table-empty-message" style="text-align: center; padding: 30px; color: var(--text-muted);">
              <i class="fa-solid fa-inbox" style="font-size: 1.8rem; margin-bottom: 8px; display: block; opacity: 0.5;"></i>
              <strong>No bookings found.</strong>
              <div>No reservations matched the selected status filter.</div>
            </div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = bookings.map(b => {
      const statusClass = getBookingStatusPillClass(b.status);
      const initials = getInitials(b.guest_name);
      const bookingCode = b.booking_code || `BK-${b.id}`;

      return `
        <tr>
          <td><strong>#${escapeHtml(bookingCode)}</strong></td>
          <td>
            <div class="guest-cell">
              <div class="guest-avatar">${initials}</div>
              <div>
                <strong>${escapeHtml(b.guest_name)}</strong>
                <div style="font-size:0.74rem; color:var(--text-muted);">${escapeHtml(b.guest_email || 'guest@hotel.com')}</div>
              </div>
            </div>
          </td>
          <td><span class="room-number-pill">Room ${escapeHtml(b.room_number)}</span></td>
          <td>
            <div style="font-size: 0.8rem;">${formatDateDisplay(b.check_in)} &rarr; ${formatDateDisplay(b.check_out)}</div>
          </td>
          <td><strong style="color: #FFFFFF;">₹${Number(b.amount || 0).toLocaleString('en-IN')}</strong></td>
          <td><span class="status-pill ${statusClass}"><i class="${getBookingStatusIcon(b.status)}"></i> ${escapeHtml(b.status)}</span></td>
          <td style="text-align: right; font-size: 0.8rem; color: var(--text-muted); max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
            ${escapeHtml(b.special_requests || 'None')}
          </td>
        </tr>
      `;
    }).join('');

  } catch (err) {
    console.warn('Could not fetch /api/bookings:', err);
  }
}

function initBookingFilters() {
  const statSel = document.getElementById('filter-booking-status');
  const refreshBtn = document.getElementById('btn-refresh-bookings');

  if (statSel) {
    statSel.addEventListener('change', () => fetchRecentBookingsTable());
  }

  if (refreshBtn) {
    refreshBtn.addEventListener('click', () => {
      fetchRecentBookingsTable();
      if (window.showToast) window.showToast('Bookings Refreshed', 'Fetched latest database records.', 'info');
    });
  }
}

function getBookingStatusPillClass(status) {
  const s = (status || '').toLowerCase();
  if (s.includes('in') || s.includes('checked-in')) return 'checkedin';
  if (s.includes('out') || s.includes('checked-out')) return 'checkedout';
  if (s.includes('confirm')) return 'confirmed';
  if (s.includes('cancel')) return 'cancelled';
  return 'pending';
}

function getBookingStatusIcon(status) {
  const s = (status || '').toLowerCase();
  if (s.includes('in')) return 'fa-solid fa-circle-check';
  if (s.includes('out')) return 'fa-solid fa-door-closed';
  if (s.includes('confirm')) return 'fa-solid fa-calendar-check';
  if (s.includes('cancel')) return 'fa-solid fa-ban';
  return 'fa-solid fa-clock';
}

function formatDateDisplay(dateStr) {
  if (!dateStr) return '--';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
  } catch (e) {
    return dateStr;
  }
}

function getInitials(name) {
  if (!name) return 'AU';
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return name.slice(0, 2).toUpperCase();
}

function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/* ==========================================================================
   10. ADD NEW ROOM MODAL & DIRECT MYSQL INSERTION
   ========================================================================== */
function initAddRoomModal() {
  const modal = document.getElementById('add-room-modal');
  const btnOpenHeader = document.getElementById('btn-open-add-room-modal');
  const btnOpenQuick = document.getElementById('btn-quick-add-room');
  const btnClose = document.getElementById('btn-close-room-modal');
  const btnCancel = document.getElementById('btn-cancel-room-modal');
  const form = document.getElementById('dashboard-add-room-form');
  const alertBox = document.getElementById('add-room-modal-alert');
  const submitBtn = document.getElementById('btn-save-room-submit');

  if (!modal || !form) return;

  function openModal() {
    modal.classList.add('active');
    if (alertBox) {
      alertBox.style.display = 'none';
      alertBox.className = 'alert-box';
    }
    const numInput = document.getElementById('room-number-input');
    if (numInput) {
      setTimeout(() => numInput.focus(), 150);
    }
  }

  function closeModal() {
    modal.classList.remove('active');
  }

  if (btnOpenHeader) btnOpenHeader.addEventListener('click', openModal);
  if (btnOpenQuick) btnOpenQuick.addEventListener('click', openModal);
  if (btnClose) btnClose.addEventListener('click', closeModal);
  if (btnCancel) btnCancel.addEventListener('click', closeModal);

  // Close when clicking modal backdrop overlay
  modal.addEventListener('click', (e) => {
    if (e.target === modal) {
      closeModal();
    }
  });

  // Close on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal.classList.contains('active')) {
      closeModal();
    }
  });

  // Handle Form Submission
  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const roomNumber = document.getElementById('room-number-input').value.trim();
    const roomType = document.getElementById('room-type-input').value.trim();
    const roomPrice = parseFloat(document.getElementById('room-price-input').value);
    const roomCapacity = parseInt(document.getElementById('room-capacity-input').value, 10);
    const roomFloor = document.getElementById('room-floor-input').value.trim();
    const roomStatus = document.getElementById('room-status-input').value.trim();
    const roomBed = document.getElementById('room-bed-input').value.trim();
    const roomDemand = parseFloat(document.getElementById('room-demand-input')?.value || '1.15');
    const roomDesc = document.getElementById('room-desc-input').value.trim();

    // Collect Amenities
    const amenities = [];
    document.querySelectorAll('.room-amenity-cb:checked').forEach(cb => {
      amenities.push(cb.value);
    });

    // Form Field Validation
    if (!roomNumber) {
      showModalAlert('Please enter a valid Room Number.', 'danger');
      document.getElementById('room-number-input').focus();
      return;
    }
    if (!roomType) {
      showModalAlert('Please select a Room Type.', 'danger');
      return;
    }
    if (isNaN(roomPrice) || roomPrice <= 0) {
      showModalAlert('Please enter a valid price per night (e.g. 3500).', 'danger');
      document.getElementById('room-price-input').focus();
      return;
    }
    if (isNaN(roomCapacity) || roomCapacity < 1) {
      showModalAlert('Please enter guest capacity (minimum 1 guest).', 'danger');
      document.getElementById('room-capacity-input').focus();
      return;
    }
    if (!roomFloor) {
      showModalAlert('Please select a Floor level.', 'danger');
      return;
    }
    if (!roomStatus) {
      showModalAlert('Please select Room Status.', 'danger');
      return;
    }

    // Set Submit Button Loading
    const originalSubmitHtml = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving to MySQL...';

    const payload = {
      number: roomNumber,
      type: roomType,
      price: roomPrice,
      base_price: roomPrice,
      demand_score: isNaN(roomDemand) ? 1.15 : roomDemand,
      capacity: roomCapacity,
      floor: roomFloor,
      status: roomStatus,
      bed_type: roomBed,
      amenities: amenities,
      description: roomDesc
    };

    try {
      const response = await fetch('/api/rooms', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const resData = await response.json();

      if (!response.ok || resData.status !== 'success') {
        const errorMsg = resData.message || resData.error || 'Failed to save room in MySQL database.';
        showModalAlert(errorMsg, 'danger');
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalSubmitHtml;
        return;
      }

      // Successful Registration
      closeModal();
      form.reset();
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalSubmitHtml;

      if (window.showToast) {
        window.showToast(
          'Room Registered',
          `Room ${roomNumber} (${roomType}) successfully added to MySQL database.`,
          'success'
        );
      }

      // Automatically refresh dashboard statistics to reflect the newly created room
      fetchDashboardStatistics();

    } catch (err) {
      console.error('Error submitting room:', err);
      showModalAlert('Network or server exception while connecting to MySQL.', 'danger');
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalSubmitHtml;
    }
  });

  function showModalAlert(message, type) {
    if (!alertBox) return;
    alertBox.textContent = message;
    alertBox.className = `alert-box alert-${type}`;
    alertBox.style.display = 'block';
  }
}

/* ==========================================================================
   11. CHART.JS VISUALIZATION INITIALIZATION
   ========================================================================== */
function initChartJS() {
  if (typeof Chart === 'undefined') {
    console.warn('Chart.js library is not loaded.');
    return;
  }

  // Global Typography & Styling Defaults
  Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
  Chart.defaults.color = '#64748B';

  // 1. Weekly Bookings Bar Chart
  const bookingCtx = document.getElementById('weeklyBookingsChart');
  if (bookingCtx) {
    weeklyChartInstance = new Chart(bookingCtx, {
      type: 'bar',
      data: {
        labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        datasets: [
          {
            label: 'Confirmed Bookings',
            data: [0, 0, 0, 0, 0, 0, 0],
            backgroundColor: '#2563EB',
            borderRadius: 6,
            barThickness: 20
          },
          {
            label: 'Check-ins Completed',
            data: [0, 0, 0, 0, 0, 0, 0],
            backgroundColor: '#D6A85F',
            borderRadius: 6,
            barThickness: 20
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'top',
            labels: {
              boxWidth: 12,
              usePointStyle: true,
              pointStyle: 'circle',
              font: { weight: '600', size: 12 }
            }
          },
          tooltip: {
            backgroundColor: '#142D4E',
            titleFont: { size: 13, weight: 'bold' },
            padding: 12,
            cornerRadius: 8
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: '#F1F5F9' },
            ticks: { precision: 0 }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    });
  }

  // 2. Room Occupancy Donut Chart
  const occupancyCtx = document.getElementById('roomOccupancyChart');
  if (occupancyCtx) {
    occupancyChartInstance = new Chart(occupancyCtx, {
      type: 'doughnut',
      data: {
        labels: ['Occupied', 'Available', 'Reserved', 'Maintenance'],
        datasets: [{
          data: [0, 0, 0, 0],
          backgroundColor: [
            '#2563EB', // Royal Blue
            '#10B981', // Emerald Green
            '#D6A85F', // Warm Gold
            '#F59E0B'  // Warm Amber
          ],
          borderWidth: 3,
          borderColor: '#FFFFFF',
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              boxWidth: 12,
              usePointStyle: true,
              pointStyle: 'circle',
              font: { weight: '600', size: 12 }
            }
          },
          tooltip: {
            backgroundColor: '#142D4E',
            padding: 12,
            cornerRadius: 8,
            callbacks: {
              label: function(context) {
                const total = context.dataset.data.reduce((a, b) => a + b, 0) || 1;
                const val = context.raw;
                const pct = Math.round((val / total) * 100);
                return ` ${context.label}: ${pct}%`;
              }
            }
          }
        }
      }
    });
  }
}

/* ==========================================================================
   12. TABLE SEARCH FILTER
   ========================================================================== */
function initTableSearch() {
  const searchInput = document.getElementById('dashboard-search-input');
  const table = document.getElementById('recent-bookings-table');
  if (!searchInput || !table) return;

  searchInput.addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase().trim();
    const rows = table.querySelectorAll('tbody tr');

    rows.forEach(row => {
      const text = row.textContent.toLowerCase();
      if (text.includes(term)) {
        row.style.display = '';
      } else {
        row.style.display = 'none';
      }
    });
  });
}
