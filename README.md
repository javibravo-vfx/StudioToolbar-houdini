<div align="center">
  <img src="assets/icon256.png" width="96" alt="Studio Toolbar logo">
  <h1>Studio Toolbar for Houdini</h1>
  <p><strong>A pipeline toolbar for Houdini: projects, shots, versions, $JOB, paths and renders.</strong></p>
</div>

## Download

| Houdini | Download |
| :--- | :--- |
| Houdini 20 or newer | **[Download Studio Toolbar for Houdini — ZIP](https://github.com/javibravo-vfx/StudioToolbar-houdini/releases/latest)** |

1. Unzip it and copy its `StudioToolbar-houdini` folder's contents to the studio drive, e.g. `T:\.studio-toolbar\houdini\`.
2. Copy `packages\StudioToolbar.json` to the `packages` folder of your Houdini version, e.g. `Documents\houdini22.0\packages\` (it points to `T:/.studio-toolbar/houdini`; edit it if your share is elsewhere) and restart Houdini.
3. Show the **Studio Toolbar** shelf and click **Studio Toolbar**: it docks above the Scene View. Save the desktop to keep it.

Nothing else to install. Set your root, project prefix and folder layout in **⚙ Pipeline Setup**.

**Part of Studio Toolbar** — also for [3ds Max](https://github.com/javibravo-vfx/StudioToolbar-max), [Maya](https://github.com/javibravo-vfx/StudioToolbar-maya), [Blender](https://github.com/javibravo-vfx/StudioToolbar-blender) and [Nuke](https://github.com/javibravo-vfx/StudioToolbar-nuke), with the same pipeline settings.

## Features

- **Pipeline navigation** — Project › Sequence › Shot › Task dropdowns, read from disk; sets `$JOB`; **+** creates task folders.
- **Versioned scenes** — open recent versions, save the next one in one click (`.hip` / `.hiplc` / `.hipnc`); GET reads the shot from the open file.
- **Paths** — `$STM_SCENE`, `$STM_CACHE`, `$STM_RENDER`… saved in the .hip, for ROPs and file nodes.
- **Set Render** — Mantra, Karma, Redshift, Arnold, USD Render and V-Ray to the task's publish folder, versioned with the .hip.
- **One Pipeline Setup** — folder filters, departments, tasks and outputs for any studio layout, shared by every Studio Toolbar.

## Screenshots

**Toolbar**

![Studio Toolbar for Houdini — Toolbar](docs/toolbar.png)

---

[User guide](docs/USER-GUIDE.md) · [Release notes](https://github.com/javibravo-vfx/StudioToolbar-houdini/releases)

Created by **Javi Bravo**.

---

<p align="center">If this keeps your Houdini pipeline tidy and you'd like to support the project, buy me a coffee! ☕</p>

<p align="center">
  <a href="https://ko-fi.com/R6R51FQ52H"><img src="assets/kofi-support.svg" width="212" alt="Support me on Ko-fi"></a>
</p>
