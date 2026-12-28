/* Mother & Baby 360 v1.0.0: what makes the server-rendered pages feel like one mobile app. Every page still works without it. */
(function () {
  var NAV = "mb360-nav";
  function store(k, v) { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) { return null; } }

  /* The screens the mother walked through since the last tab screen, so "←" goes back to the screen she came from.
     A screen already in the list cuts the list back to it (two screens that link to each other never make a loop),
     a form that was sent is taken out (no way back into a sent form), and with no earlier screen "←" uses its own link. */
  var STACK = "mb360-stack", SENT = "mb360-sent";
  function stack(v) {
    if (v !== undefined) return store(STACK, JSON.stringify(v.slice(-30)));
    try { return JSON.parse(store(STACK) || "[]"); } catch (e) { return []; }
  }
  function pathOf(u) { return u.split("?")[0]; }

  /* The same screen again (a form sent back to it, a refresh, a choice that reloads it): no slide, no jump to the top */
  var LAST = "mb360-last", LASTY = "mb360-last-y", SWIPEX = "mb360-swipe-x", REPLY = "mb360-reply";
  var same = store(LAST) === location.pathname;
  (function record() {
    /* A TCI host screen (booking, its appointment list) ends the sub-app's walk: "←" in Mẹ & Bé never leads back into TCI */
    if (location.pathname.indexOf("/m/") !== 0) { stack([]); return; }
    var s = document.querySelector("[data-tabbar]") ? [] : stack();
    if (store(SENT)) { s.pop(); store(SENT, ""); }
    for (var i = 0; i < s.length; i++) if (pathOf(s[i]) === location.pathname) { s = s.slice(0, i); break; }
    s = s.filter(function (u) { return !/\/alert$/.test(pathOf(u)); });      /* D-213: the alert sheet is shown once, "←" never opens it again */
    s.push(location.pathname + (/[?&]tour=/.test(location.search) ? "" : location.search));   /* or "←" to Home would start the tour's last card again */
    stack(s);
  })();

  function backHref() {
    var s = stack();
    while (s.length && pathOf(s[s.length - 1]) === location.pathname) s.pop();
    return s.length ? s[s.length - 1] : null;
  }

  /* D-213 (proposed): "←" goes back in the browser's own history when the screen is there, so the phone's back button after it
     does not lead forward into the screen she just left */
  function goBack(href) {
    var nav = window.navigation, list = nav && nav.entries ? nav.entries() : [], to = new URL(href, location.href).href;
    for (var i = nav && nav.currentEntry ? nav.currentEntry.index - 1 : -1; i >= 0; i--) {
      if (list[i].url === to) { nav.traverseTo(list[i].key); return; }
    }
    location.href = href;
  }

  /* D-142 (proposed): the next screen is fetched while the finger is still down (pointer down comes about a tenth of a
     second before the tap), so the tap does not wait for the server. D-207 (proposed): the tabs are fetched as soon as
     the screen stands. Same pages as the rules in _speculation.html:
     the sub-app and the clinical web, never a notification or the status page of a report (opening it marks the answer read) and never a hand-off to TCI. */
  var asked = {};
  function prefetch(href) {
    if (!href || !window.HTMLScriptElement || !HTMLScriptElement.supports || !HTMLScriptElement.supports("speculationrules")) return;
    var u = new URL(href, location.href);
    if (u.origin !== location.origin || !/^\/(m|staff)\//.test(u.pathname) || /^\/m\/[^/]+\/(notices|reports|cases)\/[^/]+/.test(u.pathname)) return;
    if (u.href === location.href || asked[u.href]) return;
    asked[u.href] = 1;
    var rules = document.createElement("script");
    rules.type = "speculationrules";
    rules.dataset.ahead = "";
    rules.textContent = JSON.stringify({ prefetch: [{ source: "list", urls: [u.href] }] });
    document.head.appendChild(rules);
  }
  document.addEventListener("pointerdown", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || a.closest("[data-no-prefetch], [target], [download]")) return;
    prefetch(a.hasAttribute("data-back") ? backHref() || a.href : a.href);
  }, { capture: true, passive: true });

  /* A slow server shows as a thin bar at the top, never as a screen that does not answer the tap */
  var waitTimer, leavingUntil = 0;
  function waiting(ms) {
    leavingUntil = Date.now() + ms;        /* the next screen is on its way: this one is not loaded again under it */
    clearTimeout(waitTimer);
    waitTimer = setTimeout(function () {
      var scr = document.querySelector(".scr");
      if (!scr || scr.querySelector(".nav-wait")) return;
      var bar = document.createElement("div");
      bar.className = "nav-wait";
      scr.appendChild(bar);
    }, 150);
  }
  window.addEventListener("pageshow", function () {
    clearTimeout(waitTimer);
    leavingUntil = 0;
    document.querySelectorAll(".nav-wait").forEach(function (b) { b.remove(); });
    var scr = document.querySelector(".scr");
    if (scr) { scr.classList.remove("dragging", "settle"); scr.style.transform = ""; }
  });

  /* Screen transitions: back = pop, tab = fade, everything else = push */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a) return;
    store(NAV, a.hasAttribute("data-back") || a.hasAttribute("data-pop") ? "pop" : a.classList.contains("tab") ? "tab" : "push");
    var href = a.getAttribute("href") || "";
    if (href && href.charAt(0) !== "#" && !/^(tel|mailto):/.test(href) && !a.target && !a.hasAttribute("download")
        && !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) && e.button === 0) waiting(10000);
    if (a.hasAttribute("data-back")) {
      var back = backHref();
      if (back) { e.preventDefault(); goBack(back); }
    }
  });

  /* D-206 (proposed; extends D-181 and D-194): every screen is current without leaving it. It asks the server every two
     seconds whether anything was written (GET /changes: one short text), and at once when she comes back to it. Only then
     the page is fetched: the tab bar changes in place, new notices show a banner, and the screen is loaded again only when
     its own content changed — never while she types, touches it, has a dialog open or is leaving. */
  function words(el) {
    if (!el) return "";
    var c = el.cloneNode(true);
    c.querySelectorAll(".dt-show, .zoom, .toast, script").forEach(function (x) { x.remove(); });
    return c.textContent.replace(/\s+/g, " ").trim();
  }
  function state(doc) { return words(doc.querySelector(".scr .body")) + "|" + !!doc.querySelector("[data-notice-toast]"); }
  /* D-213 (proposed): the newest unread notice, not how many: a case counts once, so "passed to a doctor" after "viewed" added nothing */
  function news(doc) { var a = doc.querySelector("template[data-news]"); a = a && a.content.firstElementChild; return a ? +a.dataset.newest : 0; }
  /* What the server sent, before this script changes any text (a greeting, an opened notice): never a reload for our own change */
  var sent = state(document), replies = document.querySelectorAll("[data-response]").length;
  var meta = document.querySelector("meta[name=mb360-version]"), version = meta && meta.content;
  var fetched = Date.now(), touched = 0, asking = false, held = false, NEWS = "mb360-news";
  ["pointerdown", "touchmove", "wheel", "keydown"].forEach(function (n) {
    document.addEventListener(n, function () { touched = Date.now(); }, { capture: true, passive: true });
  });
  function typed() {
    return [].some.call(document.querySelectorAll(".scr input, .scr textarea"), function (x) {
      if (x.closest("[data-mood-day]")) return false;          /* the mood she tapped is kept in the tab, not lost */
      return /checkbox|radio/.test(x.type) ? x.checked !== x.defaultChecked : x.type !== "hidden" && x.value !== x.defaultValue;
    });
  }
  function busy() {
    return document.hidden || Date.now() < leavingUntil || Date.now() - touched < 1200 || typed() || !!document.querySelector("dialog[open], .tour");
  }
  function banner() {
    var t = document.querySelector("template[data-news]");
    if (!t || !+t.dataset.news || /\/notices$/.test(location.pathname)) return;
    document.querySelectorAll(".notice-toast").forEach(function (x) { x.remove(); });
    var a = t.content.firstElementChild.cloneNode(true);
    document.querySelector(".scr").appendChild(a);
    setTimeout(function () { a.remove(); }, 6500);
  }
  /* D-210 (proposed): a new answer from clinical staff opens by itself, once, on whatever screen she is on; it waits while
     she types or touches the screen, while another dialog is open and until the tour is over */
  var ANSWER = "mb360-answer", answerTimer;
  function unseen() {
    var t = document.querySelector("template[data-answer]");
    return !!t && !!t.dataset.answer && store(ANSWER) !== t.dataset.answer;
  }
  function answer() {
    clearTimeout(answerTimer);
    if (!unseen()) return;
    var t = document.querySelector("template[data-answer]"), id = t.dataset.answer;
    if (Date.now() < leavingUntil || Date.now() - touched < 1200 || document.querySelector("dialog[open], .tour")) { answerTimer = setTimeout(answer, 600); return; }
    var d = t.content.querySelector("dialog").cloneNode(true);
    document.querySelectorAll(".notice-toast").forEach(function (x) { x.remove(); });      /* the dialog says it already */
    document.querySelector(".scr").appendChild(d);
    d.addEventListener("close", function () { store(ANSWER, id); setTimeout(function () { d.remove(); answer(); }, 240); });
    d.querySelector("a").addEventListener("click", function () { d.close(); });
    d.showModal();
  }
  function recheck(now) {
    asking = true;
    fetch(location.href, { credentials: "same-origin", cache: "no-store" }).then(function (r) {
      /* a restarted server opens her session again and sends her to the same address */
      return r.ok && new URL(r.url).pathname === location.pathname ? r.text() : "";
    }).then(function (html) {
      asking = false; version = now; fetched = Date.now(); held = false;
      var fresh = html && new DOMParser().parseFromString(html, "text/html");
      if (!fresh || !fresh.querySelector(".scr .body")) return;
      var more = news(fresh) > news(document);
      held = state(fresh) !== sent;
      [".tabs", "template[data-news]", "template[data-answer]"].forEach(function (sel) {
        var old = document.querySelector(sel), neu = fresh.querySelector(sel);
        if (old && neu && old.outerHTML !== neu.outerHTML) old.replaceWith(document.importNode(neu, true));
      });
      if (unseen()) { answer(); tabsAhead(); return; }          /* first the answer; the screen behind it follows once it is closed */
      if (held && !busy()) {
        if (fresh.querySelectorAll("[data-response]").length > replies) store(REPLY, location.pathname);
        if (more || document.querySelector(".scr > .notice-toast")) store(NEWS, "1");
        location.reload();
        return;
      }
      if (more) banner();
      tabsAhead();
    }).catch(function () { asking = false; });
  }
  /* D-207 (proposed): the tabs are the most likely next screens; after a change the browser dropped its copies (GET /changes) */
  function tabsAhead() {
    asked = {};
    document.querySelectorAll("head > script[data-ahead]").forEach(function (s) { s.remove(); });
    document.querySelectorAll("[data-tabbar] a:not([aria-current])").forEach(function (a) { prefetch(a.href); });
  }
  function check() {
    if (!version || asking || document.hidden || Date.now() < leavingUntil || (held && busy())) return;
    asking = true;
    fetch("/changes?v=" + encodeURIComponent(version), { cache: "no-store" }).then(function (r) { return r.ok ? r.text() : ""; }).then(function (now) {
      asking = false;
      /* once a minute also without a change: a reminder can fall due with nobody writing anything */
      if (now && (now !== version || held || Date.now() - fetched > 60000)) recheck(now);
    }).catch(function () { asking = false; });
  }
  setInterval(check, 2000);
  document.addEventListener("visibilitychange", check);
  /* Brought back from the browser's cache, or fetched before the tap: checked at once, it may be from before the change */
  window.addEventListener("pageshow", function (e) {
    var n = performance.getEntriesByType("navigation")[0];
    if (e.persisted || (n && n.deliveryType)) check();
  });
  window.addEventListener("load", function () {
    if (store(NEWS)) { store(NEWS, ""); if (!unseen()) banner(); }
    answer();
    setTimeout(tabsAhead, 400);
  });
  window.addEventListener("load", function () {      /* after the last scroll place is put back: a new answer comes into view */
    var all = document.querySelectorAll("[data-response]");
    if (store(REPLY) === location.pathname && all.length) all[all.length - 1].scrollIntoView({ block: "center" });
    store(REPLY, "");
  });
  window.addEventListener("pagereveal", function (e) {
    var x = store(SWIPEX);
    if (x) { document.documentElement.style.setProperty("--swipe-x", x + "px"); store(SWIPEX, ""); }
    if (e.viewTransition) {
      var nav = store(NAV) || "tab";
      /* The browser's own back and forward (or the phone's back gesture): the direction comes from the history */
      var act = window.navigation && navigation.activation;
      if (act && act.navigationType === "traverse" && act.from && act.entry) nav = act.from.index > act.entry.index ? "pop" : "push";
      document.documentElement.dataset.nav = same ? "same" : nav;
      var done = function () { delete document.documentElement.dataset.nav; };
      e.viewTransition.ready.catch(done);            /* skipped by the browser: the screen simply shows */
      e.viewTransition.finished.then(done, done);
    }
  });

  function ready(fn) { if (document.readyState !== "loading") fn(); else document.addEventListener("DOMContentLoaded", fn); }

  function toast(text) {
    var old = document.querySelector(".toast.js");
    if (old) old.remove();
    var t = document.createElement("div");
    t.className = "toast js";
    t.setAttribute("role", "status");
    t.textContent = text;
    document.querySelector(".scr").appendChild(t);
    setTimeout(function () { t.remove(); }, 3200);
  }

  ready(function () {
    var body = document.querySelector(".scr .body");

    /* The scroll position comes back when the mother returns to a screen */
    var key = "mb360-scroll:" + location.pathname + location.search;
    /* Same screen again: stay where she was — unless the screen now opens with a confirmation (shown at the top)
       or an error (brought into view) */
    var err = body && body.querySelector(".err");
    if (body && same && err) err.scrollIntoView({ block: "center" });
    else if (body && same && store(LASTY) && !body.querySelector(".okbox")) body.scrollTop = +store(LASTY);
    else if (body && (store(NAV) === "pop" || store(NAV) === "swipe") && store(key)) body.scrollTop = +store(key);
    window.addEventListener("pagehide", function () {
      store(LAST, location.pathname);
      if (body) { store(key, body.scrollTop); store(LASTY, body.scrollTop); }
    });

    /* D-142 (proposed): swipe from the left edge of the screen to go back, as in a phone app. The screen follows the
       finger; let go past a third of the width (or with a quick flick) and it goes back, otherwise it slides home. */
    var scr = document.querySelector(".scr"), backLink = document.querySelector("a[data-back]");
    if (scr && backLink && "ontouchstart" in window) {
      var g = null, gone = false;
      scr.addEventListener("touchstart", function (e) {
        if (e.touches.length !== 1) return;
        var t = e.touches[0], r = scr.getBoundingClientRect();
        if (t.clientX - r.left > 24 || e.target.closest(".scroll-x, [data-swipe], input, textarea, select, dialog")) return;
        g = { x: t.clientX, y: t.clientY, t: Date.now(), w: r.width, on: false, dx: 0 };
        prefetch(backHref() || backLink.href);
      }, { passive: true });
      scr.addEventListener("touchmove", function (e) {
        if (!g) return;
        var t = e.touches[0], dx = t.clientX - g.x, dy = t.clientY - g.y;
        if (!g.on) {
          if (Math.abs(dy) > 8 && Math.abs(dy) > Math.abs(dx)) { g = null; return; }
          if (dx < 8) return;
          g.on = true;
          scr.classList.remove("settle");
          scr.classList.add("dragging");
        }
        e.preventDefault();
        g.dx = Math.max(0, dx);
        scr.style.transform = "translateX(" + g.dx + "px)";
      }, { passive: false });
      var letGo = function (cancel) {
        if (!g) return;
        var on = g.on, dx = g.dx, fast = dx / Math.max(1, Date.now() - g.t) > 0.45 && dx > 40, far = dx > g.w / 3;
        g = null;
        if (!on) return;
        scr.classList.remove("dragging");
        scr.classList.add("settle");
        if (!cancel && (far || fast)) {
          scr.style.transform = "translateX(100%)";
          gone = true;
          backLink.click();
          store(NAV, "swipe");
        } else scr.style.transform = "";
      };
      scr.addEventListener("touchend", function () { letGo(false); });
      scr.addEventListener("touchcancel", function () { letGo(true); });
      /* The old screen leaves from where it was when the new one is ready, so nothing jumps */
      var keep = function () {
        if (!gone) return;
        gone = false;
        store(SWIPEX, String(new DOMMatrixReadOnly(getComputedStyle(scr).transform).m41));
      };
      window.addEventListener("pageswap", keep);
      window.addEventListener("pagehide", keep);
    }

    /* The way back is the most likely next screen: it is fetched as soon as this one is shown */
    if (backLink) setTimeout(function () { prefetch(backHref() || backLink.href); }, 300);

    /* Forms: one tap, one submit. The button keeps its name/value in the request. */
    document.querySelectorAll("form").forEach(function (form) {
      form.addEventListener("submit", function (e) {
        if (e.defaultPrevented || form.method.toLowerCase() === "dialog") return;
        waiting(90000);                                       /* a chatbot answer can take that long */
        store(NAV, form.method.toLowerCase() === "get" ? "tab" : "push");
        if (form.method.toLowerCase() === "post") store(SENT, "1");
        var btn = e.submitter;
        if (form.method.toLowerCase() === "post" && btn && btn.classList.contains("btn")) {
          if (form.dataset.sent) { e.preventDefault(); return; }
          form.dataset.sent = "1";
          btn.classList.add("busy");
        }
      });
    });
    window.addEventListener("pageshow", function () {
      document.querySelectorAll("form[data-sent]").forEach(function (f) { delete f.dataset.sent; });
      document.querySelectorAll(".busy").forEach(function (b) { b.classList.remove("busy"); });
    });

    /* S-083 "Close app": FR-021 clears what the sub-app kept on the device */
    var closing = document.querySelector("[data-close-form]");
    if (closing) closing.addEventListener("submit", function () {
      try { Object.keys(sessionStorage).forEach(function (k) { if (k.indexOf("mb360") === 0) sessionStorage.removeItem(k); }); } catch (e) {}
    });

    /* Symptoms: "No symptoms" excludes the others; the free text only with "Other" */
    var symptoms = document.querySelectorAll('input[name="symptoms"]');
    var otherRow = document.querySelector("[data-other-row]");
    function syncOther() {
      if (!otherRow) return;
      var other = document.querySelector('input[name="symptoms"][value="Other"]');
      var on = other && other.checked;
      otherRow.hidden = !on && !otherRow.querySelector(".err");
      if (!on) { var i = otherRow.querySelector("input"); if (i && !otherRow.querySelector(".err")) i.value = ""; }
    }
    symptoms.forEach(function (box) {
      box.addEventListener("change", function () {
        if (box.checked) symptoms.forEach(function (x) {
          if (x !== box && (box.value === "No symptoms" || x.value === "No symptoms")) x.checked = false;
        });
        syncOther();
      });
    });
    syncOther();

    /* Live hint on the report form: rules come from THRESHOLD_RULE through the page; the server decides on submit */
    var live = document.querySelector("[data-live-rules]");
    if (live) {
      var rules = JSON.parse(live.dataset.liveRules);
      var box = live.querySelector("[data-threshold-card]");
      var check = function () {
        var f = function (n) { var el = live.querySelector('[name="' + n + '"]'); return el ? el.value : ""; };
        var above = null;
        if (rules.systolic !== undefined && f("systolic") && f("diastolic")) above = +f("systolic") >= rules.systolic || +f("diastolic") >= rules.diastolic;
        if (rules.above && f("level")) above = rules.above.indexOf(f("level")) >= 0;
        if (f("glucose_context") && f("value") && rules[f("glucose_context")] !== undefined) above = +f("value") >= rules[f("glucose_context")];
        if (!box) return;
        box.dataset.state = above === null ? "idle" : above ? "above" : "normal";
      };
      live.addEventListener("input", check);
      check();
    }

    /* Glucose timing: threshold text follows the choice */
    document.querySelectorAll("[data-reload-on-change]").forEach(function (el) {
      el.addEventListener("change", function () { location.href = el.dataset.reloadOnChange + encodeURIComponent(el.value); });
    });

    /* D-192: the baby of the week wiggles, says hello and sends hearts when touched */
    var baby = document.querySelector("[data-baby]");
    if (baby) {
      var says = document.querySelector("[data-baby-says]"), lines = baby.dataset.baby.split("|"), turn = 0, hush;
      var still = matchMedia("(prefers-reduced-motion:reduce)").matches;
      var quiet = function () { clearTimeout(hush); hush = setTimeout(function () { says.classList.add("off"); }, 3500); };
      quiet();
      baby.addEventListener("click", function () {
        says.textContent = lines[turn++ % lines.length];
        says.classList.remove("off");
        quiet();
        if (still) return;
        baby.classList.remove("hi"); void baby.offsetWidth; baby.classList.add("hi");
        if (baby.parentNode.querySelectorAll(".baby-heart").length > 12) return;   // fast tapping never piles up
        for (var i = 0; i < 4; i++) {
          var heart = document.createElement("span"), x = Math.random() * 150 - 75;
          heart.className = "baby-heart"; heart.setAttribute("aria-hidden", "true"); heart.textContent = "\u2665";
          heart.style.fontSize = 18 + Math.random() * 14 + "px";
          baby.parentNode.appendChild(heart);
          heart.animate([{ opacity: 0, transform: "translate(-50%,0) scale(.4)" }, { opacity: 1, offset: .25 },
            { opacity: 0, transform: "translate(calc(-50% + " + x + "px),-130px) scale(1.1)" }],
            { duration: 1300 + Math.random() * 600, delay: i * 90, easing: "ease-out", fill: "both" }).onfinish = heart.remove.bind(heart);
        }
      });
      baby.addEventListener("animationend", function (event) { if (event.animationName === "baby-wiggle") baby.classList.remove("hi"); });
    }

    /* D-218: the heartbeat of the last visit, made with Web Audio (no recording): two soft sounds a beat, 20 seconds at most */
    (function (orb, Sound) {
      if (!orb || !Sound) return;
      var gap = 60 / orb.dataset.heartBpm, trace = document.querySelector(".babyc .ecg"), calm = matchMedia("(prefers-reduced-motion:reduce)");
      var ctx, out, hiss, clock, next, end, beats = [];
      var fade = function (gain, at, peak, rise, len) {
        gain.setValueAtTime(.0001, at); gain.exponentialRampToValueAtTime(peak, at + rise); gain.exponentialRampToValueAtTime(.0001, at + len);
      };
      var thump = function (at, pitch, len, loud) {
        var tone = ctx.createOscillator(), a = ctx.createGain(), air = ctx.createBufferSource(), band = ctx.createBiquadFilter(), b = ctx.createGain();
        tone.frequency.setValueAtTime(pitch, at); tone.frequency.exponentialRampToValueAtTime(pitch / 2, at + len);
        fade(a.gain, at, loud, .012, len); tone.connect(a).connect(out); tone.start(at); tone.stop(at + len);
        air.buffer = hiss; band.type = "bandpass"; band.frequency.value = pitch * 3;
        fade(b.gain, at, loud * .55, .03, len * 1.2); air.connect(band).connect(b).connect(out); air.start(at); air.stop(at + len * 1.2);
      };
      var show = function () {
        if (navigator.vibrate) navigator.vibrate(40);        // Android; an iPhone has no vibration for web pages
        if (calm.matches) return;
        orb.animate([{ scale: 1 }, { scale: 1.05, offset: .2 }, { scale: 1, offset: .5 }, { scale: 1.02, offset: .65 }, { scale: 1 }], { duration: gap * 950 });
        orb.animate([{ opacity: .6, scale: 1 }, { opacity: 0, scale: 1.16 }], { duration: gap * 950, pseudoElement: "::after" });
      };
      var hush = function () {
        if (!clock) return;
        clearInterval(clock); clock = 0; beats.forEach(clearTimeout); beats = [];
        out.gain.setTargetAtTime(0, ctx.currentTime, .04);
        orb.setAttribute("aria-pressed", "false"); if (trace) trace.style.removeProperty("--two-beats");
      };
      var plan = function () {
        while (next < ctx.currentTime + .25 && next < end) {
          thump(next, 170, .11, .9); thump(next + gap * .42, 230, .08, .5);
          beats.push(setTimeout(show, Math.max(0, (next - ctx.currentTime) * 1000)));
          next += gap;
        }
        if (ctx.currentTime >= end) hush();
      };
      orb.addEventListener("click", function () {
        if (clock) return hush();
        if (!ctx) {
          if (navigator.audioSession) navigator.audioSession.type = "playback";   // an iPhone on silent plays it too
          ctx = new Sound(); hiss = ctx.createBuffer(1, ctx.sampleRate / 2, ctx.sampleRate);
          for (var d = hiss.getChannelData(0), i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
        }
        document.getElementById("heart-note").hidden = false;
        ctx.resume().then(function () {
          if (clock) return;
          out = ctx.createGain(); out.gain.value = .8; out.connect(ctx.destination);
          next = ctx.currentTime + .08; end = next + 20;
          orb.setAttribute("aria-pressed", "true"); if (trace) trace.style.setProperty("--two-beats", gap * 2 + "s");
          clock = setInterval(plan, 60); plan();
        });
      });
      document.addEventListener("visibilitychange", function () { if (document.hidden) hush(); });
      window.addEventListener("pagehide", hush);
    })(document.querySelector("[data-heart-bpm]"), window.AudioContext || window.webkitAudioContext);

    // Share a draft only within this tab, mother and diary date.
    var moods = document.querySelector("[data-mood-day]");
    if (moods) {
      var moodKey = "mb360-mood-" + moods.dataset.motherId;
      var day = moods.dataset.moodDay;
      var choices = moods.querySelectorAll("input");
      var clearMood = document.querySelector("[data-clear-mood]");
      var selectedMood;
      function syncMood() {
        selectedMood = moods.querySelector(":checked");
        if (clearMood) clearMood.hidden = !selectedMood;
      }
      function restoreMood() {
        var draft = store(moodKey);
        if (!draft || !draft.startsWith(day + ":")) draft = day + ":" + moods.dataset.savedMood;
        if (!moods.hasAttribute("data-validation")) {
          choices.forEach(function (item) { item.checked = draft === day + ":" + item.value; });
        }
        syncMood();
      }
      restoreMood();
      window.addEventListener("pageshow", restoreMood);
      function resetMood() {
        if (selectedMood) selectedMood.checked = false;
        store(moodKey, "");
        syncMood();
      }
      moods.addEventListener("click", function (event) {
        if (event.target === selectedMood) resetMood();
      });
      moods.addEventListener("change", function () {
        syncMood();
        store(moodKey, selectedMood ? day + ":" + selectedMood.value : "");
      });
      if (clearMood) clearMood.addEventListener("click", function () {
        resetMood();
        choices[0].focus();
      });
    }

    /* Diary photos: previews and the limit of the form */
    var photos = document.querySelector("[data-photos]");
    if (photos) {
      var list = document.querySelector("[data-photo-list]"), add = list.querySelector(".add");
      var picked = [], MAX = Number(photos.dataset.max), shrinking = Promise.resolve();
      /* D-222 (proposed): a phone photo is several MB and took most of the saving time; 1600 px is enough for the screen and the
         album. A photo that cannot be drawn, or would not get smaller, is sent as it is. */
      var shrink = function (file) {
        return new Promise(function (done) {
          var img = new Image(), url = URL.createObjectURL(file);
          var end = function (small) { URL.revokeObjectURL(url); done(small && small.size < file.size ? new File([small], "photo.jpg", { type: "image/jpeg" }) : file); };
          img.onerror = function () { end(); };
          img.onload = function () {
            try {
              var k = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight)), c = document.createElement("canvas"), g = c.getContext("2d");
              c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
              g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
              g.drawImage(img, 0, 0, c.width, c.height);
              c.toBlob(end, "image/jpeg", .82);
            } catch (e) { end(); }
          };
          img.src = url;
        });
      };
      /* The browser replaces the selection each time the picker opens: keep the earlier photos and add the new ones */
      var show = function () {
        var files = new DataTransfer();
        list.querySelectorAll(".ph-item").forEach(function (i) { URL.revokeObjectURL(i.firstChild.src); i.remove(); });
        picked.forEach(function (file, n) {
          files.items.add(file);
          var item = document.createElement("span"), img = document.createElement("img"), del = document.createElement("button");
          item.className = "ph-item";
          img.src = URL.createObjectURL(file);
          img.className = "ph-prev";
          img.alt = "";
          del.type = "button";
          del.textContent = "×";
          del.setAttribute("aria-label", photos.dataset.remove + " " + (n + 1));
          del.addEventListener("click", function () { picked.splice(n, 1); show(); photos.focus({ preventScroll: true }); });
          item.append(img, del);
          list.insertBefore(item, add);
        });
        photos.files = files.files;
        add.hidden = picked.length >= MAX;
      };
      photos.addEventListener("change", function () {
        var all = picked.concat(Array.prototype.slice.call(photos.files));
        if (all.length > MAX) toast(photos.dataset.limit);
        var fresh = all.slice(picked.length, MAX);
        picked = all.slice(0, MAX);
        show();
        fresh.forEach(function (file) {                       /* one after the other: a phone has little memory */
          shrinking = shrinking.then(function () { return shrink(file); }).then(function (small) {
            var at = picked.indexOf(file);                    /* -1: she took it out again meanwhile */
            if (at >= 0 && small !== file) { picked[at] = small; show(); }
          });
        });
      });

      /* D-222 (proposed): the diary is sent while the page stays open. As an ordinary form the browser was already leaving during
         the upload, and Safari stopped drawing the screen. Not saved: everything she wrote and chose is still there. */
      var diary = photos.form;
      diary.addEventListener("submit", function (e) {
        if (e.defaultPrevented) return;
        e.preventDefault();
        if (document.activeElement) document.activeElement.blur();
        diary.querySelectorAll(".err").forEach(function (x) { x.remove(); }); diary.querySelectorAll(".er").forEach(function (x) { x.classList.remove("er"); });
        var stay = function () {
          store(SENT, "");
          leavingUntil = 0; clearTimeout(waitTimer);
          document.querySelectorAll(".nav-wait").forEach(function (b) { b.remove(); });
          delete diary.dataset.sent;
          diary.querySelectorAll(".busy").forEach(function (b) { b.classList.remove("busy"); });
        };
        shrinking.then(function () {
          return fetch(diary.action, { method: "POST", body: new FormData(diary), headers: { Accept: "application/json" } });
        }).then(function (r) {
          if (r.redirected && new URL(r.url).pathname === location.pathname) throw r;      /* a restarted server opened her session again: she saves once more */
          if (r.redirected) { location.href = r.url; return; }
          if (r.ok) return r.json().then(function (saved) { location.href = saved.to; });
          if (r.status !== 422) throw r;
          return r.text().then(function (html) {
            var theirs = new DOMParser().parseFromString(html, "text/html").querySelectorAll("[data-diary] .fld"), mine = diary.querySelectorAll(".fld");
            stay();
            theirs.forEach(function (box, n) {
              box.querySelectorAll(".err").forEach(function (x) { if (x.closest(".fld") === box) mine[n].appendChild(x).setAttribute("role", "alert"); });
              mine[n].querySelectorAll(":scope > .unit .inp").forEach(function (i) { i.classList.toggle("er", !!mine[n].querySelector(".err")); });
            });
            diary.querySelector(".err").scrollIntoView({ block: "center" });
          });
        }).catch(function () { stay(); toast(diary.dataset.failed); });
      });
    }

    /* Tap a picture to see it full screen */
    var zoom = document.createElement("div");
    zoom.className = "zoom";
    zoom.hidden = true;
    zoom.innerHTML = "<img alt=''>";
    zoom.addEventListener("click", function () { zoom.hidden = true; });
    document.querySelector(".scr").appendChild(zoom);
    document.addEventListener("click", function (e) {
      var img = e.target.closest("[data-zoom]");
      if (!img) return;
      zoom.firstChild.src = img.currentSrc || img.src;
      zoom.firstChild.alt = img.alt;
      zoom.hidden = false;
    });

    /* D-196 (proposed): a value moves when she scrolls to it (at page load nobody saw it). The number on the page is always
       the real one; it counts up once, for under a second, and is put back exactly as the server wrote it. */
    if (window.IntersectionObserver && !matchMedia("(prefers-reduced-motion:reduce)").matches) {
      var countUp = function (el) {
        var real = el.textContent, t0 = performance.now(), over = false;
        var end = function () { over = true; el.textContent = real; };
        setTimeout(end, 1000);
        (function step(now) {
          if (over) return;
          var k = Math.min(1, Math.max(0, now - t0) / 900), part = 1 - Math.pow(1 - k, 3);
          if (k === 1) return end();
          el.textContent = real.replace(/\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?/g, function (n) {
            var big = /^\d{1,3}([.,])\d{3}/.exec(n), dec = big ? null : /([.,])(\d+)$/.exec(n);
            if (big) return String(Math.round(+n.replace(/[.,]/g, "") * part)).replace(/\B(?=(\d{3})+$)/g, big[1]);
            return (+n.replace(",", ".") * part).toFixed(dec ? dec[2].length : 0).replace(".", dec ? dec[1] : ".");
          });
          requestAnimationFrame(step);
        })(t0);
      };
      var seen = new IntersectionObserver(function (list) {
        list.forEach(function (e) {
          if (!e.isIntersecting) return;
          seen.unobserve(e.target);
          e.target.classList.replace("mv-wait", "mv-in");
          e.target.querySelectorAll(".metric-reading strong, .babyc-now b, .babyc-two b, .history-latest .t-disp, .watched .val, .history-stats .b").forEach(function (el) {
            if (/\d/.test(el.textContent) && !el.children.length) countUp(el);
          });
        });
      }, { threshold: .2 });
      document.querySelectorAll(".metric-grid .tile, .babyc, .watched, .card:has(>.history-latest)").forEach(function (el) { el.classList.add("mv-wait"); seen.observe(el); });
    }

    /* Timeline: swipe between weeks */
    var swipe = document.querySelector("[data-swipe]");
    if (swipe) {
      var x0 = null;
      swipe.addEventListener("touchstart", function (e) { x0 = e.target.closest(".week-picker") ? null : e.touches[0].clientX; }, { passive: true });
      swipe.addEventListener("touchend", function (e) {
        if (x0 === null) return;
        var dx = e.changedTouches[0].clientX - x0;
        var to = document.querySelector(dx > 0 ? "[data-week-prev]" : "[data-week-next]");
        if (Math.abs(dx) > 70 && to) to.click();
        x0 = null;
      });
    }

    /* D-163, revised 22/12/2026: an unread reminder or other notice pops in each time Home opens, then slides away;
       once read it no longer comes (the server stops sending it). Once per session was too rare to be seen. */
    var notice = document.querySelector("[data-notice-toast]");
    if (notice) {
      /* Into the app frame: fixed to the window, it sat off-centre beside the one-column app on a computer */
      (document.querySelector(".scr") || document.body).appendChild(notice);
      var later = function () { setTimeout(function () { notice.remove(); }, 6500); };
      if (document.querySelector(".tour")) document.addEventListener("mb360-tour-end", later, { once: true }); else later();
    }

    /* Chat: newest message in view; the question appears at once while the answer is on its way */
    var chat = document.querySelector("[data-chat]");
    if (chat) {
      var prompt = chat.querySelector("[data-check-in]");
      if (prompt) {
        function showDailyQuestion() {
          var draft = store("mb360-mood-" + prompt.dataset.motherId);
          prompt.hidden = !!draft && draft.startsWith(prompt.dataset.day + ":");
        }
        showDailyQuestion();
        window.addEventListener("pageshow", showDailyQuestion);
      }
      var toEnd = function () {
        var last = chat.querySelector(".me:last-of-type, .bot:not(.typing):last-of-type, .card:last-of-type");
        var items = chat.querySelectorAll(".me, .bot:not(.typing), .card");
        if (items.length) items[items.length - 1].scrollIntoView({ block: "end" });
        chat.scrollTop = chat.scrollHeight;
      };
      if (!chat.querySelector(".chat-welcome") || chat.querySelector("[data-error-for]")) {
        toEnd();
        window.addEventListener("load", toEnd);
        setTimeout(toEnd, 120);
      }
      var form = document.querySelector("[data-composer]");
      var send = function (text) {
        var q = document.createElement("p");
        q.className = "me";
        q.textContent = text;
        var typing = document.getElementById("typing");
        if (prompt) prompt.hidden = true;
        chat.insertBefore(q, typing);
        typing.style.display = "flex";
        chat.scrollTop = chat.scrollHeight;
      };
      form.addEventListener("submit", function () {
        var input = form.querySelector("input[name=text]");
        if (input.value.trim()) send(input.value.trim());
      });
      document.querySelectorAll("[data-suggest]").forEach(function (b) {
        b.addEventListener("click", function () {
          form.querySelector("input[name=text]").value = b.dataset.suggest;
          form.requestSubmit();
        });
      });
    }

    /* D-27: the date control keeps the phone's picker but always shows dd/mm/yyyy */
    function two(n) { return (n < 10 ? "0" : "") + n; }
    document.querySelectorAll('input[type="date"], input[type="datetime-local"]').forEach(function (input) {
      var wrap = document.createElement("span");
      wrap.className = "dt-wrap";
      var show = document.createElement("span");
      show.className = "dt-show";
      show.setAttribute("aria-hidden", "true");
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
      wrap.appendChild(show);
      input.classList.add("dt-masked");
      var paint = function () {
        var m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?/.exec(input.value);
        if (!m) { show.textContent = input.placeholder || "dd/mm/yyyy"; show.classList.add("empty"); return; }
        show.classList.remove("empty");
        var d = input.hasAttribute("data-short") ? m[3] + "/" + m[2] : m[3] + "/" + m[2] + "/" + m[1];
        show.textContent = m[4] ? d + " · " + m[4] : d;
      };
      input.addEventListener("input", paint);
      input.addEventListener("change", paint);
      paint();
      if (input.showPicker) wrap.addEventListener("click", function () { try { input.showPicker(); } catch (e) { input.focus(); } });
    });

    // S-007 (D-187): the two tabs change in place and each keeps its own date; the server still works the week out
    var setup = document.getElementById("setup");
    if (setup) {
      var tabs = setup.querySelectorAll(".ways [role=tab]"), asked = 0;
      var choose = function (tab) {
        tabs.forEach(function (t) {
          var on = t === tab, panel = document.getElementById("way-" + t.value);
          t.setAttribute("aria-selected", on); t.tabIndex = on ? 0 : -1;
          panel.hidden = !on; panel.querySelector("input").disabled = !on;
        });
        setup.elements.date_type.value = tab.value;
      };
      tabs.forEach(function (t, i) {
        t.addEventListener("click", function (e) { e.preventDefault(); choose(t); });
        t.addEventListener("keydown", function (e) {
          if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); choose(tabs[1 - i]); tabs[1 - i].focus(); }
        });
      });
      setup.querySelectorAll(".way input").forEach(function (input) {
        input.addEventListener("change", function () {
          if (input.value && +input.value.slice(0, 4) < 2000) return;   // the year is still being typed
          var body = new FormData(setup), mine = ++asked, id = input.closest(".way").id, recount = document.getElementById("recount");
          body.set("preview", "week");
          fetch(setup.action, { method: "POST", body: new URLSearchParams(body) }).then(function (r) { if (!r.ok) throw r; return r.text(); }).then(function (html) {
            var next = new DOMParser().parseFromString(html, "text/html").getElementById(id);
            if (mine !== asked) return;
            input.classList.toggle("er", next.querySelector("input").classList.contains("er"));
            document.querySelector("#" + id + " .answer").innerHTML = next.querySelector(".answer").innerHTML;
          }).catch(function () { if (mine === asked) setup.requestSubmit(recount); });
        });
      });
    }

    /* Installable app, offline notice */
    if ("serviceWorker" in navigator && document.documentElement.dataset.sw) navigator.serviceWorker.register("/sw.js");
  });
})();

