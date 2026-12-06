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

  // ---------------- 4. Leaflet.js + OpenStreetMap (Nagpur) ----------------
  const mapEl = document.getElementById('nagpur-map');
  let nagpurMap = null;

  if (mapEl && typeof L !== 'undefined') {
    const NAGPUR_CENTER = [21.1458, 79.0882];

    nagpurMap = L.map('nagpur-map', {
      center: NAGPUR_CENTER,
      zoom: 12,
      zoomControl: true,
      attributionControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(nagpurMap);

    // Nagpur road traffic overlays (Smooth = Green, Moderate = Yellow, Heavy = Red)
    const roadSegments = [
      // Smooth Traffic (Green)
      {
        name: 'Amravati Road / Seminary Hills',
        status: 'Smooth Traffic',
        color: '#22C55E',
        coords: [
          [21.161, 79.035],
          [21.156, 79.054],
          [21.151, 79.075],
        ],
      },
      {
        name: 'Ambazari Lake - Hingna Corridor',
        status: 'Smooth Traffic',
        color: '#22C55E',
        coords: [
          [21.124, 79.026],
          [21.132, 79.044],
          [21.138, 79.061],
        ],
      },
      {
        name: 'Kamptee Road North',
        status: 'Smooth Traffic',
        color: '#22C55E',
        coords: [
          [21.186, 79.112],
          [21.171, 79.099],
          [21.158, 79.091],
        ],
      },
      // Moderate Traffic (Yellow)
      {
        name: 'Inner Ring Road (West-South Arc)',
        status: 'Moderate Traffic',
        color: '#F59E0B',
        coords: [
          [21.153, 79.055],
          [21.134, 79.057],
          [21.119, 79.069],
          [21.121, 79.098],
        ],
      },
      {
        name: 'Central Avenue Corridor',
        status: 'Moderate Traffic',
        color: '#F59E0B',
        coords: [
          [21.148, 79.089],
          [21.151, 79.107],
          [21.154, 79.126],
        ],
      },
      {
        name: 'Sadar Kingsway - Civil Lines',
        status: 'Moderate Traffic',
        color: '#F59E0B',
        coords: [
          [21.162, 79.079],
          [21.153, 79.084],
          [21.147, 79.086],
        ],
      },
      // Heavy Traffic (Red)
      {
        name: 'Sitabuldi Variety Square - Railway Station',
        status: 'Heavy Traffic',
        color: '#EF4444',
        coords: [
          [21.143, 79.081],
          [21.147, 79.086],
          [21.150, 79.091],
        ],
      },
      {
        name: 'Wardha Road - Ajni Square',
        status: 'Heavy Traffic',
        color: '#EF4444',
        coords: [
          [21.142, 79.081],
          [21.129, 79.078],
          [21.118, 79.075],
        ],
      },
      {
        name: 'Wardhaman Nagar - CA Road Junction',
        status: 'Heavy Traffic',
        color: '#EF4444',
        coords: [
          [21.151, 79.111],
          [21.147, 79.119],
          [21.143, 79.127],
        ],
      },
    ];

    roadSegments.forEach((seg) => {
      const polyline = L.polyline(seg.coords, {
        color: seg.color,
        weight: 5,
        opacity: 0.85,
        lineCap: 'round',
      }).addTo(nagpurMap);

      polyline.bindPopup(`<strong>${seg.name}</strong><br/>Status: ${seg.status}`);

      const midpoint = seg.coords[Math.floor(seg.coords.length / 2)];
      L.circleMarker(midpoint, {
        radius: 6,
        color: '#FFFFFF',
        weight: 2,
        fillColor: seg.color,
        fillOpacity: 1,
      })
        .bindPopup(`<strong>${seg.name}</strong><br/>${seg.status}`)
        .addTo(nagpurMap);
    });

    // Central Nagpur badge & pulsing blue dot
    const pulseIcon = L.divIcon({
      className: '',
      html: '<div class="nagpur-pulse-dot"></div>',
      iconSize: [16, 16],
      iconAnchor: [8, 8],
    });
    L.marker(NAGPUR_CENTER, { icon: pulseIcon })
      .bindPopup('<strong>Nagpur</strong><br/>Zero Mile Smart City Hub')
      .addTo(nagpurMap);

    const labelIcon = L.divIcon({
      className: '',
      html: '<div class="nagpur-center-badge">Nagpur</div>',
      iconSize: [76, 28],
      iconAnchor: [38, 42],
    });
    L.marker(NAGPUR_CENTER, { icon: labelIcon, interactive: false }).addTo(nagpurMap);
  }

  // Expand / collapse Live City Map inline (without separate City Map page)
  const mapCard = document.getElementById('map-card');
  const fullMapBtn = document.getElementById('toggle-full-map');
  if (mapCard && fullMapBtn) {
    fullMapBtn.addEventListener('click', () => {
      const expanded = mapCard.classList.toggle('is-expanded');
      fullMapBtn.textContent = expanded ? 'Close Full Map \u2192' : 'View Full Map \u2192';
      setTimeout(() => {
        nagpurMap?.invalidateSize();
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
