/**
 * UrbanPulse AI Dashboard Client Logic:
 * - Four mini Chart.js sparklines on metric cards
 * - Main Chart.js City Trends smooth area-line graph
 * - Real Leaflet.js + OpenStreetMap Nagpur map with traffic overlays
 * - Modular Ask UrbanPulse AI request handler (/api/assistant)
 * - Live Weather & AQI Sync (/api/weather)
 */

(function () {
  const cityPopover = document.getElementById('city-popover');

  // ---------------- 1. Chart.js Sparklines & City Trends ----------------
  function renderSparkline(canvasId, data, strokeColor, fillStart) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || typeof Chart === 'undefined') return;
    const ctx = canvas.getContext('2d');
    const grad = ctx.createLinearGradient(0, 0, 0, canvas.height || 36);
    grad.addColorStop(0, fillStart);
    grad.addColorStop(1, 'rgba(255, 255, 255, 0)');

    new Chart(ctx, {
      type: 'line',
      data: {
        labels: data.map((_, idx) => idx),
        datasets: [
          {
            data,
            borderColor: strokeColor,
            borderWidth: 2,
            backgroundColor: grad,
            fill: true,
            tension: 0.42,
            pointRadius: 0,
            pointHoverRadius: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales: {
          x: { display: false },
          y: { display: false, min: Math.min(...data) - 6, max: Math.max(...data) + 6 },
        },
        events: [],
      },
    });
  }

  const m = window.DASHBOARD_METRICS || {};
  const tSpark = (m.traffic && m.traffic.sparkline) || [77, 78, 78, 76, 74, 59, 55];
  const aSpark = (m.aqi && m.aqi.sparkline) || [73, 75, 78, 81, 84, 92, 95];
  const wSpark = (m.waste && m.waste.sparkline) || [396.2, 396.1, 397.3, 399.7, 403.3, 367.8, 373.1];
  const waSpark = (m.water && m.water.sparkline) || [495.2, 498.4, 500.2, 500.6, 500.0, 498.6, 496.8];
  const trendLabels = (m.traffic && m.traffic.labels) || ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  renderSparkline('spark-traffic', tSpark, '#2563EB', 'rgba(37, 99, 235, 0.22)');
  renderSparkline('spark-aqi', aSpark, '#22A06B', 'rgba(34, 160, 107, 0.22)');
  renderSparkline('spark-waste', wSpark, '#F97316', 'rgba(249, 115, 22, 0.22)');
  renderSparkline('spark-water', waSpark, '#2563EB', 'rgba(37, 99, 235, 0.22)');

  const trendsCanvas = document.getElementById('city-trends-chart');
  if (trendsCanvas && typeof Chart !== 'undefined') {
    const tCtx = trendsCanvas.getContext('2d');
    const areaGradient = tCtx.createLinearGradient(0, 0, 0, 180);
    areaGradient.addColorStop(0, 'rgba(37, 99, 235, 0.26)');
    areaGradient.addColorStop(1, 'rgba(37, 99, 235, 0.01)');

    new Chart(tCtx, {
      type: 'line',
      data: {
        labels: trendLabels,
        datasets: [
          {
            label: 'Traffic Flow',
            data: tSpark,
            borderColor: '#2563EB',
            borderWidth: 2.5,
            backgroundColor: areaGradient,
            fill: true,
            tension: 0.42,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: '#2563EB',
            pointBorderColor: '#FFFFFF',
            pointBorderWidth: 1.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#14213D',
            padding: 10,
            cornerRadius: 8,
            displayColors: false,
            callbacks: {
              label: (ctx) => `Traffic Flow: ${ctx.parsed.y}%`,
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: {
              color: '#64748B',
              font: { family: 'Inter, sans-serif', size: 12, weight: '500' },
            },
          },
          y: {
            min: 0,
            max: 105,
            border: { display: false },
            grid: {
              color: '#EEF2F7',
              drawTicks: false,
            },
            ticks: {
              stepSize: 50,
              padding: 8,
              color: '#64748B',
              font: { family: 'Inter, sans-serif', size: 11.5, weight: '500' },
              callback: (value) => (value <= 100 ? value : ''),
            },
          },
        },
      },
    });
  }

  // ---------------- 4. Real-Time Traffic Map (Nagpur) ----------------
  // Uses Google Routes API via /api/traffic/routes (server-side key kept in .env)
  // rendered on Leaflet + OpenStreetMap. NEVER draws fake/random traffic roads.
  const mapEl = document.getElementById('nagpur-map');
  const statusBadgeEl = document.getElementById('traffic-status-badge');
  const msgEl = document.getElementById('traffic-message');
  const updatedMetaEl = document.getElementById('traffic-updated-meta');
  const roadSelectEl = document.getElementById('ctrl-road-select');
  const toggleTrafficBtn = document.getElementById('ctrl-toggle-traffic');
  const zoomInBtn = document.getElementById('ctrl-zoom-in');
  const zoomOutBtn = document.getElementById('ctrl-zoom-out');
  const locateBtn = document.getElementById('ctrl-locate');
  const refreshBtn = document.getElementById('ctrl-refresh-traffic');
  const routePanel = document.getElementById('route-info-panel');
  const routeCloseBtn = document.getElementById('route-info-close');

  const NAGPUR_CENTER = { lat: 21.1458, lng: 79.0882 };
  let nagpurMap = null;
  let leafletRouteGroup = null;
  let trafficEnabled = true;

  function fmtDuration(sec) {
    if (sec === null || sec === undefined) return 'Unavailable';
    const mins = Math.round(sec / 60);
    return mins < 1 ? '< 1 min' : `${mins} min`;
  }

  function showRouteInfo(route, fallbackTimestamp) {
    if (!routePanel || !route) return;
    document.getElementById('route-info-name').textContent = route.name || 'Selected Road';
    document.getElementById('route-info-cond').textContent =
      route.status + (route.cached ? ' (Cached)' : '');
    document.getElementById('route-info-dur').textContent = fmtDuration(route.duration_sec);
    document.getElementById('route-info-normal').textContent = fmtDuration(route.static_duration_sec);
    document.getElementById('route-info-delay').textContent =
      route.delay_sec !== null && route.delay_sec !== undefined
        ? fmtDuration(route.delay_sec)
        : 'Unavailable';
    document.getElementById('route-info-source').textContent = `Source: ${route.source || 'Google Routes API'}`;
    document.getElementById('route-info-updated').textContent = `Fetched: ${route.fetched_at || fallbackTimestamp || 'N/A'}`;
    routePanel.hidden = false;
  }

  if (routeCloseBtn && routePanel) {
    routeCloseBtn.addEventListener('click', () => {
      routePanel.hidden = true;
    });
  }

  function updateTrafficStatusUI(data) {
    const okRoutes = (data && data.routes ? data.routes : []).filter((r) => r.available);
    const hasTraffic = okRoutes.some((r) => r.traffic_available);

    if (statusBadgeEl) {
      if (hasTraffic && data.cached) {
        statusBadgeEl.textContent = 'Google Routes (Cached)';
        statusBadgeEl.className = 'traffic-status-badge is-unavailable';
      } else if (hasTraffic) {
        statusBadgeEl.textContent = 'Google Routes Live';
        statusBadgeEl.className = 'traffic-status-badge is-live';
      } else if (okRoutes.length > 0) {
        statusBadgeEl.textContent = 'Route Loaded (No Traffic Intervals)';
        statusBadgeEl.className = 'traffic-status-badge is-unavailable';
      } else {
        statusBadgeEl.textContent = 'Traffic Data Unavailable';
        statusBadgeEl.className = 'traffic-status-badge is-unavailable';
      }
    }

    if (msgEl) {
      msgEl.textContent =
        (data && data.message) ||
        'Traffic data unavailable. Check GOOGLE_MAPS_API_KEY in .env.';
    }
    if (updatedMetaEl) {
      const cacheTag = data && data.cached ? ' • Cached' : '';
      updatedMetaEl.textContent =
        data && data.fetched_at
          ? `Source: Google Routes API${cacheTag} • Updated: ${data.fetched_at}`
          : 'Source: OpenStreetMap (base map only)';
    }
  }

  function clearRouteOverlays() {
    if (leafletRouteGroup) {
      leafletRouteGroup.clearLayers();
    }
  }

  function renderGoogleRoutesOnLeaflet(data) {
    clearRouteOverlays();
    if (!trafficEnabled || !leafletRouteGroup || !data || !data.routes) return;

    const allBounds = [];
    data.routes.forEach((route) => {
      if (!route.available) return;
      const segs = route.segments && route.segments.length
        ? route.segments
        : route.coords && route.coords.length >= 2
          ? [{ coords: route.coords, color: '#94A3B8', status: 'Unavailable' }]
          : [];

      segs.forEach((seg) => {
        if (!seg.coords || seg.coords.length < 2) return;
        const poly = L.polyline(seg.coords, {
          color: seg.color || '#94A3B8',
          weight: 5,
          opacity: 0.9,
          lineCap: 'round',
        });
        poly.on('click', () => showRouteInfo(route, data.fetched_at));
        poly.bindTooltip(`${route.name}: ${seg.status}`, { sticky: true });
        poly.addTo(leafletRouteGroup);
        seg.coords.forEach((pt) => allBounds.push(pt));
      });
    });

    if (allBounds.length && nagpurMap && roadSelectEl && roadSelectEl.value !== 'all') {
      nagpurMap.fitBounds(allBounds, { padding: [32, 32], maxZoom: 14 });
    }
    if (data.routes.length === 1 && data.routes[0].available) {
      showRouteInfo(data.routes[0], data.fetched_at);
    }
  }

  async function fetchGoogleRoutesTraffic(forceRefresh = false) {
    const selectedRoad = (roadSelectEl && roadSelectEl.value) || 'all';
    if (refreshBtn) {
      refreshBtn.disabled = true;
      refreshBtn.textContent = 'Loading...';
    }
    if (msgEl) {
      msgEl.textContent = 'Fetching Nagpur traffic from Google Routes API...';
    }
    try {
      const qs = new URLSearchParams({ road: selectedRoad });
      if (forceRefresh) qs.set('refresh', '1');
      const res = await fetch(`/api/traffic/routes?${qs.toString()}`, { credentials: 'same-origin' });
      if (!res.ok) throw new Error('routes api error');
      const data = await res.json();
      updateTrafficStatusUI(data);
      renderGoogleRoutesOnLeaflet(data);
    } catch (_err) {
      updateTrafficStatusUI({
        available: false,
        routes: [],
        message: 'Unable to fetch traffic data from Google Routes API right now.',
      });
    } finally {
      if (refreshBtn) {
        refreshBtn.disabled = false;
        refreshBtn.textContent = 'Refresh';
      }
    }
  }

  function initLeafletNagpurMap() {
    if (!mapEl || typeof L === 'undefined') return;
    nagpurMap = L.map('nagpur-map', {
      center: [NAGPUR_CENTER.lat, NAGPUR_CENTER.lng],
      zoom: 12,
      zoomControl: false,
      attributionControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(nagpurMap);

    leafletRouteGroup = L.layerGroup().addTo(nagpurMap);

    // Central Nagpur hub marker only (NO fake traffic lines)
    const pulseIcon = L.divIcon({
      className: '',
      html: '<div class="nagpur-pulse-dot"></div>',
      iconSize: [16, 16],
      iconAnchor: [8, 8],
    });
    L.marker([NAGPUR_CENTER.lat, NAGPUR_CENTER.lng], { icon: pulseIcon })
      .bindPopup('<strong>Nagpur</strong><br/>Zero Mile Smart City Center')
      .addTo(nagpurMap);

    const labelIcon = L.divIcon({
      className: '',
      html: '<div class="nagpur-center-badge">Nagpur</div>',
      iconSize: [76, 28],
      iconAnchor: [38, 42],
    });
    L.marker([NAGPUR_CENTER.lat, NAGPUR_CENTER.lng], { icon: labelIcon, interactive: false }).addTo(nagpurMap);

    fetchGoogleRoutesTraffic(false);
  }

  initLeafletNagpurMap();

  roadSelectEl?.addEventListener('change', () => {
    if (roadSelectEl.value === 'all' && nagpurMap) {
      nagpurMap.setView([NAGPUR_CENTER.lat, NAGPUR_CENTER.lng], 12);
    }
    fetchGoogleRoutesTraffic(false);
  });

  toggleTrafficBtn?.addEventListener('click', () => {
    trafficEnabled = !trafficEnabled;
    toggleTrafficBtn.classList.toggle('is-active', trafficEnabled);
    toggleTrafficBtn.textContent = trafficEnabled ? 'Traffic ON' : 'Traffic OFF';
    if (!trafficEnabled) {
      clearRouteOverlays();
    } else {
      fetchGoogleRoutesTraffic(false);
    }
  });

  zoomInBtn?.addEventListener('click', () => {
    if (nagpurMap) nagpurMap.zoomIn();
  });

  zoomOutBtn?.addEventListener('click', () => {
    if (nagpurMap) nagpurMap.zoomOut();
  });

  locateBtn?.addEventListener('click', () => {
    if (!navigator.geolocation || !nagpurMap) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      nagpurMap.setView([pos.coords.latitude, pos.coords.longitude], 14);
    });
  });

  refreshBtn?.addEventListener('click', () => {
    fetchGoogleRoutesTraffic(true);
  });

  // Expand / collapse Live City Map inline
  const mapCard = document.getElementById('map-card');
  const fullMapBtn = document.getElementById('toggle-full-map');
  if (mapCard && fullMapBtn) {
    fullMapBtn.addEventListener('click', () => {
      const expanded = mapCard.classList.toggle('is-expanded');
      fullMapBtn.textContent = expanded ? 'Close Full Map \u2192' : 'View Full Map \u2192';
      setTimeout(() => {
        if (nagpurMap) nagpurMap.invalidateSize();
      }, 150);
    });
  }

  // ---------------- 5. Modular Ask UrbanPulse AI Assistant ----------------
  const assistantForm = document.getElementById('assistant-form');
  const assistantInput = document.getElementById('assistant-input');
  const assistantSend = document.getElementById('assistant-send-btn');
  const assistantResponse = document.getElementById('assistant-response');
  const assistantReplyText = document.getElementById('assistant-reply-text');
  const assistantMetaTime = document.getElementById('assistant-meta-time');

  async function askUrbanPulseAI(question) {
    const res = await fetch('/api/assistant', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });
    if (res.status === 401) {
      window.location.href = '/login';
      return null;
    }
    return res.json();
  }

  if (assistantForm && assistantInput && assistantResponse) {
    assistantForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const question = assistantInput.value.trim();
      if (!question) {
        assistantInput.focus();
        return;
      }

      assistantSend.disabled = true;
      try {
        const data = await askUrbanPulseAI(question);
        if (data && data.reply) {
          assistantReplyText.textContent = data.reply;
          if (assistantMetaTime) {
            assistantMetaTime.textContent = data.timestamp || 'Live';
          }
          assistantResponse.hidden = false;
          assistantInput.value = '';
        }
      } catch (_err) {
        assistantReplyText.textContent =
          'Unable to reach the assistant right now. Please try again.';
        assistantResponse.hidden = false;
      } finally {
        assistantSend.disabled = false;
      }
    });
  }

  // ---------------- 6. Live Weather & AQI Sync (.env API Keys) ----------------
  const aqiValueEl = document.getElementById('aqi-value');
  const aqiStatusEl = document.getElementById('aqi-status');
  const cityPopoverSpan = cityPopover ? cityPopover.querySelector('span') : null;

  fetch('/api/weather', { credentials: 'same-origin' })
    .then((res) => (res.ok ? res.json() : null))
    .then((weather) => {
      if (!weather || weather.source === 'fallback') return;
      if (aqiValueEl && typeof weather.aqi === 'number') {
        aqiValueEl.textContent = String(weather.aqi);
      }
      if (aqiStatusEl && weather.aqi_status) {
        aqiStatusEl.textContent = weather.aqi_status;
      }
      if (cityPopoverSpan) {
        if (weather.temp_c !== null && weather.condition) {
          cityPopoverSpan.textContent = `Nagpur \u2022 ${weather.temp_c}\u00b0C ${weather.condition} (${weather.source})`;
        } else if (weather.station) {
          cityPopoverSpan.textContent = `Station: ${weather.station} (data.gov.in)`;
        }
      }
    })
    .catch(() => {
      // Keep default Dashboard values if offline
    });
})();
