import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{html,js,svelte,ts}'],
  theme: {
    extend: {
      colors: {
        surface: '#0f172a',
        muted: '#334155',
        accent: '#0ea5e9'
      }
    }
  },
  plugins: []
};

export default config;
