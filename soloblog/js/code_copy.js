// Something wider than its box scrolls sideways - with the keyboard too,
// once Tab can reach it. Only while it is wider: a phone turned on its
// side can have room for all of it.
function scrollsByKeyboard(box, name) {
  function set() {
    var wider = box.scrollWidth > box.clientWidth + 1;
    if (wider === box.hasAttribute('tabindex')) return;
    if (wider) {
      box.tabIndex = 0;
      box.setAttribute('role', 'region');
      if (name) box.setAttribute('aria-label', name);
    } else ['tabindex', 'role', 'aria-label'].forEach(function (a) { box.removeAttribute(a); });
  }
  set();
  if (window.ResizeObserver) new ResizeObserver(set).observe(box);
}
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.prose pre, [data-post-body] pre').forEach(function (pre) {
    var btn = document.createElement('button');
    btn.textContent = _t('Copy');
    btn.className = 'btn btn-xs copy-btn';
    btn.onclick = function () {
      var code = pre.querySelector('code');
      // a refused copy (no permission, a site on plain http) says so
      function show(word) {
        btn.textContent = _t(word);
        setTimeout(function () { btn.textContent = _t('Copy'); }, 1500);
      }
      try {
        navigator.clipboard.writeText(code ? code.innerText : pre.innerText)
          .then(function () { show('Copied!'); }, function () { show("Couldn't copy"); });
      } catch (e) { show("Couldn't copy"); }
    };
    // beside the code, not in it: inside, it scrolled away with a long
    // line. The code's margins pass through the wrapper, so the button
    // sits in the code's corner
    var wrap = document.createElement('div');
    wrap.className = 'relative';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    wrap.appendChild(btn);
    // named by its first line, so several on a page can be told apart
    scrollsByKeyboard(pre, _t('Code') + ': ' + pre.textContent.trim().split('\n')[0].slice(0, 40));
  });
  // a table, named by its headings
  document.querySelectorAll('[data-post-body] .overflow-x-auto > table').forEach(function (table) {
    var heads = [].map.call(table.querySelectorAll('thead th'), function (th) { return th.textContent.trim(); });
    scrollsByKeyboard(table.parentNode, heads.filter(Boolean).join(', ').slice(0, 80));
  });
});