(function () {
  var tip = document.createElement("div");
  tip.className = "trend-tip";
  function hide() { tip.remove(); }
  document.addEventListener("pointermove", function (event) {
    var label = event.target.getAttribute("data-trend-tip");
    if (!label) return hide();
    if (tip.textContent !== label) tip.textContent = label;
    if (!tip.isConnected) document.body.appendChild(tip);
    tip.style.left = Math.max(8, Math.min(event.clientX - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 8)) + "px";
    tip.style.top = (event.clientY > tip.offsetHeight + 20 ? event.clientY - tip.offsetHeight - 12 : event.clientY + 12) + "px";
  });
  document.addEventListener("scroll", hide, true);
  document.addEventListener("pointerleave", hide);
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") hide(); });
})();

// D-211 (proposed): the ring of diary photos on S-105. Swipe, tap a side photo to bring it here, tap the middle one to see it full screen.
(function () {
  const box = document.querySelector("dialog[data-ring]"), open = document.querySelector("[data-ring-open]");
  if (!box || !open || !box.showModal) return;
  const items = Array.from(box.querySelectorAll(".pv-it")), stage = box.querySelector(".pv-stage"), range = box.querySelector(".pv-range");
  const views = box.querySelectorAll(".pv"), pic = box.querySelector(".pv-pic"), big = pic.firstElementChild, last = items.length - 1;
  const STEP = 130, still = matchMedia("(prefers-reduced-motion:reduce)").matches;
  let at = last;
  const clamp = n => Math.max(0, Math.min(last, n));
  const put = (view, name, text) => { view.querySelector("[data-show=" + name + "]").textContent = text; };
  function draw(moved) {
    items.forEach((it, i) => {
      const o = i - at + moved, far = Math.abs(o), side = o < 0 ? -1 : 1, near = Math.min(far, 1), rest = Math.max(0, far - 1);
      if (far <= 4 && it.dataset.src) { it.firstElementChild.src = it.dataset.src; delete it.dataset.src; }
      it.style.transform = "translateX(" + side * (near * 128 + rest * 46) + "px) translateZ(" + (-170 * near - 60 * rest) + "px) rotateY(" + -side * 38 * near + "deg)";
      it.style.zIndex = 99 - Math.min(90, Math.round(far * 4));
      it.style.opacity = far > 3 ? 0 : 1;
      it.lastElementChild.style.opacity = Math.min(.75, far * .28);
    });
    const now = items[clamp(Math.round(at - moved))].dataset;
    put(views[0], "date", now.date); put(views[0], "sub", now.sub);
    if (!moved) range.value = at;
  }
  function go(n) { at = clamp(n); draw(0); }
  function fill() {
    const d = items[at].dataset, img = items[at].firstElementChild, link = views[1].querySelector("a");
    big.src = img.src; big.alt = img.alt; link.href = d.href;
    put(views[1], "date", d.date); put(views[1], "sub", d.sub); put(views[1], "text", d.text); put(views[1], "count", at + 1 + " / " + items.length);
  }
  function full(on) {
    if (on) fill();
    views[0].inert = on; views[1].hidden = !on;
    box.querySelector(on ? "[data-shut]" : "[data-full]").focus({preventScroll:true});
    if (!on || still) return;
    const a = items[at].getBoundingClientRect(), b = pic.getBoundingClientRect();
    big.animate([{transform:"translate(" + (a.x + a.width / 2 - b.x - b.width / 2) + "px," + (a.y + a.height / 2 - b.y - b.height / 2) + "px) scale(" + a.width / b.width + ")"}, {transform:"none"}], {duration:320, easing:"cubic-bezier(.22,.7,.2,1)"});
  }
  function turn(n) {
    const old = at;
    go(at + n);
    if (at === old) return;
    fill();
    if (!still) big.animate([{transform:"translateX(" + n * 60 + "px)", opacity:0}, {transform:"none", opacity:1}], {duration:240, easing:"ease-out"});
  }
  function drag(el, move, end) {
    let from = null;
    el.addEventListener("pointerdown", e => { if (!e.isPrimary) return; from = [e.clientX, e.clientY]; el.setPointerCapture(e.pointerId); });
    el.addEventListener("pointermove", e => { if (from) move(e.clientX - from[0]); });
    el.addEventListener("pointerup", e => { if (!from) return; const x = e.clientX - from[0], y = e.clientY - from[1]; from = null; end(x, y, e); });
    el.addEventListener("pointercancel", () => { if (from) { from = null; end(0, 99); } });
  }
  drag(stage, x => { if (Math.abs(x) > 5) { stage.classList.add("drag"); draw(x / STEP); } }, (x, y, e) => {
    stage.classList.remove("drag"); void stage.offsetWidth;
    if (Math.abs(x) < 6 && Math.abs(y) < 6) {
      const mid = items[at].getBoundingClientRect();
      if (e.clientX < mid.left) go(at - 1); else if (e.clientX > mid.right) go(at + 1); else if (e.clientY > mid.top && e.clientY < mid.bottom) full(true);
    } else go(at + (Math.round(-x / STEP) || (Math.abs(x) > 35 ? -Math.sign(x) : 0)));
  });
  drag(pic, () => {}, (x, y) => { if (y > 70 && y > Math.abs(x)) full(false); else if (Math.abs(x) > 40) turn(x < 0 ? 1 : -1); });
  range.addEventListener("input", () => go(+range.value));
  open.addEventListener("click", () => { views[0].inert = false; views[1].hidden = true; go(last); box.showModal(); });
  box.querySelector("[data-close]").addEventListener("click", () => box.close());
  box.querySelector("[data-shut]").addEventListener("click", () => full(false));
  box.querySelector("[data-full]").addEventListener("click", () => full(true));
  box.addEventListener("cancel", e => { if (!views[1].hidden) { e.preventDefault(); full(false); } });
  box.addEventListener("keydown", e => {
    const n = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (n && e.target !== range) { if (views[1].hidden) go(at + n); else turn(n); }
  });
})();

