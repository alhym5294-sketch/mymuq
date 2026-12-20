/* مخططات كنفاس خفيفة بدون مكتبات خارجية */
const Charts = {
  _colors() {
    const s = getComputedStyle(document.documentElement);
    return [
      s.getPropertyValue('--color-chart-1').trim() || '#6366f1',
      s.getPropertyValue('--color-chart-2').trim() || '#06b6d4',
      s.getPropertyValue('--color-chart-3').trim() || '#10b981',
      s.getPropertyValue('--color-chart-4').trim() || '#f59e0b',
      s.getPropertyValue('--color-chart-5').trim() || '#ec4899'
    ];
  },

  line(canvas, { labels, datasets, grid = true }) {
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = (rect.height || 280) * dpr;
    canvas.style.width = rect.width + 'px';
    canvas.style.height = (rect.height || 280) + 'px';
    ctx.scale(dpr, dpr);

    const W = rect.width;
    const H = rect.height || 280;
    const pad = { top: 20, right: 20, bottom: 36, left: 44 };
    const colors = this._colors();
    const textColor = getComputedStyle(document.documentElement).getPropertyValue('--color-text-muted').trim();
    const gridColor = getComputedStyle(document.documentElement).getPropertyValue('--color-border').trim();

    const allVals = datasets.flatMap(d => d.data);
    const max = Math.max(...allVals) * 1.1 || 10;
    const min = 0;
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    ctx.clearRect(0, 0, W, H);

    if (grid) {
      ctx.strokeStyle = gridColor;
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = pad.top + (plotH / 4) * i;
        ctx.beginPath();
        ctx.moveTo(pad.left, y);
        ctx.lineTo(W - pad.right, y);
        ctx.stroke();
        const val = Math.round(max - (max / 4) * i);
        ctx.fillStyle = textColor;
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(String(val), pad.left - 8, y + 4);
      }
    }

    labels.forEach((label, i) => {
      const x = pad.left + (plotW / (labels.length - 1 || 1)) * i;
      ctx.fillStyle = textColor;
      ctx.font = '11px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(label, x, H - 10);
    });

    datasets.forEach((ds, di) => {
      const color = ds.color || colors[di % colors.length];
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ds.data.forEach((v, i) => {
        const x = pad.left + (plotW / (labels.length - 1 || 1)) * i;
        const y = pad.top + plotH - ((v - min) / (max - min)) * plotH;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();

      if (ds.fill) {
        const lastX = pad.left + plotW;
        ctx.lineTo(lastX, pad.top + plotH);
        ctx.lineTo(pad.left, pad.top + plotH);
        ctx.closePath();
        ctx.fillStyle = color + '22';
        ctx.fill();
      }

      ds.data.forEach((v, i) => {
        const x = pad.left + (plotW / (labels.length - 1 || 1)) * i;
        const y = pad.top + plotH - ((v - min) / (max - min)) * plotH;
        ctx.beginPath();
        ctx.arc(x, y, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--color-bg-elevated').trim();
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    });
  },

  doughnut(canvas, { data, labels }) {
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const size = Math.min(canvas.parentElement.clientWidth, canvas.parentElement.clientHeight || 200);
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    canvas.style.width = size + 'px';
    canvas.style.height = size + 'px';
    ctx.scale(dpr, dpr);

    const colors = this._colors();
    const total = data.reduce((a, b) => a + b, 0) || 1;
    const cx = size / 2;
    const cy = size / 2;
    const r = size * 0.38;
    const inner = r * 0.58;
    let angle = -Math.PI / 2;

    data.forEach((val, i) => {
      const slice = (val / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(cx, cy, r, angle, angle + slice);
      ctx.arc(cx, cy, inner, angle + slice, angle, true);
      ctx.closePath();
      ctx.fillStyle = colors[i % colors.length];
      ctx.fill();
      angle += slice;
    });

    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--color-text').trim();
    ctx.font = 'bold 18px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(String(total), cx, cy - 6);
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--color-text-muted').trim();
    ctx.font = '11px Inter, sans-serif';
    ctx.fillText(labels?.center || '', cx, cy + 12);
  },

  bar(canvas, { labels, data }) {
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = (rect.height || 200) * dpr;
    canvas.style.width = rect.width + 'px';
    canvas.style.height = (rect.height || 200) + 'px';
    ctx.scale(dpr, dpr);

    const W = rect.width;
    const H = rect.height || 200;
    const pad = { top: 16, right: 12, bottom: 32, left: 12 };
    const colors = this._colors();
    const textColor = getComputedStyle(document.documentElement).getPropertyValue('--color-text-muted').trim();
    const max = Math.max(...data) * 1.15 || 10;
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;
    const barW = plotW / data.length * 0.55;
    const gap = plotW / data.length;

    ctx.clearRect(0, 0, W, H);

    data.forEach((v, i) => {
      const x = pad.left + gap * i + (gap - barW) / 2;
      const h = (v / max) * plotH;
      const y = pad.top + plotH - h;
      const radius = 4;
      ctx.fillStyle = colors[i % colors.length];
      ctx.beginPath();
      ctx.moveTo(x + radius, y);
      ctx.lineTo(x + barW - radius, y);
      ctx.quadraticCurveTo(x + barW, y, x + barW, y + radius);
      ctx.lineTo(x + barW, y + h);
      ctx.lineTo(x, y + h);
      ctx.lineTo(x, y + radius);
      ctx.quadraticCurveTo(x, y, x + radius, y);
      ctx.fill();

      ctx.fillStyle = textColor;
      ctx.font = '10px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(labels[i] || '', x + barW / 2, H - 10);
    });
  }
};
