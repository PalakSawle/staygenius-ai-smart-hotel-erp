/**
 * StayGenius AI - Phase 2 AI Dynamic Pricing Studio Controller
 * Connects directly to Flask + Pandas + Scikit-Learn + MySQL endpoints:
 *  - GET  /api/pricing/overview
 *  - POST /api/pricing/recalculate
 *  - POST /api/pricing/demand
 */

let pricingChartInstance = null;
let allPricingRooms = [];

document.addEventListener('DOMContentLoaded', () => {
  initSidebarAndProfile();
  initPricingChart();
  initPricingControls();
  loadPricingOverview();
});

function initSidebarAndProfile() {
  const sidebar = document.getElementById('admin-sidebar');
  const toggleBtn = document.getElementById('menu-toggle-btn');
  const closeBtn = document.getElementById('sidebar-close-btn');

  if (toggleBtn && sidebar) toggleBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
  if (closeBtn && sidebar) closeBtn.addEventListener('click', () => sidebar.classList.remove('open'));

  document.querySelectorAll('.btn-sidebar-logout').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      if (confirm('Sign out of StayGenius Hotel ERP?')) {
        sessionStorage.removeItem('staygenius_admin_auth');
        sessionStorage.removeItem('staygenius_admin_user');
        window.location.href = '/login';
      }
    });
  });

  // Load admin profile from sessionStorage
  const stored = sessionStorage.getItem('staygenius_admin_user');
  if (stored) {
    try {
      const user = JSON.parse(stored);
      const name = user.name || 'Admin User';
      const role = user.role || 'General Manager & ERP Admin';
      const parts = name.trim().split(/\s+/);
      const initials = parts.length >= 2 ? (parts[0][0] + parts[1][0]).toUpperCase() : name.slice(0, 2).toUpperCase();

      const els = {
        'top-admin-name': name,
        'top-admin-role': role,
        'top-avatar-initials': initials,
        'sidebar-user-name': name,
        'sidebar-user-role': role,
        'sidebar-avatar-initials': initials
      };
      Object.entries(els).forEach(([id, val]) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      });
    } catch (_) {}
  }
}

function initPricingControls() {
  const recalcBtn = document.getElementById('btn-recalculate-pricing');
  if (recalcBtn) {
    recalcBtn.addEventListener('click', async () => {
      const icon = recalcBtn.querySelector('i');
      const label = recalcBtn.querySelector('span');
      recalcBtn.disabled = true;
      if (icon) icon.className = 'fa-solid fa-spinner fa-spin';
      if (label) label.textContent = 'Running ML Model...';

      try {
        const res = await fetch('/api/pricing/recalculate', { method: 'POST' });
        const payload = await res.json();
        if (!res.ok || payload.status !== 'success') {
          throw new Error(payload.message || 'Recalculation failed');
        }
        renderPricingDashboard(payload.pricing);
        if (window.showToast) {
          window.showToast('AI Prices Optimized', payload.message, 'success');
        }
      } catch (err) {
        if (window.showToast) {
          window.showToast('Recalculation Error', err.message, 'danger');
        }
      } finally {
        recalcBtn.disabled = false;
        if (icon) icon.className = 'fa-solid fa-bolt';
        if (label) label.textContent = 'Recalculate AI Prices';
      }
    });
  }

  ['pricing-search-input', 'pricing-type-filter', 'pricing-status-filter'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener(id === 'pricing-search-input' ? 'input' : 'change', renderPricingTable);
  });
}

async function loadPricingOverview() {
  const pill = document.getElementById('pricing-db-pill');
  const statusLbl = document.getElementById('pricing-engine-status');
  const errAlert = document.getElementById('pricing-error-alert');
  const errText = document.getElementById('pricing-error-text');

  try {
    const res = await fetch('/api/pricing/overview');
    const payload = await res.json();

    if (!res.ok || payload.status !== 'success' || !payload.pricing) {
      throw new Error(payload.message || 'MySQL database disconnected');
    }

    if (pill) {
      pill.classList.remove('disconnected');
      pill.classList.add('connected');
    }
    if (statusLbl) statusLbl.textContent = 'AI Pricing Engine Active (MySQL Synced)';
    if (errAlert) errAlert.style.display = 'none';

    renderPricingDashboard(payload.pricing);
  } catch (err) {
    if (pill) {
      pill.classList.remove('connected');
      pill.classList.add('disconnected');
    }
    if (statusLbl) statusLbl.textContent = 'MySQL Disconnected';
    if (errAlert) errAlert.style.display = 'flex';
    if (errText) errText.textContent = err.message;

    const tbody = document.getElementById('pricing-table-tbody');
    if (tbody) {
      tbody.innerHTML = `
        <tr>
          <td colspan="8" style="text-align: center; padding: 36px; color: #991B1B;">
            <i class="fa-solid fa-database" style="font-size: 1.8rem; margin-bottom: 8px; display: block;"></i>
            <strong>Unable to load AI dynamic prices.</strong>
            <div style="font-size: 0.85rem; margin-top: 4px;">${escapeHtml(err.message)}</div>
          </td>
        </tr>
      `;
    }
  }
}

