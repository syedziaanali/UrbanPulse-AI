/**
 * UrbanPulse AI — City Map Page (/city-map)
 * Displays an authentic Leaflet.js + OpenStreetMap view of Nagpur with toggleable
 * Traffic, Air Quality, Waste Management, and Water Management layers.
 * Strictly renders verified Nagpur API/dataset records or "Data Currently Unavailable".
 */
(function () {
  const NAGPUR_CENTER = [21.1458, 79.0882];
  const mapEl = document.getElementById('full-nagpur-map');
  if (!mapEl || typeof L === 'undefined') return;

  const map = L.map('full-nagpur-map', {
    center: NAGPUR_CENTER,
    zoom: 12,
    zoomControl: true,
    attributionControl: true,
  });

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(map);

  // Nagpur center indicator
  const centerPulse = L.divIcon({
    className: '',
    html: '<div class="nagpur-pulse-dot"></div>',
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });
  L.marker(NAGPUR_CENTER, { icon: centerPulse })
    .bindPopup('<strong>Nagpur</strong><br/>Zero Mile Center (21.1458, 79.0882)')
    .addTo(map);

  const layers = {
    traffic: L.layerGroup().addTo(map),
    air_quality: L.layerGroup().addTo(map),
    waste: L.layerGroup().addTo(map),
    water: L.layerGroup().addTo(map),
  };

  const selectedTitleEl = document.getElementById('selected-location-title');
  const selectedMetaEl = document.getElementById('selected-location-meta');
  const layerStatusListEl = document.getElementById('layer-status-list');
  const syncStatusEl = document.getElementById('map-sync-status');

  function updateInfoPanel(title, lines) {
    if (selectedTitleEl) selectedTitleEl.textContent = title;
    if (selectedMetaEl) {
      selectedMetaEl.innerHTML = lines.join('<br/>');
    }
  }

  function renderLayerSummary(data) {
    if (!layerStatusListEl) return;
    const entries = [
      { key: 'traffic', label: 'Traffic', info: data.traffic },
      { key: 'air_quality', label: 'Air Quality', info: data.air_quality },
      { key: 'waste', label: 'Waste Management', info: data.waste },
      { key: 'water', label: 'Water Management', info: data.water },
    ];

    layerStatusListEl.innerHTML = entries
      .map(({ label, info }) => {
        const ok = info && info.available;
        const badge = ok
          ? '<span class="layer-badge-ok">Live / Verified</span>'
          : '<span class="layer-badge-na">Unavailable</span>';
        const detail = ok
          ? `Source: ${info.source}<br/>Last Updated: ${info.last_updated || 'N/A'}`
          : `Data Currently Unavailable<br/>Source: ${(info && info.source) || 'N/A'}`;
        return `
          <div class="layer-status-item">
            <div class="layer-status-head">
              <span>${label}</span>
              ${badge}
            </div>
            <div class="layer-status-meta">${detail}</div>
          </div>
        `;
      })
      .join('');
  }

  // Layer filter buttons
  document.querySelectorAll('.layer-toggle').forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.layer;
      const group = layers[key];
      if (!group) return;

      const isActive = btn.classList.toggle('active');
      btn.setAttribute('aria-pressed', String(isActive));
      if (isActive) {
        group.addTo(map);
      } else {
        map.removeLayer(group);
      }
    });
  });

  // Load real Nagpur layers from Flask
  fetch('/api/city-map', { credentials: 'same-origin' })
    .then((res) => {
      if (res.status === 401) {
        window.location.href = '/login';
        return null;
      }
      return res.json();
    })
    .then((data) => {
      if (!data) return;

      renderLayerSummary(data);

      let activeLayerCount = 0;

      // 1. Traffic Layer (real TomTom corridors if configured)
      if (data.traffic && data.traffic.available) {
        activeLayerCount += 1;
        (data.traffic.corridors || []).forEach((corridor) => {
          if (corridor.coordinates && corridor.coordinates.length > 1) {
            const line = L.polyline(corridor.coordinates, {
              color: corridor.color,
              weight: 5,
              opacity: 0.88,
            }).addTo(layers.traffic);
            line.on('click', () => {
              updateInfoPanel(corridor.name, [
                `Traffic Condition: <strong>${corridor.congestion_level}</strong>`,
                `Speed: ${corridor.current_speed} km/h (Free Flow: ${corridor.free_flow_speed} km/h)`,
                `Source: ${corridor.source}`,
                `Last Updated: ${corridor.last_update}`,
              ]);
            });
          }

          const marker = L.circleMarker([corridor.latitude, corridor.longitude], {
            radius: 7,
            color: '#FFFFFF',
            weight: 2,
            fillColor: corridor.color,
            fillOpacity: 1,
          })
            .bindPopup(
              `<strong>${corridor.name}</strong><br/>Traffic: ${corridor.congestion_level} (${corridor.current_speed} km/h)`
            )
            .addTo(layers.traffic);

          marker.on('click', () => {
            updateInfoPanel(corridor.name, [
              `Traffic Condition: <strong>${corridor.congestion_level}</strong>`,
              `Speed: ${corridor.current_speed} km/h (Free Flow: ${corridor.free_flow_speed} km/h)`,
              `Source: ${corridor.source}`,
              `Last Updated: ${corridor.last_update}`,
            ]);
          });
        });
      }

      // 2. Air Quality Layer (real data.gov.in CPCB Nagpur stations)
      if (data.air_quality && data.air_quality.available) {
        activeLayerCount += 1;
        (data.air_quality.stations || []).forEach((st) => {
          const lat = st.latitude || NAGPUR_CENTER[0];
          const lon = st.longitude || NAGPUR_CENTER[1];
          const markerColor =
            st.aqi <= 80 ? '#22C55E' : st.aqi <= 150 ? '#F59E0B' : '#EF4444';

          const pollutantLines = Object.entries(st.pollutants || {})
            .map(([k, v]) => `${k}: ${v}`)
            .join(', ');

          const marker = L.circleMarker([lat, lon], {
            radius: 8,
            color: '#FFFFFF',
            weight: 2,
            fillColor: markerColor,
            fillOpacity: 0.95,
          })
            .bindPopup(
              `<strong>${st.station}</strong><br/>AQI: ${st.aqi} (${st.aqi_status})<br/>${pollutantLines}`
            )
            .addTo(layers.air_quality);

          marker.on('click', () => {
            updateInfoPanel(st.station, [
              `Air Quality (AQI): <strong>${st.aqi} (${st.aqi_status})</strong>`,
              `Pollutants: ${pollutantLines || 'N/A'}`,
              `Coordinates: ${lat}, ${lon}`,
              `Source: ${st.source}`,
              `Last Updated: ${st.last_update}`,
            ]);
          });
        });
      }

      // 3. Waste Management Layer (verified SQLite records if any)
      if (data.waste && data.waste.available) {
        activeLayerCount += 1;
        (data.waste.records || []).forEach((rec) => {
          if (rec.latitude == null || rec.longitude == null) return;
          const marker = L.circleMarker([rec.latitude, rec.longitude], {
            radius: 7,
            color: '#FFFFFF',
            weight: 2,
            fillColor: '#F97316',
            fillOpacity: 1,
          })
            .bindPopup(`<strong>${rec.zone_name}</strong><br/>Collection: ${rec.collection_pct}%`)
            .addTo(layers.waste);

          marker.on('click', () => {
            updateInfoPanel(rec.zone_name, [
              `Waste Collection: <strong>${rec.collection_pct}%</strong> (${rec.status || 'Verified'})`,
              `Source: ${rec.source}`,
              `Last Updated: ${rec.recorded_at}`,
            ]);
          });
        });
      }

      // 4. Water Management Layer (verified SQLite records if any)
      if (data.water && data.water.available) {
        activeLayerCount += 1;
        (data.water.records || []).forEach((rec) => {
          if (rec.latitude == null || rec.longitude == null) return;
          const marker = L.circleMarker([rec.latitude, rec.longitude], {
            radius: 7,
            color: '#FFFFFF',
            weight: 2,
            fillColor: '#0EA5E9',
            fillOpacity: 1,
          })
            .bindPopup(`<strong>${rec.zone_name}</strong><br/>Usage: ${rec.consumption_mld} MLD`)
            .addTo(layers.water);

          marker.on('click', () => {
            updateInfoPanel(rec.zone_name, [
              `Water Usage: <strong>${rec.consumption_mld} MLD</strong> (${rec.pressure_status || 'Verified'})`,
              `Source: ${rec.source}`,
              `Last Updated: ${rec.recorded_at}`,
            ]);
          });
        });
      }

      if (syncStatusEl) {
        if (activeLayerCount > 0) {
          syncStatusEl.className = 'layer-badge-ok';
          syncStatusEl.textContent = `${activeLayerCount} Live Layer(s) Active`;
        } else {
          syncStatusEl.className = 'layer-badge-na';
          syncStatusEl.textContent = 'Live Feeds Unconfigured';
        }
      }
    })
    .catch(() => {
      if (syncStatusEl) {
        syncStatusEl.textContent = 'Data Currently Unavailable';
      }
    });
})();
