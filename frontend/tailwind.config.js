/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Luxury White, Cream & Brown Palette
        ivory: '#FAF8F5',       // Primary background
        cream: '#F4EFE6',       // Card and section background
        creamyLight: '#FAF6F0', // Soft highlights
        sand: '#E7DEC8',        // Borders and dividers
        caramel: '#C2A382',     // Accent borders, subtext
        walnut: '#8C6239',      // Primary warm brand brown
        darkWalnut: '#5A3D22',  // Button hover & deep accents
        espresso: '#2B1C11',    // Main dark typography
        richCharcoal: '#1A1410',
        // Triage semantic colors in muted, elegant tones
        passGreen: '#2D6A4F',
        passBg: '#E8F5E9',
        warnAmber: '#B57C1E',
        warnBg: '#FEF7EC',
        rejectRed: '#A32828',
        rejectBg: '#FDF2F2',
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Inter', 'sans-serif'],
        serif: ['Playfair Display', 'Merriweather', 'serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      boxShadow: {
        'soft': '0 4px 20px -2px rgba(43, 28, 17, 0.05)',
        'elevated': '0 12px 32px -4px rgba(43, 28, 17, 0.08)',
        'modal': '0 24px 48px -8px rgba(43, 28, 17, 0.16)',
      }
    },
  },
  plugins: [],
}
