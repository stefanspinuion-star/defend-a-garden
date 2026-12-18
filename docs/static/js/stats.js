// Live plaque: numbers from stats.json (written by the Pages workflow every 30 min). Shows visits, and players
// now only when someone is in the garden; hides itself when the file is missing or older than 3 hours.
(function () {
  var box = document.querySelector(".plaque");
  if (!box || !window.fetch) return;
  fetch(box.getAttribute("data-src"), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (s) {
    if (!s || !s.at || typeof s.visits !== "number" || typeof s.playing !== "number" || Date.now() - Date.parse(s.at) > 3 * 3600 * 1000) return;
    var fmt = new Intl.NumberFormat(document.documentElement.lang);
    var parts = [];
    if (s.playing > 0) parts.push(box.getAttribute("data-playing").replace("{n}", fmt.format(s.playing)));
    parts.push(box.getAttribute("data-visits").replace("{n}", fmt.format(s.visits)));
    box.querySelector("span").textContent = parts.join(" · ");
    box.hidden = false;
  }).catch(function () {});
})();
