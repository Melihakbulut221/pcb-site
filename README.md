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
5. Commit, push to `main` and run `tools/deploy.sh` (see Deploy).

Board size, stack-up, part count, vias, nets and the DRC/ERC/parity results are
read from the KiCad files; you never type them.

## Run it locally

```bash
KICAD_CLI=/path/to/kicad-cli python3 tools/export_kicad.py   # needs Pillow
npm install
npm run dev
```

`tools/export_kicad.py <slug>` exports one project only. Generated files go to
`public/p/` and are not committed; the deploy script makes them again.

## Change the name and links

`src/site.config.ts` holds the site name, your name, the intro text and the
GitHub/LinkedIn links. Colours and fonts are at the top of
`src/styles/global.css`.

## Deploy

```bash
tools/deploy.sh          # or: npm run deploy
```

The script exports every KiCad project, builds the site for
`https://<owner>.github.io/<repo>/` (read from the `origin` remote) and
force-pushes `dist/` to the `gh-pages` branch. In the repository settings,
Pages → Source is "Deploy from a branch", branch `gh-pages`, folder `/`.
`SKIP_EXPORT=1 tools/deploy.sh` reuses the files already in `public/p/`.

Paths that differ per machine go in `.deploy.env` at the repository root
(git-ignored):

```bash
KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
PYTHON=/path/to/python3        # needs Pillow
PATH=/path/to/node/bin:$PATH   # only if node is not on PATH
```

### Optional: build on GitHub instead

`tools/github-actions/site.yml` does the same in GitHub Actions (export in the
`kicad/kicad:10.0` container, build, deploy). To use it, move it to
`.github/workflows/site.yml` and set Pages → Source to "GitHub Actions".
Pushing a workflow file needs a token with the `workflow` scope
(`gh auth refresh -h github.com -s workflow`). It has not been run yet.
