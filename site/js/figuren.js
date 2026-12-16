/* Dienstpagina's: de lijntekening bij de dienst. De stoelen komen uit hairline-stoelen.js. */
import { settle, terrain } from './hairline.js';

const figuren = { settle, terrain };
document.querySelectorAll('[data-figure]').forEach((el) => {
  const maak = figuren[el.dataset.figure];
  if (!maak) return;
  try { maak(el, { intensity: 0.45, theme: 'light', label: el.dataset.label }); } catch (e) { /* zonder tekening blijft de tekst staan */ }
});