// The recap is a local view over the full journey. Store only the seen flag.
(function () {
  const dialog = document.querySelector("dialog[data-recap]");
  if (!dialog || !dialog.showModal) return;
  const trigger = document.querySelector(".recap-open");
  const cover = dialog.querySelector(".recap-cover");
  const story = dialog.querySelector(".recap-story");
  const cards = Array.from(dialog.querySelectorAll(".recap-card"));
  const previous = dialog.querySelector("[data-prev]");
  const next = dialog.querySelector("[data-next]");
  const key = "mb360-recap-seen-" + dialog.dataset.recap;
  let index;
  function render(position) {
    if (position >= cards.length) return dialog.close();
    index = Math.max(-1, position);
    cover.hidden = index !== -1;
    story.hidden = index === -1;
    previous.disabled = index === -1;
    cards.forEach((card, i) => { card.hidden = i !== index; });
    story.querySelectorAll("i").forEach((dot, i) => dot.classList.toggle("seen", i <= index));
    const label = index < 0 ? 0 : index === cards.length - 1 ? 2 : 1;
    Array.from(next.children).forEach((span, i) => { span.hidden = i !== label; });
    if (dialog.open) next.focus({preventScroll:true});
    dialog.scrollTop = 0;
  }
  function openRecap() {
    render(-1);
    dialog.showModal();
    next.focus({preventScroll:true});
    try { localStorage.setItem(key, "1"); } catch {}
  }
  trigger.hidden = false;
  trigger.addEventListener("click", openRecap);
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  previous.addEventListener("click", () => render(index - 1));
  next.addEventListener("click", () => render(index + 1));
  cards.forEach(card => card.addEventListener("click", () => render(index + 1)));
  dialog.addEventListener("keydown", event => {
    if (event.key === "ArrowRight") render(index + 1);
    if (event.key === "ArrowLeft") render(index - 1);
  });
  try { if (!localStorage.getItem(key)) openRecap(); } catch { openRecap(); }
})();

// Only the current filter stays open when switching between menus.
document.querySelectorAll(".nt-filter").forEach(function (menu) {
  if (menu.classList.contains("week-picker")) {
    menu.addEventListener("toggle", function () {
      if (!menu.open) return;
      const list = menu.querySelector(".nt-options");
      const week = list.querySelector("[aria-current]");
      list.scrollTop = week.offsetTop - (list.clientHeight - week.offsetHeight) / 2;
    });
  }
  function closeOutsideFilter(event) {
    if (!menu.contains(event.target)) menu.open = false;
  }
  document.addEventListener("click", closeOutsideFilter);
  document.addEventListener("focusin", closeOutsideFilter);
  menu.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
});
