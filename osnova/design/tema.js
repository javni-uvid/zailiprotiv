// The reader's theme (29 Nov 2026, the family's, from Za ili Protiv): light, dark or as the device, kept in this
// browser only ("tema"), sent nowhere. The head's own line applies it before the first paint (family.html); here only
// the buttons, which mark the one chosen and show the group, hidden until now.
(function () {
  var bs = document.querySelectorAll("[data-tema]"), root = document.documentElement;
  if (!bs.length) return;
  function mark() {
    var now = root.getAttribute("data-theme") || "";
    for (var i = 0; i < bs.length; i++) bs[i].setAttribute("aria-pressed", String(bs[i].getAttribute("data-tema") === now));
  }
  for (var i = 0; i < bs.length; i++) bs[i].addEventListener("click", function () {
    var t = this.getAttribute("data-tema");
    try { if (t) localStorage.setItem("tema", t); else localStorage.removeItem("tema"); } catch (e) { /* a private window: this page only */ }
    if (t) root.setAttribute("data-theme", t); else root.removeAttribute("data-theme");
    mark();
  });
  mark();
  var g = bs[0].closest("[hidden]"); if (g) g.hidden = false;
})();
