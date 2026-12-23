/* S-104 onboarding guide (D-186 proposed): turns the pages in place and moves the picture between them. Without it the links load each page. */
(function () {
  const root = document.querySelector("[data-guide]");
  if (!root) return;
  const $ = (s) => root.querySelector(s), clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const still = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const scene = $(".guide-scene"), copy = $(".guide-copy"), secs = [...copy.children], last = secs.length - 1;
  const next = $("[data-guide-next]"), back = $("[data-guide-back]"), dots = $("[data-dots]");
  const baby = $("[data-baby]"), letter = $("[data-letter]"), reply = $("[data-reply]"), week = $("[data-week]"), ticks = [...$("[data-ticks]").children];

  /* A part with no place on a page shrinks away near its closest place */
  const items = [...scene.querySelectorAll("[data-pose]")].map((el, n) => {
    const list = JSON.parse(el.dataset.pose), key = [week, $("[data-hello]")].findIndex((t) => t && el.contains(t));
    const full = list.map((a, i) => {
      if (a) return [a[0], a[1], a[2], a[3] || 0, a[4] ?? 1];
      const near = list.map((_, j) => j).filter((j) => list[j]).sort((x, y) => Math.abs(x - i) - Math.abs(y - i))[0], b = list[near];
      return [b[0] + (near - i) * 46, b[1] + 26, b[2] * 0.35, (b[3] || 0) + 24, 0];
    });
    return { el, full, hard: 90 + (n % 8) * 6, half: [-54, 66][key] || 0, now: null, speed: [0, 0, 0, 0, 0] };
  });
  const at = (full, p) => {
    const q = clamp(p, 0, last), i = Math.min(last - 1, Math.floor(q));
    return full[i].map((a, j) => a + (full[i + 1][j] - a) * (q - i) - (j ? 0 : (p - q) * 90));
  };
  let grow = 1;                                   // the words in the picture never go under 14px on a short phone
  function put(o) {
    const [x, y, s, r] = o.now, op = clamp(o.now[4], 0, 1), k = o.half ? grow : 1;
    o.el.setAttribute("transform", `translate(${(x + o.half * (k - 1)).toFixed(2)} ${y.toFixed(2)}) rotate(${r.toFixed(2)}) scale(${(s * k).toFixed(4)} ${(Math.abs(s) * k).toFixed(4)})`);
    o.el.style.opacity = op;
    o.el.style.display = op < 0.02 ? "none" : "";
  }

  let page = +root.dataset.p, p = page, vp = 0, drag = null, clock = 0, shown = -1;
  const snap = () => { p = page; items.forEach((o) => { o.now = at(o.full, p); put(o); }); paint(); };

  /* The parts that tell a small story: her weeks go by and the baby grows; her letter reaches the nurse and the answer comes back */
  const wave = (x) => 0.5 - 0.5 * Math.cos(clamp(x, 0, 1) * Math.PI);
  function fly(el, u, home) {
    const t = home ? 1 - wave(u) : wave(u), m = 1 - t, s = u > 0 && u < 1 ? Math.min(1, u * 7, (1 - u) * 7) * 1.12 : 0;
    const x = 112 * m ** 3 + 420 * t * m * m + 750 * t * t * m + 278 * t ** 3, y = 168 * (t ** 3 + m ** 3) + 190 * t * m;
    el.style.display = s ? "" : "none";
    el.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${((t - 0.5) * (home ? 20 : 26)).toFixed(1)}) scale(${s.toFixed(3)})`);
  }
  function live() {
    if (p < 0.9) {
      const u = wave((still ? 0.47 : (clock % 11) / 11) / 0.78), w = Math.round(8 + 32 * u);
      if (w !== shown) { shown = w; week.textContent = week.dataset.week.replace("{n}", w); ticks.forEach((e, i) => { e.style.opacity = i < w ? 1 : 0.22; }); }
      baby.setAttribute("transform", `translate(103 110) scale(${(0.62 + 0.5 * u).toFixed(3)}) translate(-103 -110)`);
    }
    if (p > 1.4 && p < 2.6) { const c = still ? 0.22 : (clock % 6.4) / 6.4; fly(letter, c / 0.44); fly(reply, (c - 0.52) / 0.44, true); }
  }
  function paint() {
    secs.forEach((e, i) => {
      const d = i - p;
      e.style.opacity = Math.max(0, 1 - Math.abs(d) * 1.9);
      [...e.children].forEach((c, k) => { c.style.transform = d ? `translateX(${d * (62 + k * 34)}%)` : ""; });
    });
    live();
  }

  function mark() {
    root.dataset.p = page;
    back.hidden = page === 0;
    back.href = location.pathname + "?page=" + page;
    next.href = page === last ? next.dataset.done : location.pathname + "?page=" + (page + 2);
    next.textContent = page === last ? next.dataset.finish : next.dataset.next;
    dots.setAttribute("aria-label", page + 1 + " / " + (last + 1));
    [...dots.children].forEach((e, i) => e.classList.toggle("on", i === page));
    secs.forEach((e, i) => { e.classList.toggle("on", i === page); e.setAttribute("aria-hidden", i !== page); });
    copy.style.height = secs[page].offsetHeight + "px";
  }
  function go(i, quiet) {
    i = clamp(i, 0, last);
    if (i !== page && !quiet) history.pushState(null, "", location.pathname + "?page=" + (i + 1));
    page = i;
    mark();
    if (still) snap();
  }
  [[next, 1], [back, -1]].forEach(([a, step]) => a.addEventListener("click", (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || page + step > last) return;
    e.preventDefault();
    e.stopPropagation();                          // app.js would show its waiting bar for a screen that never loads
    go(page + step);
  }));
  addEventListener("popstate", () => go((+new URLSearchParams(location.search).get("page") || 1) - 1, true));
  addEventListener("keydown", (e) => { if (e.key === "ArrowRight") go(page + 1); if (e.key === "ArrowLeft") go(page - 1); });

  /* The picture follows the finger; past a quarter of the width, or with a quick flick, the page turns */
  root.addEventListener("pointerdown", (e) => { if (e.isPrimary && !e.target.closest("a")) drag = { x: e.clientX, p, t: e.timeStamp, id: e.pointerId }; });
  addEventListener("pointermove", (e) => {
    if (still || !drag || e.pointerId !== drag.id) return;
    p = drag.p + (drag.x - e.clientX) / root.clientWidth;
    if (p < 0) p *= 0.3;
    if (p > last) p = last + (p - last) * 0.3;
    vp = 0;
  });
  function drop(e) {
    if (!drag || e.pointerId !== drag.id) return;
    const d = drag.x - e.clientX, quick = Math.abs(d) > 24 && Math.abs(d) / Math.max(1, e.timeStamp - drag.t) > 0.35, from = Math.round(drag.p);
    drag = null;
    go(e.type === "pointerup" && (quick || Math.abs(d) > root.clientWidth * 0.28) ? from + Math.sign(d) : from);
  }
  addEventListener("pointerup", drop);
  addEventListener("pointercancel", drop);

  let before = 0;
  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min((now - (before || now)) / 1000, 0.04), steps = Math.max(1, Math.ceil(dt / 0.009)), h = dt / steps;
    before = now;
    clock += dt;
    for (let k = 0; k < steps; k++) {
      if (!drag) { vp += ((page - p) * 95 - vp * 17) * h; p += vp * h; }
      items.forEach((o) => {
        const to = at(o.full, p);
        for (let j = 0; j < 5; j++) { o.speed[j] += ((to[j] - o.now[j]) * o.hard - o.speed[j] * 14) * h; o.now[j] += o.speed[j] * h; }
      });
    }
    items.forEach(put);
    paint();
  }

  root.classList.add("live");
  mark();
  const fit = () => {
    copy.style.height = secs[page].offsetHeight + "px";
    grow = Math.max(1, 14.5 / 18 / Math.min(scene.clientWidth / 390, scene.clientHeight / 540));
    if (still) items.forEach(put);
  };
  snap();
  new ResizeObserver(fit).observe(root);
  if (!still) requestAnimationFrame(frame);
})();
