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
    // a code block wider than its box scrolls sideways - by keyboard too
    if (pre.scrollWidth > pre.clientWidth) {
      pre.tabIndex = 0;
      pre.setAttribute('role', 'region');
      pre.setAttribute('aria-label', _t('Code'));
    }
  });
});
