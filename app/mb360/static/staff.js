/* Clinical web: pages change without a flash or a jump (19/12/2026). Every page still works without this file.
   1. After a form, the page comes back where the staff member was, not at the top.
   2. One click, one send: a button that was clicked waits, a second click sends nothing.
   3. Every page fetches itself two seconds after anything was written (D-206, proposed; GET /changes), and every minute,
      and swaps only what changed: no full reload, no lost scroll. While she is typing or choosing, the menu, its counts
      and the red frame still change; the page itself waits until she is done.
   5. After an action the case page says what was done; the note leaves the address, so a reload does not repeat it.
   6. D-27: date fields keep the browser's picker but always show dd/mm/yyyy.
   7. D-159 (proposed): the menu folds to its icons. 8. D-159: the case page's right column is three tabs.
   4. CLI BR-021 (D-130, proposed): only an interrupting level (RESPONSE_RULE.interrupts, today Urgent) interrupts —
      the page title shows how many; a short sound plays when the number grows, only after she switched it on.
   10. CLI FR-047, BR-029 (D-171, proposed): reminders on the open page for the cases she holds and has not handled —
      times from RESPONSE_RULE written by the server; a pop-up for an interrupting level, a small box otherwise.
      D-182 (proposed): the look of the team's template of 22/12/2026.
   14. D-184 (proposed), the doctor: the clock on the open case, the note that an urgent case went to the head nurse, the
       guidance box with its count.
   11. D-171: "Assign to …" waits 5 seconds with "Undo" before it is sent. 12. D-171: the sound prompt of a shift. */
