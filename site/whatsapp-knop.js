/*
  Zwevende WhatsApp-knop voor raakpunt.com.
  Opent een chat met Daan via wa.me; er wordt niets van WhatsApp of Meta
  op de site geladen, dus geen cookies of externe scripts.
  Nummer of openingszin aanpassen? Alleen hier.
*/
(function () {
  var NUMMER = "31624504833";

  var pad = location.pathname.toLowerCase();
  var tekst = "Hoi Daan, ik kom via raakpunt.com en heb een vraag.";
  if (/vertrouwens/.test(pad)) {
    tekst = "Hoi Daan, ik kom via raakpunt.com en heb een vraag over extern vertrouwenspersoon voor onze organisatie.";
  } else if (/tender|inschrijven|aanbesteding/.test(pad)) {
    tekst = "Hoi Daan, ik kom via raakpunt.com en heb een vraag over een aanbesteding.";
  } else if (/organisatieadvies/.test(pad)) {
    tekst = "Hoi Daan, ik kom via raakpunt.com en heb een vraag over organisatieadvies.";
  } else if (/coaching/.test(pad)) {
    tekst = "Hoi Daan, ik kom via raakpunt.com en heb een vraag over coaching of training.";
  }

  var css =
    ".wa-knop{position:fixed;right:20px;bottom:20px;right:max(20px,env(safe-area-inset-right));bottom:max(20px,env(safe-area-inset-bottom));z-index:40;" +
    "display:inline-flex;align-items:center;gap:10px;padding:12px 18px 12px 14px;border-radius:999px;" +
    "background:#4D5A2E;color:#fff;border:2px solid #C8D1A8;text-decoration:none;" +
    "font:600 15px/1 Inter,'Segoe UI',system-ui,sans-serif;box-shadow:0 6px 20px rgba(22,29,19,.28);" +
    "transition:transform .2s ease,background .2s ease;}" +
    ".wa-knop:hover{transform:translateY(-2px);background:#7B8C5A;}" +
    ".wa-knop:focus-visible{outline:3px solid #EBC98A;outline-offset:3px;}" +
    ".wa-knop svg{width:24px;height:24px;flex:none;}" +
    "@media (max-width:600px){.wa-knop{padding:14px;}.wa-knop span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}}" +
    "body>footer{padding-bottom:92px;}" +
    "@media print{.wa-knop{display:none;}}" +
    "@media (prefers-reduced-motion:reduce){.wa-knop{transition:none;}.wa-knop:hover{transform:none;}}";

  var stijl = document.createElement("style");
  stijl.textContent = css;
  document.head.appendChild(stijl);

  var a = document.createElement("a");
  a.className = "wa-knop";
  a.href = "https://wa.me/" + NUMMER + "?text=" + encodeURIComponent(tekst);
  a.target = "_blank";
  a.rel = "noopener";
  a.setAttribute("aria-label", "Stuur Daan een bericht via WhatsApp (opent in een nieuw venster)");
  a.innerHTML =
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M4.5 19.5l1.2-3.6A8 8 0 1 1 8.6 18.6z"/>' +
    '<path d="M9.2 8.6c.2-.5.6-.6.9-.6h.4c.2 0 .4.1.5.4l.6 1.4c.1.2 0 .5-.1.6l-.5.6c.6 1.1 1.4 1.9 2.5 2.5l.6-.5c.2-.2.4-.2.6-.1l1.4.6c.3.1.4.3.4.5v.4c0 .3-.1.7-.6.9-.6.3-1.5.4-2.6-.1-1.6-.7-3-2.1-3.7-3.7-.5-1.1-.4-2-.2-2.9z" fill="currentColor" stroke="none"/>' +
    "</svg><span>WhatsApp</span>";
  a.addEventListener("click", function () {
    if (window.goatcounter && window.goatcounter.count) {
      window.goatcounter.count({ path: "whatsapp-klik", title: "WhatsApp-knop", event: true });
    }
  });

  document.body.appendChild(a);
})();
