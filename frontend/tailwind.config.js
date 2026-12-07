/** @type {import('tailwindcss').Config} */
const colors = require('tailwindcss/colors');

export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        slate: colors.zinc,
        obsidian: {
          950: '#09090B',
          900: '#121215',
          850: '#0E0E11',
          800: '#1A1A1E',
          700: '#242429',
        },
        signal: {
          DEFAULT: '#FF5500',
          hover: '#FF6A1A',
          active: '#E04800',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
    },
  },
  plugins: [],
}
