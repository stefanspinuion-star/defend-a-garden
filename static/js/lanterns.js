// Hero lanterns: a tap lights or puts out one, and the lamps of the scene behind them follow (--lit, 0..1: how many burn);
// when all burn, the hint says the garden is ready for the night.
// Hidden without JavaScript (the buttons would do nothing). Nothing is stored or sent.
(function () {
  var box = document.querySelector(".lanterns");
  if (!box) return;
  var lamps = box.querySelectorAll(".lantern");
  var hint = box.querySelector(".lantern-hint");
  var first = hint ? hint.textContent : "";
  var scene = document.querySelector(".scene");
  box.hidden = false;
  Array.prototype.forEach.call(lamps, function (lamp) {
    lamp.addEventListener("click", function () {
      var lit = lamp.getAttribute("aria-pressed") !== "true";
      lamp.setAttribute("aria-pressed", String(lit));
      var all = box.querySelectorAll('.lantern[aria-pressed="true"]').length === lamps.length;
      var n = box.querySelectorAll('.lantern[aria-pressed="true"]').length;
      if (scene) scene.style.setProperty("--lit", String(n / lamps.length));
      box.classList.toggle("all-lit", all);
      if (hint) hint.textContent = all ? box.getAttribute("data-done") : first;
    });
  });
})();
