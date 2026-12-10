import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        khoj: {
          amber: "#F59E0B",
          amberDark: "#B45309",
          ink: "#0F172A",
          gemini: "#4F46E5",
        },
      },
      boxShadow: {
        card: "0 12px 32px -12px rgba(15, 23, 42, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
