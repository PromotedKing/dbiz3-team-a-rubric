/* FR-030, D-188 (proposed): the app tour. Each step lights one part of the mother's own screen and, on the other tabs, the
   tab that leads there; a step on another tab opens that tab. "Skip" or Escape goes to the last card. Nothing is stored. */
(function () {
  var tour = document.querySelector("[data-tour]");
  if (!tour) return;
  var $ = function (name) { return tour.querySelector("[data-tour-" + name + "]"); };
  var steps = [].slice.call(tour.querySelectorAll("[data-tour-step]")), LAST = steps.length, first = +tour.dataset.start - 1;
  var here = first < LAST ? steps[first].dataset.tab : "home";
  var dim = $("dim"), spot = $("spot"), card = $("card"), end = $("end"), next = $("next"), back = $("back");
  var at = first, target = null, tab = null, box = card;
  var still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  history.replaceState(history.state, "", location.pathname);   /* a refresh or "back" does not start it again */

  function address(i) { return tour.dataset.home + (i < LAST ? steps[i].dataset.path : "home") + "?tour=" + (i + 1); }
  function rounded(r, k) {   /* a rounded rectangle, cut out of the dimmed layer */
    var a = "a" + k + " " + k + " 0 0 1 ", w = r.w - 2 * k, h = r.h - 2 * k;
    return "M" + (r.x + k) + " " + r.y + "h" + w + a + k + " " + k + "v" + h + a + -k + " " + k + "h" + -w + a + -k + " " + -k + "v" + -h + a + k + " " + -k + "z";
  }
  function place() {
    if (at >= LAST) { dim.style.clipPath = ""; var s = frame(); end.style.left = s.left + "px"; end.style.width = s.width + "px"; return; }
    var f = frame(), pad = 6, gap = 10, H = innerHeight, holes = "", t = (tab || target).getBoundingClientRect();
    var floor = tab ? t.top - 4 : H - 8;                          /* the card never covers the lit tab */
    if (tab) holes += rounded({ x: Math.max(f.left, t.left) + 1, y: t.top + 4, w: Math.min(t.width, f.width) - 2, h: Math.min(t.height, 64) - 8 }, 14);
    var width = Math.min(f.width - 32, 400), h = card.offsetHeight, y;
    card.style.width = width + "px";
    card.style.left = f.left + (f.width - width) / 2 + "px";
    h = card.offsetHeight;
    if (target !== tab) {
      var r = target.getBoundingClientRect(), x = Math.max(r.left - pad, f.left + 4), top = r.top - pad, tall = r.height + 2 * pad;
      var above = top - gap - h >= 8 && top + tall + gap + h > floor;
      if (!above) tall = Math.max(60, Math.min(tall, floor - h - gap - top));   /* a long part is lit from its top */
      var hole = { x: x, y: top, w: Math.min(r.right + pad, f.right - 4) - x, h: tall };
      holes += rounded(hole, Math.min(26, tall / 2));
      spot.style.cssText = "left:" + hole.x + "px;top:" + top + "px;width:" + hole.w + "px;height:" + tall + "px";
      y = above ? top - gap - h : top + tall + gap;
      card.dataset.side = above ? "above" : "below";
    } else { y = floor - gap - h; card.dataset.side = "above"; }
    spot.hidden = target === tab;
    card.style.top = Math.max(8, Math.min(y, floor - h)) + "px";
    dim.style.clipPath = 'path(evenodd,"M0 0H' + innerWidth + "V" + H + 'H0z' + holes + '")';
  }
  function frame() { return (document.querySelector(".scr") || document.body).getBoundingClientRect(); }
  function fresh(e) { e.classList.remove("fresh"); void e.offsetWidth; e.classList.add("fresh"); }
  function show(i) {
    if (i < LAST ? steps[i].dataset.tab !== here : here !== "home") { location.replace(address(i)); return; }
    at = i;
    card.hidden = spot.hidden = i >= LAST;
    end.hidden = i < LAST;
    if (i >= LAST) {
      box = end; place(); fresh(end); end.focus({ preventScroll: true });
      return;
    }
    var s = steps[i], part = function (tag) { var e = s.querySelector(tag); return e ? e.textContent : ""; };
    box = card;
    tab = here === "home" ? null : document.querySelector('[data-tabbar] [data-tab="' + here + '"]');
    target = document.querySelector(s.dataset.target) || tab;
    if (!target) { show(i + 1); return; }
    $("when").textContent = part("i"); $("title").textContent = part("b"); $("text").textContent = part("span");
    $("urgent").textContent = part("em"); $("urgent").hidden = !part("em");
    $("count").setAttribute("aria-label", s.dataset.count);
    [].forEach.call($("count").children, function (d, k) { d.className = k === i ? "on" : ""; });
    back.hidden = i === 0;
    next.textContent = i === LAST - 1 ? next.dataset.done : next.dataset.next;
    if (target !== tab) target.scrollIntoView({ block: "start", behavior: "instant" });
    place(); fresh(card); fresh(spot);
    card.focus({ preventScroll: true });
    /* the next tab is fetched while she reads, so it opens at once */
    var then = i + 1 < LAST ? steps[i + 1].dataset.tab : "home";
    if (then !== here && HTMLScriptElement.supports && HTMLScriptElement.supports("speculationrules")) {
      var rules = document.createElement("script");
      rules.type = "speculationrules";
      rules.textContent = JSON.stringify({ prefetch: [{ urls: [address(i + 1)], eagerness: "immediate" }] });
      document.head.append(rules);
    }
  }
  function close() {
    tour.remove();   /* the notice pop-up, held back until now, plays */
    document.documentElement.classList.remove("touring");
    document.dispatchEvent(new Event("mb360-tour-end"));
    removeEventListener("resize", soon);
    removeEventListener("scroll", soon, true);
    var body = document.querySelector(".scr .body");
    if (body) body.scrollTo({ top: 0, behavior: still ? "auto" : "smooth" });
  }
  next.addEventListener("click", function () { show(at + 1); });
  back.addEventListener("click", function () { show(at - 1); });
  $("skip").addEventListener("click", function () { show(LAST); });
  $("close").addEventListener("click", close);
  tour.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.preventDefault(); at < LAST ? show(LAST) : close(); }
    if (e.key === "Tab") {   /* keep the keyboard inside the card */
      var b = [].slice.call(box.querySelectorAll("button:not([hidden])")), i = b.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); b[b.length - 1].focus(); }
      else if (!e.shiftKey && i === b.length - 1) { e.preventDefault(); b[0].focus(); }
    }
  });
  var queued = false;
  function soon() { if (!queued) { queued = true; requestAnimationFrame(function () { queued = false; place(); }); } }
  function open() {
    addEventListener("resize", soon);
    addEventListener("scroll", soon, true);
    tour.hidden = false;
    document.documentElement.classList.add("touring");
    show(first);
  }
  if (first > 0) { card.hidden = spot.hidden = true; tour.hidden = false; }   /* between two tabs the screen stays dimmed */
  /* Start once the screen has settled: lit over a page still sliding in, the tour lagged right after onboarding */
  var moving = document.getAnimations ? document.getAnimations().filter(function (a) {   /* the heartbeat loops for ever: not waited for */
    return a.effect && isFinite(a.effect.getComputedTiming().endTime);
  }).map(function (a) { return a.finished.catch(function () {}); }) : [];
  Promise.race([Promise.all(moving), new Promise(function (r) { setTimeout(r, first > 0 ? 350 : 1200); })]).then(function () { requestAnimationFrame(open); });
})();
