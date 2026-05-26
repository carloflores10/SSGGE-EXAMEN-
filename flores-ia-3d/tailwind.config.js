/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#050816",
        primary: "#007bff",
        secondary: "#8a2be2",
        cyan: "#00ffff",
      },
    },
  },
  plugins: [],
}
