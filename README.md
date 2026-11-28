# Copper Notes

A hub for open circuit boards. Anyone can add a KiCad project with a pull request, and
the site turns each one into a browsable page: board renders with a
clickable BOM, every copper layer, a 3D model, results figures, revisions and the
fabrication files. Built with Astro, deployed to GitHub Pages.

## Add a project

Anyone can add a board with a pull request. The steps for contributors are in
[CONTRIBUTING.md](CONTRIBUTING.md), which is also the site's Contribute page. In short: a folder
`projects/<slug>/` with `kicad/`, optional `media/` and a `project.md` whose fields are checked in
`src/content.config.ts`. `python3 tools/check_project.py projects/<slug>` checks a folder.

Board size, stack-up, part count, vias, nets and the DRC/ERC/parity results are
read from the KiCad files; nobody types them.

### Reviewing a pull request (maintainers)

```bash
gh pr checkout <number>
python3 tools/check_project.py projects/<slug> --export   # layout, fields, sizes, then the export
npm run dev                                              # look at the page
```

Check that the design is the contributor's to share and the license is stated, then merge and run
`tools/deploy.sh` on `main`.

## Run it locally

```bash
KICAD_CLI=/path/to/kicad-cli python3 tools/export_kicad.py   # needs Pillow
npm install
npm run dev
```

`tools/export_kicad.py <slug>` exports one project only. Generated files go to
`public/p/` and are not committed; the deploy script makes them again.

The home page plays a turning-board video of every project behind the site name.
`tools/make_loop.mjs` makes them from each `model.glb` (puppeteer-core, Chrome and ffmpeg; about
5 minutes per board on a laptop) and only redoes a board when its `.kicad_pcb` changes.

## Change the name and links

`src/site.config.ts` holds the site name, the owner (projects without an `author`
belong to them), the default license, the intro text and the links. Colours and fonts are at the top of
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
PUPPETEER_DIR=/path/to/folder/with/puppeteer-core   # these three only for the board videos
CHROME=/path/to/chrome-or-chrome-headless-shell
FFMPEG=/path/to/ffmpeg
```

### Optional: build on GitHub instead

`tools/github-actions/site.yml` does the same in GitHub Actions (export in the
`kicad/kicad:10.0` container, build, deploy). To use it, move it to
`.github/workflows/site.yml` and set Pages → Source to "GitHub Actions".
Pushing a workflow file needs a token with the `workflow` scope
(`gh auth refresh -h github.com -s workflow`). It has not been run yet.
