function copyPreviewLink(url) {
  var el = document.getElementById('preview-copied');
  // "Copied" beside the button, or "Couldn't copy" when the browser
  // refuses (no permission, a site on plain http)
  var show = function (ok) {
    if (!el) return;
    if (el._word === undefined) el._word = el.textContent;
    el.textContent = ok ? el._word : "Couldn't copy";
    el.classList.toggle('text-success', ok);
    el.classList.toggle('text-error', !ok);
    el.classList.remove('hidden');
    clearTimeout(el._timer);
    el._timer = setTimeout(function () { el.classList.add('hidden'); }, 2000);
  };
  try { navigator.clipboard.writeText(url).then(function () { show(true); }, function () { show(false); }); }
  catch (e) { show(false); }
}
