// Trusted Types on the admin's own pages, where the browser enforces
// them (csp.py): HTML can only reach the page through a policy.
// "soloblog" is ours - setHTML in actions.js - for our own icons and the
// server's HTML. "default" is what the browser uses for everything else
// that writes HTML, chiefly htmx's swaps and the editor's preview: it
// takes out what could run - <script> elements, on... handlers and
// javascript: links - and lets the rest through as it was. Script URLs
// are only this site's own. It runs before any other script, so these
// two are the only policies the page can have.
(function () {
  if (!window.trustedTypes || !trustedTypes.createPolicy) return;
  var own = trustedTypes.createPolicy('soloblog', { createHTML: function (html) { return html; } });
  window.soloblogHTML = own;
  var URL_ATTRS = ['href', 'src', 'action', 'formaction', 'xlink:href'];
  function clean(root) {
    var els = root.querySelectorAll('*');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (el.localName === 'script') { el.remove(); continue; }
      if (el.localName === 'template') clean(el.content);
      for (var j = el.attributes.length - 1; j >= 0; j--) {
        var a = el.attributes[j];
        if (/^on/i.test(a.name) ||
            (URL_ATTRS.indexOf(a.name.toLowerCase()) > -1 && /^[\s\x00-\x1f]*javascript:/i.test(a.value))) {
          el.removeAttribute(a.name);
        }
      }
    }
  }
  try {
    trustedTypes.createPolicy('default', {
      createHTML: function (html) {
        html = String(html);
        // a whole document (htmx parses its responses as one) keeps its
        // <head> and <body>; anything else is parsed as a fragment, so a
        // table's rows stay rows
        if (/<(html|head|body)[\s>]/i.test(html)) {
          var doc = new DOMParser().parseFromString(own.createHTML(html), 'text/html');
          clean(doc);
          return doc.documentElement.outerHTML;
        }
        var t = document.createElement('template');
        t.innerHTML = own.createHTML(html);
        clean(t.content);
        return t.innerHTML;
      },
      createScriptURL: function (url) {
        return new URL(url, location.href).origin === location.origin ? url : null;
      }
    });
  } catch (e) {}
})();
