/* FR-030, D-158 (proposed): the Home tour. One step at a time: the part of Home it talks about is lit, the rest is dimmed,
   and a card says what it is for. "Skip", Escape or the last "Got it" end it; nothing is stored. */
(function () {
  var tour = document.querySelector("[data-tour]");
  if (!tour) return;
  var steps = [].slice.call(tour.querySelectorAll("[data-tour-step]")).filter(function (s) {
    return document.querySelector(s.dataset.target);
  });
  if (!steps.length) return;
  var spot = tour.querySelector("[data-tour-spot]"), card = tour.querySelector(".tour-card");
  var next = tour.querySelector("[data-tour-next]"), back = tour.querySelector("[data-tour-back]");
  var at = 0, target = null, opener = document.activeElement;
  var still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  function frame() {
    var scr = document.querySelector(".scr") || document.body;
    return scr.getBoundingClientRect();
  }
  function place() {
    if (!target) return;
    var r = target.getBoundingClientRect(), f = frame(), pad = 6;
    var left = Math.max(r.left - pad, f.left + 4), right = Math.min(r.right + pad, f.right - 4);
    spot.style.top = (r.top - pad) + "px";
    spot.style.left = left + "px";
    spot.style.width = (right - left) + "px";
    spot.style.height = (r.height + pad * 2) + "px";
    var w = Math.min(f.width - 32, 400);
    card.style.width = w + "px";
    card.style.left = (f.left + (f.width - w) / 2) + "px";
    var h = card.offsetHeight, below = r.bottom + pad + 12, above = r.top - pad - 12 - h;
    var room = window.innerHeight;
    card.style.top = (below + h <= room - 8 ? below : Math.max(8, above)) + "px";
  }
  function show(i) {
    at = i;
    var s = steps[i];
    target = document.querySelector(s.dataset.target);
    tour.querySelector("[data-tour-count]").textContent = s.dataset.count;
    tour.querySelector("[data-tour-title]").textContent = s.querySelector("b").textContent;
    tour.querySelector("[data-tour-text]").textContent = s.querySelector("span").textContent;
    tour.querySelector("[data-tour-how]").replaceChildren(s.querySelector(".guide-steps").cloneNode(true));
    back.hidden = i === 0;
    next.textContent = i === steps.length - 1 ? next.dataset.done : next.dataset.next;
    var inBar = target.closest("[data-tabbar]");
    /* at the top, so that the card fits under it on a short screen too */
    if (!inBar) target.scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
    place();
    setTimeout(place, still ? 0 : 380);
    next.focus({ preventScroll: true });
  }
  function end() {
    tour.hidden = true;
    document.documentElement.classList.remove("touring");
    removeEventListener("resize", soon);
    removeEventListener("scroll", soon, true);
    if (opener && opener.focus) opener.focus({ preventScroll: true });
  }
  next.addEventListener("click", function () { at < steps.length - 1 ? show(at + 1) : end(); });
  back.addEventListener("click", function () { if (at > 0) show(at - 1); });
  tour.querySelector("[data-tour-skip]").addEventListener("click", end);
  tour.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.preventDefault(); end(); }
    if (e.key === "Tab") {   /* keep the keyboard inside the card */
      var b = [].slice.call(card.querySelectorAll("button:not([hidden])"));
      var i = b.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); b[b.length - 1].focus(); }
      else if (!e.shiftKey && i === b.length - 1) { e.preventDefault(); b[0].focus(); }
    }
  });
  var queued = false;
  function soon() { if (!queued) { queued = true; requestAnimationFrame(function () { queued = false; place(); }); } }
  /* Start once the screen has settled: lit over a page still sliding in, the tour lagged right after onboarding */
  function start() {
    addEventListener("resize", soon);
    addEventListener("scroll", soon, true);
    tour.hidden = false;
    document.documentElement.classList.add("touring");
    show(0);
  }
  var moving = document.getAnimations ? document.getAnimations().filter(function (a) {   /* the heartbeat loops for ever: not waited for */
    return a.effect && isFinite(a.effect.getComputedTiming().endTime);
  }).map(function (a) { return a.finished.catch(function () {}); }) : [];
  Promise.race([Promise.all(moving), new Promise(function (r) { setTimeout(r, 1200); })]).then(function () { requestAnimationFrame(start); });
})();
