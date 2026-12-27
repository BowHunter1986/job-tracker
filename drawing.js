// The proposal drawing: a dimensioned plan and a cut-through of the slab, on one letter-size sheet.
// One list of lines and words makes the picture on the screen, the PDF and the DXF for CAD programs, so they always agree.
// Sizes are in feet in the plan and inches for thickness. Used by the app and by the customer's page.
window.Drawing = (() => {
  const N = v => Number.isFinite(+v) ? +v : 0, cv = document.createElement('canvas').getContext('2d');
  const wide = (t, z, b) => { cv.font = `${b ? '700' : '400'} 100px Helvetica,Arial,sans-serif`; return cv.measureText(t).width * z / 100; };
  const ftin = n => { let i = Math.round(Math.abs(n) * 12), f = Math.floor(i / 12); i -= f * 12; return `${f}'-${i}"`; };
  const inch = n => { const w = Math.floor(n + 1e-6), q = Math.round((n - w) * 8); return q === 8 ? `${w + 1}"` : q ? `${w ? w + ' ' : ''}${q % 4 === 0 ? '1/2' : q % 2 === 0 ? q / 2 + '/4' : q + '/8'}"` : `${w}"`; };
  const area = p => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0) / 2;
  const size = d => { const p = d.parts.filter(x => x.new), sq = p.reduce((s, x) => s + Math.abs(area(x.pts)), 0); let yd = sq * d.thick / 12 / 27; if (d.edgeD > d.thick && d.edgeW) for (const x of p) x.pts.forEach((a, i) => { const b = x.pts[(i + 1) % x.pts.length]; yd += Math.hypot(b[0] - a[0], b[1] - a[1]) * d.edgeW / 12 * (d.edgeD - d.thick) / 12 / 27; }); return { sq, yd }; };
  // Turns whatever was saved into something safe to draw, or null.
  function read(s) {
    let d; try { d = typeof s === 'string' ? JSON.parse(s) : s; } catch { return null; }
    if (!d || !Array.isArray(d.parts)) return null;
    const t = (v, n) => typeof v === 'string' ? v.slice(0, n) : '', lim = (v, a, b) => Math.min(b, Math.max(a, N(v)));
    const parts = d.parts.slice(0, 12).map(p => ({ label: t(p?.label, 60), new: p?.new !== false, pts: (Array.isArray(p?.pts) ? p.pts : []).slice(0, 40).filter(q => Array.isArray(q) && q.length === 2 && q.every(Number.isFinite) && q.every(v => Math.abs(v) < 5000)) })).map(p => ({ ...p, pts: p.pts.filter((q, i, l) => { const o = l[(i + 1) % l.length]; return Math.hypot(q[0] - o[0], q[1] - o[1]) > .02; }) })).filter(p => p.pts.length > 2 && Math.abs(area(p.pts)) > .2);
    if (!parts.some(p => p.new)) return null;
    return { parts, thick: lim(d.thick, 1, 60) || 4, base: lim(d.base, 0, 60), baseText: t(d.baseText, 60) || 'compacted gravel', rebar: t(d.rebar, 80), joint: lim(d.joint, 0, 200), finish: t(d.finish, 80), edgeW: lim(d.edgeW, 0, 60), edgeD: lim(d.edgeD, 0, 96), notes: (Array.isArray(d.notes) ? d.notes : []).slice(0, 10).map(x => t(x, 220)).filter(Boolean) };
  }
  // A small set of marks. y runs down the page. Every mark names its layer.
  function pen() {
    const o = [];
    return { o,
      line: (l, a, b, c, d, w = .6, dash = 0) => o.push({ k: 'l', l, p: [[a, b], [c, d]], w, dash }),
      poly: (l, p, w = 1, fill = null, dash = 0) => o.push({ k: 'p', l, p, w, fill, dash }),
      dot: (l, x, y, r, c = 0) => o.push({ k: 'd', l, x, y, r, c }),
      ring: (l, x, y, r, w = .5) => o.push({ k: 'c', l, x, y, r, w }),
      text: (l, t, x, y, z = 8, at = 0, a = 0, b = 0) => o.push({ k: 't', l, t: String(t), x, y, z, at, a, b }) };   // at: 0 left, 1 middle, 2 right; a: degrees, clockwise
  }
  // A dimension from a to b, set off to its left side by h.
  function dim(g, a, b, h, t, z) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < .01) return; const u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], n = [u[1], -u[0]], at = (p, k) => [p[0] + n[0] * k, p[1] + n[1] * k], s = Math.sign(h), A = at(a, h), B = at(b, h);
    for (const [p, q] of [[a, A], [b, B]]) { const r = at(p, s * z * .4), e = [q[0] + n[0] * s * z * .4, q[1] + n[1] * s * z * .4]; g.line('DIMENSIONS', ...r, ...e, .35); g.line('DIMENSIONS', q[0] - (u[0] - n[0]) * z * .3, q[1] - (u[1] - n[1]) * z * .3, q[0] + (u[0] - n[0]) * z * .3, q[1] + (u[1] - n[1]) * z * .3, 1); }
    g.line('DIMENSIONS', ...A, ...B, .35);
    let deg = Math.atan2(u[1], u[0]) * 180 / Math.PI; if (deg > 90.5) deg -= 180; if (deg <= -89.5) deg += 180;
    const r = deg * Math.PI / 180, up = [Math.sin(r), -Math.cos(r)], tight = wide(t, z) > L - 2, m = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], out = n[0] * s * up[0] + n[1] * s * up[1] > 0, k = tight ? (out ? z * .8 : -z * 1.55) : z * .35;
    g.text('DIMENSIONS', t, m[0] + up[0] * k, m[1] + up[1] * k, z, 1, deg);
  }
  const box = p => { const x = p.map(q => q[0]), y = p.map(q => q[1]); return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)]; };
  // Where a straight cut crosses a shape: pairs of ends. i = 0 for up and down cuts, 1 for side to side.
  const cuts = (p, i, v) => { const o = []; p.forEach((a, k) => { const b = p[(k + 1) % p.length]; if ((a[i] <= v) !== (b[i] <= v)) o.push(a[1 - i] + (b[1 - i] - a[1 - i]) * (v - a[i]) / (b[i] - a[i])); }); o.sort((a, b) => a - b); const r = []; for (let k = 0; k + 1 < o.length; k += 2) r.push([o[k], o[k + 1]]); return r; };
  const spots = (p, J) => { const b = box(p), f = i => { const n = Math.ceil((b[i + 2] - b[i]) / J - .02), o = []; for (let k = 1; k < n; k++) o.push(b[i] + (b[i + 2] - b[i]) * k / n); return o; }; return [f(0), f(1)]; };
  // The middle of the widest stretch inside a shape, so a label sits on it.
  const heart = p => { const b = box(p); let best = null; for (let i = 1; i < 16; i++) { const y = b[1] + (b[3] - b[1]) * i / 16; for (let [s, e] of cuts(p, 1, y)) { for (const q of [-1, 1]) { const o = cuts(p, 1, y + q * (b[3] - b[1]) / 15).find(c => c[0] < e && c[1] > s); if (!o) { e = s; break; } s = Math.max(s, o[0]); e = Math.min(e, o[1]); } if (e <= s) continue; const v = (e - s) * (1 - Math.abs(i - 8) / 24); if (!best || v > best[3]) best = [(s + e) / 2, y, e - s, v]; } } return best || [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0]; };
  function plan(g, d, k, ox, oy, z) {
    const T = q => [ox + q[0] * k, oy + q[1] * k];
    for (const x of d.parts.filter(x => !x.new)) g.poly('EXISTING', x.pts.map(T), .7, .93, 1);
    for (const x of d.parts.filter(x => x.new)) g.poly('CONCRETE', x.pts.map(T), 1.8, .85);
    for (const x of d.parts.filter(x => x.new)) if (d.joint) { const [X, Y] = spots(x.pts, d.joint); for (const v of X) for (const [a, b] of cuts(x.pts, 0, v)) g.line('JOINTS', ...T([v, a]), ...T([v, b]), .5, 1); for (const v of Y) for (const [a, b] of cuts(x.pts, 1, v)) g.line('JOINTS', ...T([a, v]), ...T([b, v]), .5, 1); }
    for (const x of d.parts) {
      if (x.new) { const w = area(x.pts) > 0 ? 1 : -1; x.pts.forEach((a, i) => { const b = x.pts[(i + 1) % x.pts.length]; const l = Math.hypot(b[0] - a[0], b[1] - a[1]), o = [(a[0] + b[0]) / 2 + (b[1] - a[1]) / l * w * .1, (a[1] + b[1]) / 2 - (b[0] - a[0]) / l * w * .1]; if (l * k > z * .8 && !d.parts.some(q => q !== x && q.new && cuts(q.pts, 1, o[1]).some(c => c[0] < o[0] && c[1] > o[0]))) dim(g, T(a), T(b), w * z * 2, ftin(Math.hypot(b[0] - a[0], b[1] - a[1])), z); }); }
      const [hx, hy, hw] = heart(x.pts), [X, Y] = T([hx, hy]), l = x.label || (x.new ? 'New concrete' : 'Existing'), lines = x.new ? [l, `${Math.round(Math.abs(area(x.pts))).toLocaleString('en-US')} sq ft`] : [l];
      const f = Math.min(1, hw * k * .92 / Math.max(...lines.map((t, i) => wide(t, z * 1.15, !i)))), s = z * 1.15 * Math.max(.55, f), tw = Math.max(...lines.map((t, i) => wide(t, s, !i))) / 2 + 3;
      if (x.new && d.joint) g.poly('LABELS', [[X - tw, Y - s * lines.length * .65 - 1], [X + tw, Y - s * lines.length * .65 - 1], [X + tw, Y + s * lines.length * .65 + 1], [X - tw, Y + s * lines.length * .65 + 1]], 0, .85);
      lines.forEach((t, i) => g.text('LABELS', t, X, Y + s * (i * 1.25 + (lines.length === 1 ? .35 : -.2)), s, 1, 0, !i));
    }
  }
  // The cut-through at the edge of the slab, to its own true scale. k is points for one inch. Returns how tall it is.
  function section(g, d, k, ox, oy, wIn, z, dots) {
    const t = d.thick * k, w = wIn * k, deep = d.edgeD > d.thick && d.edgeW > 0, ed = deep ? d.edgeD * k : t, ew = deep ? Math.min(d.edgeW, wIn * .6) * k : 0, sl = deep ? Math.min((ed - t), w - ew - 12) : 0, b = d.base * k;
    const top = [[ox, oy], [ox + w, oy]], under = deep ? [[ox + w, oy + t], [ox + ew + sl, oy + t], [ox + ew, oy + ed], [ox, oy + ed]] : [[ox + w, oy + t], [ox, oy + t]], con = [...top, ...under];
    let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    if (b) { const g0 = deep ? [[ox + ew + sl, oy + t], [ox + w, oy + t], [ox + w, oy + t + b], [ox + ew + sl + Math.min(b, 0), oy + t + b]] : [[ox, oy + t], [ox + w, oy + t], [ox + w, oy + t + b], [ox, oy + t + b]]; const x0 = g0[0][0]; g.poly('BASE', g0, .6, .97); if (dots) for (let y = oy + t + 3; y < oy + t + b - 1.5; y += 5) for (let x = x0 + 3 + rnd() * 3; x < ox + w - 2; x += 5 + rnd() * 3) g.ring('BASE', x, Math.min(y + rnd() * 1.5, oy + t + b - 2.2), 1.1 + rnd() * .9, .4); }
    g.poly('CONCRETE', con, 1.5, .85);
    if (dots) for (let i = 0; i < w * t / 34; i++) { const x = ox + 3 + rnd() * (w - 6), y = oy + 3 + rnd() * (t - 6); g.dot('CONCRETE', x, y, .35 + rnd() * .35, .35); }
    const bar = d.rebar && !/^(none|no\b)/i.test(d.rebar); if (bar) { const y = oy + t * .55, r = Math.max(1.3, .25 * k); g.line('REBAR', ox + 2.5 * k, y, ox + w, y, 1.1); for (let x = ox + 4 * k; x < ox + w - 4; x += 16 * k) g.dot('REBAR', x, y + r * 1.3, r, 0); if (deep) g.dot('REBAR', ox + ew * .5, oy + ed - 3 * k, r, 0); }
    const bot = Math.max(oy + ed, oy + t + b), gx = ox - 16; g.line('GROUND', gx, oy + Math.min(t * .4, 3 * k), ox, oy + Math.min(t * .4, 3 * k), .8); for (let i = 0; i < 3; i++) g.line('GROUND', gx + i * 5, oy + Math.min(t * .4, 3 * k), gx + i * 5 - 3, oy + Math.min(t * .4, 3 * k) + 4, .4);
    const zx = ox + w, m = (oy + bot) / 2; g.line('GROUND', zx, oy - 6, zx, m - 5, .5); g.line('GROUND', zx, m - 5, zx + 4, m - 2, .5); g.line('GROUND', zx + 4, m - 2, zx - 4, m + 2, .5); g.line('GROUND', zx - 4, m + 2, zx, m + 5, .5); g.line('GROUND', zx, m + 5, zx, bot + 6, .5);
    return bot - oy;
  }
  const SC = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200, 300, 400, 600, 1000];
  function wrap(t, z, w) { const o = []; let l = ''; for (const x of String(t).split(/\s+/)) { const n = l ? l + ' ' + x : x; if (wide(n, z) > w && l) { o.push(l); l = x; } else l = n; } if (l) o.push(l); return o; }
  const cut = (t, z, w, b) => { t = String(t || ''); if (wide(t, z, b) <= w) return t; while (t && wide(t + '...', z, b) > w) t = t.slice(0, -1); return t.trim() + '...'; };
  // The whole sheet, 11 by 8.5 inches in points. m: {title, job, customer, address, date}
  function sheet(d, m, near) {
    const g = pen(), W = 792, H = 612, B = 22, X2 = 520, Y2 = 522, z = near ? 14 : 8;
    g.poly('SHEET', [[B, B], [W - B, B], [W - B, H - B], [B, H - B]], 1.4); g.line('SHEET', B, Y2, W - B, Y2, 1.4); g.line('SHEET', X2, B, X2, Y2, .8);
    const b = box(d.parts.flatMap(p => p.pts)), fw = b[2] - b[0], fh = b[3] - b[1], aw = X2 - B - z * 6.5 - 22, ah = Y2 - B - z * 6.5 - (near ? 22 : 48), per = SC.find(n => fw * 72 / n <= aw && fh * 72 / n <= ah) || Math.max(fw * 72 / aw, fh * 72 / ah), k = 72 / per;
    plan(g, d, k, B + (X2 - B - fw * k) / 2 - b[0] * k, B + (Y2 - B - (near ? 0 : 28) - fh * k) / 2 - b[1] * k, z);
    if (near) return g.o;
    g.text('LABELS', 'PLAN VIEW', B + 12, Y2 - 22, 10, 0, 0, 1); g.text('LABELS', `Scale: 1 inch = ${+per.toFixed(1)} ${per === 1 ? 'foot' : 'feet'}, printed at full size`, B + 12, Y2 - 10, 7.5);
    const rx = X2 + 14, rw = W - B - X2 - 28, deepIn = Math.max(d.edgeD > d.thick && d.edgeW ? d.edgeD : 0, d.thick + d.base), wIn = Math.max(30, Math.min(60, deepIn * 2.6)), sk = Math.min((rw - 62) / wIn, 105 / deepIn), sx = rx + 18, sy = B + 46;
    g.text('LABELS', 'CUT THROUGH THE EDGE', rx, B + 18, 10, 0, 0, 1);
    const sh = section(g, d, sk, sx, sy, wIn, z, true), sr = sx + wIn * sk, dx = sr + 12;
    dim(g, [sr, sy], [sr, sy + d.thick * sk], 12, inch(d.thick), 7.5); if (d.base) dim(g, [sr, sy + d.thick * sk], [sr, sy + (d.thick + d.base) * sk], 12, inch(d.base), 7.5);
    if (d.edgeD > d.thick && d.edgeW) { dim(g, [sx, sy + d.edgeD * sk], [sx, sy], 9 + 12, inch(d.edgeD), 7.5); dim(g, [sx + Math.min(d.edgeW, wIn * .6) * sk, sy + d.edgeD * sk], [sx, sy + d.edgeD * sk], 12, inch(d.edgeW), 7.5); }
    let y = sy + sh + 36; const q = size(d), row = (h, t) => { const l = wrap(t, 8, rw - 62); g.text('NOTES', h, rx, y, 8, 0, 0, 1); for (const x of l) { g.text('NOTES', x, rx + 62, y, 8); y += 10.5; } y += 2.5; };
    row('Concrete', `${inch(d.thick)} thick${d.finish ? ', ' + d.finish : ''}`); if (d.edgeD > d.thick && d.edgeW) row('Edges', `Thickened to ${inch(d.edgeD)} deep, ${inch(d.edgeW)} wide`); if (d.base) row('Base', `${inch(d.base)} ${d.baseText}`); row('Steel', d.rebar || 'None shown'); row('Joints', d.joint ? `No more than ${ftin(d.joint)} apart, shown dashed` : 'None shown'); row('Area', `${Math.round(q.sq).toLocaleString('en-US')} sq ft`); row('Volume', `About ${q.yd.toFixed(1)} cubic yards, before extra for waste`);
    if (d.notes.length) { y += 4; g.line('SHEET', rx, y - 8, rx + rw, y - 8, .4); y += 6; g.text('NOTES', 'NOTES', rx, y, 9, 0, 0, 1); y += 12; d.notes.forEach((t, i) => { const l = wrap(t, 7.5, rw - 14); if (y + l.length * 9.5 > Y2 - 8) return; g.text('NOTES', `${i + 1}.`, rx, y, 7.5); for (const x of l) { g.text('NOTES', x, rx + 14, y, 7.5); y += 9.5; } y += 2; }); }
    const cx = [B, 246, 520, 668], ty = Y2; for (const x of cx.slice(1)) g.line('SHEET', x, Y2, x, H - B, .6);
    g.text('TITLE', 'Jensen Custom Construction LLC', cx[0] + 10, ty + 18, 11.5, 0, 0, 1); g.text('TITLE', 'Toledo, Oregon', cx[0] + 10, ty + 32, 8); g.text('TITLE', '541-619-4258', cx[0] + 10, ty + 43, 8); g.text('TITLE', 'Oregon CCB #201521', cx[0] + 10, ty + 54, 8);
    const cw = cx[2] - cx[1] - 20; g.text('TITLE', cut(m.title || 'Concrete proposal', 13, cw, 1), cx[1] + 10, ty + 19, 13, 0, 0, 1); [m.customer, m.address].filter(Boolean).forEach((t, i) => g.text('TITLE', cut(t, 8.5, cw), cx[1] + 10, ty + 34 + i * 12, 8.5)); g.text('TITLE', cut('Job: ' + (m.job || ''), 8.5, cw), cx[1] + 10, ty + 34 + [m.customer, m.address].filter(Boolean).length * 12, 8.5);
    g.text('TITLE', 'PROPOSAL DRAWING', cx[2] + 10, ty + 18, 9, 0, 0, 1); ['Not an engineered plan or a', 'survey. Sizes get checked', 'on site before work starts.'].forEach((t, i) => g.text('TITLE', t, cx[2] + 10, ty + 31 + i * 10, 7.5));
    g.text('TITLE', 'Date', cx[3] + 10, ty + 18, 7.5); g.text('TITLE', m.date || '', cx[3] + 10, ty + 31, 9.5, 0, 0, 1); g.text('TITLE', 'Sheet 1 of 1', cx[3] + 10, ty + 52, 8);
    return g.o;
  }
  const e = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'), f2 = n => (Math.round(n * 100) / 100).toString(), gray = c => { const v = Math.round(c * 255); return `rgb(${v},${v},${v})`; };
  function svg(d, m, near) {   // near: only the plan, big enough to read on a phone
    return `<svg class="dwg" viewBox="${near ? '23 23 496 498' : '0 0 792 612'}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${e('Proposal drawing. ' + d.parts.filter(p => p.new).map(p => `${p.label || 'New concrete'}, sides ${p.pts.map((a, i) => ftin(Math.hypot(p.pts[(i + 1) % p.pts.length][0] - a[0], p.pts[(i + 1) % p.pts.length][1] - a[1]))).join(', ')}`).join('. ') + `. ${inch(d.thick)} thick.`)}" font-family="Helvetica,Arial,sans-serif"><rect width="792" height="612" fill="#fff"/>` + sheet(d, m, near).map(x => {
      if (x.k === 'l' || x.k === 'p') return `<path d="M${x.p.map(q => f2(q[0]) + ' ' + f2(q[1])).join('L')}${x.k === 'p' ? 'Z' : ''}" fill="${x.fill == null ? 'none' : gray(x.fill)}" stroke="${x.w ? '#111' : 'none'}" stroke-width="${x.w}"${x.dash ? ' stroke-dasharray="6 3"' : ''}/>`;
      if (x.k === 'd') return `<circle cx="${f2(x.x)}" cy="${f2(x.y)}" r="${f2(x.r)}" fill="${gray(x.c)}"/>`; if (x.k === 'c') return `<circle cx="${f2(x.x)}" cy="${f2(x.y)}" r="${f2(x.r)}" fill="none" stroke="#111" stroke-width="${x.w}"/>`;
      return `<text x="${f2(x.x)}" y="${f2(x.y)}" font-size="${f2(x.z)}"${x.b ? ' font-weight="700"' : ''}${x.at ? ` text-anchor="${x.at === 1 ? 'middle' : 'end'}"` : ''}${x.a ? ` transform="rotate(${f2(x.a)} ${f2(x.x)} ${f2(x.y)})"` : ''} fill="#111">${e(x.t)}</text>`;
    }).join('') + '</svg>';
  }
  const latin = s => [...String(s)].map(c => ({ '’': "'", '‘': "'", '“': '"', '”': '"', '–': '-', '—': '-', '…': '...', '×': 'x' })[c] || (c.charCodeAt(0) < 256 && c.length === 1 ? c : '?')).join('');
  const file = (s, type) => new Blob([Uint8Array.from(s, c => c.charCodeAt(0))], { type });
  function pdf(d, m) {
    const y = v => f2(612 - v), ps = s => latin(s).replace(/([\\()])/g, '\\$1'), arc = (x, Y, r) => { const c = r * .5523, a = 612 - Y; return `${f2(x + r)} ${f2(a)} m ${f2(x + r)} ${f2(a + c)} ${f2(x + c)} ${f2(a + r)} ${f2(x)} ${f2(a + r)} c ${f2(x - c)} ${f2(a + r)} ${f2(x - r)} ${f2(a + c)} ${f2(x - r)} ${f2(a)} c ${f2(x - r)} ${f2(a - c)} ${f2(x - c)} ${f2(a - r)} ${f2(x)} ${f2(a - r)} c ${f2(x + c)} ${f2(a - r)} ${f2(x + r)} ${f2(a - c)} ${f2(x + r)} ${f2(a)} c`; };
    let s = '1 j\n';
    for (const x of sheet(d, m)) {
      if (x.k === 'l' || x.k === 'p') s += `[${x.dash ? '6 3' : ''}] 0 d 0 G ${x.fill == null ? '' : f2(x.fill) + ' g '}${x.w} w ${x.p.map((q, i) => `${f2(q[0])} ${y(q[1])} ${i ? 'l' : 'm'}`).join(' ')} ${x.k === 'l' ? 'S' : x.fill == null ? 's' : x.w ? 'b' : 'f'}\n`;
      else if (x.k === 'd') s += `${f2(x.c)} g ${arc(x.x, x.y, x.r)} f\n`; else if (x.k === 'c') s += `[] 0 d ${x.w} w ${arc(x.x, x.y, x.r)} s\n`;
      else { const r = -x.a * Math.PI / 180, c = Math.cos(r), n = Math.sin(r), t = latin(x.t), o = x.at ? wide(t, x.z, x.b) * x.at / 2 : 0; s += `BT 0 g /F${x.b ? 2 : 1} ${f2(x.z)} Tf ${c.toFixed(5)} ${n.toFixed(5)} ${(-n).toFixed(5)} ${c.toFixed(5)} ${f2(x.x - o * c)} ${f2(612 - x.y - o * n)} Tm (${ps(t)}) Tj ET\n`; }
    }
    const o = ['<</Type/Catalog/Pages 2 0 R/Lang(en-US)>>', '<</Type/Pages/Count 1/Kids[3 0 R]>>', '<</Type/Page/Parent 2 0 R/MediaBox[0 0 792 612]/Resources<</Font<</F1 5 0 R/F2 6 0 R>>>>/Contents 4 0 R>>', `<</Length ${s.length}>>stream\n${s}endstream`, '<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>', '<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold/Encoding/WinAnsiEncoding>>', `<</Title(${ps(m.title || 'Proposal drawing')})/Author(Jensen Custom Construction LLC)>>`];
    let out = '%PDF-1.4\n%\xe2\xe3\xcf\xd3\n', x = ''; o.forEach((b, i) => { x += String(out.length).padStart(10, '0') + ' 00000 n \n'; out += `${i + 1} 0 obj\n${b}\nendobj\n`; });
    return file(out + `xref\n0 ${o.length + 1}\n0000000000 65535 f \n${x}trailer\n<</Size ${o.length + 1}/Root 1 0 R/Info 7 0 R>>\nstartxref\n${out.length}\n%%EOF\n`, 'application/pdf');
  }
  // DXF, the plain exchange file that CAD programs open. Real size, in inches, one layer for each kind of thing.
  function dxf(d, m) {
    const g = pen(), b = box(d.parts.flatMap(p => p.pts)), big = Math.max(b[2] - b[0], b[3] - b[1]), z = Math.max(2, big * 12 / 55), w = Math.max(30, Math.min(60, Math.max(d.edgeD, d.thick + d.base) * 2.6)), sx = b[2] * 12 + z * 9;
    plan(g, d, 12, 0, 0, z); section(g, d, 1, sx, b[1] * 12, w, 1, false);
    const L = [['CONCRETE', 7], ['EXISTING', 8], ['JOINTS', 5], ['DIMENSIONS', 3], ['LABELS', 7], ['BASE', 30], ['REBAR', 1], ['GROUND', 8], ['NOTES', 7]], c = (...a) => { for (let i = 0; i < a.length; i += 2) o.push(a[i], typeof a[i + 1] === 'number' && a[i] >= 10 && a[i] < 60 ? a[i + 1].toFixed(4) : a[i + 1]); }, o = [];
    const nt = [m.title || 'Concrete proposal', [m.customer, m.address].filter(Boolean).join(', '), 'Jensen Custom Construction LLC, Oregon CCB #201521', `${inch(d.thick)} concrete${d.base ? `, ${inch(d.base)} ${d.baseText}` : ''}`, `Steel: ${d.rebar || 'none shown'}`, ...d.notes, 'Proposal drawing. Not an engineered plan or a survey. Units are inches.'].filter(Boolean);
    nt.forEach((t, i) => g.text('NOTES', t, b[0] * 12, b[3] * 12 + z * (6 + i * 1.7), z));
    g.text('NOTES', 'Cut through the edge, real size', sx, b[1] * 12 - z, z * .7);
    c(0, 'SECTION', 2, 'HEADER', 9, '$ACADVER', 1, 'AC1009', 9, '$INSUNITS', 70, 1, 0, 'ENDSEC', 0, 'SECTION', 2, 'TABLES', 0, 'TABLE', 2, 'LTYPE', 70, 2, 0, 'LTYPE', 2, 'CONTINUOUS', 70, 0, 3, 'Solid', 72, 65, 73, 0, 40, 0, 0, 'LTYPE', 2, 'DASHED', 70, 0, 3, 'Dashed', 72, 65, 73, 2, 40, z * 1.5, 49, z, 49, -z / 2, 0, 'ENDTAB', 0, 'TABLE', 2, 'LAYER', 70, L.length);
    for (const [n, k] of L) c(0, 'LAYER', 2, n, 70, 0, 62, k, 6, n === 'JOINTS' || n === 'EXISTING' ? 'DASHED' : 'CONTINUOUS'); c(0, 'ENDTAB', 0, 'ENDSEC', 0, 'SECTION', 2, 'ENTITIES');
    for (const x of g.o) {
      if (x.k === 'l') c(0, 'LINE', 8, x.l, 10, x.p[0][0], 20, -x.p[0][1], 30, 0, 11, x.p[1][0], 21, -x.p[1][1], 31, 0);
      else if (x.k === 'p') { if (!x.w) continue; c(0, 'POLYLINE', 8, x.l, 66, 1, 10, 0, 20, 0, 30, 0, 70, 1); for (const q of x.p) c(0, 'VERTEX', 8, x.l, 10, q[0], 20, -q[1], 30, 0); c(0, 'SEQEND', 8, x.l); }
      else if (x.k === 'd' || x.k === 'c') c(0, 'CIRCLE', 8, x.l, 10, x.x, 20, -x.y, 30, 0, 40, x.r);
      else c(0, 'TEXT', 8, x.l, 10, x.x, 20, -x.y, 30, 0, 40, x.z * .72, 1, latin(x.t).replace(/%%/g, '%').replace(/[\r\n]/g, ' ').slice(0, 250), 50, -x.a, ...(x.at ? [72, x.at, 11, x.x, 21, -x.y, 31, 0] : []));
    }
    c(0, 'ENDSEC', 0, 'EOF'); return file(o.join('\r\n') + '\r\n', 'application/dxf');
  }
  return { read, svg, pdf, dxf, size, sheet, ftin };
})();
