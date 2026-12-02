// Global behaviour: mobile navigation toggle.
document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("nav-toggle");
  const menu = document.getElementById("nav-menu");
  if (toggle && menu) {
    toggle.addEventListener("click", () => {
      const expanded = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", String(!expanded));
      menu.classList.toggle("hidden", expanded);
      menu.classList.toggle("flex", !expanded);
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