function renderPricingDashboard(pricing) {
  allPricingRooms = pricing.rooms || [];

  // Status bar metadata
  const r2El = document.getElementById('ml-model-r2');
  const calcEl = document.getElementById('ml-last-calculated');
  if (r2El) r2El.textContent = pricing.model_r2 !== undefined ? pricing.model_r2.toFixed(4) : '--';
  if (calcEl) calcEl.textContent = pricing.last_calculated || '--';

  // 4 KPI Cards
  const surgeEl = document.getElementById('kpi-avg-surge');
  const surgingRoomsEl = document.getElementById('kpi-surging-rooms');
  const liftEl = document.getElementById('kpi-daily-lift');
  const revCompareEl = document.getElementById('kpi-revenue-compare');
  const occEl = document.getElementById('kpi-occupancy-rate');
  const demandEl = document.getElementById('kpi-avg-demand');

  const avgSurge = Number(pricing.avg_surge_pct || 0);
  if (surgeEl) surgeEl.textContent = `${avgSurge >= 0 ? '+' : ''}${avgSurge}%`;
  if (surgingRoomsEl) {
    surgingRoomsEl.innerHTML = `<i class="fa-solid fa-fire"></i> ${pricing.surging_rooms || 0} of ${pricing.total_rooms || 0} rooms above base rate`;
  }
  if (liftEl) liftEl.textContent = pricing.projected_daily_lift_formatted || '₹0';
  if (revCompareEl) {
    revCompareEl.innerHTML = `<i class="fa-solid fa-coins"></i> Base ₹${Math.round(pricing.total_base_daily || 0).toLocaleString('en-IN')} → AI ₹${Math.round(pricing.total_dynamic_daily || 0).toLocaleString('en-IN')}`;
  }
  if (occEl) occEl.textContent = `${pricing.occupancy_rate_pct || 0}%`;
  if (demandEl) demandEl.textContent = `${Number(pricing.avg_demand_score || 0).toFixed(2)}x`;

  // ML Coefficients
  const coefs = pricing.model_coefficients || {};
  const setCoef = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val !== undefined ? (val >= 0 ? `+${val}` : `${val}`) : '--';
  };
  setCoef('coef-demand', coefs.demand_score);
  setCoef('coef-occupancy', coefs.occupancy_rate);
  setCoef('coef-tier', coefs.room_tier);
  setCoef('coef-status', coefs.status_pressure);
  setCoef('coef-intercept', coefs.intercept);

  // Update Chart.js
  if (pricingChartInstance && pricing.type_comparison) {
    pricingChartInstance.data.labels = pricing.type_comparison.labels || [];
    pricingChartInstance.data.datasets[0].data = pricing.type_comparison.avg_base_prices || [];
    pricingChartInstance.data.datasets[1].data = pricing.type_comparison.avg_dynamic_prices || [];
    pricingChartInstance.update();
  }

  // Render Matrix Table
  renderPricingTable();
}

