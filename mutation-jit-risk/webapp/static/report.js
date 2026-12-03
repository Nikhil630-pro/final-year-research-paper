// Report page: live progress polling while running, charts + table filter when done.
(function () {
  const el = document.getElementById('report-data');
  if (!el) return;
  const cfg = JSON.parse(el.textContent);

  if (cfg.state === 'queued' || cfg.state === 'running') {
    setInterval(async () => {
      const s = await (await fetch(cfg.statusUrl)).json();
      document.getElementById('step').textContent = s.step;
      document.getElementById('bar').style.width = s.progress + '%';
      if (s.state === 'done' || s.state === 'failed') location.reload();
    }, 2500);
    return;
  }
  if (cfg.state !== 'done' || typeof Chart === 'undefined') return;

  const C = cfg.charts;
  const col = b => ({High: '#d64545', Medium: '#e5a33a', Low: '#3aa57a'}[b]);
  new Chart(document.getElementById('timeline'), {
    type: 'scatter',
    data: {datasets: [{data: C.timeline.labels.map((d, i) => ({x: i, y: C.timeline.risk[i]})),
      pointBackgroundColor: C.timeline.band.map(col), pointRadius: 4}]},
    options: {plugins: {legend: {display: false},
        tooltip: {callbacks: {label: c => C.timeline.labels[c.raw.x] + ': ' + Math.round(100 * c.raw.y) + '%'}}},
      scales: {x: {title: {display: true, text: 'commits (oldest \u2192 newest)'}, ticks: {display: false}},
        y: {min: 0, max: 1, title: {display: true, text: 'bug risk'}, ticks: {callback: v => Math.round(v * 100) + '%'}}}}
  });
  new Chart(document.getElementById('hist'), {
    type: 'bar',
    data: {labels: ['0-10%', '10-20%', '20-30%', '30-40%', '40-50%', '50-60%', '60-70%', '70-80%', '80-90%', '90-100%'],
      datasets: [{data: C.hist, backgroundColor: C.hist.map((_, i) => i >= 6 ? '#d64545' : i >= 3 ? '#e5a33a' : '#3aa57a')}]},
    options: {plugins: {legend: {display: false}}, scales: {y: {title: {display: true, text: 'commits'}}}}
  });
  document.getElementById('filter').addEventListener('input', e => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#commits tbody tr').forEach(tr => {
      tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });
})();
