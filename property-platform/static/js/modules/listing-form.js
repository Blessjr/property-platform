// Owner listing form: "Suggest description" (calls the assistant service).
(function () {
  "use strict";
  const form = document.getElementById("listing-form");
  const btn = document.getElementById("ai-describe");
  if (!form || !btn) return;

  btn.addEventListener("click", async () => {
    const data = new FormData();
    ["title", "category", "listing_type", "price", "currency", "rent_period", "city", "address",
     "bedrooms", "bathrooms", "area_m2", "year", "mileage", "brand"].forEach((name) => {
      const field = form.elements[name];
      if (field && field.value) data.append(name, field.value);
    });
    const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Writing…";
    try {
      const res = await fetch(form.dataset.describeUrl, { method: "POST", body: data, headers: { "X-CSRFToken": csrf } });
      if (!res.ok) throw new Error(res.status);
      const { description } = await res.json();
      const box = form.elements["description"];
      if (!box.value.trim() || window.confirm("Replace the current description?")) box.value = description;
    } catch (_) {
      window.alert("The assistant is unavailable right now.");
    } finally {
      btn.disabled = false;
      btn.textContent = original;
    }
  });
})();
