## What you need

- A board designed in **KiCad 8 or newer** that you made yourself, or have the right to share.
- A **GitHub account**. Boards arrive as pull requests; nothing is uploaded through the site.
- An open hardware license for the files. If you name none, the site uses **CERN-OHL-S-2.0**.

## 1. Fork and add a folder

Fork [the repository](https://github.com/Melihakbulut221/pcb-site) and add one folder for your board.
The folder name becomes the address of the page, so use lowercase words and dashes:

```text
projects/
  my-usb-c-hub/
    kicad/          the .kicad_pcb, the .kicad_sch with the same name, the .kicad_pro,
                    and project libraries (*.pretty, *.kicad_sym, fp-lib-table, sym-lib-table)
    media/          optional: plots, photos, scope shots (PNG or JPG)
    project.md      a short text about the board
```

Put exactly one `.kicad_pcb` in `kicad/`. Leave out backups, `*.kicad_prl`, Gerbers and other
generated files: the site makes those itself.

## 2. Write project.md

Copy the [example](https://github.com/Melihakbulut221/pcb-site/blob/main/projects/vrm-48v-1v/project.md)
and change it. The fields at the top:

```yaml
---
title: "USB-C hub, 4 ports"
summary: "One sentence for the project list."
tags: [USB, Power]
status: "Built and tested"           # be honest: "Simulated, not built" is fine
date: 2026-12-01
author:
  name: "Your Name"
  github: "your-github-name"         # links your page on the site
  url: "https://your.site"           # optional
license: "CERN-OHL-P-2.0"            # optional
---

Write about the design below the line: why it exists, what was hard, what you would change.
```

Optional fields (`highlights`, `roles`, `layerNotes`, `figures`, `revisions`, `openItems`) fill the
results, layer and revision tabs. The example shows all of them.

Board size, layer count, parts, vias, nets and the DRC, ERC and parity results are read from your
KiCad files. Do not type them.

## 3. Check it

```bash
python3 tools/check_project.py projects/my-usb-c-hub
```

The script checks the folder layout, the fields in `project.md` and the file sizes. If KiCad is
installed, add `--export` to run the same export the site uses and see the DRC and ERC counts.
Violations do not block a board, but the page shows them.

## 4. Open a pull request

Open a pull request with only your folder in it. A maintainer reviews it, runs the export and
merges it. The site is then rebuilt and your board gets its page, with your name on it and on the
[people](https://melihakbulut221.github.io/pcb-site/people/) list.

To change your board later, open another pull request that edits your folder.

## Rules

- Your own work, or work you may share. Credit others in `project.md`.
- No more than **25 MB** per project and **10 MB** per file.
- No personal data in the files (addresses, phone numbers) unless you want it public.
- Boards may be removed at their author's request.
