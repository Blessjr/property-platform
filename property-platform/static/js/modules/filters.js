// AI search box: turns a sentence into filters and reloads the page with them.
(function () {
  "use strict";
  const form = document.getElementById("ai-search-form");
  const input = document.getElementById("ai-query");
  const status = document.getElementById("ai-status");
  if (!form || !input) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    status.textContent = "Understanding your request…";
    try {
      const res = await fetch(`${form.dataset.url}?q=${encodeURIComponent(text)}`);
      if (!res.ok) throw new Error(res.status);
      const { filters } = await res.json();
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== "" && value != null) {
          params.set(key, value);
        }
      });
      window.location.search = params.toString();
    } catch (err) {
      status.textContent = "Sorry, the assistant is unavailable. Use the filters below.";
    }
  });
})();
