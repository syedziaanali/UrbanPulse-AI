/**
 * UrbanPulse AI — Analytics Page (/analytics)
 * Fetches verified historical Nagpur data for Today, Last 7 Days, Last 30 Days,
 * or Custom Date Range and renders Chart.js visualizations or "Data Currently Unavailable".
 */
(function () {
  const chartInstances = {};
  let currentRange = '7d';

  const customBox = document.getElementById('custom-date-box');
  const startInput = document.getElementById('custom-start');
  const endInput = document.getElementById('custom-end');
  const applyCustomBtn = document.getElementById('apply-custom-date');

  // Set sensible default date inputs
  const todayStr = new Date().toISOString().slice(0, 10);
  const weekAgoStr = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10);
  if (startInput) startInput.value = weekAgoStr;
  if (endInput) endInput.value = todayStr;

  function renderUnavailable(wrapId, metaId, badgeId, sourceName) {
    const wrap = document.getElementById(wrapId);
    const meta = document.getElementById(metaId);
    const badge = document.getElementById(badgeId);

    if (chartInstances[wrapId]) {
      chartInstances[wrapId].destroy();
      delete chartInstances[wrapId];
    }

    if (wrap) {
      wrap.innerHTML = `
        <div class="unavailable-state">
          <strong>Data Currently Unavailable</strong>
          <span>No verified Nagpur historical records found for this date range (${sourceName}).</span>
        </div>
      `;
    }
    if (meta) {
      meta.innerHTML = `<span>Source: ${sourceName}</span><span>Last Updated: N/A</span>`;
    }
    if (badge) {
      badge.className = 'layer-badge-na';
      badge.textContent = 'Unavailable';
    }
  }

  function ensureCanvas(wrapId, canvasId) {
    const wrap = document.getElementById(wrapId);
    if (!wrap) return null;
    let canvas = document.getElementById(canvasId);
    if (!canvas) {
      wrap.innerHTML = `<canvas id="${canvasId}"></canvas>`;
      canvas = document.getElementById(canvasId);
    }
    return canvas;
  }

  function updateOverview(valId, subId, block) {
    const valEl = document.getElementById(valId);
    const subEl = document.getElementById(subId);
    if (!valEl || !subEl) return;

    if (block && block.available) {
      valEl.textContent = block.value;
      subEl.textContent = block.status;
    } else {
      valEl.textContent = 'Unavailable';
      subEl.textContent = 'Data Currently Unavailable';
    }
  }

  function renderSingleLineChart(wrapId, canvasId, metaId, badgeId, block, label, color) {
    if (!block || !block.available || !block.labels || !block.labels.length) {
      renderUnavailable(wrapId, metaId, badgeId, (block && block.source) || 'Nagpur Dataset');
      return;
    }

    if (chartInstances[wrapId]) {
      chartInstances[wrapId].destroy();
    }

    const canvas = ensureCanvas(wrapId, canvasId);
    if (!canvas || typeof Chart === 'undefined') return;

    const ctx = canvas.getContext('2d');
    chartInstances[wrapId] = new Chart(ctx, {
      type: 'line',
      data: {
        labels: block.labels,
        datasets: [
          {
            label,
            data: block.values,
            borderColor: color,
            backgroundColor: `${color}22`,
            borderWidth: 2.5,
            fill: true,
            tension: 0.35,
            pointRadius: 3.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: true, position: 'top' } },
        scales: {
          x: { grid: { display: false }, ticks: { color: '#64748B', maxTicksLimit: 6 } },
          y: { grid: { color: '#EEF2F7' }, ticks: { color: '#64748B' } },
        },
      },
    });

    const badge = document.getElementById(badgeId);
    const meta = document.getElementById(metaId);
    if (badge) {
      badge.className = 'layer-badge-ok';
      badge.textContent = 'Verified';
    }
    if (meta) {
      meta.innerHTML = `<span>Source: ${block.source}</span><span>Last Updated: ${block.last_updated}</span>`;
    }
  }

  function renderAirQualityChart(block) {
    const wrapId = 'wrap-aqi';
    const canvasId = 'chart-aqi';
    const metaId = 'meta-aqi';
    const badgeId = 'badge-aqi';

    if (!block || !block.available || !block.labels || !block.labels.length) {
      renderUnavailable(wrapId, metaId, badgeId, (block && block.source) || 'data.gov.in (CPCB)');
      return;
    }

    if (chartInstances[wrapId]) {
      chartInstances[wrapId].destroy();
    }

    const canvas = ensureCanvas(wrapId, canvasId);
    if (!canvas || typeof Chart === 'undefined') return;

    const ctx = canvas.getContext('2d');
    const datasets = [
      {
        label: 'AQI',
        data: block.aqi,
        borderColor: '#22A06B',
        backgroundColor: 'rgba(34, 160, 107, 0.16)',
        borderWidth: 2.5,
        fill: true,
        tension: 0.35,
        pointRadius: 3.5,
      },
    ];

    if (block.pm25 && block.pm25.some((v) => v !== null)) {
      datasets.push({
        label: 'PM2.5',
        data: block.pm25,
        borderColor: '#2563EB',
        borderWidth: 2,
        fill: false,
        tension: 0.35,
        pointRadius: 3,
      });
    }

    if (block.pm10 && block.pm10.some((v) => v !== null)) {
      datasets.push({
        label: 'PM10',
        data: block.pm10,
        borderColor: '#F97316',
        borderWidth: 2,
        fill: false,
        tension: 0.35,
        pointRadius: 3,
      });
    }

    chartInstances[wrapId] = new Chart(ctx, {
      type: 'line',
      data: { labels: block.labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: true, position: 'top' } },
        scales: {
          x: { grid: { display: false }, ticks: { color: '#64748B', maxTicksLimit: 6 } },
          y: { grid: { color: '#EEF2F7' }, ticks: { color: '#64748B' } },
        },
      },
    });

    const badge = document.getElementById(badgeId);
    const meta = document.getElementById(metaId);
    if (badge) {
      badge.className = 'layer-badge-ok';
      badge.textContent = 'Verified';
    }
    if (meta) {
      meta.innerHTML = `<span>Source: ${block.source}</span><span>Last Updated: ${block.last_updated}</span>`;
    }
  }

  function loadAnalytics(rangeKey) {
    currentRange = rangeKey;
    const params = new URLSearchParams({ range: rangeKey });
    if (rangeKey === 'custom' && startInput && endInput) {
      params.set('start', startInput.value);
      params.set('end', endInput.value);
    }

    fetch(`/api/analytics?${params.toString()}`, { credentials: 'same-origin' })
      .then((res) => {
        if (res.status === 401) {
          window.location.href = '/login';
          return null;
        }
        return res.json();
      })
      .then((data) => {
        if (!data) return;

        updateOverview('ov-traffic-val', 'ov-traffic-sub', data.traffic);
        updateOverview('ov-aqi-val', 'ov-aqi-sub', data.air_quality);
        updateOverview('ov-waste-val', 'ov-waste-sub', data.waste);
        updateOverview('ov-water-val', 'ov-water-sub', data.water);

        renderSingleLineChart('wrap-traffic', 'chart-traffic', 'meta-traffic', 'badge-traffic', data.traffic, 'Traffic Flow (%)', '#2563EB');
        renderAirQualityChart(data.air_quality);
        renderSingleLineChart('wrap-waste', 'chart-waste', 'meta-waste', 'badge-waste', data.waste, 'Collection (%)', '#F97316');
        renderSingleLineChart('wrap-water', 'chart-water', 'meta-water', 'badge-water', data.water, 'Consumption (MLD)', '#0EA5E9');
      })
      .catch(() => {
        renderUnavailable('wrap-traffic', 'meta-traffic', 'badge-traffic', 'TomTom Traffic API');
        renderUnavailable('wrap-aqi', 'meta-aqi', 'badge-aqi', 'data.gov.in (CPCB)');
        renderUnavailable('wrap-waste', 'meta-waste', 'badge-waste', 'Nagpur Municipal Dataset');
        renderUnavailable('wrap-water', 'meta-water', 'badge-water', 'Nagpur Municipal Dataset');
      });
  }

  document.querySelectorAll('.filter-pill-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-pill-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const range = btn.dataset.range;
      if (range === 'custom') {
        customBox?.classList.add('open');
      } else {
        customBox?.classList.remove('open');
        loadAnalytics(range);
      }
    });
  });

  if (applyCustomBtn) {
    applyCustomBtn.addEventListener('click', () => {
      loadAnalytics('custom');
    });
  }

  loadAnalytics(currentRange);
})();
