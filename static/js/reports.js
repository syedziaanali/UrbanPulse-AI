/**
 * UrbanPulse AI — Reports Module (/reports)
 */
(function () {
  const catEl = document.getElementById('rep-category');
  const rangeEl = document.getElementById('rep-range');
  const customBox = document.getElementById('rep-custom-box');
  const startEl = document.getElementById('rep-start');
  const endEl = document.getElementById('rep-end');
  const genBtn = document.getElementById('gen-report-btn');
  const pdfBtn = document.getElementById('download-pdf-btn');
  const csvBtn = document.getElementById('download-csv-btn');
  const printBtn = document.getElementById('print-report-btn');
  const titleEl = document.getElementById('rep-title');
  const metaEl = document.getElementById('rep-meta');
  const sectionsEl = document.getElementById('rep-sections');

  const todayStr = new Date().toISOString().slice(0, 10);
  const weekAgo = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10);
  if (startEl) startEl.value = weekAgo;
  if (endEl) endEl.value = todayStr;

  function buildQuery() {
    const p = new URLSearchParams({
      category: catEl.value,
      range: rangeEl.value,
    });
    if (rangeEl.value === 'custom') {
      p.set('start', startEl.value);
      p.set('end', endEl.value);
    }
    return p.toString();
  }

  function updateExportLinks() {
    const q = buildQuery();
    pdfBtn.href = `/api/reports/export?format=pdf&${q}`;
    csvBtn.href = `/api/reports/export?format=csv&${q}`;
  }

  function loadReport() {
    updateExportLinks();
    fetch(`/api/reports/generate?${buildQuery()}`, { credentials: 'same-origin' })
      .then((res) => res.json())
      .then((rep) => {
        titleEl.textContent = rep.title;
        metaEl.innerHTML = `Date Range: <strong>${rep.start_date} to ${rep.end_date}</strong> &nbsp;|&nbsp; Generated: ${rep.generated_at}<br/>Sources: ${(rep.sources || []).join('; ')}`;

        const html = (rep.sections || [])
          .map((sec, idx) => {
            if (!sec.available) {
              return `
                <div style="margin-top:16px;padding:16px;border-radius:12px;background:#f8faff;border:1px dashed #d6e0ef;">
                  <h3 class="panel-title">${sec.title}</h3>
                  <p style="font-size:13px;color:#64748b;margin-top:4px;">${sec.summary || 'Data Currently Unavailable'}</p>
                </div>
              `;
            }
            const chartBlock =
              sec.labels && sec.labels.length
                ? `<div style="height:200px;margin:12px 0;"><canvas id="rep-chart-${idx}"></canvas></div>`
                : '';
            const rowsHtml = (sec.rows || [])
              .slice(0, 15)
              .map(
                (r) =>
                  `<tr><td>${r.date}</td><td>${r.metric}</td><td><strong>${r.value}</strong></td><td>${r.unit}</td></tr>`
              )
              .join('');

            return `
              <div style="margin-top:18px;padding-top:16px;border-top:1px solid #edf2f8;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                  <h3 class="panel-title">${sec.title}</h3>
                  <span class="layer-badge-ok">${sec.data_classification}</span>
                </div>
                <p style="font-size:12.5px;color:#475569;margin-top:4px;">
                  Latest: <strong>${sec.latest}</strong> | Status: ${sec.status}
                  ${sec.avg ? ` | Avg: ${sec.avg} | Min: ${sec.min} | Max: ${sec.max}` : ''}
                </p>
                ${chartBlock}
                <div class="data-table-wrap">
                  <table class="data-table">
                    <thead><tr><th>Date</th><th>Metric</th><th>Value</th><th>Unit / Location</th></tr></thead>
                    <tbody>${rowsHtml}</tbody>
                  </table>
                </div>
              </div>
            `;
          })
          .join('');

        sectionsEl.innerHTML = html;

        // Render inline Chart.js graphs for sections with time series
        (rep.sections || []).forEach((sec, idx) => {
          if (!sec.available || !sec.labels || !sec.labels.length || typeof Chart === 'undefined') return;
          const canvas = document.getElementById(`rep-chart-${idx}`);
          if (!canvas) return;
          new Chart(canvas.getContext('2d'), {
            type: 'line',
            data: {
              labels: sec.labels,
              datasets: [
                {
                  label: sec.title,
                  data: sec.values,
                  borderColor: '#2563EB',
                  backgroundColor: 'rgba(37,99,235,0.14)',
                  fill: true,
                  tension: 0.3,
                  borderWidth: 2,
                  pointRadius: 2.5,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: {
                x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } },
                y: { grid: { color: '#EEF2F7' } },
              },
            },
          });
        });
      });
  }

  rangeEl?.addEventListener('change', () => {
    if (rangeEl.value === 'custom') customBox.classList.add('open');
    else customBox.classList.remove('open');
    updateExportLinks();
  });

  genBtn?.addEventListener('click', loadReport);
  printBtn?.addEventListener('click', () => window.print());
  loadReport();
})();
