// A drawer or sidebar opening closes every menu left open under it - the
// admin menu (toggleAdminMenu), and any slide-over (media details, post
// settings, the editor's help), which open by losing translate-x-full -
// however it was opened: a click, a key, a shortcut
function closeMenus() {
  document.querySelectorAll(':popover-open').forEach(function (m) { try { m.hidePopover(); } catch (e) {} });
  var inMenu = document.activeElement && document.activeElement.closest &&
    document.activeElement.closest('.dropdown, .easymde-dropdown');
  if (inMenu) document.activeElement.blur();
}
new MutationObserver(function (changes) {
  changes.forEach(function (c) {
    if (c.oldValue && c.oldValue.indexOf('translate-x-full') >= 0 && !c.target.classList.contains('translate-x-full')) {
      closeMenus();
    }
  });
}).observe(document.documentElement, {subtree: true, attributes: true, attributeFilter: ['class'], attributeOldValue: true});
// Media's details (MediaDetailsDrawer): a dialog, its content loaded per
// file by htmx (MediaCard). On a phone it's a drawer over the page -
// showModal, so the browser keeps the page out of reach, closes it on Esc
// and gives the focus back - sliding in and out. Beside the page on a wide
// screen (data-docked) it opens alongside, with show
function toggleMediaDetails(open) {
  var panel = document.getElementById('media-details-panel');
  if (!panel) return;
  panel.toggleAttribute('data-open', !!open);
  if (panel.hasAttribute('data-docked')) { _showDocked(panel); return; }
  if (open) {
    if (!panel.open) panel.showModal();
    requestAnimationFrame(function () { panel.classList.remove('translate-x-full'); });
    return;
  }
  panel.classList.add('translate-x-full');
  setTimeout(function () { if (panel.classList.contains('translate-x-full') && panel.open) panel.close(); }, 200);
}
document.addEventListener('DOMContentLoaded', function () {
  var panel = document.getElementById('media-details-panel');
  if (!panel) return;
  // Esc: the browser would close it at once; it slides away first
  panel.addEventListener('cancel', function (e) { e.preventDefault(); toggleMediaDetails(false); });
  // a click outside it, on the dimmed page, closes it as a drawer does
  panel.addEventListener('click', function (e) { if (e.target === panel) toggleMediaDetails(false); });
});
// Media's details: on a wide screen beside the page's column once a file
// is picked, as Post settings is (placePostSettings, the same rule) -
// nothing there until then; a drawer over the page everywhere else
function _showDocked(panel) {
  var open = panel.hasAttribute('data-open');
  if (open && !panel.open) panel.show();
  if (!open && panel.open) panel.close();
  // Main makes room for it, as for Post settings (ui.Layout)
  document.documentElement.toggleAttribute('data-settings-docked', open);
  window.dispatchEvent(new Event('resize'));
}
// A side panel docked beside the page (Post settings, Media's details):
// straight after the page's column, which starts beside the admin's rail -
// past the column the admin is the panels' colour already (ui.Layout), so
// it's one with what's beyond it
function _dockBeside(panel, dock) {
  var column = document.getElementById('page-content');
  panel.style.left = dock && column ? Math.round(column.parentElement.getBoundingClientRect().right) + 'px' : '';
}
function placeMediaDetails() {
  var panel = document.getElementById('media-details-panel');
  if (!panel) return;
  var rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  var rail = document.querySelector('[data-admin-rail]');
  var left = rail && rail.offsetWidth ? rail.offsetWidth : 0;
  var dock = left > 0 && window.innerWidth - left - 22.5 * rem >= 50 * rem;
  if (dock !== panel.hasAttribute('data-docked')) {
    panel.style.transition = 'none';
    panel.toggleAttribute('data-docked', dock);
    // a line on its right, as Post settings has (_DOCKED_CLS, pin_location.js)
    ['z-30', 'top-12', 'border-r-[length:var(--border)]', 'border-base-300'].forEach(function (c) {
      panel.classList.toggle(c, dock);
    });
    ['shadow-xl', 'transition-transform', 'duration-200', 'z-40'].forEach(function (c) { panel.classList.toggle(c, !dock); });
    // the other way of being open: a drawer over the page becomes a panel
    // beside it, or the other way round - closed, then opened as that
    if (panel.open) panel.close();
    if (dock) {
      panel.classList.remove('translate-x-full');
      _showDocked(panel);
    } else {
      document.documentElement.removeAttribute('data-settings-docked');
      // a drawer again: closed, until a file is picked
      panel.removeAttribute('data-open');
      panel.classList.add('translate-x-full');
      window.dispatchEvent(new Event('resize'));
    }
    panel.getBoundingClientRect();
    panel.style.transition = '';
  }
  _dockBeside(panel, dock);
}
document.addEventListener('DOMContentLoaded', placeMediaDetails);
window.addEventListener('resize', placeMediaDetails);
// a live list swaps the page, the panel with it
document.addEventListener('htmx:afterSettle', placeMediaDetails);
// the contact form empties itself once a message has gone
document.addEventListener('htmx:afterSettle', function (e) {
  var status = document.getElementById('contact-status');
  if (e.target.id === 'contact-status' && status && status.classList.contains('text-success')) {
    var form = document.getElementById('contact-form');
    if (form) form.reset();
  }
});
// the height you can see - less while a phone's keyboard is open, which
// 100dvh doesn't follow. SEARCH_DIALOG_BOX (ui) fits it, so a picker's
// Close stays above the keyboard instead of below the fold.
(function () {
  var vv = window.visualViewport;
  if (!vv) return;
  var seen = function () { document.documentElement.style.setProperty('--seen-h', vv.height + 'px'); };
  vv.addEventListener('resize', seen);
  seen();
})();
// The admin menu on a phone (ui.Layout): a dialog over the page, opened by
// the top bar's menu button and closed by its ✕ (both data-toggles), Esc
// or a click on the dimmed page - sliding in from the left and back out.
// Opened, any menu left open under it closes
function toggleAdminMenu(open) {
  var menu = document.getElementById('admin-drawer');
  if (!menu) return;
  if (open === undefined) open = !menu.open;
  if (open) {
    closeMenus();
    if (!menu.open) menu.showModal();
    requestAnimationFrame(function () { menu.classList.remove('-translate-x-full'); });
    return;
  }
  menu.classList.add('-translate-x-full');
  setTimeout(function () { if (menu.classList.contains('-translate-x-full') && menu.open) menu.close(); }, 200);
}
document.addEventListener('click', function (e) {
  var btn = e.target.closest && e.target.closest('button[data-toggles="admin-drawer"]');
  if (btn) toggleAdminMenu();
});
document.addEventListener('DOMContentLoaded', function () {
  var menu = document.getElementById('admin-drawer');
  if (!menu) return;
  menu.addEventListener('cancel', function (e) { e.preventDefault(); toggleAdminMenu(false); });
  menu.addEventListener('click', function (e) { if (e.target === menu) toggleAdminMenu(false); });
});
// wide enough for the rail, the menu over the page has gone (lg:hidden) -
// closed too, or the page would stay out of reach behind it
window.addEventListener('resize', function () {
  var menu = document.getElementById('admin-drawer');
  if (menu && menu.open && matchMedia('(min-width: 64rem)').matches) {
    menu.classList.add('-translate-x-full');
    menu.close();
  }
});
// A page shown in a Design page's live preview (or a preset's) keeps
// showing it as you click around in the frame: a link to another page of
// the site carries the preview along, instead of showing the saved site
(function () {
  if (window.top === window.self) return;
  var params = new URLSearchParams(location.search), keep = null;
  ['design_preview', 'preset_preview'].forEach(function (k) { if (params.get(k)) keep = [k, params.get(k)]; });
  if (!keep) return;
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.target === '_blank' || a.origin !== location.origin || a.getAttribute('href').charAt(0) === '#') return;
    var url = new URL(a.href);
    if (url.pathname.indexOf('/admin') === 0) return;
    url.searchParams.set(keep[0], keep[1]);
    a.href = url.pathname + url.search + url.hash;
  }, true);
})();
// The wheel over a side panel (data-own-scroll: Post settings, Help,
// the admin menu, Media's details) scrolls the panel, or nothing - not
// the page behind it, which moved under a panel with nothing to scroll
document.addEventListener('wheel', function (e) {
  var panel = e.target.closest && e.target.closest('[data-own-scroll]');
  if (!panel || e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
  for (var el = e.target; el && el !== panel.parentElement; el = el.parentElement) {
    var s = getComputedStyle(el), scrolls = /(auto|scroll)/.test(s.overflowY) && el.scrollHeight > el.clientHeight + 1;
    if (scrolls && (e.deltaY < 0 ? el.scrollTop > 0 : el.scrollTop + el.clientHeight < el.scrollHeight - 1)) return;
  }
  e.preventDefault();
}, {passive: false});

// /...#getting-started (Open Getting started, after it was dismissed): its
// box open on arrival
document.addEventListener('DOMContentLoaded', function () {
  var box = location.hash === '#getting-started' && document.getElementById('getting-started');
  if (box && box.showModal) box.showModal();
});
