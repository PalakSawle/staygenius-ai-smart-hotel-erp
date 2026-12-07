/**
 * StayGenius AI - Room Management & AI Dynamic Pricing Controller
 * Connected directly to Flask + MySQL + Scikit-Learn Dynamic Pricing Engine:
 *  - GET    /api/rooms
 *  - POST   /api/rooms
 *  - PUT    /api/rooms/<id>
 *  - DELETE /api/rooms/<id>
 *  - POST   /api/rooms/status
 *  - POST   /api/pricing/recalculate
 */

let currentRooms = [];
let editingRoomId = null;
let deletingRoomId = null;

document.addEventListener('DOMContentLoaded', () => {
  initSidebarAndAuth();
  initToolbar();
  initModals();
  initRecalculatePricesButton();
  fetchRoomsFromMySQL();
});

/* ==========================================================================
   SIDEBAR & LOGOUT
   ========================================================================== */
function initSidebarAndAuth() {
  const sidebar = document.getElementById('admin-sidebar');
  const toggleBtn = document.getElementById('menu-toggle-btn');
  const closeBtn = document.getElementById('sidebar-close-btn');

  if (toggleBtn && sidebar) toggleBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
  if (closeBtn && sidebar) closeBtn.addEventListener('click', () => sidebar.classList.remove('open'));

  document.querySelectorAll('.btn-sidebar-logout').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      if (confirm('Are you sure you want to sign out of StayGenius Hotel ERP?')) {
        sessionStorage.removeItem('staygenius_admin_auth');
        sessionStorage.removeItem('staygenius_admin_user');
        window.location.href = '/login';
      }
    });
  });
}

/* ==========================================================================
   LIVE MYSQL DATA FETCHING
   ========================================================================== */
async function fetchRoomsFromMySQL() {
  const gridContainer = document.getElementById('rooms-grid-container');
  if (gridContainer && currentRooms.length === 0) {
    gridContainer.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 48px; color: var(--text-muted);">
        <i class="fa-solid fa-spinner fa-spin" style="font-size: 1.8rem; margin-bottom: 10px; display: block;"></i>
        Loading live rooms &amp; AI dynamic prices from MySQL database...
      </div>
    `;
  }

  try {
    const res = await fetch('/api/rooms');
    const payload = await res.json();

    if (!res.ok || payload.status !== 'success') {
      throw new Error(payload.message || 'Could not fetch rooms from MySQL.');
    }

    currentRooms = (payload.rooms || []).map(r => ({
      id: r.id,
      number: String(r.number),
      type: r.type,
      base_price: Number(r.base_price || r.price || 0),
      current_price: Number(r.current_price || r.price || 0),
      price: Number(r.current_price || r.price || 0),
      demand_score: Number(r.demand_score || 1.0),
      surge_pct: Number(r.surge_pct || 0),
      price_delta: Number(r.price_delta || 0),
      capacity: Number(r.capacity || 2),
      floor: r.floor || 'Floor 1',
      bedType: r.bed_type || r.bedType || 'Double Bed',
      status: r.status || 'Available',
      amenities: Array.isArray(r.amenities) ? r.amenities : (r.amenities ? String(r.amenities).split(',').map(a => a.trim()).filter(Boolean) : []),
      image: r.image || 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80',
      description: r.description || ''
    }));

    renderAll();
  } catch (err) {
    console.error('Failed to fetch rooms from MySQL:', err);
    if (gridContainer) {
      gridContainer.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 48px; color: #991B1B; background: #FFF5F5; border-radius: 12px; border: 1px solid #FEB2B2;">
          <i class="fa-solid fa-database" style="font-size: 2rem; margin-bottom: 10px; display: block;"></i>
          <strong>MySQL Database Disconnected</strong>
          <p style="font-size: 0.85rem; margin-top: 4px;">${escapeHtml(err.message)}</p>
        </div>
      `;
    }
  }
}

