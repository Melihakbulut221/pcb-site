import { defineConfig } from 'astro/config';

// SITE_URL and SITE_BASE are set by the GitHub Pages workflow.
// Locally the site runs at the root.
export default defineConfig({
  site: process.env.SITE_URL || 'http://localhost:4321',
  base: process.env.SITE_BASE || '/',
});
