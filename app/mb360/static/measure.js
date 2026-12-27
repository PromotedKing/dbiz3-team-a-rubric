/* D-221 (proposed): the sheet "How to measure" of S-025A and S-051. The texts come from measuring.py through the page;
   measure-3d.js, three.js and the figure (about 2.5 MB) load when she opens it for the first time. */
const box = document.querySelector("[data-measure-sheet]");
const $ = k => box.querySelector(`[data-m=${k}]`);
const W = JSON.parse($("texts").textContent);
const still = matchMedia("(prefers-reduced-motion:reduce)");
/* shared with measure-3d.js: guide, step, wrong way shown; it replaces changed() */
const ui = {box, $, W, still, gi: 0, step: 0, bad: false, changed() {}};
const steps = () => W.guides[ui.gi].steps;
const button = (text, click) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.onclick = click; return b; };
let loading;

function paint() {
  const all = steps(), s = all[ui.step];
  $("ttl").textContent = `${ui.step + 1}. ${s.t}`;
  $("txt").textContent = ui.bad ? s.no : s.ok;
  [...$("dots").children].forEach((b, i) => { b.classList.toggle("on", i <= ui.step); b.setAttribute("aria-current", i === ui.step ? "step" : "false"); });
  [...$("tabs").children].forEach((b, i) => { b.classList.toggle("on", i === ui.gi); b.setAttribute("aria-pressed", i === ui.gi); });
  for (const [k, on] of [["ok", !ui.bad], ["no", ui.bad]]) { $(k).classList.toggle("on", on); $(k).setAttribute("aria-pressed", on); }
  $("seg").style.visibility = s.no ? "visible" : "hidden";
  $("prev").disabled = ui.step === 0;
  $("next").textContent = ui.step === all.length - 1 ? W.done : W.next;
}

function go(step, bad = false) {
  const why = step === ui.step ? "side" : "step";
  Object.assign(ui, {step, bad});
  paint();
  ui.changed(why);
}

function pick(gi) {
  Object.assign(ui, {gi, step: 0, bad: false});
  $("dots").replaceChildren(...steps().map((s, i) => { const b = button("", () => go(i)); b.setAttribute("aria-label", `${W.step} ${i + 1}: ${s.t}`); return b; }));
  paint();
  ui.changed("guide");
  const tabs = $("tabs"), tab = tabs.children[gi];
  tabs.scrollTo({left: tab.offsetLeft - (tabs.clientWidth - tab.offsetWidth) / 2, behavior: still.matches ? "auto" : "smooth"});
}

function open(id) {
  box.showModal();
  box.scrollTop = 0;
  pick(W.guides.findIndex(g => g.id === id));
  loading ??= import("./measure-3d.js?v=1").then(m => m.start(ui)).then(() => {
    $("msg").hidden = true;
    $("hint").hidden = $("again").hidden = false;
  }).catch(e => { console.warn(e); $("msg").textContent = W.fail; });   // the steps below stay readable
}

$("tabs").append(...W.guides.map((g, i) => button(g.n, () => pick(i))));
$("prev").onclick = () => go(ui.step - 1);
$("next").onclick = () => ui.step === steps().length - 1 ? box.close() : go(ui.step + 1);
$("ok").onclick = () => go(ui.step);
$("no").onclick = () => go(ui.step, true);
$("again").onclick = () => ui.changed("again");
$("close").onclick = () => box.close();
for (const b of document.querySelectorAll("[data-measure]")) b.addEventListener("click", () => open(b.dataset.measure));
