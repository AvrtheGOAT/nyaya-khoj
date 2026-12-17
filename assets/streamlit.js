/* Nyaya Khoj on Streamlit: theme switch, the example that writes itself into
   the search box, Enter to search, and the small page behaviours.
   nkst.py injects this once into the top page from a zero-height component.
   Event delegation only, so Streamlit re-renders never detach anything.
   Stores one value in localStorage: "nk-theme" = light | dark. */
(function () {
  "use strict";
  var W = window, D = document, root = D.documentElement;
  var reduce = W.matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------------- theme ---------------- */
  function saved() { try { return localStorage.getItem("nk-theme"); } catch (e) { return null; } }
  function current() { return root.dataset.theme === "dark" ? "dark" : "light"; }

  function labels(theme) {
    var btns = D.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
      btns[i].setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
    }
  }

  function apply(theme, persist) {
    root.dataset.theme = theme;
    if (persist) { try { localStorage.setItem("nk-theme", theme); } catch (e) { /* private mode */ } }
    labels(theme);
  }

  apply(saved() || (W.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"), false);

  function toggle(btn) {
    var next = current() === "dark" ? "light" : "dark";
    if (reduce.matches) { apply(next, true); return; }
    if (D.startViewTransition) {                 /* circle wipe from the button */
      var r = btn.getBoundingClientRect();
      var x = r.left + r.width / 2, y = r.top + r.height / 2;
      var end = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      var t = D.startViewTransition(function () { apply(next, true); });
      t.ready.then(function () {
        root.animate(
          { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + end + "px at " + x + "px " + y + "px)"] },
          { duration: 650, easing: "cubic-bezier(0.65, 0, 0.35, 1)", pseudoElement: "::view-transition-new(root)" }
        );
      });
      return;
    }
    root.classList.add("theme-fade");             /* fallback: cross-fade colours */
    apply(next, true);
    setTimeout(function () { root.classList.remove("theme-fade"); }, 500);
  }

  W.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (m) {
    if (!saved()) apply(m.matches ? "dark" : "light", false);
  });

  /* ---------------- the search box ---------------- */
  function box() { return D.querySelector('[data-testid="stForm"] textarea'); }
  function examples() { return W.NK_EXAMPLES || []; }

  /* set the value the way React expects, so Streamlit sees it */
  function fill(el, text) {
    var setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
    setter.call(el, text);
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }

  var seg = W.Intl && Intl.Segmenter ? new Intl.Segmenter(undefined, { granularity: "grapheme" }) : null;
  function graphemes(s) {
    if (!seg) return Array.from(s);
    var out = [], it = seg.segment(s)[Symbol.iterator](), n;
    while (!(n = it.next()).done) out.push(n.value.segment);
    return out;
  }

  var idx = 0, phase = "type", shown = "", timer = null;

  function syncPill() {
    var el = box(), empty = !el || !el.value;
    var pills = D.querySelectorAll("[data-use-example]");
    for (var i = 0; i < pills.length; i++) pills[i].classList.toggle("hidden", !empty);
    var hint = D.getElementById("nk-query-hint");
    if (hint) hint.style.display = empty ? "" : "none";
  }

  function show(ex) {
    var el = box();
    if (el) {
      el.setAttribute("placeholder", shown || " ");
      if (ex) el.setAttribute("lang", ex.lang);
    }
    var tag = D.getElementById("nk-example-lang");
    if (tag && ex) tag.textContent = ex.name;
  }

  function step() {
    var list = examples();
    if (!list.length) { timer = setTimeout(step, 500); return; }
    var ex = list[idx % list.length], g = graphemes(ex.text);
    var el = box();
    if (!el) { timer = setTimeout(step, 400); return; }
    if (reduce.matches) { shown = ex.text; show(ex); idx++; timer = setTimeout(step, 4200); return; }
    if (el.value) { timer = setTimeout(step, 600); return; }   /* reader is typing */
    var n = graphemes(shown).length;
    if (phase === "type") {
      if (n < g.length) { shown = g.slice(0, n + 1).join(""); show(ex); timer = setTimeout(step, 42); }
      else { phase = "hold"; timer = setTimeout(step, 2400); }
    } else if (phase === "hold") {
      phase = "erase"; timer = setTimeout(step, 20);
    } else if (n > 0) {
      shown = g.slice(0, n - 1).join(""); show(ex); timer = setTimeout(step, 16);
    } else {
      phase = "type"; idx++; timer = setTimeout(step, 260);
    }
  }

  function useExample() {
    var el = box(), list = examples();
    if (!el || !list.length) return;
    var ex = list[idx % list.length];
    if (!el.value) { fill(el, ex.text); el.setAttribute("lang", ex.lang); }
    el.focus();
    syncPill();
  }

  /* Streamlit stores a form text box's value only on blur or on its own
     Ctrl+Enter, which also submits. Enter goes through that path so the
     search never sees a stale value. If the text is unchanged since the last
     search, Streamlit ignores it, and the button is clicked instead. */
  function submit() {
    var el = box();
    if (!el) return;
    var ev = new KeyboardEvent("keydown", { key: "Enter", code: "Enter", ctrlKey: true,
                                            bubbles: true, cancelable: true });
    el.dispatchEvent(ev);
    if (ev.defaultPrevented) return;
    var b = D.querySelector('[data-testid="stFormSubmitButton"] button');
    if (b && !b.disabled) b.click();
  }

  function focusBox(clear) {
    var el = box();
    if (!el) return;
    if (clear && el.value) fill(el, "");
    el.scrollIntoView({ behavior: reduce.matches ? "auto" : "smooth", block: "center" });
    el.focus({ preventScroll: true });
    syncPill();
  }

  D.addEventListener("keydown", function (e) {
    var el = e.target;
    if (!el || el !== box()) return;
    if (e.key === "Tab" && !e.shiftKey && !el.value && examples().length) {
      e.preventDefault(); useExample();
    } else if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !e.ctrlKey && !e.metaKey) {
      e.preventDefault(); e.stopPropagation(); submit();
    }
  }, true);

  /* typing clears the "describe what happened" error, as in the Reflex build */
  D.addEventListener("input", function (e) {
    var el = box();
    if (e.target !== el) return;
    syncPill();
    var er = D.getElementById("nk-query-error");
    if (er && el.value.trim()) { er.style.display = "none"; er.classList.remove("nk-invalid"); }
  }, true);

  D.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var b = t.closest("[data-theme-toggle]");
    if (b) { e.preventDefault(); toggle(b); return; }
    if (t.closest("[data-use-example]")) { e.preventDefault(); useExample(); return; }
    if (t.closest("[data-new-search]")) { e.preventDefault(); focusBox(true); return; }
    if (t.closest("[data-focus-ask]")) { e.preventDefault(); focusBox(false); return; }
  }, true);

  /* ---------------- after each Streamlit render ---------------- */
  var lastRun = null, lastErr = null, started = false, queued = false;

  function afterRender() {
    queued = false;
    labels(current());
    syncPill();
    if (!started && box()) { started = true; step(); }

    var res = D.querySelector("[data-results-run]");
    if (res && res.getAttribute("data-results-run") !== lastRun) {
      lastRun = res.getAttribute("data-results-run");
      res.scrollIntoView({ behavior: reduce.matches ? "auto" : "smooth", block: "start" });
    }
    var err = D.querySelector("[data-error-run]");
    if (err && err.getAttribute("data-error-run") !== lastErr) {
      lastErr = err.getAttribute("data-error-run");
      var el = box(); if (el) el.focus({ preventScroll: true });
    }
    stickyCta();
  }

  function stickyCta() {
    var cta = D.querySelector(".mobile-cta"), form = D.querySelector('[data-testid="stForm"]');
    if (!cta) return;
    var gone = !form || form.getBoundingClientRect().bottom < 0;
    var foot = D.querySelector(".foot");
    var atFoot = foot && foot.getBoundingClientRect().top < innerHeight;
    cta.classList.toggle("show", gone && !atFoot);
  }

  D.addEventListener("scroll", stickyCta, true);
  new MutationObserver(function () {
    if (!queued) { queued = true; requestAnimationFrame(afterRender); }
  }).observe(D.body, { childList: true, subtree: true });
  afterRender();
})();
