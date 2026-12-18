/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#182B55",
        lavender: "#E8E0F5",
        babypink: "#F8E5EF",
        paleblue: "#E5EFFB",
        softyellow: "#FFF2CC",
        lightgreen: "#E4F1E5",
        silvergrey: "#E7E9EF",
        darkgrey: "#454B59",
        mutedpurple: "#B8A4D9",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 10px 30px -10px rgba(24, 43, 85, 0.08)",
        card: "0 4px 20px -4px rgba(24, 43, 85, 0.06)",
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.5rem",
      },
    },
  },
  plugins: [],
};
