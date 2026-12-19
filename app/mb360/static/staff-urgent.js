// CLI BR-021 (D-130, proposed): only an interrupting level (RESPONSE_RULE.interrupts, today Urgent) interrupts.
// The page title shows how many there are; a short sound plays when the number grows, only after the staff member
// switched it on (browsers block sound before a click). The choice and the last count stay in this browser only.
(function () {
  var banner = document.querySelector(".urgent-banner");
  if (!banner) return;
  var n = parseInt(banner.getAttribute("data-interrupt") || "0", 10);
  if (n > 0) document.title = "(" + n + ") " + document.title;
  var button = banner.querySelector("[data-sound]");
  var store = window.localStorage;
  var on = store && store.getItem("mb360-sound") === "on";
  var last = parseInt((store && store.getItem("mb360-interrupt")) || "0", 10);
  if (store) store.setItem("mb360-interrupt", String(n));
  function beep() {
    try {
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.frequency.value = 880; gain.gain.value = 0.15;
      osc.connect(gain); gain.connect(ctx.destination);
      osc.start(); osc.stop(ctx.currentTime + 0.4);
    } catch (e) { /* no audio: the banner and the title still show it */ }
  }
  if (button && !on) {
    button.hidden = false;
    button.addEventListener("click", function () {
      if (store) store.setItem("mb360-sound", "on");
      button.hidden = true;
      beep();
    });
  }
  if (on && n > last) beep();
})();
