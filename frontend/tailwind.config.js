/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        paper: '#F2F5F8',
        ink: '#0F1B2D',
        graphite: '#4A5A70',
        rule: '#CBD3DC',
        trace: '#2450D8',
        leaf: '#2E7D5B',
        alert: '#B42318',
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
        sans: ['"Hanken Grotesk"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
