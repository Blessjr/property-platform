/** @type {import('tailwindcss').Config} */
/**
 * PropertyHub design system — professional international SaaS + marketplace.
 *
 * Brand palette (spec):
 *   Primary Deep Navy   #0F172A   (brand-950 / navy / emerald-950)
 *   Secondary Prof. Blue #1D4ED8   (brand-600 / brand-700 / emerald-600 / emerald-700)
 *   Accent Teal          #0D9488   (accent / teal-500 / teal-600)
 *   Background           #F8FAFC
 *   Card                 #FFFFFF
 *   Text                 #1E293B  +  secondary #64748B
 *   Success              #16A34A
 *   Warning              #F59E0B
 *   Danger               #DC2626
 * Remaps the `emerald` scale already used across templates.
 */
const blue = {
  50: "#eff6ff",
  100: "#dbeafe",
  200: "#bfdbfe",
  300: "#93c5fd",
  400: "#60a5fa",
  500: "#3b82f6",
  600: "#1d4ed8", // professional blue
  700: "#1d4ed8",
  800: "#1e40af",
  900: "#1e3a8a",
  950: "#0f172a", // deep navy
};

const navy = {
  50: "#eef4fb",
  100: "#dce8f7",
  200: "#bcd3ef",
  300: "#8fb5e3",
  400: "#5b8fd4",
  500: "#3572c4",
  600: "#1d4ed8",
  700: "#1d4ed8",
  800: "#1e40af",
  900: "#1e3a8a",
  950: "#0f172a",
};

const teal = {
  50: "#f0fdfa",
  100: "#ccfbf1",
  200: "#99f6e4",
  300: "#5eead4",
  400: "#2dd4bf",
  500: "#0d9488", // accent teal
  600: "#0f766e", // owner primary
  700: "#115e59",
  800: "#134e4a",
  900: "#134e4a",
  950: "#042f2e",
};

const gold = {
  50: "#fdf8ec",
  100: "#faefcf",
  200: "#f4dfa4",
  300: "#eccb6e",
  400: "#e3b94a",
  500: "#f59e0b", // warning / accent
  600: "#d97706",
  700: "#b45309",
  800: "#7f651f",
  900: "#68531e",
  950: "#3a2e0f",
};

module.exports = {
  content: ["./templates/**/*.html", "./static/js/**/*.js", "./apps/**/*.py"],
  theme: {
    extend: {
      colors: {
        slate: {
          50: "#f8fafc",
          100: "#f1f5f9",
          200: "#e2e8f0",
          300: "#cbd5e1",
          400: "#64748b",
          500: "#64748b",
          600: "#475569",
          700: "#334155", // main text
          800: "#1e293b", // dark slate
          900: "#0f172a",
          950: "#020617",
        },
        emerald: blue, // re-theme existing `emerald-*` to professional blue
        teal,
        brand: navy,
        gold,
        navy,
        accent: teal,
        success: { DEFAULT: "#16a34a", 50: "#f0fdf4", 100: "#dcfce7", 600: "#16a34a", 700: "#15803d" },
        warning: { DEFAULT: "#f59e0b", 50: "#fffbeb", 100: "#fef3c7", 600: "#f59e0b", 700: "#b45309" },
        danger: { DEFAULT: "#dc2626", 50: "#fef2f2", 100: "#fee2e2", 600: "#dc2626", 700: "#b91c1c" },
        aed: gold,
      },
      fontFamily: {
        sans: ["Inter", "Cairo", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "Noto Sans Arabic", "sans-serif"],
        arabic: ["Cairo", "Tajawal", "Noto Sans Arabic", "Arial", "sans-serif"],
        display: ["Inter", "Poppins", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      borderRadius: { "2xl": "1rem", "3xl": "1.25rem" },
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
