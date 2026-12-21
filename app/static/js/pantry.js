// Filters the ingredient list as you type and keeps a count of what is ticked.
// The form works without this script too.
(function () {
  var search = document.querySelector("[data-pantry-search]");
  var list = document.querySelector("[data-pantry-list]");
  if (!search || !list) { return; }
  var chips = Array.prototype.slice.call(list.querySelectorAll(".pantry-chip"));
  var count = document.querySelector("[data-pantry-count]");
  var empty = document.querySelector("[data-pantry-empty]");
  var limit = 120;

  function update() {
    var ticked = list.querySelectorAll("input:checked").length;
    if (count) { count.textContent = ticked; }
    var boxes = list.querySelectorAll("input[type=checkbox]");
    Array.prototype.forEach.call(boxes, function (box) {
      if (!box.checked) { box.disabled = ticked >= limit; }
    });
  }

  search.addEventListener("input", function () {
    var q = search.value.trim().toLowerCase();
    var shown = 0;
    chips.forEach(function (chip) {
      var match = !q || chip.dataset.name.indexOf(q) !== -1;
      chip.hidden = !match;
      if (match) { shown += 1; }
    });
    if (empty) { empty.hidden = shown !== 0; }
  });
  list.addEventListener("change", update);
  update();
})();