(function () {
  var SCROLL = "mb360-staff-scroll";
  function get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, v); } catch (e) {} }
  function pathOf(u) { var a = document.createElement("a"); a.href = u || location.href; return a.pathname; }

  /* What the server sent, part by part, before this script changes anything: the next copy is compared with it (see 3) */
  var PARTS = [".staff-side .who", "[data-live-time]", ".staff-nav", "dialog[data-ack-popup]", "[data-reminders]", ".urgent-banner", "main"], sent = {};
  function part(doc, sel) { var e = doc.querySelector(sel); return e ? e.outerHTML : ""; }
  PARTS.forEach(function (sel) { sent[sel] = part(document, sel); });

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
    var name = form.dataset.undoName, sel = form.querySelector("select[name=nurse_id]"), one = form.querySelector("input[name=nurse_id]:checked");
    if (one) name = one.dataset.name;
    var box1 = form.closest("dialog[data-pick]");                 /* D-183: the box closes, "Undo" opens it again */
    if (box1 && box1.close) box1.close();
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
    undo.addEventListener("click", function () { clearInterval(timer); delete form.dataset.waiting; toast.remove(); if (box1 && box1.showModal) box1.showModal(); });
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
      var slow = form.dataset.slow && form.querySelector("[data-slow-text]");     // D-219: the AI needs a while
      if (slow) slow.textContent = form.dataset.slow;
    }
  });
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-sent]").forEach(function (f) { delete f.dataset.sent; });
    document.querySelectorAll(".busy").forEach(function (b) { b.classList.remove("busy"); });
  });

  /* 15. D-197: a tap on a guidance template writes its text into the box; words she changed herself are asked about first */
  var picked = null;
  document.addEventListener("change", function (e) {
    var radio = e.target;
    if (!radio.matches || !radio.matches("[data-template-chips] input[name=template_id]")) return;
    var chips = radio.closest("[data-template-chips]"), box = radio.form && radio.form.querySelector("textarea[name=custom_text]");
    if (!box) return;
    var filled = box.dataset.filled || "", text = radio.dataset.content || "";
    var typed = box.value.trim() !== "" && box.value !== filled;
    if (typed && text && !window.confirm(chips.dataset.replace)) {
      (picked && chips.contains(picked) ? picked : chips.querySelector("input[value='']")).checked = true;
      return;
    }
    picked = radio;
    if (text) { box.value = text; box.dataset.filled = box.value; box.rows = 12; }
    else if (!typed) { box.value = ""; delete box.dataset.filled; box.rows = 3; }
  });

  /* 16. D-200 (proposed): guidance with nothing in the box is not sent; the page says so under the box and stays */
  function emptyText(form, bad) {
    var box = form.querySelector("textarea[name=custom_text]");
    form.querySelector("[data-empty-text]").hidden = !bad;
    if (bad) { box.setAttribute("aria-invalid", "true"); box.focus(); } else box.removeAttribute("aria-invalid");
  }
  document.addEventListener("submit", function (e) {          /* capture: before "one click, one send" */
    var form = e.target;
    if (!form.matches("[data-needs-text]") || form.elements.custom_text.value.trim()) return;
    e.preventDefault(); e.stopPropagation();
    emptyText(form, true);
  }, true);
  ["input", "change"].forEach(function (name) {
    document.addEventListener(name, function (e) {
      var form = e.target.form;
      if (form && form.matches("[data-needs-text]") && form.elements.custom_text.value.trim()) emptyText(form, false);
    });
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
      button.querySelector(".sl").textContent = on ? button.dataset.on : button.dataset.off;
      /* D-171: while off, the switch says so and offers "Turn on" */
      button.querySelector(".sp").textContent = on ? "" : button.dataset.turnOn;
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
    /* D-212 (proposed): in a narrow window the menu is its icons; opened there, it lies over the page and is not remembered */
    var root = document.documentElement.classList, narrow = matchMedia("(min-width: 701px) and (max-width: 1099px)");
    var paintSide = function () {
      var closed = document.documentElement.classList.contains("side-closed");
      toggle.setAttribute("aria-expanded", closed ? "false" : "true");
      toggle.setAttribute("aria-label", closed ? toggle.dataset.show : toggle.dataset.hide);
      toggle.title = toggle.getAttribute("aria-label");
    };
    paintSide();
    toggle.addEventListener("click", function () {
      var closed = document.documentElement.classList.toggle("side-closed");
      if (!narrow.matches) try { localStorage.setItem("mb360-side", closed ? "closed" : "open"); } catch (e) {}
      paintSide();
    });
    narrow.addEventListener("change", function () {
      var kept = null;
      try { kept = localStorage.getItem("mb360-side"); } catch (e) {}
      root.toggle("side-float", narrow.matches);
      root.toggle("side-closed", narrow.matches || kept === "closed");
      paintSide();
    });
    /* folded, the person at the foot opens the menu: language and sign-out are there */
    document.addEventListener("click", function (e) { if (e.target.closest(".staff-side .who") && root.contains("side-closed")) { root.remove("side-closed"); paintSide(); } });
    var fold = function () { if (narrow.matches && !root.contains("side-closed")) { root.add("side-closed"); paintSide(); } };
    document.addEventListener("click", function (e) { if (!e.target.closest(".staff-side, [data-side-toggle]")) fold(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") fold(); });
  }

  /* 8. D-159 (proposed): the mother's context on the case page in three tabs — Pregnancy, Readings, Case history.
     Without this file every part shows, one under the other. */
  function sideTabs() {
    var side = document.querySelector("[data-side-tabs]");
    if (!side) return;
    var aside = side.parentNode, tabs = side.querySelectorAll("[role=tab]"), KEY = "mb360-side-tab", start = side.dataset.first || tabs[0].dataset.tab;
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
    show(first && side.querySelector('[data-tab="' + first + '"]') ? first : start);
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
  sideTabs();
  /* D-219 (proposed): the AI part of the form only for a mother who allowed it; the server checks again */
  function callForm() {
    var pick = document.getElementById("call-mother"), ai = document.querySelector("[data-call-ai]");
    if (!pick || !ai) return;
    var o = pick.selectedOptions[0], no = !!(o && o.value) && !("allowed" in o.dataset);
    ai.hidden = ai.disabled = no; document.querySelector("[data-call-refused]").hidden = !no;
  }
  callForm();
  document.addEventListener("change", function (e) { if (e.target.id === "call-mother") callForm(); });
  window.addEventListener("pageshow", callForm);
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

  /* 13. D-183 (proposed): the box "Who gets this case?" — the button names the nurse who is chosen; Esc and a tap beside the box cancel */
  (function () {
    var d = document.querySelector("dialog[data-pick]");
    if (!d) return;
    var cancel = d.querySelector(".hcancel"), go = d.querySelector("[data-go]");
    if (d.showModal) { try { d.close(); d.showModal(); } catch (e) { d.setAttribute("open", ""); } }
    d.addEventListener("cancel", function (e) { e.preventDefault(); location.href = cancel.href; });
    d.addEventListener("click", function (e) { if (e.target === d) location.href = cancel.href; });
    d.addEventListener("change", function (e) { if (go && e.target.name === "nurse_id") go.textContent = go.dataset.go.replace("{name}", e.target.dataset.name); });
  })();

  /* 10. FR-047, BR-029 (D-171, proposed): reminders on the open page. The server writes, for each case she holds and has
     not handled, when its limit started, every how many minutes it reminds and when the case moves on (RESPONSE_RULE),
     and its own time; reminder k falls at start + k × every while before start + until. "Seen" keeps reminder k closed
     in this tab (sessionStorage), so a reload or the minute refresh does not show it again. Nothing is sent or stored. */
  var skew = null, showing = null;
  function remind() {
    var box = document.querySelector("[data-reminders]");
    /* the pop-up of a case given to her (D-167) comes first: a reminder waits until it is closed */
    if (!box || showing || document.querySelector("dialog[open]")) return;
    if (movedUp(box)) return;
    var server = Date.parse(box.dataset.now);
    if (isNaN(server)) return;
    if (skew === null || box.dataset.now !== box.dataset.seenNow) { skew = server - Date.now(); box.dataset.seenNow = box.dataset.now; }
    var now = Date.now() + skew, items = Array.prototype.slice.call(box.querySelectorAll("[data-remind-case]"));
    items.sort(function (a, b) { return b.dataset.interrupts - a.dataset.interrupts; });      /* an urgent one before the small box */
    for (var i = 0; i < items.length; i++) {
      var it = items[i], start = Date.parse(it.dataset.start), every = parseInt(it.dataset.every, 10), until = parseInt(it.dataset.until, 10);
      if (isNaN(start) || !every || !until) continue;
      if (document.querySelector('[data-wait-clock="' + it.dataset.remindCase + '"]')) continue;     /* 14: said on the page itself */
      var gone = (now - start) / 60000, last = Math.ceil(until / every) - 1, k = Math.min(Math.floor(gone / every), last);
      if (k < 1 || gone >= until) continue;
      var key = "mb360-remind-" + it.dataset.remindCase + "-" + it.dataset.start + "-" + k;
      if (get(key)) continue;
      show(box, it, k, Math.max(0, Math.ceil(until - gone)), every, key);
      return;
    }
  }
  function make(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  /* a sentence whose {time} and {t} stand in bold */
  function fill(el, text, values) {
    text.split(/(\{\w+\})/).forEach(function (part) {
      var name = /^\{(\w+)\}$/.exec(part);
      if (name && values[name[1]] !== undefined) el.appendChild(make("b", "", String(values[name[1]])));
      else if (part) el.appendChild(document.createTextNode(part));
    });
    return el;
  }
  /* D-182 (proposed): the look of the team's template of 22/12/2026 — what the mother reported, since when it waits, how
     much of the time is gone as a bar, and what happens at its end; the urgent cases of one mother share a pop-up */
  function show(box, it, k, left, every, key) {
    var urgent = it.dataset.interrupts === "1", L = box.dataset, until = parseInt(it.dataset.until, 10), gone = until - left;
    var minutes = function (n) { return L.labelMin.replace("{m}", n); };
    var all = box.querySelectorAll("[data-remind-case]"), group = [it], next = null, keys = [key];
    for (var i = 0; i < all.length; i++) {
      if (all[i] === it) continue;
      if (urgent && all[i].dataset.interrupts === "1" && all[i].dataset.user === it.dataset.user) {
        group.push(all[i]);
        keys.push("mb360-remind-" + all[i].dataset.remindCase + "-" + all[i].dataset.start + "-" + k);
      } else if (!urgent && all[i].dataset.interrupts !== "1") {
        var rest = Math.ceil(parseInt(all[i].dataset.until, 10) - (Date.now() + skew - Date.parse(all[i].dataset.start)) / 60000);
        if (rest > 0 && (!next || rest < next.rest)) next = { it: all[i], rest: rest };
      }
    }
    var el = make(urgent ? "dialog" : "div", urgent ? "remind-pop" : "remind-toast");
    el.setAttribute("role", urgent ? "alertdialog" : "status");
    el.setAttribute("data-reminder", it.dataset.remindCase);
    var step = L.labelStep.replace("{k}", k), head = make("div", "rh"), words = make("div");
    if (urgent) {
      words.appendChild(make("b", "", L.labelUrgent));
      words.appendChild(make("small", "", step + " · " + it.dataset.after.replace("{n}", k * every)));
    } else {
      words.appendChild(make("b", "", step + " · " + L.labelOther));
      var past = gone - k * every;
      words.appendChild(make("small", "", past < 1 ? L.labelNow : L.labelAgo.replace("{t}", minutes(past))));
    }
    head.appendChild(make("i", "ri")); head.appendChild(words); el.appendChild(head);
    var body = make("div", "rb"), who = make("p", "rw");
    who.appendChild(make("strong", "", it.dataset.mother));
    if (it.dataset.week) who.appendChild(document.createTextNode(" · " + it.dataset.week));
    if (urgent) who.appendChild(document.createTextNode(" · " + it.dataset.level));
    else who.appendChild(make("span", "lv-tag lv-" + it.dataset.tone, it.dataset.level));
    body.appendChild(who);
    var what = make("p", "rq");
    if (group.length > 1) what.textContent = L.labelMany.replace("{n}", group.length).replace("{list}", group.map(function (g) { return g.dataset.problem; }).join(" · "));
    else if (urgent && L.labelUrgentBody) what.textContent = it.dataset.problem;
    else { what.appendChild(make("b", "", it.dataset.source)); what.appendChild(document.createTextNode(" · " + it.dataset.problem)); }
    body.appendChild(what);
    if (urgent && L.labelUrgentBody) body.appendChild(fill(make("p", "rs"), L.labelUrgentBody, { left: minutes(left) }));
    else body.appendChild(fill(make("p", "rs"), it.dataset.body, { time: it.dataset.start.slice(11, 16), t: minutes(gone) }));
    var bar = make("i", "rbar"), full = make("u"); full.style.width = Math.min(100, Math.round(gone * 100 / until)) + "%"; bar.appendChild(full); body.appendChild(bar);
    var ends = make("p", "rt");
    [it.dataset.began, L.labelLeft.replace("{t}", minutes(left)), (urgent ? L.labelNext : L.labelNextShort).replace("{n}", until)].forEach(function (t) { ends.appendChild(make("span", "", t)); });
    if (!(urgent && L.labelUrgentBody)) body.appendChild(ends);
    var acts = make("p", "ra"), go = make("a", "btn go", urgent ? L.labelOpen : L.labelOpenOther), ok = make("button", "btn outline", L.labelSeen);
    go.href = it.dataset.href; ok.type = "button";
    acts.appendChild(go); acts.appendChild(ok); body.appendChild(acts);
    if (urgent) body.appendChild(make("p", "rn", L.labelAgain.replace("{n}", every)));
    el.appendChild(body);
    var host = el;
    if (!urgent) {                    /* the small box, and under it the next case that runs out of time */
      host = make("div", "remind-stack"); host.appendChild(el);
      if (next) {
        var line = make("p", "remind-next");
        line.appendChild(make("span", "lv-tag lv-" + next.it.dataset.tone, next.it.dataset.level));
        var text = make("span"); text.appendChild(make("b", "", next.it.dataset.mother));
        text.appendChild(document.createTextNode(" · " + L.labelShort.replace("{t}", minutes(next.rest)))); line.appendChild(text);
        var list = make("a", "link", L.labelList + " ›"); list.href = L.list; line.appendChild(list);
        host.appendChild(line);
      }
    }
    document.body.appendChild(host);
    showing = host;
    var seen = function () { keys.forEach(function (x) { set(x, "1"); }); };
    ok.addEventListener("click", function () { seen(); host.remove(); showing = null; remind(); });
    go.addEventListener("click", seen);
    if (urgent) {
      el.addEventListener("cancel", function (e) { e.preventDefault(); });
      if (el.showModal) { try { el.showModal(); } catch (e) { el.setAttribute("open", ""); } } else el.setAttribute("open", "");
      try { if (localStorage.getItem("mb360-sound") === "on") beep(); } catch (e) {}
    }
  }
  /* 14. D-184 (proposed). BR-028: an urgent case he did not answer in time went to the head nurse — said once */
  function movedUp(box) {
    var it = Array.prototype.find.call(box.querySelectorAll("[data-moved-case]"), function (m) {
      return !get("mb360-moved-" + m.dataset.movedCase + "-" + m.dataset.key) && location.pathname !== pathOf(m.dataset.href);
    });
    if (!it) return false;
    var el = make("dialog", "remind-pop moved-pop"), head = make("div", "rh"), words = make("div"), body = make("div", "rb");
    el.setAttribute("role", "alertdialog"); el.setAttribute("data-moved", it.dataset.movedCase);
    words.appendChild(make("b", "", it.dataset.title)); words.appendChild(make("small", "", it.dataset.sub));
    head.appendChild(make("i", "ri")); head.appendChild(words); el.appendChild(head);
    var who = make("p", "rw"); who.appendChild(make("strong", "", it.dataset.mother));
    who.appendChild(document.createTextNode([""].concat([it.dataset.week, it.dataset.level].filter(Boolean)).join(" · ")));
    body.appendChild(who); body.appendChild(make("p", "rq", it.dataset.problem));
    var says = make("p", "rs"), at = it.dataset.head ? it.dataset.body.indexOf(it.dataset.head) : -1;
    if (at < 0) says.textContent = it.dataset.body;
    else { says.appendChild(document.createTextNode(it.dataset.body.slice(0, at))); says.appendChild(make("b", "", it.dataset.head)); says.appendChild(document.createTextNode(it.dataset.body.slice(at + it.dataset.head.length))); }
    body.appendChild(says);
    var acts = make("p", "ra"), go = make("a", "btn go", box.dataset.labelOpen), ok = make("button", "btn outline", box.dataset.labelSeen);
    go.href = it.dataset.href; ok.type = "button"; acts.appendChild(go); acts.appendChild(ok); body.appendChild(acts); el.appendChild(body);
    document.body.appendChild(el);
    showing = el;
    var seen = function () { set("mb360-moved-" + it.dataset.movedCase + "-" + it.dataset.key, "1"); };
    ok.addEventListener("click", function () { seen(); el.remove(); showing = null; remind(); });
    go.addEventListener("click", seen);
    el.addEventListener("cancel", function (e) { e.preventDefault(); });
    if (el.showModal) { try { el.showModal(); } catch (e) { el.setAttribute("open", ""); } } else el.setAttribute("open", "");
    return true;
  }
  /* BR-029 on the open case: the minutes stay right and the reminder takes the place of the time box, without a pop-up over
     what he is typing; it rings as the pop-up does */
  var rung = 0;
  function waitClock() {
    var w = document.querySelector("[data-wait-clock]"), box = document.querySelector("[data-reminders]");
    if (!w || !box) return;
    if (skew === null) skew = Date.parse(box.dataset.now) - Date.now();
    var every = parseInt(w.dataset.every, 10), until = parseInt(w.dataset.until, 10), gone = (Date.now() + skew - Date.parse(w.dataset.start)) / 60000;
    if (isNaN(gone) || !every || !until) return;
    var k = Math.min(Math.floor(gone / every), Math.ceil(until / every) - 1), now = gone >= until ? "late" : k < 1 ? "wait" : "remind";
    var min = function (n) { return box.dataset.labelMin.replace("{m}", n); };
    var values = { k: k, gone: min(Math.floor(gone)), next: min(Math.max(1, Math.ceil((k + 1) * every - gone))), left: min(Math.max(1, Math.ceil(until - gone))) };
    w.querySelectorAll("[data-w]").forEach(function (part) {
      part.hidden = part.dataset.w !== now;
      part.querySelectorAll("[data-fill]").forEach(function (f) {
        f.textContent = "";
        if (now === "wait") fill(f, f.dataset.fill, values);
        else f.textContent = f.dataset.fill.replace(/\{(\w+)\}/g, function (all, name) { return values[name] === undefined ? all : values[name]; });
      });
    });
    if (now === "remind" && k > rung) {
      rung = k;
      var key = "mb360-remind-" + w.dataset.waitClock + "-" + w.dataset.start + "-" + k;
      if (!get(key)) { set(key, "1"); try { if (localStorage.getItem("mb360-sound") === "on") beep(); } catch (e) {} }
    }
  }
  /* the guidance box: how much is written, and nothing empty can be sent */
  function countText(area) {
    var form = area.form, n = area.value.length, out = form.querySelector("[data-counter]");
    var visit = form.elements.invite && form.elements.invite.value, max = visit ? 950 : 1000;     // D-201: the visit is a line of the same text
    area.required = !visit;
    if (out) out.textContent = out.dataset.text.replace("1000", max).replace("{n}", n);
    form.querySelector("[data-send]").disabled = n > max || !(area.value.trim() || visit);
  }
  function guidance() { document.querySelectorAll("[data-count]").forEach(countText); }
  document.addEventListener("input", function (e) { if (e.target.matches && e.target.matches("[data-count]")) countText(e.target); });
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-close-details]");
    if (b) b.closest("details").open = false;
  });
  window.addEventListener("pageshow", guidance);
  guidance();
  waitClock();
  remind();
  setInterval(function () { waitClock(); remind(); }, 15000);

  /* 3. Every page is current by itself */
  var version = (document.querySelector('meta[name="mb360-version"]') || {}).content;
  if (!version) return;
  var last = Date.now(), running = false, held = false;

  function dirty() {
    var a = document.activeElement;
    if (document.querySelector("main [data-av][data-touched]")) return true;      // D-201: a visit he is choosing
    if (a && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName)) return true;
    if (document.querySelector("form[data-sent], form[data-waiting], dialog[open], main details.instr-details[open], main details.dc-more[open]")) return true;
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
    var old = document.querySelector(sel), neu = doc.querySelector(sel), text = part(doc, sel);
    if (text === sent[sel]) return false;
    sent[sel] = text;
    if (old && neu) { old.replaceWith(document.importNode(neu, true)); return true; }
    if (old) { old.remove(); return true; }
    if (neu && before) { before.parentNode.insertBefore(document.importNode(neu, true), before); return true; }
    return false;
  }
  function refresh(now) {
    running = true;
    var here = location.href;
    fetch(here, { credentials: "same-origin", cache: "no-store" }).then(function (r) {
      return r.ok && !r.redirected ? r.text() : null;
    }).then(function (html) {
      running = false; version = now; last = Date.now(); held = false;
      if (!html || location.href !== here || document.querySelector("form[data-sent]")) return;
      var doc = new DOMParser().parseFromString(html, "text/html"), wait = dirty();
      var y = window.scrollY;
      if (!document.querySelector(".who-menu[open]")) swap(doc, ".staff-side .who");
      swap(doc, "[data-live-time]");
      swap(doc, ".staff-nav");
      if (!wait && swap(doc, "dialog[data-ack-popup]", document.querySelector("main"))) popup();
      swap(doc, "[data-reminders]");
      var changed = swap(doc, ".urgent-banner", document.querySelector("main"));
      held = wait && ["main", "dialog[data-ack-popup]"].some(function (sel) { return part(doc, sel) !== sent[sel]; });
      var boxes = "main .rt-wrap, main .side-queue, main .board, main .table-wrap, main .ntabs, main .hscroll";     /* what scrolls inside the page */
      var at = [].map.call(document.querySelectorAll(boxes), function (b) { return [b.scrollLeft, b.scrollTop]; });
      var open = [].map.call(document.querySelectorAll("main details[open] > summary"), function (s) { return s.textContent; });
      if (!wait && swap(doc, "main")) {
        document.querySelectorAll("main details > summary").forEach(function (s) { if (open.indexOf(s.textContent) >= 0) s.parentNode.open = true; });
        dates(document.querySelector("main")); sideTabs(); callForm(); guidance(); waitClock();
        document.querySelectorAll(boxes).forEach(function (b, i) { if (at[i]) { b.scrollLeft = at[i][0]; b.scrollTop = at[i][1]; } });
        document.dispatchEvent(new CustomEvent("mb360:refreshed"));
        window.scrollTo(0, y);
      }
      if (changed) urgent();
    }).catch(function () { running = false; });
  }
  function check() {
    if (running || document.hidden || (held && dirty())) return;
    running = true;
    fetch("/changes?v=" + encodeURIComponent(version), { cache: "no-store" }).then(function (r) { return r.ok ? r.text() : ""; }).then(function (now) {
      running = false;
      if (now && (now !== version || held || Date.now() - last > 60000)) refresh(now);
    }).catch(function () { running = false; });
  }
  setInterval(check, 2000);
  document.addEventListener("visibilitychange", check);
  window.addEventListener("pageshow", function (e) {            /* from the browser's cache, or fetched before the click (D-207) */
    var n = performance.getEntriesByType("navigation")[0];
    if (e.persisted || (n && n.deliveryType)) check();
  });
})();

