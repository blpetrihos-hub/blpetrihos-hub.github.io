// Charts for the guide. No libraries: each chart is drawn as SVG from the numbers embedded in the
// page (the same numbers as data/data.json and the table under each chart).
// Two families: charts read along the x axis (lines), which share a crosshair and one tooltip for
// every series, and charts read row by row (bars), where each row is its own hover and keyboard
// target. Figure 2 is an illustration, not data: its curves are computed from the three sliders.
// The chapter on Congress adds two more: a chart of steps along a fixed path, and a strip of days.
(function () {
  "use strict";
  var src = document.getElementById("chart-data");
  if (!src) return;
  var D = JSON.parse(src.textContent);
  var NS = "http://www.w3.org/2000/svg";

  function S(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function T(parent, x, y, str, cls, anchor) {
    var t = S("text", { x: x, y: y, "class": cls || null, "text-anchor": anchor || null }, parent);
    t.textContent = str;
    return t;
  }
  function H(tag, cls, parent, str) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (str !== undefined) e.textContent = str;
    if (parent) parent.appendChild(e);
    return e;
  }
  var ruler = document.createElement("canvas").getContext("2d");
  function textWidth(str, px, weight) {
    ruler.font = (weight || 400) + " " + (px || 12) + "px 'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif";
    return ruler.measureText(str).width;
  }
  function niceMax(v) {
    var p = Math.pow(10, Math.floor(Math.log10(v)));
    var m = v / p;
    var step = m <= 1.2 ? 0.25 : m <= 2.5 ? 0.5 : m <= 5 ? 1 : 2;
    return { max: Math.ceil(v / (step * p)) * step * p, step: step * p };
  }
  function num(v, d) { return v.toLocaleString("en-US", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function bn(v) { return (v < 0 ? "−$" : "$") + num(Math.abs(v), Math.abs(v) < 10 ? 2 : 1) + " bn"; }
  function col(key) { return "var(--" + key + ")"; }

  // ---- Tooltip (one per chart) ----
  function makeTip(root) {
    var tip = H("div", "viz-tip", root);
    tip.hidden = true;
    return {
      show: function (head, rows, note, x, y, below) {
        tip.textContent = "";
        H("div", "t-head", tip, head);
        rows.forEach(function (r) {
          var row = H("div", "t-row" + (r.total ? " total" : ""), tip);
          var key = H("i", "", row);
          if (r.key) key.style.borderTopColor = col(r.key); else key.style.borderTopColor = "transparent";
          H("span", "", row, r.name);
          H("b", "", row, r.value);
        });
        if (note) H("div", "t-note", tip, note);
        tip.hidden = false;
        var w = tip.offsetWidth, h = tip.offsetHeight, W = root.clientWidth;
        var left = Math.max(2, Math.min(x - w / 2, W - w - 2));
        var top = below ? y + 12 : y - h - 12;
        if (!below && top < -h * 0.6) top = y + 14;
        tip.style.left = left + "px";
        tip.style.top = top + "px";
      },
      hide: function () { tip.hidden = true; }
    };
  }
  function legend(root, items) {
    var ul = H("ul", "viz-legend", root);
    items.forEach(function (it) {
      var li = H("li", "", ul);
      var sw = H("i", it.shape || "", li);
      if (it.shape === "line" || it.shape === "dash") sw.style.borderTopColor = col(it.key); else sw.style.background = col(it.key);
      H("span", "", li, it.name);
    });
  }
  // One listener for the whole page closes any open tooltip when the reader taps elsewhere. Each
  // chart stores its own "hide" on its root, so a chart that is redrawn does not add listeners.
  var hiders = new Map();
  document.addEventListener("pointerdown", function (e) {
    hiders.forEach(function (hide, root) { if (!root.contains(e.target)) hide(); });
  });

  // ---- Charts read along the x axis ----
  // cfg: { x: [labels], xv: [numbers, optional: positions along the axis], series: [{name, key, values}],
  //        yTitle, fmt, tickEvery | ticks: [indexes], yMax, yStep, notes: [{i, s, below}], area,
  //        points (a dot on every value), endLabels, mark: {v, text}, xPrefix, label }
  function xChart(root, cfg) {
    root.textContent = "";
    if (cfg.series.length > 1) legend(root, cfg.series.map(function (s) { return { name: s.name, key: s.key, shape: "line" }; }));
    var W = Math.max(280, root.clientWidth);
    var narrow = W < 520;
    var Ht = narrow ? 250 : 320;
    var n = cfg.x.length;
    var xv = cfg.xv || cfg.x.map(function (_, i) { return i; });
    var hi = 0;
    cfg.series.forEach(function (s) { s.values.forEach(function (v) { hi = Math.max(hi, v); }); });
    var nm = niceMax(hi * 1.04);
    var yMax = cfg.yMax || nm.max, step = cfg.yStep || nm.step;
    var tickLabels = [];
    for (var tv = 0; tv <= yMax + 1e-9; tv += step) tickLabels.push(tv);
    var endPad = 22;
    if (cfg.endLabels) {
      var widest = 0;
      cfg.series.forEach(function (s) { widest = Math.max(widest, textWidth(cfg.fmt(s.values[n - 1]), 11, 650)); });
      // Leave the last points clear. The labels sit to their right.
      endPad = Math.ceil(widest) + (narrow ? 16 : 18);
    }
    var m = { l: 12 + Math.max.apply(null, tickLabels.map(function (v) { return textWidth(num(v), 12); })), r: endPad, t: 26, b: 26 };
    var pw = W - m.l - m.r, ph = Ht - m.t - m.b;
    function XV(v) { return m.l + pw * (v - xv[0]) / (xv[n - 1] - xv[0]); }
    function X(i) { return XV(xv[i]); }
    function Y(v) { return m.t + ph * (1 - v / yMax); }

    var svg = S("svg", { viewBox: "0 0 " + W + " " + Ht, role: "img", tabindex: 0, "aria-label": cfg.label + " Use the left and right arrow keys to read the values." }, root);
    T(svg, W / 2, 11, cfg.yTitle, null, "middle");
    tickLabels.forEach(function (v) {
      S("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), "class": v === 0 ? "v-axis" : "v-grid" }, svg);
      T(svg, m.l - 7, Y(v) + 4, num(v), null, "end");
    });
    var i;
    if (cfg.ticks) {
      cfg.ticks.forEach(function (k, j) {
        T(svg, X(k), Ht - 7, String(cfg.x[k]), null, j === 0 ? "start" : j === cfg.ticks.length - 1 ? "end" : "middle");
      });
    } else {
      var every = cfg.tickEvery || 10;
      for (i = 0; i < n; i++) {
        var yr = +cfg.x[i];
        if (narrow ? yr % (every * 2) === 0 : yr % every === 0) T(svg, X(i), Ht - 7, String(cfg.x[i]), null, "middle");
      }
    }

    if (cfg.mark) {
      var mx = XV(cfg.mark.v);
      S("line", { x1: mx, x2: mx, y1: m.t, y2: m.t + ph, "class": "v-mark" }, svg);
      var labelW = textWidth(cfg.mark.text, 11.5, 600);
      var placeRight = mx + 8 + labelW < W - 4;
      var span = xv[n - 1] - xv[0];
      // An early crossover sits on the axis, where both curves are still low.
      // The label goes to the top of the plot so it stays off the baseline.
      var early = cfg.mark.v < xv[0] + span * 0.18;
      var lx = placeRight ? mx + 6 : mx - 6;
      var anchor = placeRight ? "start" : "end";
      var ly = early || !placeRight ? m.t + 14 : m.t + ph - 14;
      if (!placeRight && lx - labelW < 4) { lx = 4; anchor = "start"; }
      T(svg, lx, ly, cfg.mark.text, "v-mark-label", anchor);
    }
    cfg.series.forEach(function (s) {
      var d = "";
      for (var i = 0; i < n; i++) d += (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(s.values[i]).toFixed(1);
      if (cfg.area) S("path", { d: d + "L" + X(n - 1).toFixed(1) + " " + Y(0) + "L" + X(0).toFixed(1) + " " + Y(0) + "Z", fill: col(s.key), opacity: 0.1 }, svg);
      S("path", { d: d, "class": "v-line", stroke: col(s.key) }, svg);
      if (cfg.points) for (i = 0; i < n; i++) {
        var cx = X(i), cy = Y(s.values[i]);
        // Two series can finish almost on top of each other. The later one is drawn
        // as a ring so the earlier point stays visible.
        var near = i === n - 1 && cfg.series.some(function (o) {
          return o !== s && Math.abs(Y(o.values[n - 1]) - cy) < 9;
        });
        if (near && cfg.series.indexOf(s) > 0) S("circle", { cx: cx, cy: cy, r: 6.4, fill: "none", stroke: col(s.key), "stroke-width": 2.4, "class": "v-dot" }, svg);
        else S("circle", { cx: cx, cy: cy, r: 4, fill: col(s.key), "class": "v-dot" }, svg);
      }
      else S("circle", { cx: X(n - 1), cy: Y(s.values[n - 1]), r: 4.5, fill: col(s.key), "class": "v-dot" }, svg);
    });
    if (cfg.endLabels) {
      var ends = cfg.series.map(function (s) {
        var y = Y(s.values[n - 1]);
        return { key: s.key, text: cfg.fmt(s.values[n - 1]), y: y, pointY: y };
      }).sort(function (a, b) { return a.y - b.y; });
      // 11px labels are about 15px tall. A smaller step lets 29.6% and 29.0% touch.
      var gap = narrow ? 19 : 20;
      for (var e = 1; e < ends.length; e++) {
        if (ends[e].y - ends[e - 1].y < gap) ends[e].y = ends[e - 1].y + gap;
      }
      var floor = m.t + ph - 2;
      var spill = ends[ends.length - 1].y - floor;
      if (spill > 0) ends.forEach(function (it) { it.y -= spill; });
      if (ends[0].y < m.t + 8) {
        var lift = m.t + 8 - ends[0].y;
        ends.forEach(function (it) { it.y += lift; });
      }
      ends.forEach(function (it) {
        if (Math.abs(it.y - it.pointY) > 1.5) {
          S("line", {
            x1: X(n - 1) + 5, y1: it.pointY,
            x2: X(n - 1) + (narrow ? 8 : 10), y2: it.y,
            stroke: col(it.key), "stroke-width": 1, opacity: 0.7
          }, svg);
        }
        T(svg, X(n - 1) + (narrow ? 9 : 11), it.y + 4, it.text, "v-end-label", "start").setAttribute("fill", col(it.key));
      });
    }

    // Numbered markers; the list under the chart says what each one is.
    (cfg.notes || []).forEach(function (nt, k) {
      var s = cfg.series[nt.s || 0];
      var px = X(nt.i), py = Y(s.values[nt.i]);
      var dy = nt.below ? 22 : -22;
      var g = S("g", { "class": "v-note" }, svg);
      S("line", { x1: px, x2: px, y1: py + (nt.below ? 6 : -6), y2: py + dy + (nt.below ? -9 : 9) }, g);
      S("circle", { cx: px, cy: py + dy, r: 9 }, g);
      T(g, px, py + dy + 4, String(k + 1));
      S("circle", { cx: px, cy: py, r: 4, fill: col(s.key), "class": "v-dot" }, svg);
    });

    var cross = S("line", { "class": "v-cross", y1: m.t, y2: m.t + ph, x1: 0, x2: 0, visibility: "hidden" }, svg);
    var dots = cfg.series.map(function (s) { return S("circle", { r: 4.5, fill: col(s.key), "class": "v-dot", visibility: "hidden" }, svg); });
    var tip = makeTip(root);
    var cur = -1;
    function showAt(i) {
      cur = i;
      var rows = cfg.series.map(function (s) { return { key: s.key, name: s.name, value: cfg.fmt(s.values[i]) }; });
      cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
      dots.forEach(function (d, k) { d.setAttribute("cx", X(i)); d.setAttribute("cy", Y(cfg.series[k].values[i])); d.setAttribute("visibility", "visible"); });
      var ox = svg.getBoundingClientRect().left - root.getBoundingClientRect().left;
      var oy = svg.getBoundingClientRect().top - root.getBoundingClientRect().top;
      var scale = svg.getBoundingClientRect().width / W;
      tip.show((cfg.xPrefix || "") + cfg.x[i], rows, null, ox + X(i) * scale, oy + m.t + 4, false);
    }
    function hide() {
      cur = -1; tip.hide();
      cross.setAttribute("visibility", "hidden");
      dots.forEach(function (d) { d.setAttribute("visibility", "hidden"); });
    }
    function fromEvent(e) {
      var r = svg.getBoundingClientRect();
      var px = (e.clientX - r.left) * (W / r.width);
      var best = 0, bd = Infinity;
      for (var i = 0; i < n; i++) { var dd = Math.abs(X(i) - px); if (dd < bd) { bd = dd; best = i; } }
      return best;
    }
    svg.addEventListener("pointermove", function (e) { showAt(fromEvent(e)); });
    svg.addEventListener("pointerdown", function (e) { showAt(fromEvent(e)); });
    svg.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") hide(); });
    svg.addEventListener("focus", function () { if (cur < 0 && svg.matches(":focus-visible")) showAt(n - 1); });
    svg.addEventListener("blur", hide);
    svg.addEventListener("keydown", function (e) {
      var i = cur < 0 ? n - 1 : cur;
      if (e.key === "ArrowLeft") i = Math.max(0, i - 1);
      else if (e.key === "ArrowRight") i = Math.min(n - 1, i + 1);
      else if (e.key === "Home") i = 0;
      else if (e.key === "End") i = n - 1;
      else if (e.key === "Escape") { hide(); return; }
      else return;
      e.preventDefault(); showAt(i);
    });
    hiders.set(root, hide);
  }

  // ---- Charts read row by row ----
  // cfg: { rows: [{label, sub, value, text, key, tip: [...], aria}], fmt, max, key, track, legend, label }
  function rowChart(root, cfg) {
    root.textContent = "";
    if (cfg.legend) legend(root, cfg.legend);
    var W = Math.max(280, root.clientWidth);
    // Names sit centered above each bar at every width, so the chart text matches the rest of the page.
    var stacked = true;
    function shown(r) { return r.text || cfg.fmt(r.value); }
    var labelW = stacked ? 0 : Math.min(W * 0.42, 14 + Math.max.apply(null, cfg.rows.map(function (r) {
      return Math.max(textWidth(r.label, 12.5), r.sub ? textWidth(r.sub, 12) : 0);
    })));
    var valW = 10 + Math.max.apply(null, cfg.rows.map(function (r) { return textWidth(shown(r), 12, 600); }));
    var bh = 16;
    var anySub = cfg.rows.some(function (r) { return !!r.sub; });
    var rowH = stacked ? bh + (anySub ? 40 : 24) + 12 : Math.max(bh + 14, anySub ? 44 : 0);
    var top = 4;
    var Ht = top + rowH * cfg.rows.length + 2;
    var x0 = labelW, pw = W - labelW - valW - 2;
    var max = cfg.max || Math.max.apply(null, cfg.rows.map(function (r) { return r.value || 0; }));
    var svg = S("svg", { viewBox: "0 0 " + W + " " + Ht, role: "group", "aria-label": cfg.label }, root);
    var tip = makeTip(root);
    var rowEls = [];
    function hideAll() { rowEls.forEach(function (g) { g.classList.remove("on"); }); tip.hide(); }

    cfg.rows.forEach(function (r, ri) {
      var y = top + rowH * ri;
      var g = S("g", { "class": "v-row", tabindex: 0, role: "img" }, svg);
      rowEls.push(g);
      var by;
      if (stacked) {
        T(g, W / 2, y + 13, r.label, "v-label", "middle");
        if (r.sub) T(g, W / 2, y + 29, r.sub, null, "middle");
        by = y + (r.sub ? 38 : 21);
      } else {
        by = y + (rowH - bh) / 2;
        if (r.sub) { T(g, labelW - 12, y + rowH / 2 - 3, r.label, "v-label", "end"); T(g, labelW - 12, y + rowH / 2 + 13, r.sub, null, "end"); }
        else T(g, labelW - 12, y + rowH / 2 + 4, r.label, "v-label", "end");
      }
      var w = Math.max(1.5, pw * r.value / max);
      var rr = Math.min(4, w);
      if (cfg.track) S("rect", { x: x0, y: by, width: pw, height: bh, rx: 4, "class": "v-track" }, g);
      S("line", { x1: x0, x2: x0, y1: by - 3, y2: by + bh + 3, "class": "v-axis" }, g);
      S("path", { d: "M" + x0 + " " + by + "H" + (x0 + w - rr) + "Q" + (x0 + w) + " " + by + " " + (x0 + w) + " " + (by + rr) + "V" + (by + bh - rr) + "Q" + (x0 + w) + " " + (by + bh) + " " + (x0 + w - rr) + " " + (by + bh) + "H" + x0 + "Z", fill: col(r.key || cfg.key || "s1"), "class": "v-bar" }, g);
      // On a track every value sits in one column at the right; otherwise it follows the bar.
      if (cfg.track) T(g, W, by + bh / 2 + 4, shown(r), "v-strong", "end");
      else T(g, x0 + w + 7, by + bh / 2 + 4, shown(r), "v-strong", "start");
      S("rect", { "class": "v-hit", x: 0, y: y + 1, width: W, height: rowH - 2, rx: 6 }, g);
      g.setAttribute("aria-label", r.label + (r.sub ? ", " + r.sub : "") + ": " + shown(r) + (r.aria ? ". " + r.aria : ""));
      function show(e) {
        hideAll(); g.classList.add("on");
        var rb = root.getBoundingClientRect(), sb = svg.getBoundingClientRect();
        var px = e && e.clientX !== undefined ? e.clientX - rb.left : (sb.left - rb.left) + (x0 + pw / 2) * (sb.width / W);
        var py = (sb.top - rb.top) + by * (sb.height / Ht);
        tip.show(r.label + (r.sub ? ": " + r.sub : ""), r.tip, r.note || null, px, py, false);
      }
      g.addEventListener("pointermove", show);
      g.addEventListener("pointerdown", show);
      g.addEventListener("focus", function () { show(null); });
      g.addEventListener("blur", hideAll);
    });
    svg.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") hideAll(); });
    hiders.set(root, hideAll);
  }

  // ---- Dates, for the two charts of the chapter on Congress ----
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  function dayNumber(iso) { var p = iso.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000; }
  function longDate(iso) { var p = iso.split("-"); return MONTHS[+p[1] - 1] + " " + (+p[2]) + ", " + p[0]; }
  function shortDate(iso) { var p = iso.split("-"); return MONTHS[+p[1] - 1].slice(0, 3) + " " + (+p[2]); }
  function isoOf(n) { return new Date(n * 86400000).toISOString().slice(0, 10); }

  // ---- A chart of steps: how far along a fixed path each row has come ----
  // cfg: { stages: [names], rows: [{label, sub, dates: [one per step reached], key, head, note, aria}],
  //        legend, label }
  function stageChart(root, cfg) {
    root.textContent = "";
    if (cfg.legend) legend(root, cfg.legend);
    var W = Math.max(280, root.clientWidth);
    var n = cfg.stages.length;
    // The step names fit above their columns on a wide chart. On a narrow one the columns are
    // numbered and the names go in a list under the chart.
    var named = W >= 560;
    var pad = named ? Math.ceil(Math.max(textWidth(cfg.stages[0], 11.5, 600), textWidth(cfg.stages[n - 1], 11.5, 600)) / 2) + 6 : 22;
    var x0 = pad, x1 = W - pad;
    function X(i) { return x0 + (x1 - x0) * i / (n - 1); }
    var head = 30, rowH = 82, top = head + 6;
    var Ht = top + rowH * cfg.rows.length;
    var svg = S("svg", { viewBox: "0 0 " + W + " " + Ht, role: "group", "aria-label": cfg.label }, root);
    var i;
    for (i = 0; i < n; i++) {
      S("line", { x1: X(i), x2: X(i), y1: head, y2: Ht - 4, "class": "v-grid" }, svg);
      T(svg, X(i), 14, named ? cfg.stages[i] : String(i + 1), "v-step", "middle");
    }
    S("line", { x1: 0, x2: W, y1: head, y2: head, "class": "v-axis" }, svg);
    var tip = makeTip(root);
    var rowEls = [];
    function hideAll() { rowEls.forEach(function (g) { g.classList.remove("on"); }); tip.hide(); }

    cfg.rows.forEach(function (r, ri) {
      var y = top + rowH * ri;
      var reached = r.dates.length;
      var g = S("g", { "class": "v-row", tabindex: 0, role: "img" }, svg);
      rowEls.push(g);
      var lab = T(g, W / 2, y + 15, r.label, "v-label v-strong", "middle");
      T(g, W / 2, y + 31, r.sub, null, "middle");
      // The name sits on the grid lines. A band in the surface color keeps it readable.
      var band = Math.max(textWidth(r.label, 12.5, 600), textWidth(r.sub, 12)) + 16;
      g.insertBefore(S("rect", { x: W / 2 - band / 2, y: y + 2, width: band, height: 34, "class": "v-plate" }), lab);
      var ty = y + 50;
      S("line", { x1: X(0), x2: X(n - 1), y1: ty, y2: ty, "class": "v-rail" }, g);
      if (reached > 1) S("line", { x1: X(0), x2: X(reached - 1), y1: ty, y2: ty, "class": "v-done", stroke: col(r.key) }, g);
      for (var k = 0; k < n; k++) {
        if (k < reached) S("circle", { cx: X(k), cy: ty, r: k === reached - 1 ? 7.5 : 5, fill: col(r.key), "class": "v-dot" }, g);
        else S("circle", { cx: X(k), cy: ty, r: 4.5, "class": "v-open" }, g);
      }
      T(g, X(reached - 1), ty + 23, shortDate(r.dates[reached - 1]), "v-when", "middle");
      S("rect", { "class": "v-hit", x: 0, y: y + 1, width: W, height: rowH - 4, rx: 6 }, g);
      g.setAttribute("aria-label", r.aria);
      function show(e) {
        hideAll(); g.classList.add("on");
        var rb = root.getBoundingClientRect(), sb = svg.getBoundingClientRect();
        var px = e && e.clientX !== undefined ? e.clientX - rb.left : (sb.left - rb.left) + X(reached - 1) * (sb.width / W);
        // The note for a row near the top opens downward, so it does not cover the title of the figure.
        var below = ri < cfg.rows.length / 2;
        var py = (sb.top - rb.top) + (below ? ty + 20 : ty - 10) * (sb.height / Ht);
        tip.show(r.head, r.dates.map(function (d, k) { return { key: r.key, name: cfg.stages[k], value: shortDate(d) + ", " + d.slice(0, 4) }; }), r.note, px, py, below);
      }
      g.addEventListener("pointermove", show);
      g.addEventListener("pointerdown", show);
      g.addEventListener("focus", function () { show(null); });
      g.addEventListener("blur", hideAll);
    });
    svg.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") hideAll(); });
    hiders.set(root, hideAll);
    if (!named) {
      var ol = H("ol", "viz-steps", root);
      cfg.stages.forEach(function (name) { H("li", "", ol, name); });
    }
  }

  // ---- A strip of days, drawn to scale, with a numbered marker on each date ----
  // cfg: { start, end, asOf, events: [[date, text, "event" | "deadline"]], label }
  // The list under the chart carries the same numbers, so the markers need no text of their own.
  function dateStrip(root, cfg) {
    root.textContent = "";
    var ul = H("ul", "viz-legend", root);
    [["past", "Happened by " + longDate(cfg.asOf)], ["ahead", "Still ahead on that date"]].forEach(function (it) {
      var li = H("li", "", ul);
      H("i", "dot " + it[0], li);
      H("span", "", li, it[1]);
    });
    var W = Math.max(280, root.clientWidth);
    var narrow = W < 520;
    var R = 9.5, gap = 2 * R + 3, step = 25;
    var m = { l: 18, r: 18 };
    var d0 = dayNumber(cfg.start), d1 = dayNumber(cfg.end), now = dayNumber(cfg.asOf);
    function X(d) { return m.l + (W - m.l - m.r) * (d - d0) / (d1 - d0); }
    // Dates that fall on neighboring days are set on different levels, above and below the line.
    var lanes = [-1, 1, -2, 2, -3, 3], last = {};
    var placed = cfg.events.map(function (ev) {
      var x = X(dayNumber(ev[0])), lane = lanes[lanes.length - 1];
      for (var k = 0; k < lanes.length; k++) {
        if (last[lanes[k]] === undefined || x - last[lanes[k]] >= gap) { lane = lanes[k]; break; }
      }
      last[lane] = x;
      return { x: x, lane: lane, date: ev[0], text: ev[1], ahead: dayNumber(ev[0]) > now };
    });
    var up = 0, down = 0;
    placed.forEach(function (p) { if (p.lane < 0) up = Math.max(up, -p.lane); else down = Math.max(down, p.lane); });
    var axisY = 24 + up * step + R;
    var Ht = axisY + down * step + R + 30;
    var svg = S("svg", { viewBox: "0 0 " + W + " " + Ht, role: "group", "aria-label": cfg.label }, root);

    var nx = (X(now) + X(now + 1)) / 2;
    S("rect", { x: nx, y: 18, width: W - nx, height: Ht - 18 - 24, "class": "v-ahead" }, svg);
    S("line", { x1: nx, x2: nx, y1: 18, y2: Ht - 24, "class": "v-mark" }, svg);
    var nowText = "Read " + shortDate(cfg.asOf);
    var half = textWidth(nowText, 11.5, 600) / 2;
    T(svg, Math.max(half + 2, Math.min(nx, W - half - 2)), 12, nowText, "v-mark-label", "middle");
    S("line", { x1: m.l, x2: W - m.r, y1: axisY, y2: axisY, "class": "v-axis" }, svg);
    for (var d = d0; d <= d1; d++) {
      var week = (d - d0) % 7 === 0, end = d === d1;
      S("line", { x1: X(d), x2: X(d), y1: axisY - (week || end ? 4 : 2), y2: axisY + (week || end ? 4 : 2), "class": "v-axis" }, svg);
      // The last weekly label would run into the closing date, which matters more.
      if (end || (week && (d1 - d) * (W - m.l - m.r) / (d1 - d0) > (narrow ? 64 : 46))) {
        var first = d === d0;
        T(svg, first ? 2 : end ? W - 2 : X(d), Ht - 6, shortDate(isoOf(d)), null, first ? "start" : end ? "end" : "middle");
      }
    }

    var tip = makeTip(root);
    var els = [];
    function hideAll() { els.forEach(function (g) { g.classList.remove("on"); }); tip.hide(); }
    placed.forEach(function (p, k) {
      var cy = axisY + p.lane * step;
      var g = S("g", { "class": "v-date " + (p.ahead ? "ahead" : "past"), tabindex: 0, role: "img" }, svg);
      els.push(g);
      S("line", { x1: p.x, x2: p.x, y1: axisY, y2: cy + (p.lane < 0 ? R : -R) }, g);
      S("circle", { cx: p.x, cy: axisY, r: 2.5, "class": "v-pin" }, g);
      S("circle", { cx: p.x, cy: cy, r: R, "class": "v-disc" }, g);
      T(g, p.x, cy + 4, String(k + 1), null, "middle");
      S("circle", { cx: p.x, cy: cy, r: R + 3, "class": "v-hit" }, g);
      g.setAttribute("aria-label", (k + 1) + ". " + longDate(p.date) + ": " + p.text + (p.ahead ? " (still ahead on " + longDate(cfg.asOf) + ")" : ""));
      function show() {
        hideAll(); g.classList.add("on");
        var rb = root.getBoundingClientRect(), sb = svg.getBoundingClientRect(), sc = sb.width / W;
        tip.show(longDate(p.date), [], p.text, (sb.left - rb.left) + p.x * sc, (sb.top - rb.top) + (cy - R) * sc, false);
      }
      g.addEventListener("pointermove", show);
      g.addEventListener("pointerdown", show);
      g.addEventListener("focus", show);
      g.addEventListener("blur", hideAll);
      g.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") hideAll(); });
    });
    hiders.set(root, hideAll);
  }

  // ---- Figure 2: two logistic adoption curves set by the sliders ----
  var YEARS = 60;
  var LN81 = Math.log(81); // a logistic curve takes ln(81)/k years to go from 10% to 90%
  function adoption(t, start, span) { return 100 / (1 + Math.exp(-(LN81 / span) * (t - start - span / 2))); }
  function modelState() {
    function val(id, d) { var e = document.getElementById(id); return e ? +e.value : d; }
    return { p: val("m-pioneer", 50), lag: val("m-lag", 10), f: val("m-follower", 20) };
  }
  function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }
  function modelText(s) {
    function pc(v) { return v > 99.5 ? "more than 99" : v < 0.5 ? "less than 1" : String(Math.round(v)); }
    var head = s.lag === 0 ? "Both economies reach 10 percent adoption in year 0. "
      : "The follower reaches 10 percent adoption " + plural(s.lag, "year") + " after the pioneer, when the pioneer is already at " + pc(adoption(s.lag, 0, s.p)) + " percent. ";
    if (s.f >= s.p) {
      if (s.lag === 0 && s.f === s.p) return head + "They adopt at the same speed, so the two curves are the same.";
      return head + (s.f === s.p ? "It adopts at the same speed" : "It adopts more slowly") + ", so it never catches up. A late start is only overcome by faster adoption.";
    }
    if (s.lag === 0) return head + "The follower adopts faster, so it is ahead from the first year. In year 30 it is at " + pc(adoption(30, 0, s.f)) + " percent and the pioneer at " + pc(adoption(30, 0, s.p)) + " percent.";
    var cross = s.lag * s.p / (s.p - s.f), at = adoption(cross, 0, s.p), yr = Math.round(cross);
    if (at > 99) return head + "It gains on the pioneer, but both have all but finished adopting before it draws level. The head start was never overcome while it mattered.";
    if (cross > YEARS) return head + "It gains on the pioneer but does not pass it within the " + YEARS + " years shown. It would pass in about year " + yr + ".";
    var later = Math.min(YEARS, yr + 10);
    var passes = head + "It passes the pioneer in year " + yr + ", when about " + pc(at) + " percent of each economy uses the technology.";
    if (later - yr < 3) return passes + " That is at the end of the " + YEARS + " years shown.";
    return passes + " By year " + later + " the follower is at " + pc(adoption(later, s.lag, s.f)) + " percent and the pioneer at " + pc(adoption(later, 0, s.p)) + " percent.";
  }
  function drawModel(el) {
    var s = modelState();
    var x = [], pv = [], fv = [];
    for (var t = 0; t <= YEARS; t++) { x.push(t); pv.push(adoption(t, 0, s.p)); fv.push(adoption(t, s.lag, s.f)); }
    var cross = s.f < s.p && s.lag > 0 ? s.lag * s.p / (s.p - s.f) : null;
    xChart(el, {
      x: x, xv: x, tickEvery: 10, xPrefix: "Year ", yMax: 100, yStep: 25,
      label: "Line chart of two invented adoption curves over " + YEARS + " years. " + modelText(s),
      yTitle: "% of the economy using the technology",
      series: [
        { name: "Pioneer: " + plural(s.p, "year") + " from 10% to 90%", key: "s1", values: pv },
        { name: "Follower: " + (s.lag ? plural(s.lag, "year") + " behind, " : "same start, ") + plural(s.f, "year") + " to 90%", key: "s2", values: fv }
      ],
      fmt: function (v) { return (v > 99.5 ? ">99" : v < 0.5 ? "<1" : Math.round(v)) + "%"; },
      mark: cross !== null && cross <= YEARS && adoption(cross, 0, s.p) <= 99 ? { v: cross, text: "Follower passes, year " + Math.round(cross) } : null
    });
    var out = document.getElementById("model-readout");
    if (out) out.textContent = modelText(s);
    [["m-pioneer", s.p], ["m-lag", s.lag], ["m-follower", s.f]].forEach(function (p) {
      var o = document.getElementById(p[0] + "-out");
      if (o) o.textContent = plural(p[1], "year");
      var inp = document.getElementById(p[0]);
      if (inp) {
        inp.setAttribute("aria-valuetext", plural(p[1], "year"));
        var pct = ((inp.value - inp.min) / (inp.max - inp.min)) * 100;
        inp.style.setProperty("--fill", pct + "%");
      }
    });
  }

  // ---- The charts ----
  var AID_YEARS = Object.keys(D.aid).sort();
  var FUND_KEYS = { "National Science Foundation: workforce and education": "s2" };
  var GROUP_KEYS = { restrict: "s1", build: "s2", other: "s0" };

  var charts = {
    "model": drawModel,
    "rd-shares": function (el) {
      xChart(el, {
        x: D.rd_shares.years, xv: D.rd_shares.years, ticks: D.rd_shares.years.map(function (_, i) { return i; }), points: true, endLabels: true,
        label: "Line chart of the share of world research and development spending held by the United States, China, the EU-27 and Japan in 2000, 2010 and 2024.",
        yTitle: "% of world research and development spending",
        series: D.rd_shares.series.map(function (s, i) { return { name: s[0], key: "s" + (i + 1), values: s[1] }; }),
        fmt: function (v) { return v.toFixed(1) + "%"; }
      });
    },
    "chips": function (el) {
      rowChart(el, {
        label: "Bar chart of CHIPS Act of 2022 appropriations by fund.",
        fmt: function (v) { return "$" + num(v, 1) + " bn"; },
        legend: [{ name: "Manufacturing, research, defense and international funds", key: "s1" }, { name: "Workforce and education fund", key: "s2" }],
        rows: D.chips.funds.map(function (f) {
          var parts = f[0].split(": "), share = (f[1] / D.chips.total * 100).toFixed(1) + "%";
          var key = FUND_KEYS[f[0]] || "s1";
          var fund = parts[1].charAt(0).toUpperCase() + parts[1].slice(1);
          // The acronym is spelled out in the caption. On the chart it wraps the label.
          var shown = fund === "International fund (ITSI)" ? "International fund" : fund;
          return { label: shown, sub: parts[0], value: f[1], key: key, aria: fund + ", " + parts[0] + ": " + share + " of the total", tip: [{ key: key, name: fund, value: "$" + num(f[1], 1) + " bn" }, { name: parts[0], value: share + " of the $" + D.chips.total + " bn total" }] };
        })
      });
    },
    "refining": function (el) {
      rowChart(el, {
        label: "Bar chart of China’s share of world refining or processing for five minerals.",
        key: "s1", max: 100, track: true, fmt: function (v) { return v + "%"; },
        rows: D.refining.map(function (r) {
          return { label: r[0], value: r[1], text: r[2], tip: [{ key: "s1", name: "China’s share of the world total", value: r[2] }] };
        })
      });
    },
    "investment-regions": function (el) {
      rowChart(el, {
        label: "Bar chart of what US companies owned abroad at the end of 2025, by region, as a share of the total.",
        key: "s1", max: 100, track: true, fmt: function (v) { return v.toFixed(1) + "%"; },
        rows: D.investment.regions.map(function (r) {
          var share = r[1] / D.investment.total * 100;
          return { label: r[0], value: share, aria: "$" + num(r[1] / 1000) + " billion", tip: [{ key: "s1", name: "Owned, end of 2025", value: "$" + num(r[1] / 1000, 1) + " bn" }, { name: "Share of the total", value: share.toFixed(1) + "%" }] };
        })
      });
    },
    "aid": function (el) {
      xChart(el, {
        area: true, x: AID_YEARS, tickEvery: 10, xPrefix: "Fiscal year ",
        label: "Line chart of US foreign aid committed each year, 1946 to 2025, adjusted for inflation.",
        yTitle: "US$ billion, adjusted for inflation (2025 dollars)",
        series: [{ name: "Aid committed", key: "s1", values: AID_YEARS.map(function (y) { return D.aid[y][1] / 1000; }) }],
        fmt: bn,
        notes: [{ i: 1949 - 1946 }, { i: 1997 - 1946, below: true }, { i: 2023 - 1946 }, { i: 2025 - 1946, below: true }]
      });
    },
    "chip-stages": function (el) {
      var B = D.chip_bills, n = B.stages.length;
      stageChart(el, {
        label: "Chart of how far each of " + B.measures.length + " chip measures had moved through Congress by " + longDate(B.as_of) + ", in " + n + " steps from introduced to became law.",
        stages: B.stages,
        legend: Object.keys(GROUP_KEYS).map(function (g) { return { name: B.groups[g], key: GROUP_KEYS[g] }; }),
        rows: B.measures.map(function (m) {
          var reached = m.steps.length;
          return {
            label: m.number, sub: m.short, dates: m.steps, key: GROUP_KEYS[m.group],
            head: m.number + ": " + m.name, note: m.sponsor + ". " + m.status + ".",
            aria: m.number + ", " + m.name + ": step " + reached + " of " + n + ", " + B.stages[reached - 1] + ". " + m.status + ". " + m.sponsor + "."
          };
        })
      });
    },
    "chip-calendar": function (el) {
      var B = D.chip_bills;
      dateStrip(el, {
        label: "Calendar strip from " + longDate(B.calendar.start) + " to " + longDate(B.calendar.end) + " with " + B.calendar.events.length + " numbered dates. The list below gives each one.",
        start: B.calendar.start, end: B.calendar.end, asOf: B.as_of, events: B.calendar.events
      });
    }
  };

  var nodes = Array.prototype.slice.call(document.querySelectorAll(".viz[data-chart]"));
  function draw(el) {
    var f = charts[el.getAttribute("data-chart")];
    if (!f) return;
    el.dataset.w = el.clientWidth;
    f(el);
  }
  nodes.forEach(draw);

  // A link to a place in the page is followed before the charts are drawn, and drawing them moves
  // everything below it. Pictures and fonts can move it again. Go back to the place until the
  // reader scrolls, then leave the page where they put it. The same settling runs when a later
  // link changes the hash, because a picture that loads on the way can shift the target.
  var readerMoved = false;
  var markMoved = function () { readerMoved = true; };
  window.addEventListener("wheel", markMoved, { passive: true });
  window.addEventListener("touchmove", markMoved, { passive: true });
  window.addEventListener("keydown", function (e) {
    if (e.key === " " || e.key === "PageDown" || e.key === "PageUp" || e.key === "ArrowDown" || e.key === "ArrowUp" || e.key === "Home" || e.key === "End") readerMoved = true;
  });
  function settleHash() {
    if (location.hash.length < 2) return;
    var target = null;
    try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) {}
    if (!target) return;
    readerMoved = false;
    var go = function () {
      if (!readerMoved) target.scrollIntoView({ behavior: "instant", block: "start" });
    };
    requestAnimationFrame(go);
    if (document.readyState !== "complete") window.addEventListener("load", go, { once: true });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(go);
    Array.prototype.forEach.call(document.images, function (img) {
      if (!img.complete) img.addEventListener("load", go, { once: true });
    });
    setTimeout(go, 400);
    setTimeout(go, 1200);
  }
  settleHash();
  window.addEventListener("hashchange", settleHash);

  // The sliders of Figure 2 redraw it as they move.
  var modelEl = document.querySelector('.viz[data-chart="model"]');
  var controls = document.getElementById("model-controls");
  if (modelEl && controls) {
    controls.addEventListener("input", function () { draw(modelEl); });
    var reset = document.getElementById("m-reset");
    if (reset) reset.addEventListener("click", function () {
      Array.prototype.forEach.call(controls.querySelectorAll('input[type="range"]'), function (inp) { inp.value = inp.defaultValue; });
      draw(modelEl);
    });
  }

  var pending = null;
  function redraw() {
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(function () {
      nodes.forEach(function (el) { if (String(el.clientWidth) !== el.dataset.w) draw(el); });
    });
  }
  window.addEventListener("resize", redraw);
  // Print at a fixed width so the charts fit the page whatever the window was.
  window.addEventListener("beforeprint", function () { nodes.forEach(function (el) { el.style.width = "640px"; draw(el); }); });
  window.addEventListener("afterprint", function () { nodes.forEach(function (el) { el.style.width = ""; draw(el); }); });
})();
