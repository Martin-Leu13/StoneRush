// Vorspann vor dem Titelbildschirm (wie bei anderen Horrorspielen):
//   1. schwarzer Bildschirm, langsam taucht eine Warnung auf -> Klick
//   2. "INSPIRED BY REAL STORIES"  (taucht auf, bleibt, verschwindet)
//   3. "VEXTAIL PRESENTS"          (taucht auf, bleibt, verschwindet)
//   4. dann ist der Titelbildschirm zu sehen
// Beim Klick auf die Warnung darf der Browser Ton abspielen -> ab da tiefe Schläge.

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export function runIntro({ sound, touch }) {
  const el = document.getElementById('intro');
  const warn = document.getElementById('intro-warning');
  const cont = document.getElementById('intro-continue');
  const card = document.getElementById('intro-card');
  cont.textContent = touch ? 'Tap to continue' : 'Click to continue';

  // Warnung langsam einblenden, "Click to continue" kommt etwas später
  requestAnimationFrame(() => requestAnimationFrame(() => warn.classList.add('show')));
  setTimeout(() => cont.classList.add('show'), 3200);

  let clicked = false;
  el.addEventListener('click', async () => {
    if (clicked) return;
    clicked = true;
    sound.start();
    warn.classList.remove('show');
    cont.classList.remove('show');
    cont.classList.add('gone');
    await wait(1800);

    for (const [text, cls] of [['INSPIRED BY REAL STORIES', 'story'], ['VEXTAIL PRESENTS', 'presents']]) {
      // VEXTAIL in Gelb
      card.innerHTML = text.replace('VEXTAIL', '<span class="vextail">VEXTAIL</span>');
      card.className = cls;
      sound.introHit(cls === 'presents');
      card.classList.add('show');
      await wait(2000 + 2600);      // einblenden + stehen lassen
      card.classList.remove('show');
      await wait(2000 + 900);       // ausblenden + kurz schwarz
    }

    // zum Titelbildschirm aufblenden
    el.classList.add('done');
    await wait(1600);
    el.remove();
  });
}