function initRecalculatePricesButton() {
  const btn = document.getElementById('btn-recalculate-ai-prices');
  if (!btn) return;

  btn.addEventListener('click', async () => {
    const icon = btn.querySelector('i');
    const span = btn.querySelector('span');
    btn.disabled = true;
    if (icon) icon.className = 'fa-solid fa-spinner fa-spin';
    if (span) span.textContent = 'Running ML Model...';

    try {
      const res = await fetch('/api/pricing/recalculate', { method: 'POST' });
      const payload = await res.json();
      if (!res.ok || payload.status !== 'success') {
        throw new Error(payload.message || 'AI pricing recalculation failed.');
      }
      await fetchRoomsFromMySQL();
      if (window.showToast) {
        window.showToast('AI Prices Recalculated', payload.message, 'success');
      }
    } catch (err) {
      if (window.showToast) {
        window.showToast('AI Pricing Error', err.message, 'danger');
      }
    } finally {
      btn.disabled = false;
      if (icon) icon.className = 'fa-solid fa-bolt';
      if (span) span.textContent = 'Recalculate AI Prices';
    }
  });
}

/* ==========================================================================
   RENDERERS & STAT CALCULATIONS
   ========================================================================== */
function renderAll() {
  updateStatistics();
  renderRooms();
}

function updateStatistics() {
  const total = currentRooms.length;
  const available = currentRooms.filter(r => r.status === 'Available').length;
  const occupied = currentRooms.filter(r => r.status === 'Occupied').length;
  const maintenance = currentRooms.filter(r => r.status === 'Maintenance').length;

  const totalEl = document.getElementById('rooms-total-count');
  const availEl = document.getElementById('rooms-avail-count');
  const occupEl = document.getElementById('rooms-occup-count');
  const maintEl = document.getElementById('rooms-maint-count');

  if (totalEl) totalEl.textContent = total;
  if (availEl) availEl.textContent = available;
  if (occupEl) occupEl.textContent = occupied;
  if (maintEl) maintEl.textContent = maintenance;
}

function getFilteredAndSortedRooms() {
  const searchTerm = (document.getElementById('room-search-input')?.value || '').toLowerCase().trim();
  const selectedType = document.getElementById('room-type-filter')?.value || 'All';
  const selectedStatus = document.getElementById('room-status-filter')?.value || 'All';
  const selectedSort = document.getElementById('room-price-sort')?.value || 'default';

  return currentRooms
    .filter(room => {
      const matchesSearch = !searchTerm ||
        room.number.toLowerCase().includes(searchTerm) ||
        room.type.toLowerCase().includes(searchTerm) ||
        room.bedType.toLowerCase().includes(searchTerm) ||
        (room.floor || '').toLowerCase().includes(searchTerm) ||
        (room.amenities && room.amenities.some(a => a.toLowerCase().includes(searchTerm)));

      const matchesType = (selectedType === 'All') || (room.type === selectedType);
      const matchesStatus = (selectedStatus === 'All') || (room.status === selectedStatus);
      return matchesSearch && matchesType && matchesStatus;
    })
    .sort((a, b) => {
      if (selectedSort === 'price-asc') return a.current_price - b.current_price;
      if (selectedSort === 'price-desc') return b.current_price - a.current_price;
      if (selectedSort === 'number-asc') return parseInt(a.number, 10) - parseInt(b.number, 10);
      return 0;
    });
}

