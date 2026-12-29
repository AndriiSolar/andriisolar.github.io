/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["'IBM Plex Sans'", "system-ui", "-apple-system", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
      },
      colors: {
        brand: {
          DEFAULT: "#0052FF",
          hover: "#0040CC",
          muted: "#E0E7FF",
        },
      },
    },
  },
  plugins: [],
};
