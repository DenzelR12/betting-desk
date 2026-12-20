/* Betting Desk: mobile / tablet UX layer (Claude, Dec 20 2026).
   Display only: moves and folds existing sections. Never edits data,
   grades, caps, filters or set math. Load with <script> at end of body. */
(function () {
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  var phone = function () { return window.matchMedia("(max-width: 720px)").matches; };

  // 1. Un-nest sections. #opportunities was missing its </section>, so every
  //    later section was inside it. Lift them back out, in order.
  var opp = $("#opportunities");
  if (opp) {
    var anchor = opp;
    $$("section.block", opp).forEach(function (s) {
      if (s.parentElement === opp) { anchor.parentNode.insertBefore(s, anchor.nextSibling); anchor = s; }
    });
  }

  // 2. Best first: Best Picks of the Day goes straight under the glance,
  //    ahead of Opportunities, Upset Watch and Role Change.
  var best = $("#best");
  if (best && opp && opp.parentNode) opp.parentNode.insertBefore(best, opp);
  var navBest = $$('.topnav a[href="#best"], nav.side a[href="#best"]');
  navBest.forEach(function (a) { a.parentNode.insertBefore(a, a.parentNode.firstElementChild && a.parentNode.firstElementChild.nextSibling); });

  // 3. Sticky offsets measured, not guessed.
  function measure() {
    var nav = $(".topnav"), tb = $("#bd-toolbar");
    var navH = nav && getComputedStyle(nav).display !== "none" ? nav.getBoundingClientRect().height : 0;
    var tbH = tb ? tb.getBoundingClientRect().height : 0;
    document.documentElement.style.setProperty("--mux-nav", Math.round(navH) + "px");
    document.documentElement.style.setProperty("--mux-sticky", Math.round(navH + tbH + 16) + "px");
  }
  measure(); window.addEventListener("resize", measure);

  // 4. Nav jump opens a collapsed section instead of landing on a closed header.
  $$('.topnav a[href^="#"], nav.side a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function () {
      var t = document.getElementById(a.getAttribute("href").slice(1));
      var h = t && $("h2.bd-collapsible", t);
      if (h && h.getAttribute("aria-expanded") === "false") h.click();
    });
  });

  // 5. Clamp very long sections on every device: show the top, "Show all" for the rest.
  //    Filters or search drop the clamp so matches are never hidden.
  var CLAMP = ["upsets", "rolechange", "opportunities", "matchups", "board", "teampicks", "help", "eod"];
  var clamps = [];
  function clampAll() {
    var maxH = Math.round(window.innerHeight * (phone() ? 2.2 : 1.8));
    document.documentElement.style.setProperty("--mux-max", maxH + "px");
    CLAMP.forEach(function (id) {
      var s = document.getElementById(id);
      if (!s || s.dataset.muxDone) return;
      var body = $(".bd-sect-body", s) || s;
      var target = body === s ? null : body;
      if (!target) {
        target = document.createElement("div");
        var h2 = $("h2.secttl", s);
        $$(":scope > *", s).forEach(function (k) { if (k !== h2) target.appendChild(k); });
        s.appendChild(target);
      }
      if (target.scrollHeight < maxH * 1.3) return;
      s.dataset.muxDone = "1";
      target.classList.add("mux-clamp");
      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "mux-more";
      var label = (($("h2.secttl", s) || {}).textContent || "section").split("\u2014")[0].trim();
      btn.textContent = "Show all " + label;
      btn.addEventListener("click", function () {
        var open = target.classList.toggle("mux-clamp") === false;
        btn.textContent = open ? "Show less" : "Show all " + label;
        if (!open) s.scrollIntoView({ block: "start" });
      });
      target.parentNode.insertBefore(btn, target.nextSibling);
      clamps.push([target, btn]);
    });
  }
  function filtersOn() {
    var q = $("#bd-q");
    return (q && q.value.trim()) || $$("#bd-chips .bd-chip.on").some(function (c) { return c.getAttribute("data-lg") !== ""; });
  }
  function syncFilters() {
    var on = filtersOn();
    clamps.forEach(function (p) {
      p[0].classList.toggle("mux-clamp", !on && p[1].textContent.indexOf("Show all") === 0);
      p[1].style.display = on ? "none" : "";
    });
  }
  // Renderers fill sections after load; clamp once content exists.
  setTimeout(clampAll, 600); setTimeout(clampAll, 2500);
  document.addEventListener("input", function (e) { if (e.target && e.target.id === "bd-q") setTimeout(syncFilters, 50); });
  document.addEventListener("click", function (e) { if (e.target && e.target.closest && e.target.closest("#bd-chips, #bd-clear")) setTimeout(syncFilters, 50); });

  // 6. Highlight where you are in the nav, and keep that chip in view.
  var links = $$(".topnav a[href^='#']");
  if ("IntersectionObserver" in window && links.length) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a) {
          var on = a.getAttribute("href") === "#" + e.target.id;
          a.classList.toggle("mux-here", on);
          if (on && phone()) a.scrollIntoView({ inline: "center", block: "nearest" });
        });
      });
    }, { rootMargin: "-30% 0px -65% 0px" });
    links.forEach(function (a) { var t = document.getElementById(a.getAttribute("href").slice(1)); if (t) io.observe(t); });
  }

  // 7. Back to top.
  var top = document.createElement("button");
  top.type = "button"; top.className = "mux-top"; top.setAttribute("aria-label", "Back to top"); top.textContent = "\u2191";
  top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  document.body.appendChild(top);
  window.addEventListener("scroll", function () { top.classList.toggle("show", window.scrollY > window.innerHeight * 1.5); }, { passive: true });
})();
