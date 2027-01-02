// A settings panel (ui.SettingsPanel): a heading whose button opens and
// folds the body under it. panelOpen and setPanel are the one way to ask
// and to change it - a <details> answers the same, so code that opens a
// panel (Settings' search, a link to one, Help) needn't know which it is.
function panelOpen(p) {
  return p.tagName === 'DETAILS' ? p.open : p.hasAttribute('data-open');
}
function setPanel(p, open) {
  if (p.tagName === 'DETAILS') { p.open = open; return; }
  if (panelOpen(p) === open) return;
  if (p._fold) _foldStop(p);
  p.toggleAttribute('data-open', open);
  p.classList.toggle('collapse-open', open);
  p.classList.toggle('collapse-close', !open);
  var btn = p.querySelector(':scope > h2 > [data-panel-toggle]');
  if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  // as a <details> does - what keeps a panel's state, or draws inside it, listens
  p.dispatchEvent(new Event('toggle'));
}
// each remembers its own open or folded state per browser (localStorage),
// which wins over what the server drew next time it shows - wherever it
// shows (the post editor's settings, Media's details...). On every full
// page load and every htmx swap: a swapped-in part never fires
// DOMContentLoaded again. A post's or guide's contents on a phone start
// folded - open, the whole list was a screenful before the first line -
// and remember their own state apart from a wide screen's.
function restorePanelStates(root) {
  var phone = window.matchMedia('(width < 40rem)').matches;
  (root || document).querySelectorAll('[data-panel]').forEach(function (d) {
    var folded = phone && d.dataset.panel === 'toc';
    var key = 'soloblog-panel-open:' + d.dataset.panel + (folded ? ':phone' : '');
    var stored = null;
    try { stored = localStorage.getItem(key); } catch (err) {}
    if (stored !== null) setPanel(d, stored === '1');
    else if (folded) setPanel(d, false);
    if (d.dataset.panelBound) return;
    d.dataset.panelBound = '1';
    d.addEventListener('toggle', function (e) {
      if (e.target !== d) return;
      try { localStorage.setItem(key, panelOpen(d) ? '1' : '0'); } catch (err) {}
    });
  });
}
document.addEventListener('DOMContentLoaded', function () { restorePanelStates(document); });
// on document: these scripts run in <head>, before there's a body
document.addEventListener('htmx:afterSwap', function (e) { restorePanelStates(e.target); });