/* Roster (D-182, proposed; frame 9b): a tap on a shift opens its details beside it; a second tap, Esc or a tap elsewhere
   closes it. The words come with the page (data-*); without JavaScript they are the cell's title. */
(function () {
  var open = "";                                            // the key of the open cell, so that a refresh keeps it
  var wrap = document.querySelector(".rt-wrap"), today = wrap && wrap.querySelector("th.today");
  if (today && wrap.scrollWidth > wrap.clientWidth) wrap.scrollLeft = today.offsetLeft - wrap.querySelector("th").offsetWidth;
  function pop() { return document.querySelector("[data-shift-pop]"); }
  function cell(key) {
    return Array.prototype.find.call(document.querySelectorAll("[data-shift-cell]"), function (c) { return c.dataset.shiftCell === key; });
  }
  function close(focus) {
    var c = open && cell(open);
    if (c) { c.removeAttribute("aria-expanded"); if (focus) c.focus(); }
    if (pop()) pop().hidden = true;
    open = "";
  }
  function show(c) {
    close();
    var box = pop(), page;
    open = c.dataset.shiftCell;
    c.setAttribute("aria-expanded", "true");
    box.querySelectorAll("[data-f]").forEach(function (f) {
      var text = c.dataset[f.dataset.f] || "";
      f.textContent = text;
      f.hidden = !text;
      if (f.tagName === "DD") f.previousElementSibling.hidden = !text;
    });
    box.hidden = false;
    page = box.offsetParent.getBoundingClientRect();
    var at = c.getBoundingClientRect(), left = at.right - page.left + 8;
    if (left + box.offsetWidth > page.width) left = at.left - page.left - box.offsetWidth - 8;
    if (left < 0) left = Math.max(0, Math.min(at.left - page.left, page.width - box.offsetWidth));
    var beside = left >= at.right - page.left || left + box.offsetWidth <= at.left - page.left;
    var top = beside ? at.top - page.top : at.bottom - page.top + 6;
    if (at.top + box.offsetHeight > window.innerHeight) top = (beside ? at.bottom : at.top - 6) - page.top - box.offsetHeight;
    box.style.left = left + "px";
    box.style.top = Math.max(0, top) + "px";
  }
  document.addEventListener("click", function (e) {
    var c = e.target.closest && e.target.closest("[data-shift-cell]");
    if (c) { if (c.dataset.shiftCell === open) close(); else show(c); }
    else if (open && !(e.target.closest && e.target.closest("[data-shift-pop]"))) close();
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && open) close(true); });
  document.addEventListener("mb360:refreshed", function () { var c = open && cell(open); if (c) show(c); else open = ""; });
  document.addEventListener("scroll", function (e) { if (open && e.target.classList && e.target.classList.contains("rt-wrap")) close(); }, true);
})();

