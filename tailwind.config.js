/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        muted: {
          canvas: "#14101c",
          wash: "#1e1830",
          deep: "#121018",
          ink: "#ede9ff",
          text: "#cbbce6",
          accent: "#7a5aa6",
          accent2: "#5f3d8e",
          border: "rgba(167, 139, 250, 0.28)",
        },
      },
    },
  },
  plugins: [],
};
