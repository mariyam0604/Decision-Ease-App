// Cooking timers and "keep the screen awake while cooking". Everything works without this
// script too; it only adds convenience.
(function () {
  var wakeLock = null;

  function requestWakeLock() {
    if (!("wakeLock" in navigator)) { return; }
    navigator.wakeLock.request("screen").then(function (lock) { wakeLock = lock; }).catch(function () {});
  }
  requestWakeLock();
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible" && wakeLock === null) { requestWakeLock(); }
    if (document.visibilityState === "visible" && wakeLock && wakeLock.released) { requestWakeLock(); }
  });

  function format(seconds) {
    var m = Math.floor(seconds / 60), s = seconds % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  document.querySelectorAll(".timer-btn").forEach(function (button) {
    var display = button.nextElementSibling;
    var originalLabel = button.textContent;
    var state = "idle";   // idle -> running -> done -> idle
    var interval = null;

    function reset() {
      if (interval) { clearInterval(interval); interval = null; }
      state = "idle";
      button.textContent = originalLabel;
      button.className = "timer-btn";
      display.textContent = "";
    }

    function start() {
      var endsAt = Date.now() + Number(button.dataset.minutes) * 60 * 1000;
      state = "running";
      button.textContent = "Cancel timer";
      button.className = "timer-btn running";

      function tick() {
        var left = Math.max(0, Math.round((endsAt - Date.now()) / 1000));
        display.textContent = format(left);
        if (left === 0) {
          clearInterval(interval); interval = null;
          state = "done";
          button.textContent = "Time's up. Tap to reset";
          button.className = "timer-btn done";
          try { if (navigator.vibrate) { navigator.vibrate([300, 150, 300, 150, 300]); } } catch (e) {}
        }
      }
      tick();
      interval = setInterval(tick, 500);
    }

    button.addEventListener("click", function () {
      if (state === "idle") { start(); } else { reset(); }
    });
  });
})();
