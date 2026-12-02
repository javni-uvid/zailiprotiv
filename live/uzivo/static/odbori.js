// The day's list as the chooser of the page's one player (live/uzivo/odbori.py; 1 Dec 2026, the maintainer: "ljudi dodju -
// mogu da vide raspored za dan - izaberu koji prenos zele da gledaju i da pustimo taj prenos"; "svakako bih uvek
// prioritizovao skupstinu"). A press on a row's "▶ Gledaj" plays that event in the same player (never two sounds),
// says above it what plays, with "Nazad na salu" while the hall sits; the hall's broadcast and an archive's recording
// are played by mikrofon.js, a committee's live stream here. Nothing from the broadcaster loads before a press; hls.js,
// served from this host, only for a browser that does not play HLS itself.
(function () {
  var screen = document.getElementById("screen"), player = screen && screen.closest(".player");
  if (!screen || !player) return;
  // The only streams ever played, each address written here whole: a name from the page only picks one of them, by
  // equality, so nothing the page carries is ever part of an address (2 Dec 2026, CodeQL js/xss-through-dom).
  var NAMES = ["nsOdbor1", "nsOdbor2", "nsOdbor3", "nsOdbor4", "nsOdbor5", "nsOdbor6", "nsOdbor7", "nsOdbor8", "nsOdbor9",
               "nsOdbor10", "nsOdbor11", "nsOdbor12", "nsKonf"], HLS = "/hls-1.7.4.light.min.js";
  var STREAMS = NAMES.map(function (n) {
    return "https://rrr.sz.xlcdn.com/?account=frametv&file=" + n + "&type=live&service=wowza&protocol=https&output=playlist.m3u8";
  });
  function streamOf(name) { for (var i = 0; i < NAMES.length; i++) if (NAMES[i] === name) return STREAMS[i]; return ""; }
  var bar = null, current = "sala", hls = null, stanje = state();
  function word(k) { var e = document.querySelector('#dsk-w [data-w="' + k + '"]'); return e ? e.textContent : ""; }
  function state() { var d = document.getElementById("deo"); return d ? d.getAttribute("data-stanje") || "" : ""; }
  function hallOn() { return state() !== "nema_prenosa" && !!hallButton(); }
  function hallButton() { return document.querySelector('[data-izbor="sala"][data-yt]') || document.querySelector(".play.facade[data-yt]"); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  // The line above the player: what plays, and the ways back or on.
  function say(parts) {
    if (!bar) { bar = el("div", "dsk-bar"); bar.setAttribute("aria-live", "polite"); player.insertBefore(bar, player.firstChild); }
    bar.textContent = "";
    parts.forEach(function (p) { if (p) bar.appendChild(p); });
    bar.hidden = !parts.length;
  }
  function backButton(key) {
    var h = hallButton();
    if (!h) return null;
    var b = el("button", "dsk-back", word(key || "back"));
    b.type = "button"; b.setAttribute("data-yt", h.getAttribute("data-yt")); b.setAttribute("data-t", "0"); b.setAttribute("data-izbor", "sala");
    return b;
  }
  function watching(name) {
    var p = el("p", "dsk-now"); p.appendChild(el("span", "k", word("watching"))); p.appendChild(el("b", "", name));
    return p;
  }
  function stopHls() { if (hls) { try { hls.destroy(); } catch (e) {} hls = null; } }
  // The card that plays is marked (its whole "Uživo sada" is the chooser); drawn again with the part.
  function mark() {
    [].forEach.call(document.querySelectorAll("#danas-u-skupstini [data-izbor]"), function (b) {
      var li = b.closest("li");
      if (li) li.classList.toggle("dsk-gleda", b.getAttribute("data-izbor") === current && (current !== "sala" || playing()));
    });
  }
  function playing() { return !!screen.querySelector("video, iframe"); }
  // When the chosen stream stops: back to the hall, or the next on the list that can be played.
  function stopped() {
    var next = [].filter.call(document.querySelectorAll("#danas-u-skupstini [data-hls]"), function (a) { return a.getAttribute("data-izbor") !== current; })[0];
    var go = null;
    if (next) { go = el("button", "dsk-next", word("next").replace("{}", next.getAttribute("data-naziv") || "")); go.type = "button"; go.onclick = function () { next.click(); }; }
    else { go = el("a", "dsk-next", word("schedule")); go.href = "#danas-u-skupstini"; }
    say([el("p", "dsk-stop", word("stopped")), hallOn() ? backButton() : null, go]);
  }
  function live(name, label) {
    var url = streamOf(name);
    if (!url) return;
    stopHls();
    var v = document.createElement("video");
    v.controls = true; v.playsInline = true; v.autoplay = true;
    v.addEventListener("ended", stopped);
    screen.textContent = ""; screen.appendChild(v);  // what played before goes with its sound
    var native = v.canPlayType("application/vnd.apple.mpegurl");
    if (native) {
      v.addEventListener("error", stopped);
      v.src = url;
      var p = v.play(); if (p && p.catch) p.catch(function () {});
      return;
    }
    // hls.js, from this host, once, only now
    load(function () {
      if (!window.Hls || !window.Hls.isSupported()) { cannot(); return; }
      hls = new window.Hls();
      hls.on(window.Hls.Events.ERROR, function (_, d) { if (d && d.fatal) { stopHls(); stopped(); } });
      hls.loadSource(url); hls.attachMedia(v);
      var p = v.play(); if (p && p.catch) p.catch(function () {});
    }, cannot);
  }
  var loading = null;
  function load(ok, fail) {
    if (window.Hls) { ok(); return; }
    if (loading) { loading.push([ok, fail]); return; }
    loading = [[ok, fail]];
    var s = document.createElement("script");
    s.src = HLS;
    s.onload = function () { loading.forEach(function (f) { f[0](); }); loading = null; };
    s.onerror = function () { loading.forEach(function (f) { f[1](); }); loading = null; };
    document.head.appendChild(s);
  }
  function cannot() {  // a short line, no link elsewhere (2 Dec 2026, the maintainer)
    var box = el("div", "dsk-cant"); box.appendChild(el("p", "", word("no_hls")));
    screen.textContent = ""; screen.appendChild(box);
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("[data-izbor], [data-uzivo], .play.facade, .player .play[data-file], .part[data-file]") : null;
    if (!a) return;
    var id = a.getAttribute("data-izbor") || "sala";
    if (id === "sala" || !a.hasAttribute("data-izbor")) {  // the hall, or the page's own buttons: no line above
      stopHls(); current = "sala"; say([]);
      setTimeout(mark, 0);  // once the hall's player is in
      if (a.classList.contains("dsk-back") || a.classList.contains("dsk-go")) screen.scrollIntoView({ behavior: "smooth", block: "center" });
      return;  // mikrofon.js plays it
    }
    current = id;
    mark();
    if (player.hidden) { player.hidden = false; setTimeout(function () { screen.scrollIntoView({ behavior: "smooth", block: "center" }); }, 0); }
    say([watching(a.getAttribute("data-naziv") || ""), hallOn() ? backButton() : null]);
    if (a.hasAttribute("data-hls")) {
      e.preventDefault();
      live(a.getAttribute("data-hls"), a.getAttribute("data-naziv"));
      if (!a.classList.contains("dsk-k")) screen.scrollIntoView({ behavior: "smooth", block: "center" });  // the chooser is beside it
    } else stopHls();  // a recording (data-file): mikrofon.js plays it in the same player
  });
  // A card's one opening (odbori.card): open and long, its closing at its foot too; closed from there, the page moves by
  // what went, so the card's line stands where the foot was and nothing jumps (2 Dec 2026).
  function foot(d) {
    var b = d.parentNode && d.parentNode.querySelector(":scope > .dsk-a > .dsk-zatvori");
    if (b) b.hidden = !d.open || d.getBoundingClientRect().height < window.innerHeight * 0.6;
  }
  document.addEventListener("toggle", function (e) {
    var d = e.target;
    if (d && d.classList && d.classList.contains("dsk-o")) foot(d);
  }, true);
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest(".dsk-zatvori") : null;
    var li = b && b.closest("li"), d = li && li.querySelector(":scope > .dsk-o");
    if (!d) return;
    var at = b.getBoundingClientRect().top;
    d.open = false;
    var s = d.querySelector(":scope > summary");
    if (s) window.scrollBy(0, s.getBoundingClientRect().top - at);
  });
  // What the player offers follows the part (its <template id="dsk-ponuda">, odbori._offer_now) while nothing plays in
  // it: an event that goes on air is offered, one that goes off is no longer; inside the player's fixed box, so nothing
  // on the page moves. What the screen held at first (the hall's last day) comes back when there is no offer.
  var offered = /dsk-offer|dsk-wait/.test(screen.innerHTML), first = offered ? "" : screen.innerHTML, put = "";
  function idle() { return !screen.querySelector("video, audio, iframe, .dsk-cant"); }
  function follow() {
    var tpl = document.getElementById("dsk-ponuda"), html = tpl ? tpl.innerHTML.trim() : "";
    if (!tpl || !idle() || html === put) return;
    put = html;
    if (html) { screen.innerHTML = html; if (player.classList.contains("dsk-held")) player.hidden = false; }
    else if (/dsk-offer|dsk-wait/.test(screen.innerHTML)) {
      screen.innerHTML = first;
      if (player.classList.contains("dsk-held") && !first) player.hidden = true;
    }
  }
  if (offered) { var t0 = document.getElementById("dsk-ponuda"); put = t0 ? t0.innerHTML.trim() : ""; }
  // The hall goes on after a break while the reader watches something else: not switched for them, a line offers it.
  document.addEventListener("deo", function () {
    follow(); mark();
    var was = stanje; stanje = state();
    if (current !== "sala" && was === "nema_prenosa" && stanje !== "nema_prenosa") {
      var b = backButton("resumed");
      if (b) say([bar && bar.querySelector(".dsk-now"), b]);
    }
  });
})();
