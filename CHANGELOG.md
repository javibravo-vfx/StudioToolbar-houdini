# Changelog

## 0.5.0
- **Pipeline Setup unified** with Nuke, Maya, Houdini and Blender — same pages, same file:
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
