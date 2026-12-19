/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./core/templates/**/*.html",
    "./catalog/templates/**/*.html",
    "./analytics/templates/**/*.html",
    "./core/**/*.py",
    "./catalog/**/*.py",
    "./analytics/**/*.py",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        hjs: {
          orange: "#E06319",
          "orange-hover": "#C25110",
          gold: "#F2B705",
          "gold-soft": "#FEF3C7",
          cream: "#FFFBF5",
          slate: "#1F2937",
          muted: "#6B7280",
        },
        mp: {
          shopee: "#EE4D2D",
          "shopee-hover": "#D93D1F",
          tokopedia: "#03AC0E",
          "tokopedia-hover": "#02910C",
          tiktok: "#111827",
          "tiktok-accent": "#FE2C55",
          whatsapp: "#25D366",
          "whatsapp-hover": "#1EBE5D",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 4px 20px -4px rgba(31, 41, 55, 0.08)",
        "card-hover": "0 14px 30px -8px rgba(224, 99, 25, 0.16)",
      },
    },
  },
  plugins: [],
};
