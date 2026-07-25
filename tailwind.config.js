/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: [
    "./src/app/**/*.{js,jsx,ts,tsx}",
    "./src/components/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ksp: {
          navy: "#0b1f3a",
          gold: "#c9a227",
          blue: "#1e40af",
        },
      },
    },
  },
  plugins: [],
};
