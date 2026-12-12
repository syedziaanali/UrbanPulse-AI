/**
 * UrbanPulse AI — Multi-Parameter Prediction Center (/prediction-center)
 * Connects to dedicated endpoints:
 *   /api/predictions/traffic
 *   /api/predictions/air-quality
 *   /api/predictions/waste
 *   /api/predictions/water
 */
(function () {
  let histChart = null;
  let fcstChart = null;
  let activeCategory = 'traffic';

  const ENDPOINTS = {
    traffic: '/api/predictions/traffic',
    air_quality: '/api/predictions/air-quality',
    waste: '/api/predictions/waste',
    water: '/api/predictions/water',
  };

  const CATEGORY_META = {
    traffic: {
      locations: [
        'Nagpur (City-wide)',
        'Sitabuldi Variety Square',
        'Wardha Road - Ajni Square',
        'Amravati Road - Ravi Nagar',
        'Central Avenue - Agrasen Chowk',
        'Sadar Kingsway',
      ],
      horizons: [
        { key: '15m', label: 'Next 15 minutes' },
        { key: '30m', label: 'Next 30 minutes' },
        { key: '45m', label: 'Next 45 minutes' },
        { key: '60m', label: 'Next 60 minutes' },
      ],
      defaultHorizon: '60m',
    },
    air_quality: {
      locations: [
        'Nagpur (City-wide)',
        'Civil Lines / Seminary Hills',
        'Ambazari / Dharampeth',
        'Sitabuldi / Zero Mile',
        'Wardha Road / Somalwada',
      ],
      horizons: [
        { key: '1h', label: 'Next 1 hour' },
        { key: '3h', label: 'Next 3 hours' },
        { key: '6h', label: 'Next 6 hours' },
        { key: '12h', label: 'Next 12 hours' },
        { key: '24h', label: 'Next 24 hours' },
      ],
      defaultHorizon: '24h',
    },
    waste: {
      locations: [
        'Nagpur (City-wide)',
        'Dharampeth Zone (Ward Data Required)',
        'Hanuman Nagar Zone (Ward Data Required)',
        'Lakadganj Zone (Ward Data Required)',
      ],
      horizons: [
        { key: '1d', label: 'Next 1 day' },
        { key: '3d', label: 'Next 3 days' },
        { key: '7d', label: 'Next 7 days' },
      ],
      defaultHorizon: '7d',
    },
    water: {
      locations: [
        'Nagpur (City-wide)',
        'Ambazari Supply Zone (Meter Data Required)',
        'Gorewada Supply Zone (Meter Data Required)',
        'Pench Supply Zone (Meter Data Required)',
      ],
      horizons: [
        { key: '1h', label: 'Next 1 hour' },
        { key: '6h', label: 'Next 6 hours' },
        { key: '12h', label: 'Next 12 hours' },
        { key: '24h', label: 'Next 24 hours' },
        { key: '7d', label: 'Next 7 days' },
      ],
      defaultHorizon: '7d',
    },
  };

  const tabBtns = document.querySelectorAll('.pred-tab');
  const locEl = document.getElementById('pred-location');
  const horEl = document.getElementById('pred-horizon');
  const genBtn = document.getElementById('generate-pred-btn');
  const errEl = document.getElementById('pred-error');
  const statsEl = document.getElementById('pred-stats');
  const qualityBadge = document.getElementById('pred-quality-badge');
  const trendPill = document.getElementById('pred-trend-pill');
  const advisoryEl = document.getElementById('pred-advisory');
  const extraEl = document.getElementById('pred-extra-details');
  const limitsEl = document.getElementById('pred-limitations');
  const metaEl = document.getElementById('pred-meta');
  const modelInfoEl = document.getElementById('pred-model-info');
  const chartTitleEl = document.getElementById('pred-chart-title');
  const historyBody = document.getElementById('pred-history-body');

  function populateSelectors(category) {
    const cfg = CATEGORY_META[category];
    locEl.innerHTML = cfg.locations
      .map((loc) => `<option value="${loc}">${loc}</option>`)
      .join('');
    horEl.innerHTML = cfg.horizons
      .map(
        (h) =>
          `<option value="${h.key}" ${h.key === cfg.defaultHorizon ? 'selected' : ''}>${h.label}</option>`
      )
      .join('');
  }

  function loadHistory() {
    fetch('/api/predictions/history', { credentials: 'same-origin' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!historyBody || !data) return;
        const items = data.predictions || [];
        if (!items.length) {
          historyBody.innerHTML =
            '<tr><td colspan="7" style="color:#64748b;text-align:center;">No predictions generated yet.</td></tr>';
          return;
        }
        historyBody.innerHTML = items
          .map(
            (p) => `
            <tr>
              <td>${p.created_at}</td>
              <td><strong>${p.category.replace('_', ' ')}</strong></td>
              <td>${p.location}</td>
              <td>${p.horizon_label || `${p.horizon_days} days`}</td>
              <td>${p.next_day_value ?? 'N/A'} <span style="color:#64748b;">(${p.next_day_date ?? ''})</span></td>
              <td>${p.mae ?? '--'} / ${p.rmse ?? '--'} / ${p.r2_score ?? '--'}</td>
              <td><span class="status-pill ${p.data_quality === 'SYNTHETIC_DEMO' ? 'status-under_review' : 'status-resolved'}">${p.data_quality || 'HISTORICAL'}</span></td>
            </tr>
          `
          )
          .join('');
      })
      .catch(() => {});
  }

  function renderExtraDetails(result) {
    const cc = result.current_conditions || {};
    const items = [];
    if (result.category === 'traffic') {
      items.push({ label: 'Expected Speed', value: `${cc.expected_speed_kmh ?? '--'} km/h`, note: cc.speed_note || '' });
      items.push({ label: 'Predicted End Level', value: result.forecast[result.forecast.length - 1].category_level, note: result.horizon_label });
    } else if (result.category === 'air_quality') {
      const pol = cc.pollutants || {};
      items.push({ label: 'Temperature', value: cc.temp_c !== null && cc.temp_c !== undefined ? `${cc.temp_c} °C` : 'Unavailable', note: cc.weather_condition || '' });
      items.push({ label: 'PM2.5 / PM10', value: `${pol['PM2.5'] ?? 'N/A'} / ${pol['PM10'] ?? 'N/A'}`, note: 'CPCB live feed' });
      items.push({ label: 'NO2 / SO2 / CO / O3', value: `${pol['NO2'] ?? 'N/A'} / ${pol['SO2'] ?? 'N/A'} / ${pol['CO'] ?? 'N/A'} / ${pol['O3'] ?? 'N/A'}`, note: 'Station pollutants' });
    } else if (result.category === 'waste') {
      items.push({ label: '30-Day Avg', value: `${cc.rolling_30_mean ?? '--'} t/day`, note: 'Historical baseline' });
      items.push({ label: 'High Demand Threshold (P90)', value: `${cc.p90_threshold ?? '--'} t/day`, note: 'Extra shift trigger' });
      items.push({ label: 'Forecast Demand Status', value: result.forecast[result.forecast.length - 1].demand_status || 'Normal', note: 'End of horizon' });
    } else if (result.category === 'water') {
      items.push({ label: '30-Day Avg', value: `${cc.rolling_30_mean ?? '--'} ML/day`, note: 'Historical baseline' });
      items.push({ label: 'Shortage Indicator', value: 'Unavailable', note: 'Supply dataset required' });
      items.push({ label: 'Trend Direction', value: `${result.trend_direction.toUpperCase()} (${result.percent_change}%)`, note: result.horizon_label });
    }

    if (!items.length) {
      extraEl.style.display = 'none';
      return;
    }
    extraEl.innerHTML = items
      .map(
        (it) => `
        <div class="pred-extra-card">
          <div class="stat-label">${it.label}</div>
          <div style="font-size:15px;font-weight:700;color:#14213D;margin-top:2px;">${it.value}</div>
          <div style="font-size:11px;color:#64748b;margin-top:2px;">${it.note}</div>
        </div>
      `
      )
      .join('');
    extraEl.style.display = 'grid';
  }

  function renderCharts(result) {
    const hist = result.historical || [];
    const fcst = result.forecast || [];
    const color = result.color || '#2563EB';

    if (histChart) histChart.destroy();
    const hCtx = document.getElementById('historical-chart').getContext('2d');
    histChart = new Chart(hCtx, {
      type: 'line',
      data: {
        labels: hist.map((p) => p.date),
        datasets: [
          {
            label: `Actual (${result.unit})`,
            data: hist.map((p) => p.actual),
            borderColor: color,
            backgroundColor: `${color}1A`,
            borderWidth: 2.2,
            fill: true,
            tension: 0.32,
            pointRadius: 2,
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

    if (fcstChart) fcstChart.destroy();
    const fCtx = document.getElementById('forecast-chart').getContext('2d');
    fcstChart = new Chart(fCtx, {
      type: 'line',
      data: {
        labels: fcst.map((p) => p.step_label || p.date),
        datasets: [
          {
            label: `Predicted (${result.unit})`,
            data: fcst.map((p) => p.predicted),
            borderColor: '#14213D',
            borderDash: [5, 4],
            borderWidth: 2.5,
            fill: false,
            tension: 0.3,
            pointRadius: 3.5,
          },
          {
            label: 'Upper 95% CI',
            data: fcst.map((p) => p.upper),
            borderColor: 'rgba(37, 99, 235, 0.25)',
            borderWidth: 1,
            pointRadius: 0,
            fill: '+1',
            backgroundColor: 'rgba(37, 99, 235, 0.12)',
          },
          {
            label: 'Lower 95% CI',
            data: fcst.map((p) => p.lower),
            borderColor: 'rgba(37, 99, 235, 0.25)',
            borderWidth: 1,
            pointRadius: 0,
            fill: false,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: true, position: 'top' } },
        scales: {
          x: { grid: { display: false }, ticks: { color: '#64748B' } },
          y: { grid: { color: '#EEF2F7' }, ticks: { color: '#64748B' } },
        },
      },
    });
  }

  function renderForecast(result) {
    errEl.style.display = 'none';
    if (!result || !result.available) {
      statsEl.style.display = 'none';
      advisoryEl.style.display = 'none';
      extraEl.style.display = 'none';
      limitsEl.style.display = 'none';
      errEl.textContent = (result && result.message) || 'Data Currently Unavailable';
      errEl.style.display = 'block';
      qualityBadge.textContent = 'DATA UNAVAILABLE';
      qualityBadge.className = 'status-pill status-rejected';
      return;
    }

    const isDemo = result.is_synthetic || result.data_quality === 'SYNTHETIC_DEMO';
    qualityBadge.textContent = isDemo ? 'DEMO PREDICTION • SYNTHETIC DATA' : 'VERIFIED MODEL DATA';
    qualityBadge.className = `status-pill ${isDemo ? 'status-under_review' : 'status-resolved'}`;

    const lastPt = result.forecast[result.forecast.length - 1];
    const cc = result.current_conditions || {};
    statsEl.style.display = 'grid';
    document.getElementById('pred-current-val').textContent = `${cc.value} ${result.unit}`;
    document.getElementById('pred-current-status').textContent = cc.status || '--';
    document.getElementById('pred-next-val').textContent = `${lastPt.predicted} ${result.unit}`;
    document.getElementById('pred-next-date').textContent = `${lastPt.step_label || lastPt.date}`;
    document.getElementById('pred-mae-rmse').textContent = `${result.mae} / ${result.rmse}`;
    document.getElementById('pred-holdout-info').textContent = `Holdout n=${result.holdout_samples}`;

    const accTxt = result.accuracy !== null && result.accuracy !== undefined ? ` • Acc ${result.accuracy}%` : '';
    document.getElementById('pred-r2-acc').textContent = `R² ${result.r2}${accTxt}`;
    document.getElementById('pred-samples').textContent = `${result.training_samples} train samples`;

    chartTitleEl.textContent = `${result.label} — ${result.location} (${result.horizon_label})`;
    modelInfoEl.textContent = `${result.model_name} (${result.model_version}) • ${result.confidence_note}`;

    const trendMap = {
      increase: { cls: 'status-rejected', text: `↑ ${result.percent_change}% Expected` },
      decrease: { cls: 'status-resolved', text: `↓ ${Math.abs(result.percent_change)}% Expected` },
      stable: { cls: 'status-submitted', text: `→ Stable (${result.percent_change}%)` },
    };
    const tInfo = trendMap[result.trend_direction] || trendMap.stable;
    trendPill.className = `status-pill ${tInfo.cls}`;
    trendPill.textContent = tInfo.text;

    advisoryEl.textContent = `AI Insight: ${result.insight}`;
    advisoryEl.style.display = 'block';

    renderExtraDetails(result);
    renderCharts(result);

    const limits = result.limitations || [];
    if (limits.length) {
      limitsEl.innerHTML = limits.map((l) => `<li>${l}</li>`).join('');
      limitsEl.style.display = 'block';
    } else {
      limitsEl.style.display = 'none';
    }

    metaEl.innerHTML = `<span>Source: ${result.source_info} (Last data: ${result.last_updated})</span><span>Generated: ${result.prediction_date}</span>`;
  }

  function runPrediction() {
    genBtn.disabled = true;
    genBtn.textContent = 'Running ML Model...';
    const endpoint = ENDPOINTS[activeCategory] || ENDPOINTS.traffic;

    fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({
        location: locEl.value,
        horizon: horEl.value,
      }),
    })
      .then((res) => res.json())
      .then((data) => {
        renderForecast(data);
        loadHistory();
      })
      .catch(() => {
        errEl.textContent = 'Unable to run prediction model right now.';
        errEl.style.display = 'block';
      })
      .finally(() => {
        genBtn.disabled = false;
        genBtn.textContent = 'Generate Prediction';
      });
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      tabBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      activeCategory = btn.getAttribute('data-category');
      populateSelectors(activeCategory);
      runPrediction();
    });
  });

  genBtn?.addEventListener('click', runPrediction);

  populateSelectors(activeCategory);
  loadHistory();
  runPrediction();
})();
