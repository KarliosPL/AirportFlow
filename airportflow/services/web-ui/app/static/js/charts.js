/* Lekkie wykresy SVG bez zewnetrznych CDN (dzialaja rowniez offline) */
(function () {
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function renderBarChart(containerId, items, options = {}) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (!items || items.length === 0) {
      el.innerHTML = `<div class="meta" style="padding:16px 0;color:#93a4bf">Brak danych do wyswietlenia.</div>`;
      return;
    }
    const maxVal = Math.max(...items.map((i) => i.value), 1);
    const color = options.color || "#38bdf8";
    const unit = options.unit || "";

    const rows = items.map((i) => {
      const pct = Math.max(2, Math.round((i.value / maxVal) * 100));
      const barColor = i.color || color;
      return `
        <div style="display:grid;grid-template-columns:110px 1fr 78px;gap:10px;align-items:center;margin-bottom:8px;font-size:12px;">
          <div style="color:#cbd5e1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${escapeHtml(i.label)}">${escapeHtml(i.label)}</div>
          <div style="background:#0f172a;border-radius:6px;height:18px;overflow:hidden;border:1px solid #25344f;">
            <div style="width:${pct}%;height:100%;background:${barColor};border-radius:5px;transition:width .25s ease;"></div>
          </div>
          <div style="text-align:right;font-weight:600;color:#e8eef8;">${escapeHtml(i.value)}${escapeHtml(unit)}</div>
        </div>
      `;
    }).join("");
    el.innerHTML = rows;
  }

  window.Charts = { renderBarChart };
})();
