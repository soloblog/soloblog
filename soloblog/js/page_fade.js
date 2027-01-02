// One public page fades into the next (PAGE_FADE_CSS, app.py): what the
// style alone can't do. In the page's head, to hear the first pagereveal.
(function () {
  function quiet(fade) {
    [fade.ready, fade.finished, fade.updateCallbackDone].forEach(function (p) { p.catch(function () {}); });
  }
  addEventListener('pagereveal', function (e) {
    if (!e.viewTransition) return;
    document.documentElement.setAttribute('data-faded-in', '');
    quiet(e.viewTransition);
  });
  // on the way to a page that doesn't fade, it's called off here: left to
  // the browser, that page's log gets an error
  addEventListener('pageswap', function (e) {
    var to = e.viewTransition && e.activation && e.activation.entry && e.activation.entry.url;
    if (!to || !/^\/(admin|login|setup)/.test(new URL(to).pathname)) return;
    quiet(e.viewTransition);
    e.viewTransition.skipTransition();
  });
})();
