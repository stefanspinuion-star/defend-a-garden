// Hero slideshow: after the page loads, the other four slides join the first; each shows 8 s and cross-fades
// (CSS .slide.on). The pause button stops it (WCAG 2.2.2); a hidden tab pauses it too. Reduced motion: no autoplay.
(function () {
  var hero = document.querySelector(".hero");
  if (!hero) return;
  var box = hero.querySelector(".slides");
  var tpl = document.getElementById("more-slides");
  var btn = hero.querySelector(".hero-pause");
  if (!box || !tpl || !btn) return;
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (still) return;  // the first picture stays; nothing moves
  var SHOW = 8000, i = 0, timer = null, paused = false;

  function slides() { return box.querySelectorAll(".slide"); }
  function next() {
    var s = slides();
    if (s.length < 2) return;
    var img = s[(i + 1) % s.length].querySelector("img");
    if (!img.complete) return;  // wait for it instead of fading to an empty frame
    s[i].classList.remove("on");
    i = (i + 1) % s.length;
    s[i].classList.add("on");
  }
  function run() { if (!timer && !paused && !document.hidden) timer = setInterval(next, SHOW); }
  function stop() { clearInterval(timer); timer = null; }

  function start() {
    box.appendChild(tpl.content.cloneNode(true));
    btn.hidden = false;
    run();
  }
  btn.addEventListener("click", function () {
    paused = !paused;
    btn.setAttribute("aria-pressed", String(paused));
    hero.classList.toggle("paused", paused);
    if (paused) stop(); else run();
  });
  document.addEventListener("visibilitychange", function () { if (document.hidden) stop(); else run(); });
  if (document.readyState === "complete") start(); else window.addEventListener("load", start, { once: true });
})();
