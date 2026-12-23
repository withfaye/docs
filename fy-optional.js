// Try it playground: collapses the optional fields inside nested objects (trip, travellers, context, ...),
// closed by default, like the top-level ones. Mintlify's `api.optional: "collapsed"` only collapses the
// top level: it wraps every object's optional fields in [data-testid="optional-fields-group"], but only
// hides the top-level group (hidden="until-found").
// The script only sets attributes. style.css hides the fields and draws the toggle row as the group's
// ::before, so no node is added to the tree React owns. A click on that row opens or closes the group.
(function () {
  var GROUP = '[data-testid="optional-fields-group"]';
  // Height of the toggle row drawn by style.css; a click above it toggles an open group.
  var ROW = 36;

  function label(group) {
    var n = group.children.length;
    var open = group.getAttribute("data-fy-optional") === "open";
    return (open ? "Collapse " : "Expand ") + n + " optional field" + (n === 1 ? "" : "s");
  }

  function tag(root) {
    root.querySelectorAll(GROUP).forEach(function (group) {
      // Top-level groups sit directly in a section (api-input-section-Body) and keep Mintlify's own
      // toggle. Nested groups sit in their object's field (api-input-trip, api-input-travellers, ...).
      var field = group.parentElement && group.parentElement.closest('[data-testid^="api-input-"]');
      if (!field || field.getAttribute("data-testid").indexOf("api-input-section-") === 0) return;
      if (!group.hasAttribute("data-fy-optional")) group.setAttribute("data-fy-optional", "closed");
      var text = label(group);
      if (group.getAttribute("data-fy-label") !== text) group.setAttribute("data-fy-label", text);
    });
  }

  document.addEventListener("click", function (event) {
    var group = event.target;
    if (!group || !group.hasAttribute || !group.hasAttribute("data-fy-optional")) return;
    if (event.clientY - group.getBoundingClientRect().top > ROW) return;
    var open = group.getAttribute("data-fy-optional") === "open";
    group.setAttribute("data-fy-optional", open ? "closed" : "open");
    group.setAttribute("data-fy-label", label(group));
  });

  var pending = false;
  new MutationObserver(function () {
    if (pending) return;
    pending = true;
    requestAnimationFrame(function () {
      pending = false;
      tag(document);
    });
  }).observe(document.documentElement, { childList: true, subtree: true });
  tag(document);
})();
