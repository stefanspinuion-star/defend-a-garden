// "Copy" buttons: put data-copy on the clipboard and say so for two seconds.
document.querySelectorAll("button.copy").forEach(function (b) {
  b.addEventListener("click", function () {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(b.getAttribute("data-copy")).then(function () {
      var was = b.textContent;
      b.textContent = b.getAttribute("data-done");
      setTimeout(function () { b.textContent = was; }, 2000);
    }).catch(function () {});
  });
});
