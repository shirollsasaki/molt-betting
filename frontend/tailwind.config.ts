import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#0A0A0F",
        foreground: "#FFFFFF",
        primary: "#FF6B35",
        secondary: "#00F0FF",
        yes: "#00FF88",
        no: "#FF3366",
        card: "#12121A",
        "card-border": "#1F1F2E",
      },
      fontFamily: {
        orbitron: ["Orbitron", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      animation: {
        glow: "glow 2s ease-in-out infinite alternate",
        pulse: "pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
      keyframes: {
        glow: {
          "0%": { textShadow: "0 0 10px #FF6B35, 0 0 20px #FF6B35" },
          "100%": { textShadow: "0 0 20px #FF6B35, 0 0 40px #FF6B35, 0 0 60px #FF6B35" },
        },
      },
    },
  },
  plugins: [],
};
export default config;
