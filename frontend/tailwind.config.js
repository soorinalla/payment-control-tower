/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Background hierarchy (darkest → lightest)
        navy: {
          950: '#060d1a',  // page background
          900: '#0d1829',  // card background
          800: '#0f2040',  // slightly lighter card
          700: '#1a2f52',  // hover/active states
        },
        // Border colors
        'card-border': '#1e3a5f',
        'card-border-light': '#2a4a7f',
        // Semantic status colors
        success: '#10b981',   // emerald-500
        warning: '#f59e0b',   // amber-500
        critical: '#ef4444',  // red-500
        // Text hierarchy
        'text-primary': '#e2e8f0',
        'text-secondary': '#94a3b8',
        'text-muted': '#64748b',
      },
      animation: {
        // Pulsing dot for LIVE indicator and critical alerts
        'pulse-slow': 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'pulse-fast': 'pulse 0.8s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        // Slide-up animation for investigation feed items
        'slide-up': 'slideUp 0.4s ease-out',
        // Glow effect for critical status cards
        'glow-red': 'glowRed 2s ease-in-out infinite',
        'glow-amber': 'glowAmber 2s ease-in-out infinite',
        // Fade in
        'fade-in': 'fadeIn 0.3s ease-out',
        // Shimmer for loading states
        'shimmer': 'shimmer 2s linear infinite',
      },
      keyframes: {
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        glowRed: {
          '0%, 100%': { boxShadow: '0 0 5px rgba(239,68,68,0.3)' },
          '50%': { boxShadow: '0 0 20px rgba(239,68,68,0.6), 0 0 40px rgba(239,68,68,0.3)' },
        },
        glowAmber: {
          '0%, 100%': { boxShadow: '0 0 5px rgba(245,158,11,0.3)' },
          '50%': { boxShadow: '0 0 20px rgba(245,158,11,0.6), 0 0 40px rgba(245,158,11,0.3)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
}