function renderRooms() {
  const roomsList = getFilteredAndSortedRooms();
  const gridContainer = document.getElementById('rooms-grid-container');
  const tableContainer = document.getElementById('rooms-table-body');
  const emptyState = document.getElementById('rooms-empty-state');

  if (roomsList.length === 0) {
    if (gridContainer) gridContainer.style.display = 'none';
    const tableWrap = document.getElementById('rooms-table-view-container');
    if (tableWrap) tableWrap.style.display = 'none';
    if (emptyState) emptyState.style.display = 'block';
    return;
  } else {
    if (emptyState) emptyState.style.display = 'none';
  }

  const isTableViewActive = document.querySelector('.view-toggle-btn[data-view="table"]')?.classList.contains('active');
  const tableWrap = document.getElementById('rooms-table-view-container');

  if (isTableViewActive) {
    if (gridContainer) gridContainer.style.display = 'none';
    if (tableWrap) tableWrap.style.display = 'block';
  } else {
    if (gridContainer) gridContainer.style.display = 'grid';
    if (tableWrap) tableWrap.style.display = 'none';
  }

  // 1. Grid Cards View (showing live AI Dynamic Price, Base Price, Demand Score & Surge %)
  if (gridContainer) {
    gridContainer.innerHTML = roomsList.map(room => {
      const surge = Number(room.surge_pct || 0);
      const surgeClass = surge >= 15 ? 'surge-high' : (surge > 0 ? 'surge-up' : (surge < 0 ? 'surge-down' : 'surge-neutral'));
      const surgeSign = surge >= 0 ? '+' : '';
      return `
        <div class="room-card" data-room-id="${room.id}">
          <div class="room-card-image-box">
            <img src="${escapeHtml(room.image)}"
                 alt="Room ${escapeHtml(room.number)}"
                 class="room-card-img"
                 onerror="this.src='https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80'">
            <span class="room-badge-number">Room ${escapeHtml(room.number)}</span>
            <span class="room-badge-status">
              <span class="badge ${getStatusBadgeClass(room.status)}">${escapeHtml(room.status)}</span>
            </span>
            <div class="room-card-price-overlay">
              ₹${Math.round(room.current_price).toLocaleString('en-IN')} <small style="font-size:0.72rem; font-weight:normal;">/ night (AI)</small>
            </div>
          </div>

          <div class="room-card-body">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
              <h3 class="room-type-title" style="margin-bottom:0;">${escapeHtml(room.type)}</h3>
              <span class="surge-pill ${surgeClass}" title="AI Dynamic Pricing Adjustment vs Base Tariff">
                ${surgeSign}${surge}% AI
              </span>
            </div>

            <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.78rem; color:var(--text-muted); margin-bottom:10px; padding:6px 10px; background:var(--bg-light); border-radius:8px;">
              <span>Base: <strong>₹${Math.round(room.base_price).toLocaleString('en-IN')}</strong></span>
              <span>Demand: <strong>${room.demand_score.toFixed(2)}x</strong></span>
              <span>${escapeHtml(room.floor)}</span>
            </div>

            <div class="room-specs-row">
              <span><i class="fa-solid fa-user-group"></i> ${room.capacity} Guests</span>
              <span><i class="fa-solid fa-bed"></i> ${escapeHtml(room.bedType)}</span>
            </div>

            <div class="room-amenities-chip-group">
              ${(room.amenities || []).slice(0, 4).map(am => `
                <span class="amenity-chip"><i class="${getAmenityIcon(am)}"></i> ${escapeHtml(am)}</span>
              `).join('')}
              ${(room.amenities && room.amenities.length > 4) ? `<span class="amenity-chip">+${room.amenities.length - 4} more</span>` : ''}
            </div>

            <p class="room-card-description">${escapeHtml(room.description || 'Premium hotel suite designed for optimal comfort.')}</p>

            <div class="room-card-footer">
              <select class="status-select-inline" onchange="quickUpdateStatus(${room.id}, this.value)" aria-label="Change Room Status">
                <option value="Available" ${room.status === 'Available' ? 'selected' : ''}>Available</option>
                <option value="Occupied" ${room.status === 'Occupied' ? 'selected' : ''}>Occupied</option>
                <option value="Reserved" ${room.status === 'Reserved' ? 'selected' : ''}>Reserved</option>
                <option value="Maintenance" ${room.status === 'Maintenance' ? 'selected' : ''}>Maintenance</option>
              </select>

              <div class="card-action-btn-group">
                <button class="btn-icon-action" onclick="viewRoomDetails(${room.id})" title="View Room Details">
                  <i class="fa-solid fa-eye"></i>
                </button>
                <button class="btn-icon-action" onclick="openEditModal(${room.id})" title="Edit Room">
                  <i class="fa-solid fa-pen-to-square"></i>
                </button>
                <button class="btn-icon-action delete" onclick="confirmDeleteRoom(${room.id})" title="Delete Room">
                  <i class="fa-solid fa-trash-can"></i>
                </button>
              </div>
            </div>
          </div>
        </div>
      `;
    }).join('');
  }

  // 2. Table View Rows
  if (tableContainer) {
    tableContainer.innerHTML = roomsList.map(room => {
      const surge = Number(room.surge_pct || 0);
      const surgeClass = surge >= 15 ? 'surge-high' : (surge > 0 ? 'surge-up' : (surge < 0 ? 'surge-down' : 'surge-neutral'));
      return `
        <tr>
          <td><span class="room-number-pill">Room ${escapeHtml(room.number)}</span></td>
          <td>
            <div style="display:flex; align-items:center; gap:10px;">
              <img src="${escapeHtml(room.image)}" style="width:40px; height:32px; border-radius:4px; object-fit:cover;"
                   onerror="this.src='https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80'">
              <div>
                <strong>${escapeHtml(room.type)}</strong>
                <div style="font-size:0.72rem; color:var(--text-muted);">${escapeHtml(room.floor)}</div>
              </div>
            </div>
          </td>
          <td style="color:var(--text-muted);">₹${Math.round(room.base_price).toLocaleString('en-IN')}</td>
          <td><strong style="color:var(--primary-navy);">₹${Math.round(room.current_price).toLocaleString('en-IN')}</strong></td>
          <td>
            <span class="demand-value-badge">${room.demand_score.toFixed(2)}x</span>
            <span class="surge-pill ${surgeClass}" style="margin-left:4px;">${surge >= 0 ? '+' : ''}${surge}%</span>
          </td>
          <td>${room.capacity} Guests &bull; ${escapeHtml(room.bedType)}</td>
          <td>
            <select class="status-select-inline" onchange="quickUpdateStatus(${room.id}, this.value)">
              <option value="Available" ${room.status === 'Available' ? 'selected' : ''}>Available</option>
              <option value="Occupied" ${room.status === 'Occupied' ? 'selected' : ''}>Occupied</option>
              <option value="Reserved" ${room.status === 'Reserved' ? 'selected' : ''}>Reserved</option>
              <option value="Maintenance" ${room.status === 'Maintenance' ? 'selected' : ''}>Maintenance</option>
            </select>
          </td>
          <td>
            <div class="card-action-btn-group">
              <button class="btn-icon-action" onclick="viewRoomDetails(${room.id})" title="View Details">
                <i class="fa-solid fa-eye"></i>
              </button>
              <button class="btn-icon-action" onclick="openEditModal(${room.id})" title="Edit">
                <i class="fa-solid fa-pen-to-square"></i>
              </button>
              <button class="btn-icon-action delete" onclick="confirmDeleteRoom(${room.id})" title="Delete">
                <i class="fa-solid fa-trash-can"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }
}

function getStatusBadgeClass(status) {
  if (status === 'Available') return 'badge-success';
  if (status === 'Occupied') return 'badge-blue';
  if (status === 'Reserved') return 'badge-gold';
  return 'badge-pipeline';
}

function getAmenityIcon(amenity) {
  const lower = String(amenity || '').toLowerCase();
  if (lower.includes('wi-fi')) return 'fa-solid fa-wifi';
  if (lower.includes('ac')) return 'fa-solid fa-snowflake';
  if (lower.includes('tv')) return 'fa-solid fa-tv';
  if (lower.includes('bar')) return 'fa-solid fa-wine-glass';
  if (lower.includes('balcony')) return 'fa-solid fa-panorama';
  if (lower.includes('jacuzzi')) return 'fa-solid fa-hot-tub-person';
  if (lower.includes('ocean')) return 'fa-solid fa-water';
  if (lower.includes('desk')) return 'fa-solid fa-laptop';
  return 'fa-solid fa-check';
}

function escapeHtml(text) {
  if (text === null || text === undefined) return '';
  const div = document.createElement('div');
  div.textContent = String(text);
  return div.innerHTML;
}

/* ==========================================================================
   TOOLBAR LISTENERS
   ========================================================================== */
function initToolbar() {
  const searchInput = document.getElementById('room-search-input');
  const typeFilter = document.getElementById('room-type-filter');
  const statusFilter = document.getElementById('room-status-filter');
  const priceSort = document.getElementById('room-price-sort');
  const viewButtons = document.querySelectorAll('.view-toggle-btn');

  if (searchInput) searchInput.addEventListener('input', renderRooms);
  if (typeFilter) typeFilter.addEventListener('change', renderRooms);
  if (statusFilter) statusFilter.addEventListener('change', renderRooms);
  if (priceSort) priceSort.addEventListener('change', renderRooms);

  viewButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      viewButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderRooms();
    });
  });
}

window.resetFilters = function() {
  const s = document.getElementById('room-search-input');
  const t = document.getElementById('room-type-filter');
  const st = document.getElementById('room-status-filter');
  const p = document.getElementById('room-price-sort');
  if (s) s.value = '';
  if (t) t.value = 'All';
  if (st) st.value = 'All';
  if (p) p.value = 'default';
  renderRooms();
};

/* ==========================================================================
   LIVE MYSQL CRUD OPERATIONS
   ========================================================================== */
window.quickUpdateStatus = async function(roomId, newStatus) {
  const room = currentRooms.find(r => r.id === roomId);
  if (!room) return;

  try {
    const res = await fetch('/api/rooms/status', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ room_id: room.id, number: room.number, status: newStatus })
    });
    const payload = await res.json();
    if (!res.ok || payload.status !== 'success') {
      throw new Error(payload.message || 'Status update failed.');
    }

    await fetchRoomsFromMySQL();
    if (window.showToast) {
      window.showToast('Status & AI Prices Synced', payload.message, 'success');
    }
  } catch (err) {
    if (window.showToast) {
      window.showToast('Database Error', err.message, 'danger');
    }
    fetchRoomsFromMySQL();
  }
};

window.openAddModal = function() {
  editingRoomId = null;
  const modal = document.getElementById('room-form-modal');
  const title = document.getElementById('room-modal-title');
  const form = document.getElementById('room-crud-form');

  if (title) title.textContent = 'Add New Hotel Room (MySQL)';
  if (form) {
    form.reset();
    document.getElementById('modal-room-id').value = '';
    document.getElementById('modal-room-demand').value = '1.15';
    document.getElementById('modal-room-image').value = 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80';
  }
  if (modal) modal.classList.add('active');
};

window.openEditModal = function(roomId) {
  const room = currentRooms.find(r => r.id === roomId);
  if (!room) return;

  editingRoomId = roomId;
  const modal = document.getElementById('room-form-modal');
  const title = document.getElementById('room-modal-title');

  if (title) title.textContent = `Edit Room ${room.number} (MySQL)`;

  document.getElementById('modal-room-id').value = room.id;
  document.getElementById('modal-room-number').value = room.number;
  document.getElementById('modal-room-type').value = room.type;
  document.getElementById('modal-room-price').value = room.base_price;
  document.getElementById('modal-room-demand').value = room.demand_score.toFixed(2);
  document.getElementById('modal-room-capacity').value = room.capacity;
  document.getElementById('modal-room-floor').value = room.floor || 'Floor 1';
  document.getElementById('modal-room-bed').value = room.bedType;
  document.getElementById('modal-room-status').value = room.status;
  document.getElementById('modal-room-image').value = room.image;
  document.getElementById('modal-room-desc').value = room.description || '';

  document.querySelectorAll('.amenity-checkbox').forEach(cb => {
    cb.checked = room.amenities && room.amenities.includes(cb.value);
  });

  if (modal) modal.classList.add('active');
};

function initModals() {
  const roomFormModal = document.getElementById('room-form-modal');
  const crudForm = document.getElementById('room-crud-form');
  const detailsModal = document.getElementById('room-details-modal');
  const deleteModal = document.getElementById('room-delete-modal');

  document.querySelectorAll('.preset-thumb').forEach(thumb => {
    thumb.addEventListener('click', () => {
      document.querySelectorAll('.preset-thumb').forEach(t => t.classList.remove('selected'));
      thumb.classList.add('selected');
      const imgInput = document.getElementById('modal-room-image');
      if (imgInput) imgInput.value = thumb.src;
    });
  });

  document.querySelectorAll('.modal-close-btn, .btn-modal-cancel').forEach(btn => {
    btn.addEventListener('click', () => {
      if (roomFormModal) roomFormModal.classList.remove('active');
      if (detailsModal) detailsModal.classList.remove('active');
      if (deleteModal) deleteModal.classList.remove('active');
    });
  });

  [roomFormModal, detailsModal, deleteModal].forEach(m => {
    if (m) {
      m.addEventListener('click', (e) => {
        if (e.target === m) m.classList.remove('active');
      });
    }
  });

  if (crudForm) {
    crudForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const numVal = document.getElementById('modal-room-number').value.trim();
      const typeVal = document.getElementById('modal-room-type').value;
      const basePriceVal = parseFloat(document.getElementById('modal-room-price').value);
      const demandVal = parseFloat(document.getElementById('modal-room-demand').value || '1.15');
      const capVal = parseInt(document.getElementById('modal-room-capacity').value, 10);
      const floorVal = document.getElementById('modal-room-floor').value;
      const bedVal = document.getElementById('modal-room-bed').value;
      const statusVal = document.getElementById('modal-room-status').value;
      const imgVal = document.getElementById('modal-room-image').value.trim();
      const descVal = document.getElementById('modal-room-desc').value.trim();

      const selectedAmenities = [];
      document.querySelectorAll('.amenity-checkbox:checked').forEach(cb => selectedAmenities.push(cb.value));

      if (!numVal || isNaN(basePriceVal) || basePriceVal <= 0) {
        alert('Please enter a valid Room Number and Base Price.');
        return;
      }

      const payload = {
        number: numVal,
        type: typeVal,
        base_price: basePriceVal,
        price: basePriceVal,
        demand_score: isNaN(demandVal) ? 1.15 : demandVal,
        capacity: capVal,
        floor: floorVal,
        bed_type: bedVal,
        status: statusVal,
        image: imgVal || 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80',
        description: descVal,
        amenities: selectedAmenities
      };

      try {
        const url = editingRoomId ? `/api/rooms/${editingRoomId}` : '/api/rooms';
        const method = editingRoomId ? 'PUT' : 'POST';

        const res = await fetch(url, {
          method,
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!res.ok || data.status !== 'success') {
          alert(data.message || 'Failed to save room to MySQL.');
          return;
        }

        if (roomFormModal) roomFormModal.classList.remove('active');
        await fetchRoomsFromMySQL();
        if (window.showToast) {
          window.showToast(editingRoomId ? 'Room Updated' : 'Room Added', data.message, 'success');
        }
      } catch (err) {
        alert('Network error while saving room to MySQL: ' + err.message);
      }
    });
  }

  const confirmDeleteBtn = document.getElementById('btn-confirm-delete-room');
  if (confirmDeleteBtn) {
    confirmDeleteBtn.addEventListener('click', async () => {
      if (!deletingRoomId) return;
      try {
        const res = await fetch(`/api/rooms/${deletingRoomId}`, { method: 'DELETE' });
        const data = await res.json();
        if (!res.ok || data.status !== 'success') {
          throw new Error(data.message || 'Deletion failed');
        }
        if (deleteModal) deleteModal.classList.remove('active');
        deletingRoomId = null;
        await fetchRoomsFromMySQL();
        if (window.showToast) {
          window.showToast('Room Deleted', data.message, 'info');
        }
      } catch (err) {
        if (window.showToast) {
          window.showToast('Delete Error', err.message, 'danger');
        }
      }
    });
  }
}

window.confirmDeleteRoom = function(roomId) {
  deletingRoomId = roomId;
  const room = currentRooms.find(r => r.id === roomId);
  const deleteModal = document.getElementById('room-delete-modal');
  const deleteNameSpan = document.getElementById('delete-room-number-display');

  if (room && deleteNameSpan) {
    deleteNameSpan.textContent = `Room ${room.number} (${room.type})`;
  }
  if (deleteModal) deleteModal.classList.add('active');
};

window.viewRoomDetails = function(roomId) {
  const room = currentRooms.find(r => r.id === roomId);
  if (!room) return;

  const detailsModal = document.getElementById('room-details-modal');
  if (!detailsModal) return;

  document.getElementById('detail-modal-title').textContent = `Room ${room.number} - ${room.type}`;
  document.getElementById('detail-modal-banner').src = room.image;
  document.getElementById('detail-modal-price').textContent = `₹${Math.round(room.current_price).toLocaleString('en-IN')}`;
  const metaEl = document.getElementById('detail-modal-pricing-meta');
  if (metaEl) {
    metaEl.textContent = `Base Tariff: ₹${Math.round(room.base_price).toLocaleString('en-IN')} | AI Surge: ${room.surge_pct >= 0 ? '+' : ''}${room.surge_pct}%`;
  }
  document.getElementById('detail-modal-capacity').textContent = `${room.capacity} Guests`;
  document.getElementById('detail-modal-bed').textContent = room.bedType;
  const demandEl = document.getElementById('detail-modal-demand');
  if (demandEl) demandEl.textContent = `${room.demand_score.toFixed(2)}x`;
  document.getElementById('detail-modal-status-badge').innerHTML = `<span class="badge ${getStatusBadgeClass(room.status)}">${escapeHtml(room.status)}</span>`;
  document.getElementById('detail-modal-desc').textContent = room.description || 'Luxury suite managed in MySQL.';

  const amenitiesContainer = document.getElementById('detail-modal-amenities');
  if (amenitiesContainer) {
    amenitiesContainer.innerHTML = (room.amenities || []).map(am => `
      <span class="amenity-chip" style="font-size:0.85rem; padding:6px 12px;">
        <i class="${getAmenityIcon(am)}"></i> ${escapeHtml(am)}
      </span>
    `).join('');
  }

  detailsModal.classList.add('active');
};
