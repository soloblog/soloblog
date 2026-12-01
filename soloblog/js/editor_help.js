// The Help panel (EditorHelpPanel): a drawer from the right, like Post
// settings. section: where to open it (start, shortcuts...).
var MAC = /Mac|iPhone|iPad/.test(navigator.platform || '');
function toggleEditorHelp(open, section, now) {
  var panel = document.getElementById('editor-help-panel');
  if (!panel) return;
  if (open === undefined) open = !panel.open;
  var scroll = document.getElementById('editor-help-scroll');
  if (open) {
    if (!panel.open) panel.showModal();
    scroll.classList.remove('hidden');
    // slides in from the side once it's on screen
    requestAnimationFrame(function () { panel.classList.remove('translate-x-full'); });
    // not on a touch screen: the keyboard would cover the panel
    if (_keyboardToHand()) panel.querySelector('input[type=search]').focus({ preventScroll: true });
    else if (document.activeElement) document.activeElement.blur();
    _loadEditorHelp().then(function () {
      var to = section && panel.querySelector('[data-help-section="' + section + '"]');
      scroll.scrollTop = to ? to.offsetTop - _helpHead() : 0;
    });
    return;
  }
  panel.classList.add('translate-x-full');
  // slides away, then closes - or at once, when what's next needs the
  // page (Insert writes into the post)
  var shut = function () {
    if (!panel.classList.contains('translate-x-full')) return;
    if (panel.open) panel.close();
    // not laid out while closed - its 2,000 parts slowed typing
    scroll.classList.add('hidden');
  };
  if (now) shut(); else setTimeout(shut, 200);
}
function openEditorHelp(section) { toggleEditorHelp(true, section); }
// its parts come the first time it opens - half the editor's page otherwise
var _helpLoading = null;
function _loadEditorHelp() {
  if (!_helpLoading) {
    var parts = document.getElementById('editor-help-parts');
    _helpLoading = fetch('/admin/editor/help')
      .then(function (r) { return r.ok ? r.text() : Promise.reject(); })
      .then(function (html) {
        parts.innerHTML = html;
        if (MAC) parts.querySelectorAll('kbd[data-mac]').forEach(function (k) { k.textContent = k.dataset.mac; });
        // a search typed while they came
        var box = document.querySelector('#editor-help-panel input[type=search]');
        if (box && box.value) box.dispatchEvent(new Event('input', { bubbles: true }));
      })
      .catch(function () { _helpLoading = null; });
  }
  return _helpLoading;
}
// the height of its title, search and jump row, which stay over what scrolls
function _helpHead() {
  var head = document.getElementById('editor-help-head');
  return (head ? head.offsetHeight : 0) + 4;
}
document.addEventListener('DOMContentLoaded', function () {
  var panel = document.getElementById('editor-help-panel');
  if (!panel) return;
  // search: every entry whose words have it, and the sections that still
  // have one
  var box = panel.querySelector('input[type=search]'), empty = document.getElementById('editor-help-empty');
  var count = document.getElementById('editor-help-count'), guide = document.getElementById('editor-help-guide');
  box.addEventListener('input', function () {
    // every word somewhere in the entry, as Settings' and Help's own search
    var q = box.value.trim(), words = q.toLowerCase().split(/\s+/).filter(Boolean), any = false, n = 0;
    var has = function (text) { return words.every(function (w) { return (text || '').indexOf(w) !== -1; }); };
    panel.querySelectorAll('[data-help-section]').forEach(function (s) {
      var shown = 0, all = has(s.dataset.words);
      s.querySelectorAll('[data-help-entry]').forEach(function (e) {
        var hit = !words.length || all || has(e.dataset.words);
        e.hidden = !hit;
        // a folded row (a section) opens when the search finds it
        if (e.tagName === 'DETAILS') e.open = !!words.length && hit && !all;
        if (hit) shown++;
      });
      s.hidden = words.length && !shown;
      if (!s.hidden) { any = true; n += shown; }
    });
    empty.hidden = any;
    // it's filtering, and says so - with the way back
    count.hidden = !words.length || !any;
    count.querySelector('span').textContent = n === 1 ? 'Showing 1 match' : 'Showing ' + n + ' matches';
    guide.href = '/admin/help' + (q ? '?q=' + encodeURIComponent(q) : '');
    document.getElementById('editor-help-guide-search').href = guide.href;
  });
  count.querySelector('button').addEventListener('click', function () {
    box.value = '';
    box.dispatchEvent(new Event('input', {bubbles: true}));
    box.focus();
  });
  // Insert: the example into the post, on a line of its own
  panel.addEventListener('click', function (e) {
    // a part of the panel to jump to
    var jump = e.target.closest('[data-help-jump]');
    if (jump) {
      var to = panel.querySelector('[data-help-section="' + jump.dataset.helpJump + '"]');
      // a part that isn't showing (hidden by a search) has nowhere to go
      if (to && to.offsetParent) document.getElementById('editor-help-scroll').scrollTo({ top: to.offsetTop - _helpHead(), behavior: 'smooth' });
      return;
    }
    var b = e.target.closest('[data-help-insert]');
    if (!b || !window._activeEasyMDE) return;
    toggleEditorHelp(false, null, true);
    window._activeEasyMDE.insertBlock(b.closest('[data-help-example], [data-help-entry]').querySelector('code').textContent);
  });
  // Esc: the browser closes a dialog; it slides away first
  panel.addEventListener('cancel', function (e) {
    e.preventDefault();
    toggleEditorHelp(false);
  });
  // a click outside it (on the dimmed page) closes it, as a drawer does
  panel.addEventListener('click', function (e) {
    if (e.target === panel) toggleEditorHelp(false);
  });
});
