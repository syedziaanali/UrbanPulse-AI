/**
 * UrbanPulse AI — Settings Module (/settings)
 */
(function () {
  const alertBox = document.getElementById('settings-alert');
  const profileForm = document.getElementById('profile-form');
  const passwordForm = document.getElementById('password-form');
  const prefsForm = document.getElementById('prefs-form');

  function showAlert(msg, type) {
    alertBox.textContent = msg;
    alertBox.className = `alert-banner ${type}`;
    alertBox.style.display = 'block';
    alertBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  profileForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    const fd = new FormData(profileForm);
    fetch('/api/settings/profile', {
      method: 'POST',
      credentials: 'same-origin',
      body: fd,
    })
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (!ok) {
          showAlert(body.error || 'Could not update profile.', 'error');
          return;
        }
        showAlert('Profile updated successfully.', 'success');
        if (body.avatar_url) {
          document.getElementById('avatar-preview').innerHTML = `<img src="${body.avatar_url}" alt="Avatar" />`;
        }
      })
      .catch(() => showAlert('Network error saving profile.', 'error'));
  });

  passwordForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    fetch('/api/settings/password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({
        current_password: document.getElementById('pw-current').value,
        new_password: document.getElementById('pw-new').value,
        confirm_password: document.getElementById('pw-confirm').value,
      }),
    })
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (!ok) {
          showAlert(body.error || 'Password change failed.', 'error');
          return;
        }
        showAlert('Password changed successfully.', 'success');
        passwordForm.reset();
      })
      .catch(() => showAlert('Network error changing password.', 'error'));
  });

  prefsForm?.addEventListener('submit', (e) => {
    e.preventDefault();
    fetch('/api/settings/preferences', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({
        notif_complaints: document.getElementById('n-complaints').checked,
        notif_air_quality: document.getElementById('n-aqi').checked,
        notif_traffic: document.getElementById('n-traffic').checked,
        notif_water: document.getElementById('n-water').checked,
        notif_system: document.getElementById('n-system').checked,
        date_format: document.getElementById('p-date').value,
        time_format: document.getElementById('p-time').value,
        dashboard_view: document.getElementById('p-view').value,
      }),
    })
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (!ok) {
          showAlert(body.error || 'Could not save preferences.', 'error');
          return;
        }
        showAlert('Notification settings and preferences saved.', 'success');
      })
      .catch(() => showAlert('Network error saving preferences.', 'error'));
  });
})();
