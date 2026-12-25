// The mikrofon page's script, in both its versions (the live service's page and the site's), inline in each.
(function () {
  // The player (AGENTS.md, principle 5): nothing from YouTube or the archive loads until a click asks for it.
  var screen = document.getElementById("screen");
  if (!screen) return;
  var ARCHIVE = /^https:\/\/arhiva\.videonet\.co\.rs\//, ID = /^[\w-]{6,20}$/;
  function put(el) { screen.textContent = ""; screen.appendChild(el); }
  // A press on the broadcast's ▶ or on its sound told to the site's counter, once per page: a sum per day and hour,
  // nothing with it. Only on the project's own hosts (25 Nov 2026), as in site.js.
  var told = {}, own = /^(mikrofon\.)?zailiprotiv\.rs$/.test(location.hostname);
  function count(what) {
    var api = (document.body.getAttribute("data-api") || "").replace(/\/$/, "");
    if (!own || !what || !/^https:\/\//.test(api) || told[what]) return;
    told[what] = 1;
    try { fetch(api + "/e", { method: "POST", headers: { "content-type": "text/plain" }, body: JSON.stringify({ e: what }), keepalive: true }).catch(function () {}); } catch (e) {}
  }
  // Each checks what it is given itself: whoever calls them, only a YouTube id or an archive file is ever played.
  function yt(id, t) {
    if (!ID.test(id || "")) return;
    var f = document.createElement("iframe");
    // enablejsapi: the player tells the page by messages which moment it shows (the live page's line under it)
    f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + "?autoplay=1&enablejsapi=1&origin=" +
      encodeURIComponent(location.origin) + (t > 0 ? "&start=" + t : "");
    f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    f.allowFullscreen = true;
    f.title = "YouTube";
    put(f);
  }
  // The day's turns with their place in the archive's files (each turn's "▶ snimak"), from the page as it is now:
  // who speaks at a moment of a file, and the turn before or after it.
  function turns(url) {
    var out = [];
    [].forEach.call(document.querySelectorAll("li[id] [data-file][data-t]"), function (a) {
      if (a.getAttribute("data-file") !== url) return;
      var li = a.closest("li"), name = li.querySelector("a[href*='poslanik/']") || null;
      // the line beside the name (the list or the office): not the hours, not "· 3 min", not a link
      var side = [].filter.call(li.children, function (m) {
        return /\b(meta|label)\b/.test(m.className) && m.tagName === "SPAN" && !/^[·\d]/.test(m.textContent.trim());
      })[0];
      var who = name ? name.textContent.trim() : (li.getAttribute("data-ime") || li.textContent.replace(/^[\s\d:–-]+/, "").split("·")[0].trim());
      var said = li.querySelector("details.prepis p");
      out.push({ t: +a.getAttribute("data-t") || 0, who: who, side: li.getAttribute("data-strana") || (side ? side.textContent.trim() : ""),
                 said: said ? said.textContent.trim() : "", li: li });
    });
    return out.sort(function (x, y) { return x.t - y.t; });
  }
  function at(list, sec) { var k = -1; for (var i = 0; i < list.length; i++) if (list[i].t <= sec + 1) k = i; return k; }
  // The lock screen's (and a car's, where the phone shows it) player (22 Nov 2026, the maintainer: the page as an
  // app, to listen in the car): who speaks now, the sitting's day, back and on by 15 and 30 s, and ⏮ ⏭ to the
  // turn before or after. Only for the archive's files, which the page plays itself; YouTube's player keeps its own.
  // The speaker's card while a recording plays (26 Nov 2026, the maintainer: "Da li mozemo povezati karticu govornika
  // sa timelineom"): who spoke at the playback's place, from the day's rows, with the time into that speech; "Na snimku",
  // never "Uživo"; "Između govora" where the place lies in no turn (a turn holds from its start to its end and 3 s).
  // Drawn into #rc, outside the part the live page replaces every five seconds. The live page's script (live.js) uses
  // it for YouTube's broadcast rewound (window.zipCard).
  var rc = document.getElementById("rc"), rcKey = null;
  function rcWord(k) { var w = document.getElementById("rc-w"), e = w && w.querySelector('[data-w="' + k + '"]'); return e ? e.textContent : ""; }
  function mmss(s) {
    s = Math.max(0, Math.floor(s)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
    return (h ? h + ":" + (m < 10 ? "0" : "") : "") + m + ":" + (x < 10 ? "0" : "") + x;
  }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function rcDay() {
    var d = document.getElementById("deo");
    return (d && d.getAttribute("data-dan-ime")) || rcWord("dan");
  }
  function rcOff() {
    if (!rc) return;
    rc.hidden = true; rcKey = null;
    document.documentElement.classList.remove("rec-on");
  }
  // li: the turn's row, or null between speeches; into: seconds into that turn
  function rcShow(li, into) {
    if (!rc) return;
    var key = li ? li.id : "-";
    if (key !== rcKey) {
      rcKey = key;
      rc.textContent = "";
      var lc = li && li.getAttribute("data-lc");
      rc.className = "rc" + (lc ? " lc-" + lc : "");
      var t = li && (li.querySelector(".time") || li.querySelector(".label"));
      var at = t && (t.textContent.match(/\d{1,2}:\d{2}/) || [""])[0];
      var top = el("p", "rc-k", rcWord("na") + " · " + rcDay() + (at ? " " + rcWord("u") + " " + at : ""));
      rc.appendChild(top);
      var sr = el("p", "rc-sr");
      sr.setAttribute("aria-live", "polite");
      if (!li) {
        rc.appendChild(el("p", "rc-btw", rcWord("izmedju")));
        sr.textContent = rcWord("na") + ": " + rcWord("izmedju");
      } else {
        var h = el("div", "rc-h"), name = li.querySelector(".ko a") || li.querySelector(".ko");
        var who = name ? name.textContent.trim() : (li.getAttribute("data-ime") || "");
        var img = li.querySelector("img.tf"), adresa = li.getAttribute("data-adresa");
        if (img) {
          var ph = el("a", "rc-ph"), pic = document.createElement("img");
          pic.src = img.getAttribute("src"); pic.alt = ""; pic.width = 56; pic.height = 75;
          ph.appendChild(pic);
          if (name && name.href) ph.href = name.href + "#funkcije";
          if (adresa && rc.getAttribute("data-o")) {  // the sheet "O govorniku" on the live page (live.js)
            ph.setAttribute("data-og-rec", adresa);
            ph.setAttribute("aria-label", rcWord("og") + ": " + who);
            ph.appendChild(el("span", "ph-i", rcWord("i")));
            ph.lastChild.setAttribute("aria-hidden", "true");
          }
          h.appendChild(ph);
        }
        var body = el("div", "rc-b"), w = el("p", "rc-who");
        if (name && name.href) { var a = el("a", "", who); a.href = name.href; w.appendChild(a); } else w.textContent = who;
        body.appendChild(w);
        var side = li.getAttribute("data-strana") || "";
        if (!side) {
          var lab = [].filter.call(li.querySelectorAll(":scope > .label"), function (m) { return !/^[·\d]/.test(m.textContent.trim()) && !/Povreda|Повреда/.test(m.textContent); })[0];
          side = lab ? lab.textContent.trim() : "";
        }
        if (side) { var sd = el("p", "rc-side"); sd.appendChild(el("i")); sd.lastChild.setAttribute("aria-hidden", "true"); sd.appendChild(document.createTextNode(side)); body.appendChild(sd); }
        var c = el("p", "rc-clk"); c.appendChild(el("b", "rc-t", ""));
        var pov = li.getAttribute("data-povreda");
        if (pov !== null) {  // a point of order: the notes' label, or the live rule's on a day from the live record
          var lbl = el("span", "rc-pov", "· " + rcWord("pov"));
          // only the Rules' article numbers, and a link only to the site's own page of the Rules
          var ns = (pov ? pov.split(",") : []).map(Number).filter(function (n) { return n >= 1 && n <= 298 && n === Math.floor(n); });
          // the link's base is one of the site's own addresses of its page of the Rules, picked, never the attribute itself
          var asked = rc.getAttribute("data-clan"), clan = "";
          ["https://zailiprotiv.rs/poslovnik-clanovi#clan-", "https://zailiprotiv.rs/cir/poslovnik-clanovi#clan-",
           "poslovnik-clanovi.html#clan-", "../poslovnik-clanovi.html#clan-", "../../poslovnik-clanovi.html#clan-"]
            .forEach(function (k) { if (k === asked) clan = k; });
          c.appendChild(lbl);
          if (ns.length) {  // each part kept whole, the line breaking only between them
            var cl = el("span", "rc-pov", " · " + rcWord("cl") + " ");
            ns.forEach(function (n, i) {
              var a2 = el("a", "", String(n)); if (clan) a2.href = clan + String(n); cl.appendChild(a2);
              if (i < ns.length - 2) cl.appendChild(document.createTextNode(", "));
              else if (i === ns.length - 2) cl.appendChild(document.createTextNode(" " + rcWord("i") + " "));
            });
            c.appendChild(document.createTextNode(" "));
            c.appendChild(cl);
          }
        }
        body.appendChild(c);
        h.appendChild(body);
        rc.appendChild(h);
        sr.textContent = rcWord("na") + ": " + who + (side ? ", " + side : "");
      }
      rc.appendChild(sr);
    }
    var clk = rc.querySelector(".rc-t");
    if (clk) { var txt = mmss(into); if (clk.textContent !== txt) clk.textContent = txt; }
    if (rc.hidden) { rc.hidden = false; document.documentElement.classList.add("rec-on"); }
  }
  // The row holding a second of a file: the last begun by then, while it lasts (its length from the record, and 3 s)
  function holding(list, sec) {
    var k = at(list, sec), x = k >= 0 ? list[k] : null;
    if (!x) return null;
    var len = (+x.li.getAttribute("data-do") || 0) - (+x.li.getAttribute("data-od") || 0);
    return len > 0 && sec > x.t + len + 3 ? null : x;
  }
  if (typeof window !== "undefined") window.zipCard = { show: rcShow, off: rcOff };
  var title = (document.querySelector("h1") || {}).textContent || "Narodna skupština";
  var day = document.querySelector(".sec-h h2, main h2");
  function session(v, url) {
    // a browser with no lock-screen player still gets the marked row and the card
    var ms = "mediaSession" in navigator ? navigator.mediaSession : { setActionHandler: function () {} }, shown = null;
    function now() {
      var list = turns(url), k = at(list, v.currentTime), x = k >= 0 ? list[k] : null;
      if (v.tagName === "VIDEO") { var y = holding(list, v.currentTime); rcShow(y ? y.li : null, y ? v.currentTime - y.t : 0); }
      var key = x ? x.who + "|" + x.t : "";
      if (key !== shown) {
        shown = key;
        try {
          ms.metadata = new MediaMetadata({ title: x ? x.who : title.trim(), artist: x && x.side ? x.side : "Narodna skupština",
            album: (day ? day.textContent.trim() + " · " : "") + "Za ili Protiv",
            artwork: [{ src: "/ikona-512.png", sizes: "512x512", type: "image/png" }] });
        } catch (e) {}
        var card = screen.querySelector(".listen-now");
        if (card) {
          card.querySelector("b").textContent = x ? x.who : "";
          card.querySelector("span").textContent = x && x.side ? x.side : "";
          var p = card.querySelector("p"); p.textContent = x && x.said ? x.said.slice(0, 400) + (x.said.length > 400 ? " …" : "") : ""; p.hidden = !p.textContent;
        }
        [].forEach.call(document.querySelectorAll("li.now-playing"), function (li) { li.classList.remove("now-playing"); });
        if (x) x.li.classList.add("now-playing");
      }
      if (ms.setPositionState && isFinite(v.duration) && v.duration > 0) {
        try { ms.setPositionState({ duration: v.duration, position: Math.min(v.currentTime, v.duration), playbackRate: v.playbackRate || 1 }); } catch (e) {}
      }
    }
    function turn(step) {  // ⏭ the next turn; ⏮ the start of this one, or the one before when just begun
      var list = turns(url), k = at(list, v.currentTime);
      var to = step > 0 ? k + 1 : (k >= 0 && v.currentTime - list[k].t > 5 ? k : k - 1);
      if (to >= 0 && to < list.length) v.currentTime = list[to].t;
    }
    var h = { play: function () { v.play(); }, pause: function () { v.pause(); },
              seekbackward: function (d) { v.currentTime = Math.max(0, v.currentTime - ((d && d.seekOffset) || 15)); },
              seekforward: function (d) { v.currentTime = v.currentTime + ((d && d.seekOffset) || 30); },
              seekto: function (d) { if (d && typeof d.seekTime === "number") v.currentTime = d.seekTime; },
              previoustrack: function () { turn(-1); }, nexttrack: function () { turn(1); } };
    Object.keys(h).forEach(function (k) { try { ms.setActionHandler(k, h[k]); } catch (e) {} });
    var last = 0;
    v.addEventListener("timeupdate", function () { var n = Date.now(); if (n - last > 1000) { last = n; now(); } });
    v.addEventListener("seeked", now);  // a seek, ⏮ ⏭ or a shared speech: the card at once
    v.addEventListener("play", function () { ms.playbackState = "playing"; now(); });
    v.addEventListener("pause", function () { ms.playbackState = "paused"; });
  }
  // Only the sound ("Slušaj zvuk"): the same file in an <audio>, which a phone keeps playing with the screen locked,
  // and over it who speaks and, where the page has it, the automatic transcript of that turn.
  function listenNow(box, label) {
    var line = document.createElement("div");
    line.className = "listen-now";
    if (label) {
      var heading = document.createElement("i");
      heading.className = "listen-k";
      heading.textContent = label;
      line.appendChild(heading);
    }
    line.appendChild(document.createElement("b"));
    line.appendChild(document.createElement("span"));
    var note = document.createElement("p");
    note.hidden = true;
    line.appendChild(note);
    box.appendChild(line);
  }
  function file(url, t, sound) {
    if (!ARCHIVE.test(url || "")) return;
    var v = screen.querySelector("video, audio");
    if (sound === undefined) sound = !!(v && v.tagName === "AUDIO");  // a turn's ▶ keeps the way the day is played
    if (!v || v.getAttribute("src") !== url || (v.tagName === "AUDIO") !== sound) {
      v = document.createElement(sound ? "audio" : "video");
      v.controls = true; v.preload = "metadata";
      if (!sound) v.playsInline = true;
      v.setAttribute("src", url);
      v.addEventListener("ended", function () {  // a day in several files: on to the next one
        var parts = document.querySelectorAll(".part[data-file]");
        for (var i = 0; i < parts.length - 1; i++) if (parts[i].getAttribute("data-file") === url) { file(parts[i + 1].getAttribute("data-file"), 0, sound); return; }
        rcOff();  // the day's recording is over: the card goes
      });
      if (sound) {
        var box = document.createElement("div");
        box.className = "listen-box";
        listenNow(box);
        box.appendChild(v);
        put(box);
      } else put(v);
      session(v, url);
    }
    var parts = document.querySelectorAll(".part[data-file]");
    for (var j = 0; j < parts.length; j++) parts[j].classList.toggle("on", parts[j].getAttribute("data-file") === url);
    var go = function () { v.currentTime = t || 0; var p = v.play(); if (p && p.catch) p.catch(function () {}); };
    if (v.readyState >= 1) go(); else v.addEventListener("loadedmetadata", go, { once: true });
  }
  // The live sound, ours (live/uzivo/slusaj.py): only that one address, on this page's own host. Who speaks comes
  // from the page's part, which is asked again every 5 s; the lock screen's player says it too.
  function sound(url) {
    var local = "/slusaj/z.m3u8", remote = "https://zvuk.zailiprotiv.rs/uzivo/z.m3u8";
    if (url !== local && url !== remote) return;
    var box = document.createElement("div"), v = document.createElement("audio");
    box.className = "listen-box";
    listenNow(box, "🎧 " + (document.documentElement.lang === "sr-Cyrl" ? "Само звук, уживо" : "Samo zvuk, uživo"));
    v.controls = true; v.preload = "none"; v.src = url === remote ? remote : local;
    box.appendChild(v);
    put(box);
    var shown = "";
    function now() {
      if (!screen.contains(v)) { clearInterval(timer); return; }
      var w = document.querySelector("#deo .who"), s = document.querySelector("#deo .side");
      var who = w ? w.textContent.trim() : "", side = s ? s.textContent.trim() : "";
      box.querySelector("b").textContent = who; box.querySelector("span").textContent = side;
      if ("mediaSession" in navigator && who + side !== shown) {
        shown = who + side;
        try {
          navigator.mediaSession.metadata = new MediaMetadata({ title: who || "Narodna skupština", artist: side || "Narodna skupština",
            album: "Skupština uživo · Za ili Protiv", artwork: [{ src: "/ikona-512.png", sizes: "512x512", type: "image/png" }] });
        } catch (e) {}
      }
    }
    var timer = setInterval(now, 2000);
    now();
    var p = v.play(); if (p && p.catch) p.catch(function () {});
  }
  // The button under the broadcast swaps: while our sound plays it offers the picture, while the picture plays the
  // sound, so that either is one press away (22 Nov 2026, the maintainer: "probati i jednu i drugu opciju").
  var swap = document.querySelector(".listen-live"), facade = document.querySelector(".play.facade");
  var liveSound = swap ? swap.getAttribute("data-uzivo") : "", listenNodes = swap ? Array.from(swap.childNodes) : [], watchText = facade ? facade.getAttribute("data-text") || "" : "";
  function offer(picture) {
    if (!swap || !facade) return;
    if (picture) { swap.removeAttribute("data-uzivo"); swap.setAttribute("data-yt", facade.getAttribute("data-yt")); swap.setAttribute("data-t", "0"); swap.setAttribute("data-e", facade.getAttribute("data-e") || ""); swap.textContent = watchText; }
    else { swap.removeAttribute("data-yt"); swap.removeAttribute("data-e"); swap.setAttribute("data-uzivo", liveSound); swap.replaceChildren(...listenNodes); }
  }
  document.addEventListener("click", function (e) {
    var live = e.target.closest ? e.target.closest("[data-uzivo]") : null;
    if (live) { e.preventDefault(); sound(live.getAttribute("data-uzivo")); offer(true); count("mikrofon.slusaj"); screen.scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    var a = e.target.closest ? e.target.closest("[data-file], [data-yt]") : null;
    if (!a) return;
    var url = a.getAttribute("data-file"), id = a.getAttribute("data-yt"), t = +a.getAttribute("data-t") || 0;
    if (url ? !ARCHIVE.test(url) : !ID.test(id || "")) return;
    e.preventDefault();
    count(a.getAttribute("data-e"));  // before the swap button is the sound's again
    if (url) file(url, t, a.hasAttribute("data-zvuk") ? true : undefined); else { yt(id, t); offer(false); }
    if (!screen.contains(a)) screen.scrollIntoView({ behavior: "smooth", block: "center" });
  });
})();
(function () {
  // The quiz: one question at a time, like the site's quiz; a score and a share at the end. Without the script
  // every question shows, each answer under "Odgovor". All the words are in the page, none in here.
  var box = document.getElementById("mq");
  if (!box) return;
  var qs = Array.prototype.slice.call(box.querySelectorAll(".mq-q")), end = box.querySelector(".mq-end");
  var strip = box.querySelector(".mq-strip"), marks = strip ? Array.prototype.slice.call(strip.querySelectorAll("button")) : [];
  var got = 0, done = 0, at = 0, timer = null, AUTO = 4000;
  box.classList.add("on");
  if (strip) strip.hidden = false;
  function show(i) {
    at = i;
    qs.forEach(function (q, k) { q.hidden = k !== i; });
    end.hidden = i !== qs.length;
    marks.forEach(function (m, k) { m.classList.toggle("mq-now", k === i); });
  }
  function stay() { clearTimeout(timer); var r = box.querySelector(".mq-auto.run"); if (r) r.classList.remove("run"); }
  function next(i) {
    stay();
    show(Math.min(i + 1, qs.length));
    if (box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: "start" });
  }
  qs.forEach(function (q, i) {
    q.querySelectorAll(".mq-o").forEach(function (b) {
      b.addEventListener("click", function () {
        if (q.classList.contains("done")) return;
        var a = +q.getAttribute("data-a"), ok = +b.getAttribute("data-i") === a;
        q.querySelectorAll(".mq-o")[a].classList.add("right");
        if (!ok) b.classList.add("wrong");
        q.classList.add("done", ok ? "ok" : "miss");
        q.querySelector("details").open = true;
        if (ok) got++;
        done++;
        if (marks[i]) marks[i].classList.add(ok ? "m-ok" : "m-miss");
        box.querySelectorAll(".mq-got").forEach(function (g) { g.textContent = got; });
        if (done === qs.length) {
          var key = got === qs.length ? "all" : got ? "some" : "none";
          end.querySelectorAll("[data-k]").forEach(function (p) { p.hidden = p.getAttribute("data-k") !== key; });
        }
        var bar = q.querySelector(".mq-auto");
        if (bar) { void bar.offsetWidth; bar.classList.add("run"); }
        timer = setTimeout(function () { if (at === i) next(i); }, AUTO);
      });
    });
    q.querySelector(".mq-go").addEventListener("click", function () { next(i); });
    ["pointerdown", "keydown", "touchstart"].forEach(function (ev) {
      q.querySelector(".mq-why").addEventListener(ev, function (e) { if (!e.target.closest(".mq-go")) stay(); }, { passive: true });
    });
  });
  marks.forEach(function (m, k) { m.addEventListener("click", function () { stay(); show(k); }); });
  end.querySelector(".mq-again").addEventListener("click", function () {
    got = done = 0;
    qs.forEach(function (q) {
      q.classList.remove("done", "ok", "miss");
      q.querySelector("details").open = false;
      q.querySelectorAll(".mq-o").forEach(function (b) { b.classList.remove("right", "wrong"); });
    });
    marks.forEach(function (m) { m.classList.remove("m-ok", "m-miss"); });
    end.querySelectorAll("[data-k]").forEach(function (p) { p.hidden = true; });
    box.querySelectorAll(".mq-got").forEach(function (g) { g.textContent = 0; });
    show(0);
  });
  end.querySelector(".mq-share").addEventListener("click", function () {
    var text = end.querySelector(".mq-share-text").textContent.replace(/\s+/g, " ").trim(), url = location.href.split("#")[0];
    var said = end.querySelector(".mq-shared");
    if (navigator.share) navigator.share({ text: text, url: url }).catch(function () {});
    else if (navigator.clipboard) navigator.clipboard.writeText(text + " " + url).then(function () { said.hidden = false; });
  });
  show(0);
})();

// A finished speech by its own link (25 Nov 2026, the maintainer; live/uzivo/deljenje.py): "podeli" beside a turn hands on
// the address of the second it began (/govor/<second> on the live page, #govor-<second> on the site's page of the day),
// by the share sheet or copied; opened, that address puts one button for that speech in the player's place. The place in
// the recording is the row's own, never the address's: of the address only a number is taken.
// On arrival the speech starts by itself (the maintainer, 25 Nov 2026: the one exception to "only on a click", for who
// opened a link to a speech), where the browser lets a page sound without a press; elsewhere the button waits for one,
// and until then nothing of YouTube's or the archive's is loaded.
(function () {
  "use strict";
  var words = document.getElementById("deljen");
  if (!words) return;
  var START = true;  // false: only on a press
  var SILENCE = "data:audio/wav;base64,UklGRsQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YaAAAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICA";  // 20 ms of nothing, to ask the browser whether it lets a page sound
  var NEAR = 10;  // seconds, as deljenje.NEAR
  function w(k) { var el = words.querySelector('[data-w="' + k + '"]'); return el ? el.textContent.trim() : ""; }
  function clock(sec) { return new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Belgrade" }).format(new Date(sec * 1000)); }
  function who(li) { var k = li.querySelector(".ko"); return k ? k.textContent.trim() : ""; }
  function when(li) { return w("d") + " " + clock(+li.getAttribute("data-od")); }
  // The turn a second means: the one beginning nearest within NEAR, else the one that holds it (then from that second on).
  function turnAt(sec) {
    var near = null, holds = null;
    [].forEach.call(document.querySelectorAll("li[data-od][data-do]"), function (li) {
      var od = +li.getAttribute("data-od"), d = Math.abs(od - sec);
      if (d <= NEAR && (!near || d < near.d || (d === near.d && od < near.od))) near = { li: li, od: od, d: d, into: 0 };
      if (od <= sec && sec <= +li.getAttribute("data-do") && (!holds || od < holds.od)) holds = { li: li, od: od, into: sec - od };
    });
    return near || holds;
  }
  function asked() {
    var m = /^\/(?:cir\/)?govor\/(\d{10})$/.exec(location.pathname || "") || /^#govor-(\d{10})$/.exec(location.hash || "");
    var old = m ? null : /^#g(\d{10})$/.exec(location.hash || "");  // a turn's own place in the page: only when it is gone
    return m ? +m[1] : old && !document.getElementById("g" + old[1]) ? +old[1] : 0;
  }
  function el(tag, cls, text) { var x = document.createElement(tag); x.className = cls; x.textContent = text || ""; return x; }
  // Starts the button's speech, if the browser says yes; not in a tab nobody looks at, and not over a press made meanwhile.
  function start(b) {
    if (document.hidden) {
      document.addEventListener("visibilitychange", function () { start(b); }, { once: true });
      return;
    }
    var a = new Audio(SILENCE), p = a.play();
    if (p && p.then) p.then(function () { a.pause(); if (document.contains(b)) b.click(); }, function () {});
  }
  var last = null, gone = null;  // the second last put on the page; the note that there is no recording yet
  function show() {
    var sec = asked(), x = sec ? turnAt(sec) : null;
    [].forEach.call(document.querySelectorAll("li.govor-on"), function (li) { if (!x || li !== x.li) li.classList.remove("govor-on"); });
    if (!x) return;
    x.li.classList.add("govor-on");
    var first = last !== sec, screen = document.getElementById("screen"), fold = x.li.closest("details");
    last = sec;
    if (first && fold) fold.open = true;
    var place = x.li.querySelector("[data-file][data-t], [data-yt][data-t]");
    if (!place || !screen) {
      if (!gone) { gone = el("p", "govor-no"); words.parentNode.insertBefore(gone, words); }
      var told = who(x.li) + ", " + when(x.li) + ". " + w("n");
      if (gone.textContent !== told) gone.textContent = told;  // as text, never as markup
      if (first && location.hash) gone.scrollIntoView({ block: "center" });
      return;
    }
    if (gone) { gone.remove(); gone = null; }
    var made = screen.querySelector(".play.govor");
    if (!made && !first && screen.querySelector("iframe, video, audio")) return;  // it plays: nothing is taken from under it
    var key = place.getAttribute("data-file") ? "data-file" : "data-yt", t = String((+place.getAttribute("data-t") || 0) + x.into);
    if (made && made.getAttribute("data-t") === t && made.getAttribute(key) === place.getAttribute(key)) return;
    var live = screen.querySelector(".play.facade[data-yt]:not(.govor)");  // the broadcast's own button gives way: a link leads back
    var b = el("button", "play facade govor"), box = el("span", "fx"), name = who(x.li), at = when(x.li);
    b.type = "button";
    b.setAttribute(key, place.getAttribute(key));
    b.setAttribute("data-t", t);
    b.setAttribute("aria-label", w("p") + ": " + name + ", " + at);
    box.appendChild(el("b", "fx-ko", name));
    box.appendChild(el("span", "fx-kad", at));
    b.appendChild(box);
    b.appendChild(el("span", "fx-pill", "▶ " + w("p")));
    screen.textContent = "";
    screen.appendChild(b);
    var back = words.querySelector('a[data-w="l"]');
    if (live && back) { back.hidden = false; back.className = "govor-live"; words.parentNode.insertBefore(back, words); }
    if (first && location.hash) screen.scrollIntoView({ block: "center" });
    if (first && START) start(b);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest(".share-turn") : null, li = b && b.closest("li");
    if (!li) return;
    var url = new URL(b.getAttribute("data-share") || "", location.href).href;
    var text = who(li) + ", " + when(li) + ", " + w("s"), label = b.querySelector("span") || b, done = w("c");
    if (navigator.share) { navigator.share({ text: text, url: url }).catch(function () {}); return; }
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text + " " + url).then(function () {
      var was = label.textContent;
      if (was === done) return;
      label.textContent = done;
      setTimeout(function () { label.textContent = was; }, 3000);
    }).catch(function () {});
  });
  document.addEventListener("deo", show);  // the live page's part was replaced (live.js)
  window.addEventListener("hashchange", show);
  show();
})();
