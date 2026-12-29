export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F7F8F5",
        navy: {
          DEFAULT: "#14213D",
          deep: "#0D1526",
          soft: "#1E2F52",
        },
        oxblood: {
          DEFAULT: "#6E1E2B",
          hover: "#581722",
          light: "#B84A5B",
        },
        brass: {
          DEFAULT: "#A8874A",
          soft: "#C9A96A",
        },
      },
      fontFamily: {
        serif: ["'Cormorant Garamond'", "Georgia", "serif"],
        sans: ["'Source Sans 3'", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
