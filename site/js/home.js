/* Homepage: de cirkels in de hero en de lijntekeningen bij de diensten. */
import { settle, terrain } from './hairline.js';

const figuren = { settle, terrain };
document.querySelectorAll('[data-figure]').forEach((el) => {
  const maak = figuren[el.dataset.figure];
  if (!maak) return; // de stoelen komen uit hun eigen script
  try { maak(el, { intensity: 0.45, theme: 'light', label: el.dataset.label }); } catch (e) { /* zonder tekening blijft de tekst staan */ }
});

const venn = document.getElementById('venn');
if (venn) {
  // Wijs een dienst aan: zijn cirkel blijft, de andere twee wijken
  venn.querySelectorAll('.venn-label').forEach((label) => {
    const k = label.dataset.k;
    const aan = () => { venn.classList.add('focus'); venn.querySelector('.c[data-k="' + k + '"]').classList.add('on'); };
    const uit = () => { venn.classList.remove('focus'); venn.querySelectorAll('.c').forEach((c) => c.classList.remove('on')); };
    label.addEventListener('pointerenter', aan);
    label.addEventListener('pointerleave', uit);
    label.addEventListener('focus', aan);
    label.addEventListener('blur', uit);
  });

  // De cirkels schuiven een paar pixels mee met de muis; niet bij minder beweging of op een touchscherm
  if (matchMedia('(prefers-reduced-motion: no-preference)').matches && matchMedia('(pointer: fine)').matches) {
    const groepen = [...venn.querySelectorAll('.c')];
    let raf = 0;
    window.addEventListener('pointermove', (e) => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const r = venn.getBoundingClientRect();
        if (r.bottom < 0 || r.top > innerHeight) return;
        const nx = Math.max(-1, Math.min(1, (e.clientX - (r.left + r.width / 2)) / r.width));
        const ny = Math.max(-1, Math.min(1, (e.clientY - (r.top + r.height / 2)) / r.height));
        groepen.forEach((g) => {
          const dx = +g.dataset.dx, dy = +g.dataset.dy, trek = nx * dx + ny * dy;
          g.style.transform = 'translate(' + (nx * 6 - dx * trek * 4).toFixed(1) + 'px,' + (ny * 6 - dy * trek * 4).toFixed(1) + 'px)';
        });
      });
    }, { passive: true });
  }
}
