/* Nyaya Khoj: theme switch and the rotating example in the search box.
   Plain DOM, event delegation, so React re-renders never detach anything.
   Stores one value in localStorage: "nk-theme" = light | dark. No cookies. */
(function () {
  "use strict";
  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------------- theme ---------------- */
  function current() { return root.dataset.theme === "dark" ? "dark" : "light"; }

  function labels(theme) {
    var btns = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
      btns[i].setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
    }
  }

  function apply(theme) {
    root.dataset.theme = theme;
    try { localStorage.setItem("nk-theme", theme); } catch (e) { /* private mode */ }
    labels(theme);
  }

  function toggle(btn) {
    var next = current() === "dark" ? "light" : "dark";
    if (reduce.matches) { apply(next); return; }

    if (document.startViewTransition) {
      var r = btn.getBoundingClientRect();
      var x = r.left + r.width / 2, y = r.top + r.height / 2;
      var end = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      root.classList.add("vt-theme");
      var t = document.startViewTransition(function () { apply(next); });
      t.ready.then(function () {
        root.animate(
          { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + end + "px at " + x + "px " + y + "px)"] },
          { duration: 650, easing: "cubic-bezier(0.65, 0, 0.35, 1)", pseudoElement: "::view-transition-new(root)" }
        );
      });
      t.finished.then(function () { root.classList.remove("vt-theme"); });
      return;
    }
    /* fallback: cross-fade colours */
    root.classList.add("theme-fade");
    apply(next);
    setTimeout(function () { root.classList.remove("theme-fade"); }, 500);
  }

  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("[data-theme-toggle]");
    if (btn) { e.preventDefault(); toggle(btn); }
  });

  /* keep the button's label right after React renders it */
  function syncButtons() { labels(current()); }

  /* ---------------- rotating example ---------------- */
  var BOX = "nk-query";
  var examples = [], idx = 0, shown = "", timer = null, phase = "type", started = false;

  function graphemes(s) {
    if (window.Intl && Intl.Segmenter) {
      return Array.from(new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(s), function (g) { return g.segment; });
    }
    return Array.from(s);
  }

  function box() { return document.getElementById(BOX); }

  function setHint(ex) {
    var el = box();
    if (!el) return;
    el.setAttribute("placeholder", shown);
    el.setAttribute("lang", ex ? ex.lang : "en");
    var tag = document.getElementById("nk-example-lang");
    if (tag) tag.textContent = ex ? ex.name : "";
  }

  function load() {
    var el = box();
    if (!el) return false;
    try { examples = JSON.parse(el.getAttribute("data-examples") || "[]"); } catch (e) { examples = []; }
    return examples.length > 0;
  }

  function step() {
    var el = box();
    if (!el) { timer = setTimeout(step, 500); return; }
    if (!examples.length && !load()) { timer = setTimeout(step, 500); return; }
    var ex = examples[idx % examples.length];
    var g = graphemes(ex.text);

    if (reduce.matches) {           /* no typing: swap whole examples */
      shown = ex.text; setHint(ex); idx++;
      timer = setTimeout(step, 4200); return;
    }
    if (el.value) {                 /* user is typing: pause */
      timer = setTimeout(step, 600); return;
    }
    var n = graphemes(shown).length;
    if (phase === "type") {
      if (n < g.length) { shown = g.slice(0, n + 1).join(""); setHint(ex); timer = setTimeout(step, 42); }
      else { phase = "hold"; timer = setTimeout(step, 2400); }
    } else if (phase === "hold") {
      phase = "erase"; timer = setTimeout(step, 20);
    } else {
      if (n > 0) { shown = g.slice(0, n - 1).join(""); setHint(ex); timer = setTimeout(step, 16); }
      else { phase = "type"; idx++; timer = setTimeout(step, 260); }
    }
  }

  /* Tab on an empty box takes the example on screen */
  function useExample(el) {
    var ex = examples[idx % examples.length];
    if (!ex) return;
    var setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
    setter.call(el, ex.text);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.setAttribute("lang", ex.lang);
  }

  document.addEventListener("keydown", function (e) {
    var el = e.target;
    if (!el || el.id !== BOX) return;
    if (e.key === "Tab" && !e.shiftKey && !el.value && examples.length) {
      e.preventDefault();
      useExample(el);
    }
  });
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-use-example]");
    if (!b) return;
    var el = box();
    if (el && !el.value) { useExample(el); el.focus(); }
  });

  function boot() {
    syncButtons();
    if (!started && box()) { started = true; step(); }
  }
  new MutationObserver(boot).observe(document.documentElement, { childList: true, subtree: true });
  if (document.readyState !== "loading") boot(); else document.addEventListener("DOMContentLoaded", boot);

  /* follow the OS only until the reader picks a theme */
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (m) {
    var saved = null;
    try { saved = localStorage.getItem("nk-theme"); } catch (e) {}
    if (!saved) root.dataset.theme = m.matches ? "dark" : "light";
  });
})();
