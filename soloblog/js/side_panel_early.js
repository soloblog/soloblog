// Runs right where the panels are written, before anything after them has
// been painted: where they'll be and how they'll stand is settled now. Left
// to app.js, which waits for the whole page, a long contents list showed in
// full above the writing first, and the page jumped up as it moved to the
// margin or folded. placeSidePanels and restorePanelStates still have the
// last word.
(function () {
  var side = document.currentScript.parentElement;
  var phone = matchMedia('(width < 40rem)').matches;
  if (side.hasAttribute('data-side-panel')) {
    var box = side.parentElement.getBoundingClientRect();
    var room = side.dataset.sidePanel === 'right' ? document.documentElement.clientWidth - box.right : box.left;
    side.toggleAttribute('data-beside', room >= (parseFloat(side.dataset.sideRoom) || 15.5) *
      parseFloat(getComputedStyle(document.documentElement).fontSize) + 8);
  }
  side.querySelectorAll('[data-panel]').forEach(function (p) {
    var folded = phone && p.dataset.panel === 'toc', stored = null;
    try { stored = localStorage.getItem('soloblog-panel-open:' + p.dataset.panel + (folded ? ':phone' : '')); } catch (err) {}
    if (stored === null && !folded) return;
    var open = stored === '1', button = p.querySelector(':scope > h2 > [data-panel-toggle]');
    // folded, not folding: daisyUI's transition is off meanwhile (input.css)
    p.setAttribute('data-folding', '');
    p.toggleAttribute('data-open', open);
    p.classList.toggle('collapse-open', open);
    p.classList.toggle('collapse-close', !open);
    if (button) button.setAttribute('aria-expanded', open ? 'true' : 'false');
    p.getBoundingClientRect();
    requestAnimationFrame(function () { p.removeAttribute('data-folding'); });
  });
  // "Follow the reader": at the top of the page, only the first heading's own are open
  side.querySelectorAll('[data-toc="auto"]').forEach(function (toc) {
    var first = toc.querySelector('li');
    toc.querySelectorAll('[data-toc-fold]').forEach(function (b) {
      var open = first.contains(b), list = document.getElementById(b.getAttribute('aria-controls'));
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (list) list.hidden = !open;
    });
  });
})();
