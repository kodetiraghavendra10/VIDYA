export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#FAF6F1",
        navy: {
          DEFAULT: "#4A2C1D",
          deep: "#21140E",
          soft: "#5E3A28",
          muted: "#7A543E",
          tint: "#F2E9E1",
        },
        oxblood: {
          DEFAULT: "#4A2C1D",
          hover: "#5E3A28",
          light: "#8C624A",
        },
        brass: {
          DEFAULT: "#6B442E",
          soft: "#E5D3C2",
        },
      },
      fontFamily: {
        serif: ["'Cormorant Garamond'", "Georgia", "serif"],
        sans: ["'Source Sans 3'", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
