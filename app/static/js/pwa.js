// Registers the service worker and shows an "Install app" button when the browser allows it.
(function () {
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
    });
  }

  var deferredPrompt = null;
  var button = document.getElementById("install-button");

  window.addEventListener("beforeinstallprompt", function (event) {
    event.preventDefault();
    deferredPrompt = event;
    if (button) { button.hidden = false; }
  });

  if (button) {
    button.addEventListener("click", function () {
      if (!deferredPrompt) { return; }
      deferredPrompt.prompt();
      deferredPrompt.userChoice.finally(function () {
        deferredPrompt = null;
        button.hidden = true;
      });
    });
  }

  window.addEventListener("appinstalled", function () {
    if (button) { button.hidden = true; }
  });
})();