function renderPricingTable() {
  const tbody = document.getElementById('pricing-table-tbody');
  if (!tbody) return;

  const search = (document.getElementById('pricing-search-input')?.value || '').toLowerCase().trim();
  const typeF = document.getElementById('pricing-type-filter')?.value || 'All';
  const statusF = document.getElementById('pricing-status-filter')?.value || 'All';

  const filtered = allPricingRooms.filter(r => {
    const matchSearch = !search ||
      String(r.number).toLowerCase().includes(search) ||
      (r.type || '').toLowerCase().includes(search) ||
      (r.status || '').toLowerCase().includes(search) ||
      (r.floor || '').toLowerCase().includes(search);
    const matchType = typeF === 'All' || r.type === typeF;
    const matchStatus = statusF === 'All' || r.status === statusF;
    return matchSearch && matchType && matchStatus;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align: center; padding: 30px; color: var(--text-muted);">
          No rooms match your filter criteria.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = filtered.map(r => {
    const surge = Number(r.surge_pct || 0);
    const delta = Number(r.price_delta || 0);
    const surgeClass = surge >= 15 ? 'surge-high' : (surge > 0 ? 'surge-up' : (surge < 0 ? 'surge-down' : 'surge-neutral'));
    const statusClass = getRoomStatusBadgeClass(r.status);

    return `
      <tr>
        <td><span class="room-number-pill">Room ${escapeHtml(r.number)}</span></td>
        <td>
          <strong>${escapeHtml(r.type)}</strong>
          <div style="font-size: 0.74rem; color: var(--text-muted);">${escapeHtml(r.floor)} &bull; ${r.capacity} Guests</div>
        </td>
        <td><span class="badge ${statusClass}">${escapeHtml(r.status)}</span></td>
        <td><span style="color: var(--text-muted); font-weight: 600;">₹${Math.round(r.base_price).toLocaleString('en-IN')}</span></td>
        <td>
          <div class="demand-control-wrap">
            <input type="range"
                   class="demand-slider"
                   id="slider-${r.id}"
                   min="0.80" max="2.00" step="0.05"
                   value="${Number(r.demand_score).toFixed(2)}"
                   oninput="document.getElementById('dval-${r.id}').textContent = parseFloat(this.value).toFixed(2)">
            <span class="demand-value-badge" id="dval-${r.id}">${Number(r.demand_score).toFixed(2)}</span>
            <button type="button" class="btn-apply-demand" onclick="applyRoomDemand(${r.id}, '${escapeHtml(r.number)}')" title="Save demand score to MySQL & recalculate AI price">
              Apply
            </button>
          </div>
        </td>
        <td>
          <strong style="font-size: 1rem; color: var(--primary-navy);">₹${Math.round(r.current_price).toLocaleString('en-IN')}</strong>
          <div style="font-size: 0.72rem; color: var(--text-muted);">${r.multiplier}x ML rate</div>
        </td>
        <td>
          <span class="surge-pill ${surgeClass}">
            ${surge >= 0 ? '+' : ''}${surge}% (${delta >= 0 ? '+' : '-'}₹${Math.round(Math.abs(delta)).toLocaleString('en-IN')})
          </span>
        </td>
        <td>
          <span class="signal-chip ${surgeClass}">${escapeHtml(r.pricing_signal)}</span>
        </td>
      </tr>
    `;
  }).join('');
}

window.applyRoomDemand = async function(roomId, roomNumber) {
  const slider = document.getElementById(`slider-${roomId}`);
  if (!slider) return;
  const demandVal = parseFloat(slider.value);

  try {
    const res = await fetch('/api/pricing/demand', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ room_id: roomId, demand_score: demandVal })
    });
    const payload = await res.json();
    if (!res.ok || payload.status !== 'success') {
      throw new Error(payload.message || 'Update failed');
    }

    renderPricingDashboard(payload.pricing);
    if (window.showToast) {
      const updatedPrice = payload.room ? `₹${Math.round(payload.room.current_price).toLocaleString('en-IN')}` : '';
      window.showToast(
        `Room ${roomNumber} AI Rate Updated`,
        `Demand set to ${demandVal.toFixed(2)} → New MySQL dynamic price: ${updatedPrice}`,
        'success'
      );
    }
  } catch (err) {
    if (window.showToast) {
      window.showToast('Update Error', err.message, 'danger');
    }
  }
};

function initPricingChart() {
  const ctx = document.getElementById('pricingComparisonChart');
  if (!ctx || typeof Chart === 'undefined') return;

  Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
  Chart.defaults.color = '#64748B';

  pricingChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: [],
      datasets: [
        {
          label: 'Static Base Price (₹)',
          data: [],
          backgroundColor: '#142D4E',
          borderRadius: 6,
          barThickness: 24
        },
        {
          label: 'AI Dynamic Price (₹)',
          data: [],
          backgroundColor: '#D6A85F',
          borderRadius: 6,
          barThickness: 24
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { usePointStyle: true, pointStyle: 'circle', font: { weight: '600', size: 12 } }
        },
        tooltip: {
          backgroundColor: '#142D4E',
          padding: 12,
          cornerRadius: 8,
          callbacks: {
            label: (context) => ` ${context.dataset.label}: ₹${Math.round(context.raw).toLocaleString('en-IN')}`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: '#F1F5F9' },
          ticks: { callback: (val) => '₹' + Number(val).toLocaleString('en-IN') }
        },
        x: { grid: { display: false } }
      }
    }
  });
}

function getRoomStatusBadgeClass(status) {
  if (status === 'Available') return 'badge-success';
  if (status === 'Occupied') return 'badge-blue';
  if (status === 'Reserved') return 'badge-gold';
  return 'badge-pipeline';
}

function escapeHtml(text) {
  if (text === null || text === undefined) return '';
  const div = document.createElement('div');
  div.textContent = String(text);
  return div.innerHTML;
}
