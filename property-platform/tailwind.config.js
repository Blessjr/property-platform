/** @type {import('tailwindcss').Config} */
/**
 * PropertyHub design system — "Emirates editorial".
 *
 * Deep navy ink, a single professional blue for action, restrained metallic
 * gold for accent, and a cool paper canvas. Scales are remapped so existing
 * `emerald-*` utilities keep resolving to the brand blue.
 *
 * Tokens live here (colour, type, elevation, motion); reusable component
 * recipes live in `static/src/input.css`.
 */
const brand = {
  50: "#eef4ff",
  100: "#dbe6ff",
  200: "#bfd3ff",
  300: "#93b4fd",
  400: "#6090fa",
  500: "#3b76f6",
  600: "#2563eb",
  700: "#1d4ed8",
  800: "#1e40af",
  900: "#1b357f",
  950: "#0b1526",
};

const ink = {
  50: "#f5f7fa",
  100: "#e9edf3",
  200: "#d3dce8",
  300: "#adbbcf",
  400: "#7f92ad",
  500: "#647697",
  600: "#4f6080",
  700: "#3f4d68",
  800: "#263451",
  900: "#16233c",
  950: "#0b1526",
};

const teal = {
  50: "#f0fdfa",
  100: "#ccfbf1",
  200: "#99f6e4",
  300: "#5eead4",
  400: "#2dd4bf",
  500: "#0d9488",
  600: "#0f766e",
  700: "#115e59",
  800: "#134e4a",
  900: "#134e4a",
  950: "#042f2e",
};

const gold = {
  50: "#fbf7ec",
  100: "#f6edd4",
  200: "#ecdcae",
  300: "#ddc47f",
  400: "#cfa85a",
  500: "#c1943f",
  600: "#a87c33",
  700: "#8a632c",
  800: "#6f4f27",
  900: "#5c4223",
  950: "#33240f",
};

const slate = {
  50: "#f8fafc",
  100: "#f1f5f9",
  200: "#e4e9f1",
  300: "#cbd5e1",
  400: "#94a3b8",
  500: "#647697",
  600: "#4f6080",
  700: "#3f4d68",
  800: "#263451",
  900: "#16233c",
  950: "#0b1526",
};

module.exports = {
  content: ["./templates/**/*.html", "./static/js/**/*.js", "./apps/**/*.py"],
  theme: {
    extend: {
      colors: {
        slate,
        emerald: brand, // legacy alias used across templates
        brand,
        navy: ink,
        ink,
        teal,
        accent: teal,
        gold,
        aed: gold,
        canvas: "#f6f8fc",
        surface: "#ffffff",
        success: { DEFAULT: "#15803d", 50: "#f0fdf4", 100: "#dcfce7", 600: "#15803d", 700: "#166534" },
        warning: { DEFAULT: "#d97706", 50: "#fffbeb", 100: "#fef3c7", 600: "#d97706", 700: "#b45309" },
        danger: { DEFAULT: "#dc2626", 50: "#fef2f2", 100: "#fee2e2", 600: "#dc2626", 700: "#b91c1c" },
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
        display: ["Inter", "Cairo", "ui-sans-serif", "system-ui", "sans-serif"],
        arabic: ["Cairo", "Tajawal", "Noto Sans Arabic", "Arial", "sans-serif"],
      },
      fontSize: {
        "2xs": ["0.6875rem", { lineHeight: "1rem", letterSpacing: "0.02em" }],
      },
      letterSpacing: {
        display: "-0.022em",
      },
      borderRadius: {
        xl: "0.75rem",
        "2xl": "1rem",
        "3xl": "1.25rem",
        "4xl": "1.75rem",
        "5xl": "2.25rem",
      },
      boxShadow: {
        card: "0 1px 2px rgb(11 21 38 / 0.05), 0 10px 28px -18px rgb(11 21 38 / 0.22)",
        soft: "0 10px 34px -18px rgb(11 21 38 / 0.24)",
        lift: "0 24px 60px -28px rgb(11 21 38 / 0.34)",
        glow: "0 18px 50px -22px rgb(29 78 216 / 0.55)",
        gold: "0 14px 40px -20px rgb(193 148 63 / 0.6)",
        inset: "inset 0 1px 0 rgb(255 255 255 / 0.12)",
      },
      maxWidth: { "8xl": "88rem", "9xl": "96rem" },
      spacing: { 18: "4.5rem", 112: "28rem" },
      transitionTimingFunction: {
        "out-expo": "cubic-bezier(0.16, 1, 0.3, 1)",
        spring: "cubic-bezier(0.34, 1.56, 0.64, 1)",
        "in-out-soft": "cubic-bezier(0.4, 0, 0.2, 1)",
      },
      transitionDuration: { 250: "250ms", 400: "400ms", 600: "600ms" },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translate3d(0, 14px, 0)" },
          to: { opacity: "1", transform: "translate3d(0, 0, 0)" },
        },
        "fade-in": {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        "scale-in": {
          from: { opacity: "0", transform: "scale(0.97)" },
          to: { opacity: "1", transform: "scale(1)" },
        },
        "slide-in-end": {
          from: { opacity: "0", transform: "translate3d(16px, 0, 0)" },
          to: { opacity: "1", transform: "translate3d(0, 0, 0)" },
        },
        shimmer: {
          "100%": { transform: "translateX(100%)" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-8px)" },
        },
        "pulse-soft": {
          "0%, 100%": { opacity: "0.55" },
          "50%": { opacity: "0.9" },
        },
        "count-pop": {
          "0%": { transform: "translateY(4px)", opacity: "0.4" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.5s cubic-bezier(0.16, 1, 0.3, 1) both",
        "fade-in": "fade-in 0.4s ease-out both",
        "scale-in": "scale-in 0.35s cubic-bezier(0.16, 1, 0.3, 1) both",
        "slide-in-end": "slide-in-end 0.4s cubic-bezier(0.16, 1, 0.3, 1) both",
        shimmer: "shimmer 1.6s infinite",
        float: "float 7s ease-in-out infinite",
        "pulse-soft": "pulse-soft 6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
