/* Motion & interaction layer — progressive enhancement, reduced-motion aware. */
(function () {
  "use strict";

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const reduce = () => prefersReducedMotion.matches;

  /* ── Scroll reveals ───────────────────────────────────────────────────── */
  const revealAll = (nodes) => nodes.forEach((node) => node.classList.add("is-visible"));

  function initReveals() {
    const nodes = Array.from(document.querySelectorAll("[data-reveal]"));
    if (!nodes.length) return;

    if (reduce() || !("IntersectionObserver" in window)) {
      revealAll(nodes);
      return;
    }

    nodes.forEach((node) => {
      const siblings = Array.from(node.parentElement?.children || []).filter((el) =>
        el.hasAttribute("data-reveal")
      );
      const index = siblings.indexOf(node);
      if (index > 0) {
        node.style.setProperty("--reveal-delay", `${Math.min(index * 70, 420)}ms`);
      }
    });

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -32px 0px", threshold: 0 }
    );

    nodes.forEach((node) => observer.observe(node));

    // Safety net: anything already on screen after load must never stay hidden.
    window.addEventListener("load", () => {
      const limit = window.innerHeight;
      nodes.forEach((node) => {
        if (node.classList.contains("is-visible")) return;
        if (node.getBoundingClientRect().top >= limit) return;
        node.classList.add("is-visible");
        observer.unobserve(node);
      });
    });
  }

  /* ── Header elevation on scroll ───────────────────────────────────────── */
  function initHeader() {
    const header = document.querySelector("[data-site-header]");
    if (!header) return;

    let ticking = false;
    const update = () => {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
      ticking = false;
    };

    update();
    window.addEventListener(
      "scroll",
      () => {
        if (ticking) return;
        ticking = true;
        window.requestAnimationFrame(update);
      },
      { passive: true }
    );
  }

  /* ── Mobile navigation panel ──────────────────────────────────────────── */
  function initMobileNav() {
    const toggle = document.getElementById("nav-toggle");
    const panel = document.getElementById("nav-menu");
    if (!toggle || !panel) return;

    const setOpen = (open) => {
      toggle.setAttribute("aria-expanded", String(open));
      panel.classList.toggle("hidden", !open);
      panel.classList.toggle("flex", open);
      panel.classList.toggle("is-open", open);
      document.documentElement.classList.toggle("nav-locked", open && window.innerWidth < 768);
      const iconOpen = toggle.querySelector("[data-icon-open]");
      const iconClose = toggle.querySelector("[data-icon-close]");
      if (iconOpen) iconOpen.classList.toggle("hidden", open);
      if (iconClose) iconClose.classList.toggle("hidden", !open);
    };

    toggle.addEventListener("click", () => {
      setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });

    panel.addEventListener("click", (event) => {
      if (event.target.closest("a")) setOpen(false);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        setOpen(false);
        toggle.focus();
      }
    });

    document.addEventListener("click", (event) => {
      if (toggle.getAttribute("aria-expanded") !== "true") return;
      if (event.target.closest("#nav-menu") || event.target.closest("#nav-toggle")) return;
      setOpen(false);
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth >= 768 && toggle.getAttribute("aria-expanded") === "true") {
        setOpen(false);
      }
    });
  }

  /* ── Client-side active navigation state ──────────────────────────────── */
  function initActiveNav() {
    const path = window.location.pathname.replace(/\/+$/, "") || "/";
    document.querySelectorAll("nav a[href]").forEach((link) => {
      if (link.hasAttribute("aria-current")) return;
      let url;
      try {
        url = new URL(link.getAttribute("href"), window.location.origin);
      } catch (error) {
        return;
      }
      if (url.origin !== window.location.origin) return;
      const target = url.pathname.replace(/\/+$/, "") || "/";
      if (target === "/" || target !== path) return;
      link.setAttribute("aria-current", "page");
    });
  }

  /* ── Animated counters ────────────────────────────────────────────────── */
  function initCounters() {
    const counters = Array.from(document.querySelectorAll("[data-count-to]"));
    if (!counters.length) return;

    const format = (value) =>
      new Intl.NumberFormat(document.documentElement.lang || "en", {
        maximumFractionDigits: 0,
      }).format(value);

    const run = (node) => {
      const target = Number(node.dataset.countTo);
      if (!Number.isFinite(target)) return;
      if (reduce()) {
        node.textContent = format(target);
        return;
      }
      const duration = 900;
      const start = performance.now();
      const tick = (now) => {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        node.textContent = format(Math.round(target * eased));
        if (progress < 1) window.requestAnimationFrame(tick);
      };
      window.requestAnimationFrame(tick);
    };

    if (!("IntersectionObserver" in window)) {
      counters.forEach(run);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          run(entry.target);
          observer.unobserve(entry.target);
        });
      },
      { threshold: 0.4 }
    );

    counters.forEach((node) => observer.observe(node));
  }

  /* ── Toasts ───────────────────────────────────────────────────────────── */
  function initToasts() {
    document.querySelectorAll("[data-toast]").forEach((toast) => {
      const close = toast.querySelector("[data-toast-close]");
      let timer;

      const dismiss = () => {
        window.clearTimeout(timer);
        toast.classList.add("is-leaving");
        window.setTimeout(() => {
          toast.remove();
          const region = toast.parentElement;
          if (region && !region.querySelector("[data-toast]")) region.remove();
        }, 220);
      };

      const schedule = () => {
        if (toast.dataset.toastPersistent === "true") return;
        timer = window.setTimeout(dismiss, 7000);
      };

      close?.addEventListener("click", dismiss);
      toast.addEventListener("mouseenter", () => window.clearTimeout(timer));
      toast.addEventListener("mouseleave", schedule);
      toast.addEventListener("focusin", () => window.clearTimeout(timer));
      toast.addEventListener("focusout", schedule);
      schedule();
    });
  }

  /* ── Account menu (native details) ────────────────────────────────────── */
  function initUserMenu() {
    const menus = Array.from(document.querySelectorAll("[data-user-menu]"));
    if (!menus.length) return;

    document.addEventListener("click", (event) => {
      menus.forEach((menu) => {
        if (!menu.contains(event.target)) menu.open = false;
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      menus.forEach((menu) => {
        if (!menu.open) return;
        menu.open = false;
        menu.querySelector("summary")?.focus();
      });
    });
  }

  /* ── Dashboard sidebar disclosure ─────────────────────────────────────── */
  function initDashNav() {
    const nav = document.querySelector("[data-dash-nav]");
    if (!nav) return;
    const desktop = () => window.matchMedia("(min-width: 1024px)").matches;
    nav.open = desktop();
    window.addEventListener("resize", () => {
      nav.open = desktop();
    });
  }

  /* ── Advanced filters open when active ────────────────────────────────── */
  function initFilterDisclosure() {
    const details = document.querySelector("details[data-filters-advanced]");
    if (!details) return;
    const hasActiveValue = Array.from(details.querySelectorAll("input, select")).some((field) => {
      if (field.type === "hidden") return false;
      if (field.tagName === "SELECT") return field.value && field.value !== field.options[0]?.value;
      return Boolean(field.value);
    });
    if (hasActiveValue) details.open = true;
  }

  function boot() {
    initReveals();
    initHeader();
    initMobileNav();
    initActiveNav();
    initCounters();
    initToasts();
    initUserMenu();
    initDashNav();
    initFilterDisclosure();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
