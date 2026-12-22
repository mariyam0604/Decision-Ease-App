// Wardrobe helpers. Nothing leaves the page except the form you submit.
//  1. Shows a preview of a chosen photo and guesses its main colour, only to pre-select a colour chip.
//  2. Offers "Use my location" where the browser supports it (rounded on the server).
//  3. Asks "are you sure?" before removing a piece.
(function () {
  "use strict";

  function nearestColour(r, g, b, chips) {
    var best = null, bestDistance = Infinity;
    chips.forEach(function (input) {
      var hex = input.getAttribute("data-hex") || "";
      var cr = parseInt(hex.slice(1, 3), 16), cg = parseInt(hex.slice(3, 5), 16), cb = parseInt(hex.slice(5, 7), 16);
      var d = (r - cr) * (r - cr) + (g - cg) * (g - cg) + (b - cb) * (b - cb);
      if (d < bestDistance) { bestDistance = d; best = input; }
    });
    return best;
  }

  var fileInput = document.querySelector("[data-photo-input]");
  var preview = document.querySelector("[data-photo-preview]");
  var guessNote = document.querySelector("[data-colour-guess]");
  var chips = Array.prototype.slice.call(document.querySelectorAll("[data-colour-chips] input[type=radio]"));
  if (fileInput && preview && window.FileReader) {
    fileInput.addEventListener("change", function () {
      var file = fileInput.files && fileInput.files[0];
      if (!file || !/^image\//.test(file.type)) { preview.hidden = true; return; }
      var reader = new FileReader();
      reader.onload = function () {
        preview.src = reader.result;  // a data: address, which the page is allowed to show
        preview.hidden = false;
        var image = new Image();
        image.onload = function () {
          try {
            var size = 32, canvas = document.createElement("canvas");
            canvas.width = canvas.height = size;
            var ctx = canvas.getContext("2d");
            ctx.drawImage(image, 0, 0, size, size);
            // use the middle of the photo, where the clothing usually is
            var data = ctx.getImageData(8, 8, 16, 16).data, r = 0, g = 0, b = 0, n = 0;
            for (var i = 0; i < data.length; i += 4) { r += data[i]; g += data[i + 1]; b += data[i + 2]; n++; }
            var match = nearestColour(r / n, g / n, b / n, chips);
            var chosen = chips.some(function (c) { return c.checked; });
            if (match && !chosen) {
              match.checked = true;
              if (guessNote) { guessNote.textContent = "We guessed the colour from your photo. Change it if it's wrong."; guessNote.hidden = false; }
            }
          } catch (e) { /* no guess: the person picks the colour */ }
        };
        image.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  var locate = document.querySelector("[data-use-location]");
  var styleForm = document.getElementById("style-form");
  if (locate && styleForm && navigator.geolocation) {
    locate.hidden = false;
    locate.addEventListener("click", function () {
      navigator.geolocation.getCurrentPosition(function (pos) {
        styleForm.elements["lat"].value = String(pos.coords.latitude);
        styleForm.elements["lon"].value = String(pos.coords.longitude);
        var action = document.createElement("input");
        action.type = "hidden"; action.name = "action"; action.value = "use_location";
        styleForm.appendChild(action);
        styleForm.submit();
      }, function () { window.alert("We couldn't get your location. You can search for your city instead."); },
      { maximumAge: 600000, timeout: 10000 });
    });
  }

  // While we look up the weather and work out an outfit, stop repeat taps and say something is happening.
  document.querySelectorAll("form[data-busy]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button[type=submit]");
      if (!button || button.disabled) { return; }
      var text = form.getAttribute("data-busy");
      window.setTimeout(function () { button.disabled = true; button.textContent = text; }, 0);
    });
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) { event.preventDefault(); }
    });
  });
})();
