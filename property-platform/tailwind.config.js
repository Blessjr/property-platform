/** @type {import('tailwindcss').Config} */
/**
 * PropertyHub design system — professional UAE / Dubai branding.
 *
 * Brand palette: deep "Emirates Navy" for trust + "Dubai Gold" accent,
 * remapping the `emerald` scale the templates already use so the whole
 * platform picks up the professional look without touching every class.
 */
const navy = {
  50: "#eef4fb",
  100: "#dce8f7",
  200: "#bcd3ef",
  300: "#8fb5e3",
  400: "#5b8fd4",
  500: "#3572c4",
  600: "#2a5fb3",
  700: "#214f9a",
  800: "#1c3f7d",
  900: "#18345f",
  950: "#0c1c36",
};

const gold = {
  50: "#fdf8ec",
  100: "#faefcf",
  200: "#f4dfa4",
  300: "#eccb6e",
  400: "#e3b94a",
  500: "#d4af37", // Dubai gold
  600: "#bd9a2f",
  700: "#9c7d24",
  800: "#7f651f",
  900: "#68531e",
  950: "#3a2e0f",
};

module.exports = {
  content: ["./templates/**/*.html", "./static/js/**/*.js", "./apps/**/*.py"],
  theme: {
    extend: {
      colors: {
        // Slightly darker slate-400 for WCAG AA contrast on white.
        slate: { 400: "#64748b" },
        // Re-theme existing emerald usage to the professional navy brand.
        emerald: navy,
        // Also alias teal -> navy for hero gradients.
        teal: { ...navy, 700: navy[700], 800: navy[800], 900: navy[900] },
        // Brand + accent aliases.
        brand: navy,
        gold,
        navy,
        // AED / UAE accents
        aed: gold,
      },
      fontFamily: {
        sans: [
          "Inter",
          "Cairo",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "Noto Sans Arabic",
          "sans-serif",
        ],
        arabic: ["Cairo", "Tajawal", "Noto Sans Arabic", "Arial", "sans-serif"],
        display: ["Poppins", "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.25rem",
      },
      boxShadow: {
        card: "0 1px 3px 0 rgb(12 28 54 / 0.06), 0 1px 2px -1px rgb(12 28 54 / 0.05)",
        soft: "0 8px 30px rgb(12 28 54 / 0.06)",
        lift: "0 18px 48px rgb(12 28 54 / 0.14)",
      },
      maxWidth: { "8xl": "88rem" },
      spacing: { 18: "4.5rem", 112: "28rem" },
    },
  },
  plugins: [],
};
