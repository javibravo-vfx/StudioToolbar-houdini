# Studio Toolbar for Houdini

[![Houdini](https://img.shields.io/badge/Houdini-20%2B-FF4713?logo=houdini&logoColor=white)](https://www.sidefx.com/) ![Version](https://img.shields.io/badge/version-0.4.0-informational) ![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white) ![Qt](https://img.shields.io/badge/PySide-6%20%7C%202-41CD52?logo=qt&logoColor=white) ![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-555) [![3ds Max](https://img.shields.io/badge/also%20for-3ds%20Max-0696D7)](https://github.com/javibravo-vfx/StudioToolbar-max) [![Maya](https://img.shields.io/badge/also%20for-Maya-37A5CC)](https://github.com/javibravo-vfx/StudioToolbar-maya) [![Blender](https://img.shields.io/badge/also%20for-Blender-E87D0D?logo=blender&logoColor=white)](https://github.com/javibravo-vfx/StudioToolbar-blender)

Pipeline toolbar for Houdini: project / sequence / shot / task navigation, versioned open and
save, `$JOB` and project paths, and render output — with the same folder rules, config, look and
Setup as [Studio Toolbar for MAX](https://github.com/javibravo-vfx/StudioToolbar-max),
[Maya](https://github.com/javibravo-vfx/StudioToolbar-maya) and
[Blender](https://github.com/javibravo-vfx/StudioToolbar-blender).

Houdini 20+ (tested with 22) · version 0.4.0 · Author: Javi Bravo (VFX)

![Studio Toolbar for Houdini](docs/toolbar.png)

```
<root>/<prefix><PROJECT>/<SEQ>/<PROJECT>_<SHOT>/3D/<TASK>/1_projects | 2_review | 3_publish
e.g.  T:\VFX-MOR\010\MOR_010_0010\3D\7_fx\1_projects\MOR_010_0010_fx_v003.hiplc
```

## What's in the bar

| Control | What it does |
|---|---|
| **PROJECT / SEQ / SHOT / TASK** | Dropdowns filled from disk, same filters as Max. The last selection is shared with Max, Maya and Blender. |
| Project | Like Max's project folder: `$JOB` = `<root>/<prefix>XXX/3D` (asks to create `3D` if it's missing). |
| **+** | Creates a missing task folder with its subfolders (from the Setup). |
| **Folder** | Opens the shot, the task or any of its subfolders in the file browser. |
| **OPEN ▾** | File browser that starts in the task's scenes folder · ▾ recent versions of the task. |
| **SAVE ▾** | Save dialog with the next version ready (`<shot>_<task>_v###`) · ▾ saves the next version in one click. Uses the extension your license allows (`.hip` / `.hiplc` / `.hipnc`). |
| **GET** | Fills the dropdowns from the open .hip. Turns amber when the file is in another shot/task. Runs by itself when a file is loaded. |
| **PATHS** | Max's Set Paths, as `$STM_*` variables (see below). |
| **SET RENDER** | Render nodes → `3_publish/<name>_v###/` (see below). |
| **SHOT NAME** | Names renders after the dropdowns instead of the .hip. |
| **RESET** | Removes the `$STM_*` variables; `$JOB` stays on the project. |
| **Status** | Last action, fixed width · click for the history (click a line to copy its path). |
| **⚙** | Pipeline Setup (Project · Departments · Tasks · Output), shared with Max, Maya, Blender and Nuke. |

### PATHS

Set with `set -g`, so they're saved inside the .hip and come back when it's opened. If the .hip
was copied to another shot, PATHS turns amber instead.

| Variable | Max path | Points to |
|---|---|---|
| `$STM_SCENE` | scene | `task/1_projects` |
| `$STM_IMAGE` | image | `task/1_projects/textures` |
| `$STM_PREVIEW` | preview | `task/2_review` |
| `$STM_RENDER` | renderoutput | `task/3_publish` |
| `$STM_EXPORT` | export | `task/3_publish` |
| `$STM_IMPORT` | import | `task/1_projects/import` — only if the task has it |
| `$STM_CACHE` | — | `task/1_projects/cache` — only if the task has it |
| `$STM_TASKDIR` | — | task folder |

Use them in ROPs and file nodes, e.g. `$STM_CACHE/$HIPNAME/$OS.$F4.bgeo.sc`.

### SET RENDER

Same rules as Max:

- Output → `publish/<name>_v###/<name>_v###_$F4.exr` (or `.$F4` with the Setup's dot separator).
- The **version** is always the open .hip's; the **name** is the .hip's, or `<shot>_<task>` with
  **SHOT NAME** on — to render several shots from one .hip.
- If that version already has renders it asks: **Overwrite / New version / Cancel**.
- Applies to the selected render nodes, or to all of them if none is selected: Mantra (`vm_picture`),
  Karma ROP/LOP and Render Settings (`picture`), Redshift (`RS_outputFileNamePrefix`),
  Arnold (`ar_picture`), USD Render (`outputimage`), V-Ray (`SettingsOutput_img_file_path`).
  OpenGL ROPs go to `2_review` as `.jpg`.
- AOVs written to separate files keep their own paths for now.

## Install

1. Copy this repo to the studio share as `T:\.studio-toolbar\houdini\` (next to `max\`, `maya\` and `blender\`).
2. Copy `packages\StudioToolbar.json` to the `packages` folder of your Houdini version, e.g.
   `Documents\houdini22.0\packages\` — or set `HOUDINI_PACKAGE_DIR=T:/.studio-toolbar/houdini/packages`
   for the whole studio and every version. (The `.json` points to `T:/.studio-toolbar/houdini`;
   edit it if your share is elsewhere.) Restart Houdini.
3. Show the **Studio Toolbar** shelf (shelf tabs ▾ ▸ Shelves ▸ Studio Toolbar). It has two tools:
   - **Studio Toolbar** — docks the toolbar in a thin strip above the Scene View of the current desktop.
   - **Floating** — the toolbar as a floating window.
4. Save the desktop (**Windows ▸ Desktops ▸ Save Current Desktop**) to keep it. Each desktop
   (Build, Lighting…) has its own layout, so dock it once in each one you use.

It can also be added by hand from any pane's **+** menu ▸ **Studio Toolbar**: split the pane
top/bottom, leave the toolbar **alone** in the top pane (other tabs keep it from getting thin) and
drag the divider up.

Works with PySide6 (Houdini 21+) and PySide2 (Houdini 20.x).

## Shared config

Everything lives in `~/.studio-toolbar/` and is shared with Max, Maya and Blender:

| File | Contents |
|---|---|
| `pipeline_config.ini` | Root, prefix, tasks, subfolders… (the Setup). Keys this toolbar doesn't use are kept. |
| `pipeline_presets.json` | Named Setup presets. |
| `pipeline_state.ini` | Last Project / Sequence / Shot / Task and SHOT NAME. |

On a machine where the projects aren't under `T:`, set the environment variable `STM_ROOT` to the
folder that holds the `VFX-XXX` projects — it's never written to the shared config.

## Repository

```
packages/StudioToolbar.json              Houdini package
python_panels/StudioToolbar.pypanel      Python Panel (pane tab)
toolbar/studio_toolbar.shelf             shelf: dock + floating
scripts/python/studiotoolbar_houdini.py  toolbar, docking, PATHS, SET RENDER
scripts/python/stm_pipeline.py           shared pipeline rules (same module as Maya / Blender)
scripts/python/stm_qt.py                 shared Qt look + Pipeline Setup dialog (same in every toolbar)
dev/test_houdini.py                      tests without Houdini: fake hou + real PySide6
dev/make_tree.py                         fake pipeline folder tree for the tests
```

Run the tests with `pip install PySide6-Essentials` then
`QT_QPA_PLATFORM=offscreen python dev/test_houdini.py`.

`stm_pipeline.py` and `stm_qt.py` are shared with the Maya toolbar; change them in both places together.
