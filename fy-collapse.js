// Makes Faye guide cards with the fy-collapsible class collapsible, closed by default.
// Without this script the cards stay open, so their content is never hidden for good.
// Steps inside <div className="fy-steps-collapsible"> keep their titles visible and start with their
// content closed; clicking a title opens or closes that step.
// Also turns the Going live checklist items, and any <ul className="fy-checks fy-checklist"> in a guide,
// into checkboxes. Ticks are kept in this browser's localStorage, and each Going live card head shows
// how many of its items are done.
(function () {
  var STORE = "fy-golive-checks";

  function load() {
    try {
      return JSON.parse(localStorage.getItem(STORE)) || {};
    } catch (e) {
      return {};
    }
  }

  function save(state) {
    try {
      localStorage.setItem(STORE, JSON.stringify(state));
    } catch (e) {}
  }

  function updateProgress(card) {
    var items = card.querySelectorAll('.fy-checks li[role="checkbox"]');
    var done = card.querySelectorAll('.fy-checks li[aria-checked="true"]').length;
    var badge = card.querySelector(".fy-card-progress");
    if (!badge || !items.length) return;
    badge.textContent = done + "/" + items.length;
    card.classList.toggle("fy-done", done === items.length);
  }

  function initChecks(root) {
    root.querySelectorAll(".fy-golive .fy-card:not(.fy-checks-ready)").forEach(function (card) {
      var head = card.querySelector(".fy-card-head");
      var title = card.querySelector(".fy-card-title");
      var items = card.querySelectorAll(".fy-checks li");
      if (!head || !items.length) return;
      card.classList.add("fy-checks-ready");
      var badge = document.createElement("span");
      badge.className = "fy-card-progress";
      head.insertBefore(badge, head.querySelector(".fy-owner"));
      items.forEach(function (item) {
        var key = (title ? title.textContent : "") + "|" + item.textContent.trim();
        makeCheckbox(item, key, function () {
          updateProgress(card);
        });
      });
      updateProgress(card);
    });

    // Standalone checklists in guides. Keys include the page path, so pages don't share ticks.
    root.querySelectorAll("ul.fy-checklist:not(.fy-checks-ready)").forEach(function (list) {
      list.classList.add("fy-checks-ready");
      list.querySelectorAll("li").forEach(function (item) {
        makeCheckbox(item, "page:" + location.pathname + "|" + item.textContent.trim());
      });
    });
  }

  function makeCheckbox(item, key, onChange) {
    item.setAttribute("role", "checkbox");
    item.setAttribute("tabindex", "0");
    item.setAttribute("aria-checked", String(!!load()[key]));
    function toggle() {
      var checked = item.getAttribute("aria-checked") !== "true";
      item.setAttribute("aria-checked", String(checked));
      var next = load();
      if (checked) next[key] = true;
      else delete next[key];
      save(next);
      if (onChange) onChange();
    }
    item.addEventListener("click", function (event) {
      if (event.target.closest("a")) return;
      toggle();
    });
    item.addEventListener("keydown", function (event) {
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        toggle();
      }
    });
  }

  // Collapsible steps. Only attributes are set, never Mintlify's nodes moved, because React owns them.
  function initSteps(root) {
    root.querySelectorAll('.fy-steps-collapsible [data-component-part="step-title"]:not([data-fy-step])').forEach(function (title) {
      var step = title.closest('[role="listitem"]');
      if (!step) return;
      title.setAttribute("data-fy-step", "");
      title.setAttribute("role", "button");
      title.setAttribute("tabindex", "0");
      title.setAttribute("aria-expanded", "false");
      step.setAttribute("data-fy-open", "false");
      function toggle() {
        var open = step.getAttribute("data-fy-open") !== "true";
        step.setAttribute("data-fy-open", String(open));
        title.setAttribute("aria-expanded", String(open));
      }
      title.addEventListener("click", toggle);
      title.addEventListener("keydown", function (event) {
        if (event.key === " " || event.key === "Enter") {
          event.preventDefault();
          toggle();
        }
      });
    });
  }

  function setOpen(card, head, open) {
    card.classList.toggle("fy-open", open);
    head.setAttribute("aria-expanded", String(open));
  }

  function init(root) {
    root.querySelectorAll(".fy-collapsible:not(.fy-ready)").forEach(function (card) {
      var head = card.querySelector(".fy-card-head");
      if (!head) return;
      card.classList.add("fy-ready");
      head.setAttribute("role", "button");
      head.setAttribute("tabindex", "0");
      setOpen(card, head, false);
      head.addEventListener("click", function (event) {
        if (event.target.closest("a")) return;
        setOpen(card, head, !card.classList.contains("fy-open"));
      });
      head.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          setOpen(card, head, !card.classList.contains("fy-open"));
        }
      });
    });
  }

  function start() {
    init(document);
    initChecks(document);
    initSteps(document);
    // Mintlify swaps page content without a full reload, so watch for new cards.
    new MutationObserver(function () {
      init(document);
      initChecks(document);
      initSteps(document);
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
