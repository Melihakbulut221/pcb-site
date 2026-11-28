# PCB portfolio site

A static site that turns KiCad projects into browsable pages: board renders with a
clickable BOM, every copper layer, a 3D model, results figures, revisions and the
fabrication files. Built with Astro, deployed to GitHub Pages.

## Add a project

1. Make a folder `projects/<slug>/` (the slug becomes the URL).
2. Put the KiCad project in `projects/<slug>/kicad/`: exactly one `.kicad_pcb`, the
   `.kicad_sch` with the same name, the `.kicad_pro` and any project libraries
   (`*.pretty`, `*.kicad_sym`, `fp-lib-table`, `sym-lib-table`).
3. Put figures in `projects/<slug>/media/`.
4. Write `projects/<slug>/project.md`. Copy `projects/vrm-48v-1v/project.md` and
   change it; the fields are checked in `src/content.config.ts`. The text below
   the front matter becomes the "Design notes" tab.
5. Push to `main`. The workflow exports the KiCad files, builds the site and
   deploys it.

Board size, stack-up, part count, vias, nets and the DRC/ERC/parity results are
read from the KiCad files; you never type them.

## Run it locally

```bash
KICAD_CLI=/path/to/kicad-cli python3 tools/export_kicad.py   # needs Pillow
npm install
npm run dev
```

`tools/export_kicad.py <slug>` exports one project only. Generated files go to
`public/p/` and are not committed; CI makes them again on every push.

## Change the name and links

`src/site.config.ts` holds the site name, your name, the intro text and the
GitHub/LinkedIn links. Colours and fonts are at the top of
`src/styles/global.css`.

## Deploy

In the GitHub repository settings, set Pages → Source to "GitHub Actions".
The workflow in `.github/workflows/site.yml` does the rest.
