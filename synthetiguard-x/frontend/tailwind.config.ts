import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#f8f5ef",
        ink: "#1c1a18",
        accent: "#0b7a75",
        ember: "#d1495b",
      },
      fontFamily: {
        display: ["Space Grotesk", "ui-sans-serif", "sans-serif"],
        body: ["Plus Jakarta Sans", "ui-sans-serif", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
