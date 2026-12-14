// Charts for the brief. No libraries: each chart is drawn as SVG from the numbers embedded in the
// page (the same numbers as data/data.json and the table under each chart).
// Two families: charts read along the x axis (lines, stacked columns), which share a crosshair and
// one tooltip for every series, and charts read row by row (bars, segmented bars), where each row
// is its own hover and keyboard target.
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
  function bnShort(v) { return (v < 0 ? "−$" : "$") + num(Math.abs(v), Math.abs(v) < 10 ? 1 : 0) + " bn"; }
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

  // ---- Charts read along the x axis ----
  // cfg: { kind: "line" | "cols", x: [labels], series: [{name, key, values}], yTitle, fmt, tickEvery,
  //        notes: [{i, s, below}], area, totalName, label }
  function xChart(root, cfg) {
    root.textContent = "";
    // A straight-line (least squares) trend through the first series, drawn dashed when asked for.
    var trend = null;
    if (cfg.trend) {
      var tv = cfg.series[0].values, tn = tv.length, mx = (tn - 1) / 2, my = 0, sxy = 0, sxx = 0;
      tv.forEach(function (v) { my += v / tn; });
      tv.forEach(function (v, i) { sxy += (i - mx) * (v - my); sxx += (i - mx) * (i - mx); });
      var slope = sxy / sxx;
      trend = tv.map(function (v, i) { return my + slope * (i - mx); });
    }
    var legendItems = cfg.series.map(function (s) { return { name: s.name, key: s.key, shape: cfg.kind === "line" ? "line" : "" }; });
    if (trend) legendItems.push({ name: cfg.trend, key: "v-ink2", shape: "dash" });
    if (legendItems.length > 1) legend(root, legendItems);
    var W = Math.max(280, root.clientWidth);
    var narrow = W < 520;
    var Ht = narrow ? 250 : 320;
    var n = cfg.x.length;
    var lo = 0, hi = 0;
    for (var i = 0; i < n; i++) {
      var pos = 0, neg = 0;
      cfg.series.forEach(function (s) {
        var v = s.values[i];
        if (cfg.kind === "cols") { if (v >= 0) pos += v; else neg += v; }
        else { pos = Math.max(pos, v); neg = Math.min(neg, v); }
      });
      hi = Math.max(hi, pos); lo = Math.min(lo, neg);
    }
    var nm = niceMax(hi * 1.04);
    var yMax = nm.max, step = nm.step;
    var yMin = lo < 0 ? -Math.ceil(-lo / step) * step : 0;
    var tickLabels = [];
    for (var tv = yMin; tv <= yMax + 1e-9; tv += step) tickLabels.push(tv);
    var m = { l: 12 + Math.max.apply(null, tickLabels.map(function (v) { return textWidth(num(v), 12); })), r: 14, t: 26, b: 26 };
    var pw = W - m.l - m.r, ph = Ht - m.t - m.b;
    var band = pw / n;
    function X(i) { return cfg.kind === "cols" ? m.l + band * (i + 0.5) : m.l + (n === 1 ? pw / 2 : pw * i / (n - 1)); }
    function Y(v) { return m.t + ph * (1 - (v - yMin) / (yMax - yMin)); }

    var svg = S("svg", { viewBox: "0 0 " + W + " " + Ht, role: "img", tabindex: 0, "aria-label": cfg.label + " Use the left and right arrow keys to read the values; the table under the chart lists them all." }, root);
    T(svg, 0, 11, cfg.yTitle, null, "start");
    tickLabels.forEach(function (v) {
      S("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), "class": v === 0 ? "v-axis" : "v-grid" }, svg);
      T(svg, m.l - 7, Y(v) + 4, num(v), null, "end");
    });
    var every = cfg.tickEvery || 10;
    for (i = 0; i < n; i++) {
      var yr = +cfg.x[i];
      var show = narrow ? yr % (every * 2) === 0 : yr % every === 0;
      if (show) T(svg, X(i), Ht - 7, String(cfg.x[i]), null, "middle");
    }
    var bandRect = S("rect", { "class": "v-band", y: m.t, height: ph, width: Math.max(band, 6), x: 0 }, svg);

    if (cfg.kind === "line") {
      cfg.series.forEach(function (s) {
        var d = "";
        for (var i = 0; i < n; i++) d += (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(s.values[i]).toFixed(1);
        if (cfg.area) S("path", { d: d + "L" + X(n - 1).toFixed(1) + " " + Y(0) + "L" + X(0).toFixed(1) + " " + Y(0) + "Z", fill: col(s.key), opacity: 0.1 }, svg);
        if (trend) S("line", { x1: X(0), y1: Y(trend[0]), x2: X(n - 1), y2: Y(trend[n - 1]), "class": "v-trend" }, svg);
        S("path", { d: d, "class": "v-line", stroke: col(s.key) }, svg);
        S("circle", { cx: X(n - 1), cy: Y(s.values[n - 1]), r: 4.5, fill: col(s.key), "class": "v-dot" }, svg);
      });
    } else {
      var bw = Math.max(3, Math.min(24, band * 0.74));
      for (i = 0; i < n; i++) {
        var acc = 0;
        var last = cfg.series.length - 1;
        while (last > 0 && cfg.series[last].values[i] <= 0) last--;
        cfg.series.forEach(function (s, si) {
          var v = s.values[i];
          if (v <= 0) return;
          var y1 = Y(acc + v), y0 = Y(acc);
          var h = Math.max(0.5, y0 - y1 - (si === last ? 0 : 0) - 1.5);
          var x0 = X(i) - bw / 2;
          if (si === last) {
            var r = Math.min(4, bw / 2, h);
            S("path", { d: "M" + x0 + " " + (y1 + h) + "V" + (y1 + r) + "Q" + x0 + " " + y1 + " " + (x0 + r) + " " + y1 + "H" + (x0 + bw - r) + "Q" + (x0 + bw) + " " + y1 + " " + (x0 + bw) + " " + (y1 + r) + "V" + (y1 + h) + "Z", fill: col(s.key) }, svg);
          } else {
            S("rect", { x: x0, y: y1, width: bw, height: h, fill: col(s.key) }, svg);
          }
          acc += v;
        });
      }
    }

    // Numbered markers; the list under the chart says what each one is.
    (cfg.notes || []).forEach(function (nt, k) {
      var s = cfg.series[nt.s || 0];
      var total = 0;
      if (cfg.kind === "cols") cfg.series.forEach(function (q) { total += Math.max(0, q.values[nt.i]); }); else total = s.values[nt.i];
      var px = X(nt.i), py = Y(total);
      var dy = nt.below ? 22 : -22;
      var g = S("g", { "class": "v-note" }, svg);
      S("line", { x1: px, x2: px, y1: py + (nt.below ? 6 : -6), y2: py + dy + (nt.below ? -9 : 9) }, g);
      S("circle", { cx: px, cy: py + dy, r: 9 }, g);
      T(g, px, py + dy + 4, String(k + 1));
      if (cfg.kind === "line") S("circle", { cx: px, cy: py, r: 4, fill: col(s.key), "class": "v-dot" }, svg);
    });

    var cross = S("line", { "class": "v-cross", y1: m.t, y2: m.t + ph, x1: 0, x2: 0, visibility: "hidden" }, svg);
    var dots = cfg.kind === "line" ? cfg.series.map(function (s) { return S("circle", { r: 4.5, fill: col(s.key), "class": "v-dot", visibility: "hidden" }, svg); }) : [];
    var tip = makeTip(root);
    var cur = -1;
    function showAt(i) {
      cur = i;
      var rows = cfg.series.map(function (s) { return { key: s.key, name: s.name, value: cfg.fmt(s.values[i]) }; });
      if (trend) rows.push({ key: "v-ink2", name: "Linear trend", value: cfg.fmt(trend[i]) });
      if (cfg.kind === "cols") {
        rows.reverse();
        var tot = 0; cfg.series.forEach(function (s) { tot += s.values[i]; });
        rows.push({ name: cfg.totalName || "Total", value: cfg.fmt(tot), total: true });
        bandRect.setAttribute("x", X(i) - Math.max(band, 6) / 2);
        bandRect.setAttribute("class", "v-band on");
      } else {
        cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
        dots.forEach(function (d, k) { d.setAttribute("cx", X(i)); d.setAttribute("cy", Y(cfg.series[k].values[i])); d.setAttribute("visibility", "visible"); });
      }
      var ox = svg.getBoundingClientRect().left - root.getBoundingClientRect().left;
      var oy = svg.getBoundingClientRect().top - root.getBoundingClientRect().top;
      tip.show((cfg.xPrefix || "") + cfg.x[i], rows, null, ox + X(i), oy + m.t + 4, false);
    }
    function hide() {
      cur = -1; tip.hide();
      cross.setAttribute("visibility", "hidden");
      dots.forEach(function (d) { d.setAttribute("visibility", "hidden"); });
      bandRect.setAttribute("class", "v-band");
    }
    function fromEvent(e) {
      var r = svg.getBoundingClientRect();
      var px = (e.clientX - r.left) * (W / r.width);
      var i = cfg.kind === "cols" ? Math.floor((px - m.l) / band) : Math.round((px - m.l) / pw * (n - 1));
      return Math.max(0, Math.min(n - 1, i));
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
    document.addEventListener("pointerdown", function (e) { if (!root.contains(e.target)) hide(); });
  }

  // ---- Charts read row by row ----
  // cfg: { rows: [{label, sub, value, ref, parts: [{name, key, value}], tip: [...] }], fmt, max, key,
  //        refName, legend: [...], axisTitle, label, share }
  function rowChart(root, cfg) {
    root.textContent = "";
    if (cfg.legend) legend(root, cfg.legend);
    var W = Math.max(280, root.clientWidth);
    var stacked = W < 540;
    var seg = !!cfg.rows[0].parts;
    var labelW = stacked ? 0 : Math.min(W * 0.42, 14 + Math.max.apply(null, cfg.rows.map(function (r) {
      return Math.max(textWidth(r.label, 12.5), r.sub ? textWidth(r.sub, 12) : 0);
    })));
    var valW = seg ? 0 : 10 + Math.max.apply(null, cfg.rows.map(function (r) { return textWidth(cfg.fmt(r.value), 12, 600); }));
    var bh = seg ? 26 : 16;
    var anySub = cfg.rows.some(function (r) { return !!r.sub; });
    var rowH = stacked ? bh + (anySub ? 40 : 24) + 12 : Math.max(bh + 14, anySub ? 44 : 0);
    var top = 4;
    var Ht = top + rowH * cfg.rows.length + 2;
    var hasRef = cfg.rows.some(function (r) { return r.ref !== undefined && r.ref !== null; });
    var x0 = labelW, pw = W - labelW - valW - (hasRef ? 10 : 2);
    var max = cfg.max || Math.max.apply(null, cfg.rows.map(function (r) { return Math.max(r.value || 0, r.ref || 0); }));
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
        T(g, 0, y + 13, r.label, "v-label", "start");
        if (r.sub) T(g, 0, y + 29, r.sub, null, "start");
        by = y + (r.sub ? 38 : 21);
      } else {
        by = y + (rowH - bh) / 2;
        if (r.sub) { T(g, labelW - 12, y + rowH / 2 - 3, r.label, "v-label", "end"); T(g, labelW - 12, y + rowH / 2 + 13, r.sub, null, "end"); }
        else T(g, labelW - 12, y + rowH / 2 + 4, r.label, "v-label", "end");
      }
      var aria = r.label + (r.sub ? ", " + r.sub : "") + ": ";
      if (seg) {
        var total = 0; r.parts.forEach(function (p) { total += p.value; });
        var cx = x0, shown = r.parts.filter(function (p) { return p.value / total >= 0.002; });
        shown.forEach(function (p, pi) {
          var w = pw * p.value / total;
          var gap = pi === shown.length - 1 ? 0 : 2;
          var rect = S("rect", { x: cx, y: by, width: Math.max(0.5, w - gap), height: bh, rx: 4, fill: col(p.key), "class": "v-seg" }, g);
          var lab = Math.round(p.value / total * 100) + "%";
          if (w - gap > textWidth(lab, 11.5, 600) + 12) T(g, cx + 6, by + bh / 2 + 4, lab, "v-in" + (p.key === "s4" ? " dark" : ""), "start");
          cx += w;
          void rect;
        });
        aria += r.parts.map(function (p) { return p.name + " " + Math.round(p.value / total * 100) + " percent"; }).join(", ");
      } else {
        var w = Math.max(1, pw * r.value / max);
        var rr = Math.min(4, w);
        S("line", { x1: x0, x2: x0, y1: by - 3, y2: by + bh + 3, "class": "v-axis" }, g);
        S("path", { d: "M" + x0 + " " + by + "H" + (x0 + w - rr) + "Q" + (x0 + w) + " " + by + " " + (x0 + w) + " " + (by + rr) + "V" + (by + bh - rr) + "Q" + (x0 + w) + " " + (by + bh) + " " + (x0 + w - rr) + " " + (by + bh) + "H" + x0 + "Z", fill: col(r.key || cfg.key || "s1"), "class": "v-bar" }, g);
        var endX = x0 + w;
        if (r.ref !== undefined && r.ref !== null) {
          var rx = x0 + pw * r.ref / max;
          S("line", { x1: rx, x2: rx, y1: by - 4, y2: by + bh + 4, "class": "v-ref" }, g);
          endX = Math.max(endX, rx);
        }
        // With a comparison marker on the row, values line up in a column at the right edge,
        // so a number is never read as belonging to the marker.
        if (hasRef) T(g, W, by + bh / 2 + 4, cfg.fmt(r.value), "v-strong", "end");
        else T(g, endX + 7, by + bh / 2 + 4, cfg.fmt(r.value), "v-strong", "start");
        aria += cfg.fmt(r.value) + (r.aria ? ". " + r.aria : "");
      }
      S("rect", { "class": "v-hit", x: 0, y: y + 1, width: W, height: rowH - 2, rx: 6 }, g);
      g.setAttribute("aria-label", aria);
      function show(e) {
        hideAll(); g.classList.add("on");
        var rb = root.getBoundingClientRect(), sb = svg.getBoundingClientRect();
        var px = e && e.clientX !== undefined ? e.clientX - rb.left : (sb.left - rb.left) + (x0 + pw / 2) * (sb.width / W);
        var py = (sb.top - rb.top) + (by) * (sb.height / Ht);
        var rows;
        if (seg) {
          var total = 0; r.parts.forEach(function (p) { total += p.value; });
          rows = r.parts.map(function (p) { return { key: p.key, name: p.name, value: Math.round(p.value / total * 100) + "%  ·  " + cfg.fmt(p.value) }; });
          rows.push({ name: "Total", value: cfg.fmt(total), total: true });
        } else rows = r.tip;
        tip.show(r.label + (seg && r.sub ? " · " + r.sub.split(" · ")[0] : ""), rows, r.note || null, px, py, false);
      }
      g.addEventListener("pointermove", show);
      g.addEventListener("pointerdown", show);
      g.addEventListener("focus", function () { show(null); });
      g.addEventListener("blur", hideAll);
    });
    svg.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") hideAll(); });
    document.addEventListener("pointerdown", function (e) { if (!root.contains(e.target)) hideAll(); });
  }

  // ---- The nine charts ----
  function years(obj, a, b) { var out = []; for (var y = a; y <= b; y++) out.push(String(y)); return out; }
  var Y_FA = years(D.obl, 1946, 2025), Y_21 = years(D.cat, 2001, 2025), Y_FDI = years(D.fdi_out, 1970, 2025);
  function pick(obj, ys, f) { return ys.map(function (y) { return f(obj[y]); }); }
  var REG_KEYS = { "Europe and Eurasia": "s1", "East Asia and Oceania": "s2", "South and Central Asia": "s3", "Middle East and North Africa": "s4", "Sub-Saharan Africa": "s5", "Western Hemisphere": "s6", "World": "s0" };
  var REG_ORDER = ["Europe and Eurasia", "East Asia and Oceania", "South and Central Asia", "Middle East and North Africa", "Sub-Saharan Africa", "Western Hemisphere", "World"];
  function regName(n) { return n === "World" ? "Worldwide, not tied to one country" : n; }
  function pct(a, b) { var c = (a / b - 1) * 100; return (c < 0 ? "−" : "+") + Math.abs(Math.round(c)) + "%"; }

  var charts = {
    "fa-trend": function (el) {
      xChart(el, {
        kind: "line", area: true, x: Y_FA, tickEvery: 10, xPrefix: "Fiscal year ", trend: "Linear trend, 1946–2025",
        label: "Line chart of US foreign aid committed each year, 1946 to 2025, adjusted for inflation, with a dashed straight-line trend.",
        yTitle: "US$ billion, adjusted for inflation (2025 dollars)",
        series: [{ name: "Aid committed", key: "s1", values: pick(D.obl, Y_FA, function (v) { return v[1] / 1000; }) }],
        fmt: bn,
        notes: [{ i: 1949 - 1946 }, { i: 1972 - 1946 }, { i: 1979 - 1946 }, { i: 1997 - 1946, below: true }, { i: 2010 - 1946 }, { i: 2023 - 1946 }, { i: 2025 - 1946, below: true }]
      });
    },
    "fdi-flows": function (el) {
      xChart(el, {
        kind: "line", x: Y_FDI, tickEvery: 10,
        label: "Line chart of money invested each year, 1970 to 2025, by US companies in businesses abroad and by foreign companies in US businesses, not adjusted for inflation.",
        yTitle: "US$ billion, not adjusted for inflation",
        series: [
          { name: "Money US companies invest in businesses abroad", key: "s1", values: pick(D.fdi_out, Y_FDI, function (v) { return v; }) },
          { name: "Money foreign companies invest in US businesses", key: "s2", values: pick(D.fdi_in, Y_FDI, function (v) { return v; }) }
        ],
        fmt: bn,
        notes: [{ i: 2007 - 1970, s: 0 }, { i: 2015 - 1970, s: 1 }, { i: 2018 - 1970, s: 0, below: true }]
      });
    },
    "fa-categories": function (el) {
      function c(idx) { return pick(D.cat, Y_21, function (v) { var t = 0; idx.forEach(function (i) { t += v[i]; }); return t / 1000; }); }
      xChart(el, {
        kind: "cols", x: Y_21, tickEvery: 5, xPrefix: "Fiscal year ",
        label: "Stacked column chart of US foreign aid committed each year by purpose, 2001 to 2025, adjusted for inflation.",
        yTitle: "US$ billion, adjusted for inflation (2025 dollars)",
        series: [
          { name: "Peace and security", key: "s1", values: c([0]) },
          { name: "Health", key: "s2", values: c([2]) },
          { name: "Humanitarian assistance", key: "s3", values: c([6]) },
          { name: "Economic development", key: "s4", values: c([4]) },
          { name: "Democracy, rights and governance", key: "s5", values: c([1]) },
          { name: "Education, environment, program support and other", key: "s6", values: c([3, 5, 7, 8]) }
        ],
        fmt: bn
      });
    },
    "fa-agencies": function (el) {
      function a(f) { return pick(D.ag, Y_21, function (v) { return f(v) / 1000; }); }
      xChart(el, {
        kind: "cols", x: Y_21, tickEvery: 5, xPrefix: "Fiscal year ",
        label: "Stacked column chart of US foreign aid committed each year by the agency that ran the program, 2001 to 2025.",
        yTitle: "US$ billion, adjusted for inflation (2025 dollars)",
        series: [
          { name: "USAID", key: "s1", values: a(function (v) { return v[0]; }) },
          { name: "State Department", key: "s2", values: a(function (v) { return v[2]; }) },
          { name: "Defense Department, including the Army", key: "s3", values: a(function (v) { return v[1] + v[7]; }) },
          { name: "All other agencies", key: "s0", values: a(function (v) { return v[8] - v[0] - v[2] - v[1] - v[7]; }) }
        ],
        fmt: bn
      });
    },
    "fdi-industry": function (el) {
      rowChart(el, {
        label: "Bar chart of what US companies owned abroad at the end of 2025, by industry of the business owned.",
        key: "s1", fmt: function (v) { return "$" + num(v) + " bn"; },
        rows: D.usdia_industry.map(function (r) {
          var share = (r[1] / D.usdia_total * 100).toFixed(1) + "%";
          var hc = /^Holding companies/.test(r[0]);
          return { label: hc ? "Holding companies" : r[0], sub: hc ? "firms that exist only to own other firms" : undefined, value: Math.round(r[1] / 1000), aria: share + " of the total", tip: [{ key: "s1", name: "Owned, end of 2025", value: "$" + num(r[1] / 1000, 1) + " bn" }, { name: "Share of the total", value: share }] };
        })
      });
    },
    "fa-regions": function (el) {
      rowChart(el, {
        label: "Segmented bars showing where US foreign aid went, by region, in seven periods, 1946 to 2025.",
        fmt: bnShort,
        legend: REG_ORDER.map(function (n) { return { name: regName(n), key: REG_KEYS[n] }; }),
        rows: D.eras.map(function (e) {
          return { label: e.label, sub: e.name + " · $" + num(e.total / 1000) + " bn", parts: REG_ORDER.map(function (n) { return { name: regName(n), key: REG_KEYS[n], value: e.reg[n] / 1000 }; }) };
        })
      });
    },
    "fa-recent": function (el) {
      rowChart(el, {
        label: "Bar chart of the ten countries that received the most US foreign aid committed in 2025, with a marker for 2024.",
        key: "s1", fmt: bn,
        legend: [{ name: "Fiscal year 2025", key: "s1" }, { name: "Fiscal year 2024", key: "v-ink", shape: "tick" }],
        rows: D.recent.map(function (r) {
          return { label: r[0], value: r[2] / 1000, ref: r[1] / 1000, aria: "Fiscal year 2024: " + bn(r[1] / 1000), tip: [{ key: "s1", name: "Fiscal year 2025", value: bn(r[2] / 1000) }, { name: "Fiscal year 2024", value: bn(r[1] / 1000) }, { name: "Change", value: pct(r[2], r[1]), total: true }] };
        })
      });
    },
    "fdi-hosts": function (el) {
      rowChart(el, {
        label: "Bar chart of the twelve countries where US companies owned the most at the end of 2025.",
        key: "s1", fmt: function (v) { return "$" + num(v) + " bn"; },
        rows: D.usdia_hosts.map(function (r) {
          var share = (r[1] / D.usdia_total * 100).toFixed(1) + "%";
          return { label: r[0], value: Math.round(r[1] / 1000), aria: share + " of the total", tip: [{ key: "s1", name: "Owned, end of 2025", value: "$" + num(r[1] / 1000, 1) + " bn" }, { name: "Share of the total", value: share }] };
        })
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
