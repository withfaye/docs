// Endpoint reference pages: tags each section Mintlify renders (endpoint bar, headers, path and query
// parameters, body, response) with data-fy-section, and each field's example and options rows with data-fy-inline, so style.css can show each one as its own card.
// The script only sets attributes. It never moves or rewrites Mintlify's nodes, because React owns them.
(function () {
  var SECTIONS = {
    headers: "headers",
    "path parameters": "path",
    "query parameters": "query",
    body: "body",
    response: "response",
  };

  function tag(root) {
    var page = root.querySelector('[id$="-operation-page"]');
    if (!page) return;
    var bar = page.firstElementChild;
    if (bar && !bar.hasAttribute("data-fy-section")) bar.setAttribute("data-fy-section", "endpoint");

    document.querySelectorAll(".api-section:not([data-fy-section])").forEach(function (section) {
      var title = section.querySelector(".api-section-heading-title");
      if (!title) return;
      var key = SECTIONS[title.textContent.trim().toLowerCase()];
      if (key) section.setAttribute("data-fy-section", key);
    });

    // Short field details, the "Example:" and "Available options:" rows, so style.css can put them on the
    // description's line.
    document.querySelectorAll(".param-head + * > div:not([data-fy-inline])").forEach(function (row) {
      var text = row.textContent.trim();
      var isInline = /^(example|available options):/i.test(text);
      row.setAttribute("data-fy-inline", isInline ? "true" : "false");
      // style.css relabels "Available options:" as "Options:".
      if (/^available options:/i.test(text)) row.setAttribute("data-fy-options", "true");
    });

    // Error responses: message is a string or a list of strings. The spec can't say that without a type menu,
    // so Mintlify labels it "any"; style.css relabels the pill.
    document.querySelectorAll('[data-fy-section="response"] .param-head:not([data-fy-type])').forEach(function (head) {
      var name = head.querySelector('[data-component-part="field-name"]');
      var pill = head.querySelector('[data-component-part="field-info-pill"]');
      var isMessage = !!name && !!pill && name.textContent.trim() === "message" && pill.textContent.trim() === "any";
      head.setAttribute("data-fy-type", isMessage ? "string-or-list" : "");
      if (isMessage) pill.setAttribute("data-fy-type", "string-or-list");
    });
  }

  function start() {
    tag(document);
    // Mintlify swaps page content without a full reload, so tag new sections as they appear.
    new MutationObserver(function () {
      tag(document);
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
