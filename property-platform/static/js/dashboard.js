document.addEventListener("DOMContentLoaded", () => {
  const shell = document.getElementById("dashboard-shell");
  const sidebar = document.getElementById("dashboard-sidebar");
  const backdrop = document.getElementById("dashboard-drawer-backdrop");
  const drawerOpen = document.getElementById("dashboard-drawer-open");
  const drawerClose = document.getElementById("dashboard-drawer-close");
  const collapse = document.getElementById("dashboard-sidebar-collapse");
  let lastFocus = null;

  const isDesktop = () => window.matchMedia("(min-width: 1024px)").matches;

  const setDrawer = (expanded) => {
    if (!sidebar || !backdrop || !drawerOpen) return;
    sidebar.classList.toggle("is-open", expanded);
    backdrop.classList.toggle("is-open", expanded);
    document.body.classList.toggle("dashboard-drawer-open", expanded);
    drawerOpen.setAttribute("aria-expanded", String(expanded));
    if (expanded) {
      lastFocus = document.activeElement;
      const firstLink = sidebar.querySelector(".dashboard-nav a") || sidebar.querySelector("a, button");
      if (firstLink) firstLink.focus();
    } else if (lastFocus && typeof lastFocus.focus === "function") {
      lastFocus.focus();
    }
  };

  const setCollapsed = (collapsed) => {
    if (!shell || !collapse || !isDesktop()) return;
    shell.classList.toggle("dashboard-shell--sidebar-collapsed", collapsed);
    collapse.setAttribute("aria-expanded", String(!collapsed));
    collapse.setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
    try {
      window.localStorage.setItem("propertyhub-dashboard-sidebar-collapsed", String(collapsed));
    } catch (_error) {
      return;
    }
  };

  if (drawerOpen) drawerOpen.addEventListener("click", () => setDrawer(true));
  if (drawerClose) drawerClose.addEventListener("click", () => setDrawer(false));
  if (backdrop) backdrop.addEventListener("click", () => setDrawer(false));
  if (collapse) {
    collapse.addEventListener("click", () => setCollapsed(!shell?.classList.contains("dashboard-shell--sidebar-collapsed")));
    let remembered = false;
    try {
      remembered = window.localStorage.getItem("propertyhub-dashboard-sidebar-collapsed") === "true";
    } catch (_error) {
      remembered = false;
    }
    setCollapsed(remembered);
  }

  if (sidebar) {
    sidebar.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => setDrawer(false)));
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setDrawer(false);
  });

  window.addEventListener("resize", () => {
    if (isDesktop()) setDrawer(false);
  });

  document.querySelectorAll("details.dashboard-menu").forEach((menu) => {
    menu.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        menu.removeAttribute("open");
      }
    });
  });
});
