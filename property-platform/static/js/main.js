document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("nav-toggle");
  const menu = document.getElementById("nav-menu");
  if (toggle && menu) {
    const iconOpen = toggle.querySelector(".nav-toggle-icon-open");
    const iconClose = toggle.querySelector(".nav-toggle-icon-close");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const motionDuration = reduceMotion ? 0 : 180;
    let menuAnimation;

    const setExpanded = (expanded) => {
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.setAttribute("aria-label", expanded ? "Close navigation" : "Open navigation");
      if (iconOpen) iconOpen.classList.toggle("hidden", expanded);
      if (iconClose) iconClose.classList.toggle("hidden", !expanded);
    };

    const openMenu = () => {
      if (menuAnimation) menuAnimation.cancel();
      menu.classList.remove("hidden");
      menu.classList.add("flex");
      setExpanded(true);
      if (menu.animate) {
        menuAnimation = menu.animate(
          [
            { opacity: 0, transform: "translateY(-6px)" },
            { opacity: 1, transform: "translateY(0)" },
          ],
          { duration: motionDuration, easing: "ease-out" },
        );
      }
    };

    const closeMenu = () => {
      if (toggle.getAttribute("aria-expanded") !== "true") return;
      setExpanded(false);
      const finishClose = () => {
        if (toggle.getAttribute("aria-expanded") === "true") return;
        menu.classList.add("hidden");
        menu.classList.remove("flex");
      };
      if (menuAnimation) menuAnimation.cancel();
      if (menu.animate && motionDuration > 0) {
        menuAnimation = menu.animate(
          [
            { opacity: 1, transform: "translateY(0)" },
            { opacity: 0, transform: "translateY(-6px)" },
          ],
          { duration: motionDuration, easing: "ease-in" },
        );
        menuAnimation.finished.then(finishClose).catch(() => {});
      } else {
        finishClose();
      }
    };

    toggle.addEventListener("click", () => {
      const expanded = toggle.getAttribute("aria-expanded") === "true";
      if (expanded) closeMenu();
      else openMenu();
    });

    menu.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeMenu();
    });
  }

  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const password = document.getElementById(button.getAttribute("aria-controls"));
      if (!password) return;

      const visible = password.type === "password";
      password.type = visible ? "text" : "password";
      button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
      button.setAttribute("aria-pressed", String(visible));
      button.querySelector("[data-icon-show]").classList.toggle("hidden", visible);
      button.querySelector("[data-icon-hide]").classList.toggle("hidden", !visible);
    });
  });

  const localeParts = (navigator.language || "").split(/[-_]/);
  const localeRegion = localeParts.slice(1).find((part) => /^[A-Za-z]{2}$/.test(part));
  if (localeRegion) {
    const region = localeRegion.toUpperCase();
    document.querySelectorAll("select[data-phone-country-autodetect]").forEach((select) => {
      if (Array.from(select.options).some((option) => option.value === region)) {
        select.value = region;
      }
    });
  }

  const browserTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const timezoneCookie = document.cookie.split("; ").find((cookie) => cookie.startsWith("browser_timezone="));
  const savedTimezone = timezoneCookie ? timezoneCookie.slice("browser_timezone=".length) : "";
  if (browserTimezone && savedTimezone !== browserTimezone) {
    const secure = location.protocol === "https:" ? "; Secure" : "";
    document.cookie = `browser_timezone=${browserTimezone}; Path=/; SameSite=Lax${secure}`;
    location.reload();
  }
});
