import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

// One folder per project: projects/<slug>/project.md (+ kicad/ and media/).
const projects = defineCollection({
  loader: glob({ base: './projects', pattern: '*/project.md', generateId: ({ entry }) => entry.split('/')[0] }),
  schema: z.object({
    title: z.string(),
    summary: z.string(),
    lede: z.string().optional(),
    tags: z.array(z.string()).default([]),
    status: z.string(),
    rev: z.string().optional(),
    date: z.coerce.date(),
    cover: z.string().optional(),
    highlights: z.array(z.object({ label: z.string(), value: z.string(), note: z.string().optional() })).default([]),
    roles: z.record(z.string(), z.string()).default({}),
    layerNotes: z.record(z.string(), z.string()).default({}),
    layerFigure: z.object({ src: z.string(), caption: z.string() }).optional(),
    figures: z.array(z.object({ src: z.string(), alt: z.string(), caption: z.string() })).default([]),
    revisions: z.array(z.object({ rev: z.string(), title: z.string(), items: z.array(z.string()) })).default([]),
    openItems: z.array(z.string()).default([]),
    // Who made it. Projects without an author belong to the site owner (src/site.config.ts).
    author: z
      .object({
        name: z.string(),
        github: z.string().regex(/^[A-Za-z0-9-]+$/, 'GitHub user name only, no URL').optional(),
        url: z.string().url().optional(),
      })
      .optional(),
    license: z.string().optional(),
  }),
});

export const collections = { projects };