// Everything that folds - Settings' panels, a <details> with daisyUI's
// collapse look, a post's folding headings, Help - opens and closes the
// same way: its height moves and its words fade, a little longer the
// further it goes. Pressed again half-way, it turns back from where it is.
// Not with Animations off or the reader's "reduce motion".
function _foldMotion() {
  return document.documentElement.hasAttribute('data-animate') &&
         !matchMedia('(prefers-reduced-motion: reduce)').matches;
}
function _foldStop(el) {
  [el._fold, el._fade].forEach(function (a) { if (a) { a.onfinish = null; a.cancel(); } });
  el._fold = el._fade = null;
  el.style.overflow = '';
  el.removeAttribute('data-closing');
}
// el's height goes from what it is now to what target() measures, and
// words - what's inside - fade with it. data-folding pauses daisyUI's own
// 0.2s transitions (input.css): while they run, what's measured is the
// height a panel is leaving, not the one it's going to, so it stood still
// and then jumped. data-closing turns its arrow back as it starts.
function _foldTo(el, words, opening, target, done) {
  var from = el.hidden ? 0 : el.getBoundingClientRect().height;
  var seen = el._fade ? +getComputedStyle(words).opacity : opening ? 0 : 1;
  _foldStop(el);
  el.setAttribute('data-folding', '');
  var to = target();
  el.toggleAttribute('data-closing', !opening);
  el.style.overflow = 'hidden';
  var timing = {duration: Math.min(380, 200 + Math.abs(to - from) * 0.2), easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards'};
  if (words) el._fade = words.animate({opacity: [seen, opening ? 1 : 0]}, timing);
  var fold = el._fold = el.animate({height: [from + 'px', to + 'px']}, timing);
  fold.onfinish = function () {
    done();
    _foldStop(el);
    // the browser takes in how it ended now, while daisyUI's transitions
    // are still off - otherwise it sees that and them back on together,
    // and showed the content again for a moment (Firefox)
    el.getBoundingClientRect();
    requestAnimationFrame(function () { if (!el._fold) el.removeAttribute('data-folding'); });
  };
}
// a panel's button - or its heading's edge, where daisyUI draws the arrow.
// What it says and remembers changes at once; it looks open until it has
// shrunk
function _panelLook(p, open) {
  p.classList.toggle('collapse-open', open);
  p.classList.toggle('collapse-close', !open);
}
document.addEventListener('click', function (e) {
  var head = e.target.closest && e.target.closest('[data-panel] > h2');
  if (!head || e.target.closest('a, input, select, textarea')) return;
  var p = head.parentElement, opening = !panelOpen(p);
  if (!_foldMotion()) { setPanel(p, opening); return; }
  _foldTo(p, head.nextElementSibling, opening, function () {
    setPanel(p, opening);
    _panelLook(p, true);
    return opening ? p.getBoundingClientRect().height : head.offsetHeight + p.offsetHeight - p.clientHeight;
  }, function () { _panelLook(p, opening); });
  // how it stands, and Edit, are back beside its name
  if (!opening) head.querySelectorAll('[data-panel-state], [data-panel-state] ~ *').forEach(function (word) {
    word.animate({opacity: [0, 1]}, {duration: 250, easing: 'ease-out'});
  });
});
document.addEventListener('click', function (e) {
  if (e.defaultPrevented || !_foldMotion() || !e.target.closest) return;
  var summary = e.target.closest('summary');
  var d = summary && summary.parentElement;
  if (!d || d.tagName !== 'DETAILS' || !d.classList.contains('collapse') || d.firstElementChild !== summary) return;
  // a link or button inside the title (a heading's copy-link) does its own thing
  var inner = e.target.closest('a, button, input, select, textarea');
  if (inner && summary.contains(inner)) return;
  e.preventDefault();
  // the <details> still opens and closes itself, so its toggle event - and
  // the remembered state above - work as before
  var opening = !d.open || d.hasAttribute('data-closing');
  _foldTo(d, summary.nextElementSibling, opening, function () {
    d.open = false;
    var shut = d.getBoundingClientRect().height;
    d.open = true;
    return opening ? d.getBoundingClientRect().height : shut;
  }, function () { if (!opening) d.open = false; });
});

// the contents' arrow beside a heading (render.toc_markup): folds its
// sub-headings away and back; the link beside it only goes to the heading
function tocFold(btn, open) {
  var list = document.getElementById(btn.getAttribute('aria-controls'));
  if (!list) return;
  btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  list.hidden = !open;
}
document.addEventListener('click', function (e) {
  var btn = e.target.closest && e.target.closest('[data-toc-fold]');
  if (btn) tocFold(btn, btn.getAttribute('aria-expanded') !== 'true');
});

// A folding section in a post or Help (pages.fold_sections): its heading's
// button opens and closes the body under it - smoothly when motion is on.
// Folded, the body is hidden "until found", so find-in-page opens it too.
function foldSection(btn, open) {
  var body = document.getElementById(btn.getAttribute('aria-controls'));
  if (!body) return;
  btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  if (!_foldMotion()) { body.hidden = open ? false : 'until-found'; return; }
  _foldTo(body, body, open, function () {
    body.hidden = false;
    return open ? body.scrollHeight : 0;
  }, function () { if (!open) body.hidden = 'until-found'; });
}
document.addEventListener('click', function (e) {
  var btn = e.target.closest && e.target.closest('[data-fold-toggle]');
  if (btn) foldSection(btn, btn.getAttribute('aria-expanded') !== 'true');
});
// find-in-page opened a folded body by itself: its button says so too
document.addEventListener('beforematch', function (e) {
  var btn = e.target.matches && e.target.matches('[data-fold-body]') &&
            document.querySelector('[aria-controls="' + e.target.id + '"]');
  if (btn) btn.setAttribute('aria-expanded', 'true');
}, true);
