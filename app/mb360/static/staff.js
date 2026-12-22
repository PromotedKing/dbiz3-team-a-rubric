/* Clinical web: pages change without a flash or a jump (19/12/2026). Every page still works without this file.
   1. After a form, the page comes back where the staff member was, not at the top.
   2. One click, one send: a button that was clicked waits, a second click sends nothing.
   3. List pages fetch themselves every minute and swap only what changed (no full reload, no lost scroll,
      nothing swapped while she is typing or choosing).
   5. After an action the case page says what was done; the note leaves the address, so a reload does not repeat it.
   6. D-27: date fields keep the browser's picker but always show dd/mm/yyyy.
   7. D-159 (proposed): the menu folds to its icons. 8. D-159: the case page's right column is three tabs.
   4. CLI BR-021 (D-130, proposed): only an interrupting level (RESPONSE_RULE.interrupts, today Urgent) interrupts —
      the page title shows how many; a short sound plays when the number grows, only after she switched it on.
   10. CLI FR-047, BR-029 (D-171, proposed): reminders on the open page for the cases she holds and has not handled —
      times from RESPONSE_RULE written by the server; a pop-up for an interrupting level, a small box otherwise.
   11. D-171: "Assign to …" waits 5 seconds with "Undo" before it is sent. 12. D-171: the sound prompt of a shift. */
