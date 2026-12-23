// Adds a button that collapses and expands the left navigation sidebar.
// The reader's choice is remembered across pages and visits.
(function () {
  var STORAGE_KEY = "faye-docs-sidebar";
  var BUTTON_ID = "faye-sidebar-toggle";
  var root = document.documentElement;

  var ICON_COLLAPSE =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/><path d="m16 15-3-3 3-3"/></svg>';
  var ICON_EXPAND =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/><path d="m14 9 3 3-3 3"/></svg>';

  function readState() {
    try {
      return localStorage.getItem(STORAGE_KEY) === "collapsed";
    } catch (e) {
      return false;
    }
  }

  function render(button, collapsed) {
    var label = collapsed ? "Show navigation" : "Hide navigation";
    button.innerHTML = collapsed ? ICON_EXPAND : ICON_COLLAPSE;
    button.setAttribute("aria-label", label);
    button.setAttribute("title", label);
    button.setAttribute("aria-expanded", String(!collapsed));
  }

  function apply(collapsed) {
    if (collapsed) {
      root.setAttribute("data-faye-sidebar", "collapsed");
    } else {
      root.removeAttribute("data-faye-sidebar");
    }
    var button = document.getElementById(BUTTON_ID);
    if (button) render(button, collapsed);
  }

  function ensureButton() {
    if (document.getElementById(BUTTON_ID) || !document.body) return;
    var button = document.createElement("button");
    button.id = BUTTON_ID;
    button.type = "button";
    button.setAttribute("aria-controls", "sidebar");
    button.addEventListener("click", function () {
      var collapsed = !readState();
      try {
        localStorage.setItem(STORAGE_KEY, collapsed ? "collapsed" : "expanded");
      } catch (e) {}
      apply(collapsed);
    });
    document.body.appendChild(button);
    render(button, readState());
  }

  apply(readState());
  ensureButton();

  // Client-side navigation can re-render the page body, so re-add the button if it disappears.
  new MutationObserver(function () {
    ensureButton();
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
