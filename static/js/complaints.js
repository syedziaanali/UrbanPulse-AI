/**
 * UrbanPulse AI — Complaints Management (/complaints)
 */
(function () {
  const NAGPUR = [21.1458, 79.0882];
  const form = document.getElementById('complaint-form');
  const alertBox = document.getElementById('complaint-alert');
  const tbody = document.getElementById('complaints-tbody');
  const filterCat = document.getElementById('filter-category');
  const filterStatus = document.getElementById('filter-status');
  const latInput = document.getElementById('c-lat');
  const lonInput = document.getElementById('c-lon');
  const gpsStatus = document.getElementById('gps-status');
  const gpsBtn = document.getElementById('detect-gps-btn');
  const modal = document.getElementById('complaint-modal');
  const modalBody = document.getElementById('modal-c-body');
  const modalTitle = document.getElementById('modal-c-title');
  const closeModal = document.getElementById('close-c-modal');
  const adminForm = document.getElementById('admin-update-form');

  // Default incident datetime to local now
  const dtInput = document.getElementById('c-datetime');
  if (dtInput) {
    const now = new Date();
    now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
    dtInput.value = now.toISOString().slice(0, 16);
  }

  // Mini Leaflet picker map for Nagpur
  let pickerMap = null;
  let pinMarker = null;
  if (document.getElementById('complaint-picker-map') && typeof L !== 'undefined') {
    pickerMap = L.map('complaint-picker-map', { center: NAGPUR, zoom: 12 });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap',
    }).addTo(pickerMap);

    function setPin(lat, lon) {
      if (pinMarker) pinMarker.setLatLng([lat, lon]);
      else pinMarker = L.marker([lat, lon]).addTo(pickerMap);
      latInput.value = lat.toFixed(6);
      lonInput.value = lon.toFixed(6);
      gpsStatus.textContent = `Pinned coordinates: ${lat.toFixed(5)}, ${lon.toFixed(5)}`;
    }

    pickerMap.on('click', (e) => setPin(e.latlng.lat, e.latlng.lng));

    gpsBtn?.addEventListener('click', () => {
      if (!navigator.geolocation) {
        gpsStatus.textContent = 'Geolocation not supported by this browser.';
        return;
      }
      gpsStatus.textContent = 'Requesting location permission...';
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setPin(pos.coords.latitude, pos.coords.longitude);
          pickerMap.setView([pos.coords.latitude, pos.coords.longitude], 14);
        },
        () => {
          gpsStatus.textContent = 'Location permission denied. Click on the map to pin manually.';
        }
      );
    });
  }

  function showAlert(msg, type) {
    alertBox.textContent = msg;
    alertBox.className = `alert-banner ${type}`;
    alertBox.style.display = 'block';
  }

  function statusClass(st) {
    return 'status-' + (st || 'submitted').toLowerCase().replace(/\s+/g, '-');
  }

  function loadComplaints() {
    const params = new URLSearchParams();
    if (filterCat?.value) params.set('category', filterCat.value);
    if (filterStatus?.value) params.set('status', filterStatus.value);

    fetch(`/api/complaints?${params.toString()}`, { credentials: 'same-origin' })
      .then((res) => res.json())
      .then((data) => {
        const rows = data.complaints || [];
        if (!rows.length) {
          tbody.innerHTML =
            '<tr><td colspan="7" style="text-align:center;color:#64748b;">No complaints registered yet.</td></tr>';
          return;
        }
        tbody.innerHTML = rows
          .map(
            (c) => `
            <tr>
              <td><strong>${c.complaint_code}</strong></td>
              <td>${c.title}</td>
              <td>${c.category}</td>
              <td>${c.location}</td>
              <td>${c.created_at.slice(0, 10)}</td>
              <td><span class="status-pill ${statusClass(c.status)}">${c.status}</span></td>
              <td><button type="button" class="btn-secondary view-c-btn" data-id="${c.id}" style="padding:5px 10px;font-size:12px;">View</button></td>
            </tr>
          `
          )
          .join('');

        document.querySelectorAll('.view-c-btn').forEach((btn) => {
          btn.addEventListener('click', () => openDetail(btn.dataset.id));
        });
      })
      .catch(() => {});
  }

  function openDetail(id) {
    fetch(`/api/complaints/${id}`, { credentials: 'same-origin' })
      .then((res) => res.json())
      .then((data) => {
        if (!data.complaint) return;
        const c = data.complaint;
        const hist = data.history || [];
        modalTitle.textContent = `${c.complaint_code} — ${c.title}`;
        modalBody.innerHTML = `
          <p><strong>Category:</strong> ${c.category} &nbsp;|&nbsp; <strong>Status:</strong> <span class="status-pill ${statusClass(c.status)}">${c.status}</span></p>
          <p><strong>Location:</strong> ${c.location} ${c.latitude ? `(${c.latitude}, ${c.longitude})` : ''}</p>
          <p><strong>Submitted:</strong> ${c.created_at} &nbsp;|&nbsp; <strong>Incident Date:</strong> ${c.incident_datetime}</p>
          <p style="margin-top:8px;"><strong>Description:</strong><br/>${c.description}</p>
          ${c.resolution_remarks ? `<p style="margin-top:8px;"><strong>Resolution Remarks:</strong> ${c.resolution_remarks}</p>` : ''}
          ${c.photo_url ? `<div style="margin-top:8px;"><strong>Uploaded Photograph:</strong><br/><img src="${c.photo_url}" alt="Complaint photo" class="complaint-photo-preview" /></div>` : ''}
          <div style="margin-top:12px;">
            <strong>Status History:</strong>
            <ul style="margin-left:18px;margin-top:4px;">
              ${hist.map((h) => `<li><strong>${h.status}</strong> — ${h.remarks || 'Updated'} (${h.created_at}, ${h.updated_by || 'System'})</li>`).join('')}
            </ul>
          </div>
        `;
        if (adminForm) {
          document.getElementById('admin-c-id').value = c.id;
          document.getElementById('admin-status').value = c.status;
          document.getElementById('admin-remarks').value = c.resolution_remarks || '';
        }
        modal.classList.add('open');
      });
  }

  closeModal?.addEventListener('click', () => modal.classList.remove('open'));
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) modal.classList.remove('open');
  });

  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    const btn = document.getElementById('submit-complaint-btn');
    btn.disabled = true;
    const fd = new FormData(form);
    fetch('/api/complaints', {
      method: 'POST',
      credentials: 'same-origin',
      body: fd,
    })
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (!ok) {
          showAlert(body.error || 'Could not submit complaint.', 'error');
          return;
        }
        showAlert(`Complaint ${body.complaint.complaint_code} submitted successfully!`, 'success');
        form.reset();
        if (pinMarker) {
          pickerMap.removeLayer(pinMarker);
          pinMarker = null;
        }
        if (dtInput) {
          const now = new Date();
          now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
          dtInput.value = now.toISOString().slice(0, 16);
        }
        loadComplaints();
      })
      .catch(() => showAlert('Network error submitting complaint.', 'error'))
      .finally(() => {
        btn.disabled = false;
      });
  });

  adminForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    const id = document.getElementById('admin-c-id').value;
    const status = document.getElementById('admin-status').value;
    const remarks = document.getElementById('admin-remarks').value;
    fetch(`/api/complaints/${id}/status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ status, remarks }),
    })
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (!ok) {
          showAlert(body.error || 'Update failed.', 'error');
          return;
        }
        modal.classList.remove('open');
        showAlert('Complaint status updated successfully.', 'success');
        loadComplaints();
      });
  });

  filterCat?.addEventListener('change', loadComplaints);
  filterStatus?.addEventListener('change', loadComplaints);
  loadComplaints();
})();
