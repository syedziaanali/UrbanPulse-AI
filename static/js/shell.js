/**
 * Shared layout shell logic for Dashboard, City Map, and Analytics:
 * - Live header clock
 * - Mobile sidebar drawer toggle
 * - City selector popover & user profile dropdown
 */
(function () {
  const clockEl = document.getElementById('live-clock');
  function updateLiveClock() {
    if (!clockEl) return;
    const now = new Date();
    const datePart = now.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
    const timePart = now.toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    });
    clockEl.textContent = `${datePart} \u2022 ${timePart}`;
  }
  updateLiveClock();
  setInterval(updateLiveClock, 15000);

  const sidebar = document.getElementById('sidebar');
  const backdrop = document.getElementById('sidebar-backdrop');
  const menuBtn = document.getElementById('mobile-menu-btn');

  function toggleSidebar(forceState) {
    if (!sidebar || !backdrop) return;
    const shouldOpen =
      typeof forceState === 'boolean'
        ? forceState
        : !sidebar.classList.contains('open');
    sidebar.classList.toggle('open', shouldOpen);
    backdrop.classList.toggle('open', shouldOpen);
  }

  if (menuBtn && sidebar && backdrop) {
    menuBtn.addEventListener('click', () => toggleSidebar());
    backdrop.addEventListener('click', () => toggleSidebar(false));
  }

  const cityBtn = document.getElementById('city-selector-btn');
  const cityPopover = document.getElementById('city-popover');
  const avatarBtn = document.getElementById('avatar-btn');
  const userDropdown = document.getElementById('user-dropdown');

  if (cityBtn && cityPopover) {
    cityBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      cityPopover.classList.toggle('open');
      userDropdown?.classList.remove('open');
    });
  }

  if (avatarBtn && userDropdown) {
    avatarBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      userDropdown.classList.toggle('open');
      cityPopover?.classList.remove('open');
    });
  }

  document.addEventListener('click', () => {
    cityPopover?.classList.remove('open');
    userDropdown?.classList.remove('open');
  });
})();