/* D-199 (proposed): on Measures each drawing moves once, when it is scrolled into view. The number counts up to exactly what the server wrote. */
(function () {
  var cards = document.querySelectorAll("[data-hm]");
  if (!cards.length || !window.IntersectionObserver || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  function count(el) {
    var real = el.textContent, start = performance.now(), over = false;
    if (!/\d/.test(real)) return;
    setTimeout(function () { over = true; el.textContent = real; }, 1000);
    (function step(now) {
      if (over) return;
      var left = 1 - Math.min(1, Math.max(0, now - start) / 950);
      el.textContent = real.replace(/\d+/g, function (n) { return Math.round(n * (1 - left * left * left)); });
      requestAnimationFrame(step);
    })(start);
  }
  var seen = new IntersectionObserver(function (list) {
    list.filter(function (e) { return e.isIntersecting; }).forEach(function (e, i) {
      seen.unobserve(e.target);
      e.target.style.setProperty("--d", i * 0.09 + "s");
      e.target.classList.replace("hm-wait", "hm-in");
      e.target.querySelectorAll("[data-hm-n]").forEach(count);
    });
  }, { threshold: 0.12 });
  cards.forEach(function (c) { c.classList.add("hm-wait"); seen.observe(c); });
})();

/* 18. The visit the doctor asks for (D-201): open, choose, keep, change or drop. The form sends it only while "invite" is set. */
(function () {
  function frames(box) {
    var day = box.querySelector("[name=visit_day]:checked"), now = day && day.value === "now", hour = +(day && day.getAttribute("data-hour") || 0);
    var other = box.querySelector("[data-av-other]"), date = box.querySelector("[data-av-date]"), note = box.querySelector("[data-av-now]");
    box.querySelector("[data-av-date-box]").hidden = !other.checked;
    other.value = date.value;
    box.querySelector("[data-av-frames]").hidden = now;
    if (note) note.hidden = !now;
    var all = Array.prototype.slice.call(box.querySelectorAll("[name=visit_frame]"));
    all.forEach(function (f) { f.disabled = +f.getAttribute("data-end") <= hour; if (f.disabled) f.checked = false; });
    if (!all.some(function (f) { return f.checked; })) all.filter(function (f) { return !f.disabled; })[0].checked = true;
    box.querySelector("[data-av-ok]").disabled = !day || !day.value || !date.checkValidity();
  }
  function show(box, part) {
    box.querySelector("[data-av-open]").hidden = part !== "open";
    box.querySelector("[data-av-pick]").hidden = part !== "pick";
    box.querySelector("[data-av-done]").hidden = part !== "done";
    var form = box.closest("form"), send = form.querySelector("[data-av-send]"), area = form.querySelector("[data-count]");
    form.elements.invite.value = part === "done" ? "1" : "";
    if (send) send.disabled = part !== "done";
    if (area) area.dispatchEvent(new Event("input", { bubbles: true }));
    if (part === "open") box.removeAttribute("data-touched"); else box.setAttribute("data-touched", "");
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-av] button"), box = b && b.closest("[data-av]");
    if (!box) return;
    if (b.matches("[data-av-open], [data-av-edit]")) { show(box, "pick"); frames(box); box.querySelector("[name=visit_day]:checked").focus(); }
    else if (b.matches("[data-av-cancel], [data-av-drop]")) { show(box, "open"); box.querySelector("[data-av-open]").focus(); }
    else if (b.matches("[data-av-ok]")) {
      var day = box.querySelector("[name=visit_day]:checked"), now = day.value === "now", out = box.querySelector("[data-av-text]");
      var when = day.getAttribute("data-text") || day.value.split("-").reverse().join("/");
      out.textContent = now ? when : out.getAttribute("data-words").replace("{when}", when + " · " + box.querySelector("[name=visit_frame]:checked").getAttribute("data-text"));
      box.querySelector("[data-av-done]").classList.toggle("now", now);
      show(box, "done");
      box.querySelector("[data-av-edit]").focus();
    }
  });
  document.addEventListener("change", function (e) {
    var box = e.target.closest && e.target.closest("[data-av]");
    if (box) { box.setAttribute("data-touched", ""); frames(box); }
  });
})();
