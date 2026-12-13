/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{vue,js,ts,jsx,tsx}'
  ],
  theme: {
    extend: {
      colors: {
        primary: '#004ac6',
        'primary-container': '#2563eb',
        surface: '#f7f9fb',
        'surface-low': '#f2f4f6'
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Arial', 'Helvetica', 'sans-serif']
      }
    }
  },
  plugins: []
}
