/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        carbon: {
          bg: '#060910',
          dark: '#0a0f1e',
          surface: '#0d1326',
          card: '#111a30',
          panel: '#0d1326',
          border: '#1e293b',
          borderGlow: 'rgba(34, 211, 238, 0.35)',
        },
        cyber: {
          cyan: '#22d3ee',   // restrained telemetry cyan
          neon: '#34d399',   // sustainability green
          violet: '#a78bfa',
          amber: '#f59e0b',
          rose: '#f43f5e',
          blue: '#3b82f6',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
      boxShadow: {
        'glow-cyan': '0 0 18px -6px rgba(34, 211, 238, 0.25)',
        'glow-neon': '0 0 18px -6px rgba(52, 211, 153, 0.25)',
        'glass': '0 10px 30px -12px rgba(0, 0, 0, 0.5)',
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'cyber-grid': 'linear-gradient(to right, rgba(34, 211, 238, 0.04) 1px, transparent 1px), linear-gradient(to bottom, rgba(34, 211, 238, 0.04) 1px, transparent 1px)',
      },
      animation: {
        'pulse-slow': 'pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
      keyframes: {}
    },
  },
  plugins: [],
}
