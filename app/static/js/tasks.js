// Tasks helpers. No data leaves the page: this only
//  1. remembers the browser's time zone offset in a small cookie, so "due today" means YOUR today,
//  2. stops the date picker from offering dates in the past, and
//  3. asks "are you sure?" before deleting.
(function () {
  "use strict";
  try {
    var offset = String(new Date().getTimezoneOffset());
    var secure = location.protocol === "https:" ? ";Secure" : "";
    document.cookie = "tz_offset=" + offset + ";path=/;max-age=31536000;SameSite=Lax" + secure;
  } catch (e) { /* cookies blocked: the server falls back to UTC */ }

  var now = new Date();
  var pad = function (n) { return (n < 10 ? "0" : "") + n; };
  var todayText = now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
  document.querySelectorAll("input[type=date][data-min-today]").forEach(function (input) {
    // keep an old date that is already saved, so editing a late task still works
    if (!input.value) { input.min = todayText; }
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) { event.preventDefault(); }
    });
  });
})();
