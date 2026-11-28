/* @ds-bundle: {"format":4,"namespace":"PetitsPlans","components":[{"name":"Logo"},{"name":"Button"},{"name":"FilterChip"},{"name":"CategoryTag"},{"name":"Badge"},{"name":"EventCard"},{"name":"MapPin"}]} */
(function () {
  var categories = {
    cultura: { label: "Cultura", token: "lila" },
    natura: { label: "Natura", token: "pi" },
    platja: { label: "Platja i aigua", token: "mar" },
    esport: { label: "Esport", token: "posta" },
    festes: { label: "Festes i fires", token: "sol" },
    tallers: { label: "Tallers i lectura", token: "ametller" }
  };
  function priceLabel(eur) {
    if (eur === 0 || eur === null || eur === undefined) return "Gratuït";
    var s = Number(eur).toFixed(2).replace(/\.00$/, "").replace(".", ",");
    return s + " €";
  }
  function ageLabel(min, max) {
    if ((min === null || min === undefined) && (max === null || max === undefined)) return "Totes les edats";
    if (max === null || max === undefined) return "A partir de " + min + " anys";
    return (min || 0) + "–" + max + " anys";
  }
  function timeLabel(h, m) {
    return h + "." + (m < 10 ? "0" + m : m) + " h";
  }
  window.PetitsPlans = {
    categories: categories,
    priceLabel: priceLabel,
    ageLabel: ageLabel,
    timeLabel: timeLabel,
    classFor: function (cat) { return "pp-tag pp-tag--" + cat; }
  };
})();
