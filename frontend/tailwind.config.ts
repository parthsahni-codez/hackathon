import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        "on-secondary-container": "#c9aeff",
        surface: "#141313",
        secondary: "#d2bbff",
        "on-secondary-fixed-variant": "#5a00c6",
        "on-error": "#690005",
        "inverse-surface": "#e5e2e1",
        "outline-variant": "#444748",
        "surface-container": "#201f1f",
        "tertiary-fixed": "#acedff",
        "on-surface-variant": "#c4c7c8",
        "primary-fixed": "#e2e2e2",
        "surface-container-low": "#1c1b1b",
        "surface-bright": "#3a3939",
        "surface-variant": "#353434",
        "tertiary-container": "#acedff",
        "surface-dim": "#141313",
        "surface-container-highest": "#353434",
        "on-primary": "#2f3131",
        "primary-container": "#e2e2e2",
        background: "#141313",
        "on-background": "#e5e2e1",
        "tertiary-fixed-dim": "#4cd7f6",
        "on-surface": "#e5e2e1",
        primary: "#ffffff",
        "secondary-container": "#6001d1",
        "error-container": "#93000a",
        tertiary: "#ffffff",
        error: "#ffb4ab",
        success: "#10B981",
      },
      borderRadius: {
        DEFAULT: "0.125rem",
        lg: "0.25rem",
        xl: "0.5rem",
        full: "0.75rem",
      },
      spacing: {
        xs: "4px",
        sm: "8px",
        md: "16px",
        lg: "24px",
        xl: "48px",
        "container-max": "1280px",
      },
      fontFamily: {
        sans: ["var(--font-geist)", "system-ui", "sans-serif"],
        mono: ["var(--font-jetbrains)", "monospace"],
      },
      fontSize: {
        "display-lg": ["48px", { lineHeight: "56px", letterSpacing: "-0.02em", fontWeight: "700" }],
        "headline-lg": ["32px", { lineHeight: "40px", letterSpacing: "-0.01em", fontWeight: "600" }],
        "headline-md": ["24px", { lineHeight: "32px", fontWeight: "600" }],
        "body-lg": ["16px", { lineHeight: "24px", fontWeight: "400" }],
        "body-md": ["14px", { lineHeight: "20px", fontWeight: "400" }],
        "label-md": ["13px", { lineHeight: "16px", fontWeight: "500" }],
        "code-block": ["14px", { lineHeight: "22px", fontWeight: "400" }],
      },
      maxWidth: {
        "container-max": "1280px",
      },
    },
  },
  plugins: [],
};

export default config;
