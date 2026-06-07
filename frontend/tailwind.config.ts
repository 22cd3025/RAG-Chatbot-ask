import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17201b",
        paper: "#f8faf7",
        line: "#d8dfd8",
        mint: "#2f8f72",
        coral: "#d95c4b",
        gold: "#b8841a",
      },
    },
  },
  plugins: [],
};

export default config;