(function () {
  var SCROLL = "mb360-staff-scroll";
  function get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, v); } catch (e) {} }
  function pathOf(u) { var a = document.createElement("a"); a.href = u || location.href; return a.pathname; }

  /* 1. Back where she was */
  try {
    var saved = JSON.parse(get(SCROLL) || "null");
    set(SCROLL, null);
    if (saved && Date.now() - saved.t < 20000 && (saved.path === location.pathname || saved.action === location.pathname)) {
      if ("scrollRestoration" in history) history.scrollRestoration = "manual";
      window.scrollTo(0, saved.y);
    }
  } catch (e) {}

  /* 11. D-171 (proposed, research R6): an assignment waits a few seconds with "Undo"; Undo sends nothing */
  document.addEventListener("submit", function (e) {
    var form = e.target, delay = parseInt(form.dataset.undoDelay || "0", 10);
    if (!delay || form.dataset.undoGo) return;
    e.preventDefault(); e.stopImmediatePropagation();
    if (form.dataset.waiting) return;
    var box = document.querySelector("[data-reminders]") || document.body;
    var name = form.dataset.undoName, sel = form.querySelector("select[name=nurse_id]");
    if (sel && sel.selectedOptions && sel.selectedOptions[0]) name = sel.selectedOptions[0].dataset.name || sel.selectedOptions[0].textContent;
    var toast = document.createElement("div"), left = delay;
    toast.className = "undo-toast"; toast.setAttribute("role", "status");
    var text = document.createElement("span"), undo = document.createElement("button");
    undo.type = "button"; undo.className = "btn sm outline"; undo.textContent = box.dataset.labelUndo || "Undo";
    var paint = function () { text.textContent = (box.dataset.labelAssigning || "{name}").replace("{name}", name || "") + " · " + left + " s"; };
    paint(); toast.appendChild(text); toast.appendChild(undo); document.body.appendChild(toast);
    form.dataset.waiting = "1";
    var timer = setInterval(function () {
      left -= 1; paint();
      if (left <= 0) { clearInterval(timer); form.dataset.undoGo = "1"; toast.remove(); form.submit(); }
    }, 1000);
    undo.addEventListener("click", function () { clearInterval(timer); delete form.dataset.waiting; toast.remove(); });
  }, true);

  /* 2. One click, one send */
  document.addEventListener("submit", function (e) {
    var form = e.target, post = (form.getAttribute("method") || "get").toLowerCase() === "post";
    if (post && form.dataset.sent) { e.preventDefault(); return; }
    /* an action that hands a case on (the doctor's take-over) asks first */
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) { e.preventDefault(); return; }
    set(SCROLL, JSON.stringify({ path: location.pathname, action: pathOf(form.getAttribute("action")), y: window.scrollY, t: Date.now() }));
    if (post) {
      form.dataset.sent = "1";
      if (e.submitter) e.submitter.classList.add("busy");
    }
  });
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-sent]").forEach(function (f) { delete f.dataset.sent; });
    document.querySelectorAll(".busy").forEach(function (b) { b.classList.remove("busy"); });
  });

  /* 5. What the action did */
  if (/[?&]done=/.test(location.search) && history.replaceState) {
    history.replaceState(history.state, "", location.pathname + location.search.replace(/([?&])done=[^&]*&?/, "$1").replace(/[?&]$/, "") + location.hash);
  }

  /* 6. dd/mm/yyyy */
  function dates(root) {
    root.querySelectorAll('input[type="date"]:not(.dt-masked)').forEach(function (input) {
      var wrap = document.createElement("span"), show = document.createElement("span");
      wrap.className = "dt-wrap";
      show.className = "dt-show";
      show.setAttribute("aria-hidden", "true");
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
      wrap.appendChild(show);
      input.classList.add("dt-masked");
      var paint = function () {
        var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(input.value);
        show.classList.toggle("dt-empty", !m);
        show.textContent = m ? m[3] + "/" + m[2] + "/" + m[1] : "dd/mm/yyyy";
      };
      input.addEventListener("input", paint);
      input.addEventListener("change", paint);
      paint();
      if (input.showPicker) wrap.addEventListener("click", function () { try { input.showPicker(); } catch (e) { input.focus(); } });
    });
  }
  dates(document);

  /* 4. Urgent cases: title count and the opt-in sound */
  var title = document.title.replace(/^\(\d+\) /, "");
  function urgent() {
    var banner = document.querySelector(".urgent-banner");
    var n = banner ? parseInt(banner.getAttribute("data-interrupt") || "0", 10) : 0;
    document.title = n > 0 ? "(" + n + ") " + title : title;
    var store = null;
    try { store = window.localStorage; } catch (e) {}
    var on = store && store.getItem("mb360-sound") === "on";
    var last = parseInt((store && store.getItem("mb360-interrupt")) || "0", 10);
    if (store) store.setItem("mb360-interrupt", String(n));
    sound(store);
    if (on && n > last) beep();
  }
  /* D-134 (proposed): the sound switch sits in the header, on every page, and says whether it is on */
  function sound(store) {
    var button = document.querySelector("[data-sound-toggle]");
    if (!button || button.dataset.ready) return;
    button.dataset.ready = "1";
    var paint = function () {
      var on = store && store.getItem("mb360-sound") === "on";
      button.textContent = on ? button.dataset.on : button.dataset.off;
      /* D-171: while off, the switch says so and offers "Turn on" */
      if (!on && button.dataset.turnOn) { var b = document.createElement("b"); b.textContent = button.dataset.turnOn; button.appendChild(b); }
      button.setAttribute("aria-pressed", on ? "true" : "false");
      /* D-159: off is red, so a muted shift is seen at once; on is quiet green */
      button.classList.toggle("is-off", !on);
    };
    button.hidden = !store;
    paint();
    button.addEventListener("click", function () {
      var on = store.getItem("mb360-sound") === "on";
      store.setItem("mb360-sound", on ? "off" : "on");
      paint();
      if (!on) beep();
      var p = document.querySelector("[data-sound-prompt]");
      if (p) p.hidden = true;
    });
    /* 12. D-171 (proposed): once per shift, while the sound is off, a box beside the switch asks to turn it on */
    var prompt = document.querySelector("[data-sound-prompt]");
    if (prompt && store && store.getItem("mb360-sound") !== "on") {
      var key = "mb360-sound-asked-" + prompt.dataset.shiftKey;
      if (!store.getItem(key)) {
        /* behind a modal pop-up nothing can be tapped: the box waits until it is closed */
        var ask = function () { if (document.querySelector("dialog[open]")) { setTimeout(ask, 1500); return; } prompt.hidden = false; };
        ask();
        var done = function () { store.setItem(key, "1"); prompt.hidden = true; };
        prompt.querySelector("[data-sound-on]").addEventListener("click", function () { done(); if (store.getItem("mb360-sound") !== "on") button.click(); });
        prompt.querySelector("[data-sound-later]").addEventListener("click", done);
      }
    }
  }
  function beep() {
    try {
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.frequency.value = 880; gain.gain.value = 0.15;
      osc.connect(gain); gain.connect(ctx.destination);
      osc.start(); osc.stop(ctx.currentTime + 0.4);
    } catch (e) { /* no audio: the banner and the title still show it */ }
  }
  urgent();

  /* 7. D-159 (proposed): the menu can be folded to its icons; the choice stays on this browser */
  var toggle = document.querySelector("[data-side-toggle]");
  if (toggle) {
    var paintSide = function () {
      var closed = document.documentElement.classList.contains("side-closed");
      toggle.setAttribute("aria-expanded", closed ? "false" : "true");
      toggle.setAttribute("aria-label", closed ? toggle.dataset.show : toggle.dataset.hide);
      toggle.title = toggle.getAttribute("aria-label");
    };
    paintSide();
    toggle.addEventListener("click", function () {
      var closed = document.documentElement.classList.toggle("side-closed");
      try { localStorage.setItem("mb360-side", closed ? "closed" : "open"); } catch (e) {}
      paintSide();
    });
  }

  /* 8. D-159 (proposed): the mother's context on the case page in three tabs — Pregnancy, Readings, Case history.
     Without this file every part shows, one under the other. */
  var side = document.querySelector("[data-side-tabs]");
  if (side) {
    var aside = side.parentNode, tabs = side.querySelectorAll("[role=tab]"), KEY = "mb360-side-tab";
    var show = function (key) {
      tabs.forEach(function (t) {
        var on = t.dataset.tab === key;
        t.setAttribute("aria-selected", on ? "true" : "false");
        t.tabIndex = on ? 0 : -1;
        var panel = document.getElementById(t.getAttribute("aria-controls"));
        if (panel) panel.hidden = !on;
      });
    };
    aside.classList.add("tabbed");
    side.hidden = false;
    /* in its own tab the metric history needs no second click */
    aside.querySelectorAll("#panel-readings details").forEach(function (d) { d.open = true; });
    var first = get(KEY);
    show(first && side.querySelector('[data-tab="' + first + '"]') ? first : tabs[0].dataset.tab);
    side.addEventListener("click", function (e) {
      var t = e.target.closest("[role=tab]");
      if (t) { show(t.dataset.tab); set(KEY, t.dataset.tab); }
    });
    side.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      var list = Array.prototype.slice.call(tabs), i = list.indexOf(document.activeElement);
      if (i < 0) return;
      var next = list[(i + (e.key === "ArrowRight" ? 1 : list.length - 1)) % list.length];
      show(next.dataset.tab); set(KEY, next.dataset.tab); next.focus(); e.preventDefault();
    });
  }
  /* 9. FR-039 (D-167, proposed): an Urgent case assigned to her and not acknowledged opens as a pop-up that only
        "Acknowledge" closes — Esc does not; without JavaScript it shows open at the top of the page */
  function popup() {
    var d = document.querySelector("dialog[data-ack-popup]");
    if (!d || d.dataset.ready) return;
    d.dataset.ready = "1";
    d.addEventListener("cancel", function (e) { e.preventDefault(); });
    if (d.showModal) { try { d.close(); d.showModal(); } catch (e) { d.setAttribute("open", ""); } }
  }
  popup();

  /* 10. FR-047, BR-029 (D-171, proposed): reminders on the open page. The server writes, for each case she holds and has
     not handled, when its limit started, every how many minutes it reminds and when the case moves on (RESPONSE_RULE),
     and its own time; reminder k falls at start + k × every while before start + until. "Seen" keeps reminder k closed
     in this tab (sessionStorage), so a reload or the minute refresh does not show it again. Nothing is sent or stored. */
  var skew = null, showing = null;
  function remind() {
    var box = document.querySelector("[data-reminders]");
    /* the pop-up of a case given to her (D-167) comes first: a reminder waits until it is closed */
    if (!box || showing || document.querySelector("dialog[open]")) return;
    var server = Date.parse(box.dataset.now);
    if (isNaN(server)) return;
    if (skew === null || box.dataset.now !== box.dataset.seenNow) { skew = server - Date.now(); box.dataset.seenNow = box.dataset.now; }
    var now = Date.now() + skew, items = box.querySelectorAll("[data-remind-case]");
    for (var i = 0; i < items.length; i++) {
      var it = items[i], start = Date.parse(it.dataset.start), every = parseInt(it.dataset.every, 10), until = parseInt(it.dataset.until, 10);
      if (isNaN(start) || !every || !until) continue;
      var gone = (now - start) / 60000, last = Math.ceil(until / every) - 1, k = Math.min(Math.floor(gone / every), last);
      if (k < 1 || gone >= until) continue;
      var key = "mb360-remind-" + it.dataset.remindCase + "-" + it.dataset.start + "-" + k;
      if (get(key)) continue;
      show(box, it, k, Math.max(0, Math.ceil(until - gone)), every, key);
      return;
    }
  }
  function show(box, it, k, left, every, key) {
    var urgent = it.dataset.interrupts === "1", L = box.dataset;
    var minutes = L.labelMin.replace("{m}", left);
    var el = document.createElement(urgent ? "dialog" : "div");
    el.className = urgent ? "remind-pop" : "remind-toast";
    el.setAttribute("role", urgent ? "alertdialog" : "status");
    el.setAttribute("data-reminder", it.dataset.remindCase);
    var head = document.createElement("p"); head.className = "rh";
    var title = document.createElement("b"); title.textContent = urgent ? L.labelUrgent : L.labelOther;
    var step = document.createElement("small"); step.textContent = L.labelStep.replace("{k}", k) + " · " + L.labelLeft.replace("{t}", minutes);
    head.appendChild(title); head.appendChild(step);
    var who = document.createElement("p"); who.className = "rw";
    var name = document.createElement("strong"); name.textContent = it.dataset.mother;
    who.appendChild(name); who.appendChild(document.createTextNode(" · " + it.dataset.level));
    var acts = document.createElement("p"); acts.className = "ra";
    var go = document.createElement("a"); go.className = "btn sm go"; go.href = it.dataset.href; go.textContent = L.labelOpen;
    var ok = document.createElement("button"); ok.type = "button"; ok.className = "btn sm outline"; ok.textContent = L.labelSeen;
    acts.appendChild(go); acts.appendChild(ok);
    el.appendChild(head); el.appendChild(who); el.appendChild(acts);
    if (urgent) { var note = document.createElement("p"); note.className = "caption"; note.textContent = L.labelAgain.replace("{n}", every); el.appendChild(note); }
    document.body.appendChild(el);
    showing = el;
    var close = function () { set(key, "1"); el.remove(); showing = null; remind(); };
    ok.addEventListener("click", close);
    go.addEventListener("click", function () { set(key, "1"); });
    if (urgent) {
      el.addEventListener("cancel", function (e) { e.preventDefault(); });
      if (el.showModal) { try { el.showModal(); } catch (e) { el.setAttribute("open", ""); } } else el.setAttribute("open", "");
      try { if (localStorage.getItem("mb360-sound") === "on") beep(); } catch (e) {}
    }
  }
  remind();
  setInterval(remind, 15000);

  /* 3. Live list pages */
  var live = document.querySelector('meta[name="mb360-live"]');
  if (!live) return;
  var every = parseInt(live.getAttribute("content") || "60", 10) * 1000, last = Date.now(), running = false;

  function dirty() {
    var a = document.activeElement;
    if (a && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName)) return true;
    if (document.querySelector("form[data-sent], dialog[open]")) return true;
    var fields = document.querySelectorAll("main input, main textarea, main select");
    for (var i = 0; i < fields.length; i++) {
      var f = fields[i];
      if (f.tagName === "SELECT") {
        var start = -1;
        for (var j = 0; j < f.options.length; j++) if (f.options[j].defaultSelected) { start = j; break; }
        if (!f.multiple && f.options.length && f.selectedIndex !== (start < 0 ? 0 : start)) return true;
      } else if (f.type === "checkbox" || f.type === "radio") {
        if (f.checked !== f.defaultChecked) return true;
      } else if (f.value !== f.defaultValue) return true;
    }
    return !!(window.getSelection && String(window.getSelection()));
  }
  function swap(doc, sel, before) {
    var old = document.querySelector(sel), neu = doc.querySelector(sel);
    if (old && neu) { if (old.innerHTML !== neu.innerHTML || old.className !== neu.className) { old.replaceWith(document.importNode(neu, true)); return true; } return false; }
    if (old) { old.remove(); return true; }
    if (neu && before) { before.parentNode.insertBefore(document.importNode(neu, true), before); return true; }
    return false;
  }
  function refresh() {
    if (running || document.hidden || dirty()) return;
    running = true;
    var here = location.href;
    fetch(here, { credentials: "same-origin", cache: "no-store" }).then(function (r) {
      return r.ok && !r.redirected ? r.text() : null;
    }).then(function (html) {
      running = false;
      if (!html || location.href !== here || dirty()) return;
      last = Date.now();
      var doc = new DOMParser().parseFromString(html, "text/html");
      var y = window.scrollY;
      swap(doc, ".staff-side .who");
      swap(doc, ".staff-nav");
      if (swap(doc, "dialog[data-ack-popup]", document.querySelector("main"))) popup();
      swap(doc, "[data-reminders]");
      var changed = swap(doc, ".urgent-banner", document.querySelector("main"));
      if (swap(doc, "main")) dates(document.querySelector("main"));
      window.scrollTo(0, y);
      if (changed) urgent();
    }, function () { running = false; });
  }
  setInterval(function () { if (Date.now() - last >= every) refresh(); }, 5000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden && Date.now() - last >= every) refresh(); });
})();
