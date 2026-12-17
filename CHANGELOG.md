# Changelog

## 0.5.4
- **Lighting tasks get a `lightrig` folder**: `8_lighting/1_projects/` is now created with `textures, hdri, lightrig,
  import, refs, cache` — Light Rig (3ds Max) keeps each shot's lighting setup there, so it stays with the shot.
  A setup you already use gets `lightrig` added once to every task with *light* in its name (after `hdri`);
  nothing else in your folders changes (pipeline core 0.6.2)
- **New task folders** (defaults and Pipeline Setup ▸ Load example; tasks themselves unchanged):
  `1_matchmove` footage, scan, undistort, import · `2_model` textures, import, refs · `3_retopo` none ·
  `4_rigging` import · `5_shaders` textures, refs · `6_animation` cache, import · `7_fx` textures, cache ·
  `8_lighting` textures, hdri, lightrig, import, refs, cache. A setup you already saved keeps its folders
  (only `lightrig` is added); Load example brings the new ones

## 0.5.3
- **Factory defaults = the Load example structure**: departments in the order 3D · DMP · Comp and the
  folders inside each task: 1_matchmove textures, import, footage · 2–5 textures · 6_animation cache ·
  7_fx textures, cache · 8_lighting textures, hdri, import, refs, cache. Filters and prefix stay open.
- A toolbar already in use keeps its old task folders and department order (written once into
  `pipeline_config.ini`, `defaults_version: 3`); values already saved are kept as they are.

## 0.5.2
- **Load example** — new button in the Pipeline Setup footer, next to the presets (the *Example* preset
  is gone from the dropdown): fills every page with a ready-made studio setup — root `T:`, prefix `VFX-`,
  Sequence Show `[0-9]*` / Hide `3D, SOURCE, FOOTAGE, AUDIO, RENDER`, Shot Show `{project}_*` / Hide `_*`,
  departments 3D · DMP · Comp, tasks and the folders inside them (lighting: textures, hdri, import, refs,
  cache), snapshots and plates (`_input`). Applied with Save & Apply. The same setup as VFX Explorer's
  Load example.

## 0.5.1
- **Folder filters off by default**: no project prefix, and Sequence / Shot Show and Hide all
  empty — every folder in the root is a project and every folder is listed, so a studio with another layout
  always sees its files. The old defaults (`VFX-`, `[0-9]*`, `{project}_*`, `3D, SOURCE, FOOTAGE, AUDIO, RENDER`)
  are now the grey examples in the empty fields and the built-in **Example** preset
  (⚙ ▸ Pipeline Setup ▸ Preset ▸ Load, then Save & Apply).
- **Existing setups don't change**: a toolbar already used on this computer gets the old defaults written
  once into `pipeline_config.ini` for any value it never saved (`defaults_version: 2`); values already
  saved are kept as they are. Only new installs start with the open defaults.
- With no prefix, the project of a scene is the folder right under the root; `$RECYCLE.BIN`,
  `System Volume Information` and `.` folders are never projects.
- Pipeline core 0.6.0 (same `stm_pipeline.py` / `stm_qt.py` in every Studio Toolbar).

## 0.5.0
- **Pipeline Setup unified** with Nuke, Max, Maya and Blender — same pages, same file:
  - **Project**: root, prefix and **folder filters** like VFX Explorer — Sequence Show `[0-9]*` / Hide
    (3D, SOURCE…), Shot Show `{project}_*` / Hide. Wildcards `* ? [0-9]`, `{project}`; clear Show to list
    every folder, so any studio layout works. The dropdowns follow them.
  - **Departments** (new, between Project and Tasks): the folders next to 3D (Comp, DMP…), each with
    tasks or straight to its folders, a ticked master folder and folders inside it; plates folder (`_input`).
  - **Tasks**: pick the department; its tasks, the folders inside every task (tick the master folder)
    and what goes inside the master per task — the old Folders page lives here now.
  - **Output**: snapshots and frame separator, with a 1001 example.
- Shared core 0.5.1 (`stm_pipeline.py`, `stm_qt.py`, same as Nuke): faster folder listing on network drives.

## 0.4.0
- Shelf tool docks the toolbar in a thin strip above the Scene View of the current desktop;
  **Floating** opens it as a window.
- Status with a fixed width; wider shot dropdown; shorter messages.
- Setup: previews debounced, project scan cached per root/prefix — no freeze on network drives.

## 0.3.0
- SET RENDER + SHOT NAME with Max's naming rules (Mantra, Karma, Redshift, Arnold, USD Render,
  V-Ray; OpenGL → review).

## 0.2.0
- Max look (palette, icons, chevrons).
- Project sets `$JOB` to `VFX-XXX/3D` (asks to create `3D`).
- PATHS / RESET as Max's Set Paths (`$STM_*` saved in the .hip, stale-copy warning).
- ⚙ Pipeline Setup, shared with Max.

## 0.1.0
- Project / Sequence / Shot / Task navigation, + task, GET, folders, OPEN ▾ / SAVE ▾ with versions.
