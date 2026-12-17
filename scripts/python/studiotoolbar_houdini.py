# -*- coding: utf-8 -*-
"""
Studio Toolbar for HOUDINI — pipeline navigation
Author: Javi Bravo (VFX)

Same folder rules, config, look and Setup dialog as Studio Toolbar for MAX
(~/.studio-toolbar/pipeline_config.ini and pipeline_presets.json are shared).

  PROJECT            sets the project: $JOB = <root>/<prefix>XXX/3D  (asks to create 3D if missing)
  SEQ / SHOT / TASK  dropdowns, filled from disk
  +                  create a missing task folder (with its subfolders)
  folder             open shot / task / subfolders in the file browser
  OPEN ▾             browse the task's scenes · arrow: recent versions
  SAVE ▾             save dialog with the next version name · arrow: one-click next version
  GET                fill the dropdowns from the open .hip (amber when they differ)
  PATHS              the task's paths as $STM_* variables, saved inside the .hip
  SET RENDER         render outputs → publish/<name>_v###/  (version from the .hip, like Max)
  SHOT NAME          name renders after the dropdowns instead of the .hip
  RESET              remove the path variables (back to the defaults)
  ⚙                  Pipeline Setup (shared with Max)

Load it as a Python Panel (New Pane Tab ▸ Studio Toolbar) or from the shelf tool.
"""

import os, re, sys, weakref

try:
    from PySide6 import QtWidgets, QtCore, QtGui
except ImportError:                                  # Houdini ≤ 20.5
    from PySide2 import QtWidgets, QtCore, QtGui

import hou

def _add_core_path():
    """stm_pipeline.py / stm_qt.py live next to this file in the deployed folder
    (T:/.studio-toolbar/houdini/scripts/python). In the repo they come from ../../../core."""
    here = os.path.dirname(os.path.abspath(__file__))
    for c in (here, os.path.normpath(os.path.join(here, "..", "..", "..", "core"))):
        if os.path.isfile(os.path.join(c, "stm_pipeline.py")):
            if c not in sys.path: sys.path.insert(0, c)
            return
_add_core_path()
import stm_pipeline as P
import stm_qt as Q

VERSION  = "0.5.4"
HIP_EXTS = (".hip", ".hiplc", ".hipnc")
STATUS_WIDEST = "Render set · 12 nodes (selected)"     # sets the status width

# PATHS: Max's project paths → Houdini variables (saved in the .hip with `set -g`)
#   scene → STM_SCENE · image → STM_IMAGE · preview → STM_PREVIEW
#   renderoutput → STM_RENDER · export → STM_EXPORT · import → STM_IMPORT (if the task has it)
PATH_VARS = ("STM_SCENE", "STM_IMAGE", "STM_PREVIEW", "STM_RENDER", "STM_EXPORT",
             "STM_IMPORT", "STM_CACHE", "STM_TASKDIR")
CTX_VARS  = ("STM_PROJECT", "STM_SEQ", "STM_SHOT", "STM_TASK")

# SET RENDER: image output parm of each render node, first match wins
#   Mantra · Karma ROP / Karma LOP / Render Settings · Redshift · Arnold · USD Render · V-Ray · OpenGL
RENDER_PARMS = ("vm_picture", "picture", "RS_outputFileNamePrefix", "ar_picture",
                "outputimage", "SettingsOutput_img_file_path")
REVIEW_TYPES = ("opengl", "flipbook")      # previews → review folder as .jpg

try:
    Q.set_scale(hou.ui.scaledSize)
except Exception:
    pass


# ── Houdini helpers ───────────────────────────────────────────────────────────
def _hip_path():
    try:
        return "" if hou.hipFile.isNewFile() else hou.hipFile.path()
    except Exception:
        return ""

def _hip_ext():
    try:
        name = hou.licenseCategory().name().lower()
    except Exception:
        return ".hip"
    if "indie" in name: return ".hiplc"
    if "apprentice" in name or "education" in name: return ".hipnc"
    return ".hip"

def _fwd(p):
    return p.replace("\\", "/") if p else p

def _get_var(name):
    try:
        v = hou.text.expandString("$" + name)
    except Exception:
        return None
    return None if (not v or v == "$" + name) else v

def _set_var(name, value):
    hou.hscript(f'set -g {name} = "{value}"')      # -g → saved inside the .hip
    hou.putenv(name, value)                         # visible to Python / child processes

def _unset_var(name):
    hou.hscript(f"set -u {name}")
    try: hou.unsetenv(name)
    except Exception: pass


class StudioToolbarHoudini(QtWidgets.QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("stm_root")
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        self.setStyleSheet(Q.toolbar_style())
        self.state = P.load_state()
        self._status_log = []
        self._declined_3d = set()
        self._base = P.pipeline_base(_hip_path() or None)
        self._build_ui()
        if not self.get_from_file(quiet=True):      # an open pipeline file wins over the last selection
            self._populate_projects()
        self._register_hip_callback()

        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._update_attention)
        self._timer.start(1000)
        self._update_attention()

    # ── UI (same order and look as the PIPELINE / ACTIONS sections in Max) ───
    def _build_ui(self):
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
        row_w = QtWidgets.QWidget()
        L = QtWidgets.QHBoxLayout(row_w)
        L.setContentsMargins(Q.S(12), Q.S(5), Q.S(12), Q.S(5)); L.setSpacing(Q.S(2))
        outer.addStretch(1); outer.addWidget(row_w); outer.addStretch(1)

        L.addWidget(Q.section_label("PIPELINE")); L.addSpacing(Q.S(6))
        self.project_cb = Q.combo(110, "Project — sets $JOB to the project's 3D folder")
        self.seq_cb     = Q.combo(110, "Sequence folder")
        self.shot_cb    = Q.combo(330, "Shot")
        self.task_cb    = Q.combo(150, "Task / department folder (e.g. 7_fx)")
        for w in (self.project_cb, self.seq_cb, self.shot_cb, self.task_cb):
            L.addWidget(w); L.addSpacing(Q.S(2))
        self.add_btn = Q.mini_btn("plus", "Create a new task folder for the selected shot")
        self.add_btn.clicked.connect(self._show_task_menu)
        self.folder_btn = Q.mini_btn("folder", "Open shot / task folders in the file browser")
        self.folder_btn.clicked.connect(self._show_folder_menu)
        L.addWidget(self.add_btn); L.addSpacing(Q.S(2)); L.addWidget(self.folder_btn)

        Q.section_sep(L)
        self.open_btn, self._open_menu = Q.split_btn(
            "OPEN", "OPEN — browse the scenes in the task folder\n▾ recent versions of this task")
        self.open_btn.clicked.connect(self.open_dialog)
        self._open_menu.aboutToShow.connect(self._fill_open_menu)
        self.save_btn, self._save_menu = Q.split_btn(
            "SAVE", "SAVE — save dialog in the task folder, next version pre-filled\n▾ save next version directly")
        self.save_btn.clicked.connect(self.save_dialog)
        self._save_menu.aboutToShow.connect(self._fill_save_menu)
        self.get_btn = Q.action_btn("GET", self._GET_TIP)
        self.get_btn.clicked.connect(lambda: self.get_from_file())
        self.paths_btn = Q.action_btn("PATHS", self._PATHS_TIP)
        self.paths_btn.clicked.connect(self.set_paths)
        self.reset_btn = QtWidgets.QPushButton("RESET")
        self.reset_btn.setObjectName("reset_btn"); self.reset_btn.setFixedHeight(Q.H())
        self.reset_btn.setToolTip("Remove the $STM_* path variables — back to the defaults")
        self.reset_btn.clicked.connect(self.reset_paths)
        self.render_btn = Q.action_btn("SET RENDER", self._RENDER_TIP)
        self.render_btn.clicked.connect(self.set_render)
        self.shotname_chk = QtWidgets.QCheckBox("SHOT NAME")
        self.shotname_chk.setFixedHeight(Q.H())
        self.shotname_chk.setToolTip(
            "SET RENDER naming\n"
            "  ON  → render named after the dropdowns:  shot_task_v###\n"
            "  OFF → render named after the open .hip\n"
            "The version always comes from the .hip.\n"
            "Use ON to render several shots from the same .hip.")
        self.shotname_chk.setChecked(bool(self.state.get("render_shot_name", False)))
        self.shotname_chk.toggled.connect(lambda on: P.save_state({"render_shot_name": bool(on)}))
        for b in (self.open_btn, self.save_btn, self.get_btn, self.paths_btn, self.render_btn):
            L.addWidget(b); L.addSpacing(Q.S(6))
        L.addSpacing(Q.S(6)); L.addWidget(self.shotname_chk)
        L.addSpacing(Q.S(10)); L.addWidget(self.reset_btn)

        Q.section_sep(L)
        self.status_lbl = QtWidgets.QLabel()
        self.status_lbl.setObjectName("status_lbl"); self.status_lbl.setTextFormat(QtCore.Qt.RichText)
        self.status_lbl.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.status_lbl.setToolTip("Last action — click for history")
        self.status_lbl.mousePressEvent = lambda e: self._show_status_log()
        # Fixed width (fits the longest usual message) so the bar never jumps around
        self.status_lbl.ensurePolished()
        fm = self.status_lbl.fontMetrics()
        self._status_text_w = fm.horizontalAdvance(STATUS_WIDEST)
        self.status_lbl.setFixedWidth(self._status_text_w + fm.horizontalAdvance("●  ") + Q.S(8))
        L.addWidget(self.status_lbl)
        L.addSpacing(Q.S(8))
        self.setup_btn = Q.mini_btn("gear", "Pipeline Setup — root, prefix, tasks and folder names (shared with Max)")
        self.setup_btn.clicked.connect(self.open_setup)
        L.addWidget(self.setup_btn)
        L.addStretch(1)
        self._paint_status("Ready", Q.C_DIM)

        self.project_cb.currentTextChanged.connect(self._on_project_changed)
        self.seq_cb.currentTextChanged.connect(lambda _: self._populate_shots())
        self.shot_cb.currentTextChanged.connect(lambda _: self._populate_tasks())
        self.task_cb.currentTextChanged.connect(lambda _: self._remember())

    _GET_TIP = "GET — fills Project / Sequence / Shot / Task from the open file's folder"
    _RENDER_TIP = ("SET RENDER — point render outputs to the task's publish folder:\n"
                   "  publish / <name>_v### / <name>_v###_$F4.exr\n"
                   "Version = the open .hip's version. Asks before overwriting existing renders.\n"
                   "Applies to the selected render nodes, or to all of them if none is selected\n"
                   "(Mantra, Karma, Redshift, Arnold, USD Render, V-Ray).\n"
                   "OpenGL ROPs go to the review folder as .jpg.")
    _PATHS_TIP = ("PATHS — set the task's paths (as in Max's project paths), saved inside the .hip:\n"
                  "  $STM_SCENE    scenes folder\n"
                  "  $STM_IMAGE    scenes / textures\n"
                  "  $STM_PREVIEW  review\n"
                  "  $STM_RENDER   publish (renders)\n"
                  "  $STM_EXPORT   publish\n"
                  "  $STM_IMPORT   scenes / import   (if the task has it)\n"
                  "  $STM_CACHE    scenes / cache    (if the task has it)\n"
                  "Use them in ROPs and file nodes, e.g.  $STM_RENDER/$HIPNAME/$HIPNAME.$F4.exr")

    # ── status ────────────────────────────────────────────────────────────────
    def _paint_status(self, text, color, detail=None):
        fm = self.status_lbl.fontMetrics()
        shown = fm.elidedText(text, QtCore.Qt.ElideRight, self._status_text_w)
        esc = shown.replace("&", "&amp;").replace("<", "&lt;")
        self.status_lbl.setText(f'<span style="color:{color}">●</span>&nbsp;{esc}')
        self.status_lbl.setToolTip("\n".join(x for x in (text, detail) if x) + "\n\nClick for history")

    def _set_status(self, text, color=None, detail=None):
        self._paint_status(text, color or Q.C_DIM, detail)
        self._status_log.insert(0, (QtCore.QTime.currentTime().toString("HH:mm:ss"), text, detail or ""))
        del self._status_log[25:]

    def _show_status_log(self):
        m = QtWidgets.QMenu(self)
        if not self._status_log:
            m.addAction("No actions yet").setEnabled(False)
        else:
            Q.menu_header(m, "Last actions — click to copy the path")
        for when, text, detail in self._status_log:
            a = m.addAction(f"{when}   {text}" + (f"      {detail}" if detail else ""))
            if detail:
                a.triggered.connect(lambda c=False, d=detail: QtWidgets.QApplication.clipboard().setText(d))
        m.exec(QtGui.QCursor.pos())

    # ── selection ─────────────────────────────────────────────────────────────
    def sel(self):
        return (self.project_cb.currentText(), self.seq_cb.currentText(),
                self.shot_cb.currentText(), self.task_cb.currentText())

    def _remember(self):
        p, s, sh, t = self.sel()
        if p:
            P.save_state({"project": p, "sequence": s, "shot": sh, "task": t})
            self.state.update(project=p, sequence=s, shot=sh, task=t)

    @staticmethod
    def _fill(cb, items, wanted=None):
        cb.blockSignals(True)
        cb.clear(); cb.addItems(items)
        if wanted and wanted in items: cb.setCurrentText(wanted)
        cb.setEnabled(bool(items))
        cb.blockSignals(False)

    def _populate_projects(self):
        self._fill(self.project_cb, P.list_projects(self._base), self.state.get("project"))
        self._on_project_changed(self.project_cb.currentText())    # fire the chain once

    def _on_project_changed(self, project):
        self.set_project(project)
        self._populate_sequences()

    def _populate_sequences(self):
        self._fill(self.seq_cb, P.list_sequences(self.project_cb.currentText(), self._base),
                   self.state.get("sequence"))
        self._populate_shots()

    def _populate_shots(self):
        p, s = self.project_cb.currentText(), self.seq_cb.currentText()
        self._fill(self.shot_cb, P.list_shots(p, s, self._base), self.state.get("shot"))
        self._populate_tasks()

    def _populate_tasks(self):
        p, s, sh, _ = self.sel()
        self._fill(self.task_cb, P.list_tasks(p, s, sh, self._base), self.state.get("task"))
        self._remember()

    def _dirs(self):
        p, s, sh, t = self.sel()
        return {
            "shot":    P.shot_dir(p, s, sh, self._base),
            "task":    P.task_dir(p, s, sh, t, base=self._base),
            "scenes":  P.scenes_dir(p, s, sh, t, self._base),
            "review":  P.review_dir(p, s, sh, t, self._base),
            "publish": P.publish_dir(p, s, sh, t, self._base),
            "snap":    P.snapshot_dir(p, s, sh, t, self._base),
        }

    # ── project (= Max's project folder) ──────────────────────────────────────
    def project_3d_dir(self, project=None):
        project = project if project is not None else self.project_cb.currentText()
        return os.path.join(P.project_dir(project, self._base), P.DEPT_FOLDER) if project else None

    def set_project(self, project):
        """$JOB = <root>/<prefix><project>/3D. Asks to create 3D when it's missing (like Max)."""
        if not project: return False
        path_3d = self.project_3d_dir(project)
        if not os.path.isdir(path_3d) and project not in self._declined_3d:
            ans = QtWidgets.QMessageBox.question(self, "Create Structure",
                f"Folder '{P.DEPT_FOLDER}' not found in {project}.\nDo you want to create it?\n\n{_fwd(path_3d)}",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
            if ans == QtWidgets.QMessageBox.Yes:
                try: os.makedirs(path_3d, exist_ok=True)
                except Exception as e: self._set_status("Create 3D error", Q.C_ERR); print(f"[STM] {e}")
            else:
                self._declined_3d.add(project)
        if not os.path.isdir(path_3d):
            return False
        job = _fwd(path_3d)
        if _get_var("JOB") != job:
            _set_var("JOB", job)
            self._set_status(f"Project {project}", Q.C_OK, job)
        return True

    # ── GET ───────────────────────────────────────────────────────────────────
    def get_from_file(self, quiet=False):
        hip = _hip_path()
        info = P.parse_path(hip) if hip else None
        if not info:
            if not quiet: self._set_status("File not in pipeline", Q.C_ERR, hip or None)
            return False
        self._base = P.pipeline_base(hip)
        if info["project"] not in P.list_projects(self._base):
            if not quiet: self._set_status("Project not listed", Q.C_ERR)
            return False
        self.state.update(project=info["project"], sequence=info["seq"],
                          shot=info["shot"], task=info["task"] or self.state.get("task"))
        self._fill(self.project_cb, P.list_projects(self._base), info["project"])
        self._on_project_changed(info["project"])
        self._set_status("GET OK", Q.C_OK)
        return True

    def _file_info(self):
        hip = _hip_path()
        return P.parse_path(hip) if hip else None

    def _stored_place(self):
        return {"project": _get_var("STM_PROJECT"), "seq": _get_var("STM_SEQ"),
                "shot": _get_var("STM_SHOT"), "task": _get_var("STM_TASK")}

    def _update_attention(self):
        info = self._file_info()
        p, s, sh, t = self.sel()
        get_on = bool(info) and not P.same_place(
            info, {"project": p, "seq": s, "shot": sh, "task": t},
            keys=("project", "seq", "shot") + (("task",) if info.get("task") else ()))
        stored = self._stored_place()
        stale = bool(info and info.get("task") and stored["shot"]) and not P.same_place(stored, info)
        self._attention(self.get_btn, get_on, self._GET_TIP,
                        "⚠ The open file is in a different shot/task than the dropdowns")
        self._attention(self.paths_btn, stale, self._PATHS_TIP,
                        "⚠ The paths saved in this .hip belong to another shot/task (copied file?)")

    @staticmethod
    def _attention(btn, on, base_tip, warn):
        if bool(btn.property("attention")) == on: return
        btn.setProperty("attention", on)
        btn.style().unpolish(btn); btn.style().polish(btn)
        btn.setToolTip(base_tip + (f"\n\n{warn}" if on else ""))

    # ── hip file events ───────────────────────────────────────────────────────
    def _register_hip_callback(self):
        ref = weakref.ref(self)
        def _cb(event_type, _ref=ref):
            w = _ref()
            if w is None:
                try: hou.hipFile.removeEventCallback(_cb)
                except Exception: pass
                return
            try:
                w._on_hip_event(event_type)
            except RuntimeError:                      # widget deleted on the C++ side
                try: hou.hipFile.removeEventCallback(_cb)
                except Exception: pass
        self._hip_cb = _cb
        hou.hipFile.addEventCallback(_cb)

    def _on_hip_event(self, event_type):
        if event_type == hou.hipFileEventType.AfterLoad:
            if self.get_from_file(quiet=True):
                info, stored = self._file_info(), self._stored_place()
                if stored["shot"] and info and info.get("task"):
                    if P.same_place(stored, info):
                        for k in PATH_VARS:            # make them visible to Python / child processes too
                            v = _get_var(k)
                            if v: hou.putenv(k, v)
                        self._set_status("Paths restored", Q.C_OK, _get_var("STM_TASKDIR"))
                    else:
                        self._set_status("Paths skipped — another shot", Q.C_WARN)
        self._update_attention()

    def closeEvent(self, e):
        self.cleanup(); super().closeEvent(e)

    def cleanup(self):
        try: hou.hipFile.removeEventCallback(self._hip_cb)
        except Exception: pass
        try: self._timer.stop()
        except Exception: pass

    # ── + task ────────────────────────────────────────────────────────────────
    def _show_task_menu(self):
        p, s, sh, _ = self.sel()
        if not all([p, s, sh]):
            self._set_status("Select a shot first", Q.C_ERR); return
        m = QtWidgets.QMenu(self)
        missing = P.missing_tasks(p, s, sh, self._base)
        Q.menu_header(m, "Create task folder")
        if not missing:
            m.addAction("All tasks already exist").setEnabled(False)
        for t in missing:
            m.addAction(t).triggered.connect(lambda c=False, tt=t: self._create_task(tt))
        m.exec(self.add_btn.mapToGlobal(QtCore.QPoint(0, self.add_btn.height())))

    def _create_task(self, task):
        p, s, sh, _ = self.sel()
        try:
            d = P.create_task(p, s, sh, task, self._base)
        except Exception as e:
            self._set_status("Create task error", Q.C_ERR); print(f"[STM] create task: {e}"); return
        self.state["task"] = task
        self._populate_tasks()
        self._set_status(f"Task created", Q.C_OK, _fwd(d))

    # ── folders ───────────────────────────────────────────────────────────────
    def _show_folder_menu(self):
        d = self._dirs()
        m = QtWidgets.QMenu(self)
        if not d["shot"]:
            m.addAction("Select a shot first").setEnabled(False)
        else:
            def add(label, path):
                a = m.addAction(Q.mini_icon("folder"), label)
                a.setEnabled(bool(path) and os.path.isdir(path))
                a.triggered.connect(lambda c=False, pp=path: self._open_folder(pp))
            Q.menu_header(m, "Open folder")
            add("Shot", d["shot"])
            if d["task"]:
                add("Task", d["task"])
                m.addSeparator()
                for sub in P.subfolders():
                    add(sub, os.path.join(d["task"], sub))
                if d["snap"] and os.path.normpath(d["snap"]) != os.path.normpath(d["review"] or ""):
                    add("Snapshots", d["snap"])
        m.exec(self.folder_btn.mapToGlobal(QtCore.QPoint(0, self.folder_btn.height())))

    def _open_folder(self, path):
        try:
            hou.ui.showInFileBrowser(_fwd(path).rstrip("/") + "/")
        except Exception:
            P.open_folder(path)

    # ── open / save ───────────────────────────────────────────────────────────
    def _fill_open_menu(self):
        m = self._open_menu; m.clear()
        folder = self._dirs()["scenes"]
        files = P.list_scenes(folder, HIP_EXTS)
        if not files:
            m.addAction("No scenes in this task yet").setEnabled(False); return
        Q.menu_header(m, "Recent in this task")
        current = os.path.normcase(os.path.normpath(_hip_path())) if _hip_path() else ""
        for f in files[:12]:
            full = os.path.join(folder, f)
            act = m.addAction(P.describe_file(full))
            if os.path.normcase(os.path.normpath(full)) == current:
                act.setCheckable(True); act.setChecked(True)
            act.triggered.connect(lambda c=False, pp=full: self._load(pp))

    def _load(self, path):
        try:
            hou.hipFile.load(_fwd(path), suppress_save_prompt=False)
            self._set_status("File loaded", Q.C_OK, _fwd(path))
        except hou.OperationInterrupted:
            self._set_status("Cancelled")
        except Exception as e:
            self._set_status("Open error", Q.C_ERR); print(f"[STM] open: {e}")

    def open_dialog(self):
        d = self._dirs()
        if not d["scenes"]:
            self._set_status("Select a task first", Q.C_ERR); return
        start = d["scenes"] if os.path.isdir(d["scenes"]) else d["task"]
        f = hou.ui.selectFile(start_directory=_fwd(start) + "/", title="Open Houdini Scene",
                              pattern="*.hip, *.hiplc, *.hipnc",
                              file_type=hou.fileType.Hip, chooser_mode=hou.fileChooserMode.Read)
        if f: self._load(hou.text.expandString(f))

    def _next_path(self):
        p, s, sh, t = self.sel()
        if not all([p, s, sh, t]): return None
        return P.next_scene_path(p, s, sh, t, _hip_ext(), HIP_EXTS, self._base)

    def _fill_save_menu(self):
        m = self._save_menu; m.clear()
        nxt = self._next_path()
        if not nxt:
            m.addAction("Select a task first").setEnabled(False); return
        m.addAction(Q.mini_icon("save"), f"Save next version now  →  {os.path.basename(nxt)}") \
         .triggered.connect(self.quick_save)

    def _save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        hou.hipFile.save(_fwd(path))
        m = re.search(r"_v(\d+)\.[^.]+$", os.path.basename(path))
        self._set_status(f"Saved v{m.group(1)}" if m else "Saved", Q.C_OK, _fwd(path))

    def quick_save(self):
        nxt = self._next_path()
        if not nxt:
            self._set_status("Select a task first", Q.C_ERR); return
        try: self._save(nxt)
        except Exception as e:
            self._set_status("Save error", Q.C_ERR); print(f"[STM] save: {e}")

    def save_dialog(self):
        nxt = self._next_path()
        if not nxt:
            self._set_status("Select a task first", Q.C_ERR); return
        os.makedirs(os.path.dirname(nxt), exist_ok=True)
        f = hou.ui.selectFile(start_directory=_fwd(os.path.dirname(nxt)) + "/", title="Save Houdini Scene",
                              default_value=os.path.basename(nxt), pattern="*.hip, *.hiplc, *.hipnc",
                              file_type=hou.fileType.Hip, chooser_mode=hou.fileChooserMode.Write)
        if not f: return
        f = hou.text.expandString(f)
        if not f.lower().endswith(HIP_EXTS): f += _hip_ext()
        try: self._save(f)
        except Exception as e:
            self._set_status("Save error", Q.C_ERR); print(f"[STM] save: {e}")

    # ── PATHS / RESET (= Max's Set Paths / Reset) ─────────────────────────────
    def path_values(self):
        p, s, sh, t = self.sel()
        if not all([p, s, sh, t]): return None
        d = self._dirs()
        scenes, psubs = d["scenes"], P.task_projects_subs(t)
        vals = {
            "STM_SCENE":   scenes,
            "STM_IMAGE":   os.path.join(scenes, "textures"),
            "STM_PREVIEW": d["review"],
            "STM_RENDER":  d["publish"],
            "STM_EXPORT":  d["publish"],
            "STM_TASKDIR": d["task"],
        }
        if "import" in psubs: vals["STM_IMPORT"] = os.path.join(scenes, "import")
        if "cache"  in psubs: vals["STM_CACHE"]  = os.path.join(scenes, "cache")
        return {k: _fwd(v) for k, v in vals.items()}

    def set_paths(self):
        vals = self.path_values()
        if not vals:
            self._set_status("Select a task first", Q.C_ERR); return
        p, s, sh, t = self.sel()
        try:
            self.set_project(p)
            for k in PATH_VARS:
                if k in vals: _set_var(k, vals[k])
                else:         _unset_var(k)          # e.g. STM_IMPORT from a previous task
            for k, v in zip(CTX_VARS, (p, s, sh, t)): _set_var(k, v)
            P.save_state({"project": p, "sequence": s, "shot": sh, "task": t})
            self._set_status("Paths set", Q.C_OK, vals["STM_TASKDIR"])
        except Exception as e:
            self._set_status("PATH Error", Q.C_ERR); print(f"[STM] set paths: {e}")
        self._update_attention()

    def reset_paths(self):
        box = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Warning, "Reset Paths",
                                    "Remove the $STM_* path variables from this scene?\n"
                                    "$JOB stays on the selected project.",
                                    QtWidgets.QMessageBox.Ok | QtWidgets.QMessageBox.Cancel, self)
        if box.exec() != QtWidgets.QMessageBox.Ok: return
        for k in PATH_VARS + CTX_VARS: _unset_var(k)
        self._set_status("Reset")
        self._update_attention()

    # ── SET RENDER (= Max's SET RENDER) ───────────────────────────────────────
    @staticmethod
    def _output_parm(node):
        for name in RENDER_PARMS:
            try:
                parm = node.parm(name)
            except Exception:
                parm = None
            if parm is not None:
                return parm
        return None

    def render_nodes(self):
        """(nodes, from_selection): selected render nodes, else every render node in the scene."""
        def is_render(n):
            try:
                cat = n.type().category().name()
            except Exception:
                return False
            return cat in ("Driver", "Lop") and self._output_parm(n) is not None
        sel = [n for n in hou.selectedNodes() if is_render(n)]
        if sel:
            return sel, True
        found = []
        for root in ("/out", "/stage", "/obj", "/tasks"):
            r = hou.node(root)
            if r is None: continue
            try:
                found += [n for n in r.allSubChildren(recurse_in_locked_nodes=False) if is_render(n)]
            except TypeError:
                found += [n for n in r.allSubChildren() if is_render(n)]
        return found, False

    def set_render(self):
        p, s, sh, t = self.sel()
        if not all([p, s, sh, t]):
            self._set_status("Select a task first", Q.C_ERR); return
        nodes, from_sel = self.render_nodes()
        if not nodes:
            self._set_status("No render nodes", Q.C_ERR); return
        d = self._dirs()
        cfg = P.cfg()
        sep = cfg.get("render_sep", "_")
        prefix, ver, pad = P.render_target(d["publish"], sh, t, os.path.basename(_hip_path()),
                                           self.shotname_chk.isChecked())
        folder_name = f"{prefix}_v{ver:0{pad}d}"

        # existing renders for this version → ask (same as Max)
        target = os.path.join(d["publish"], folder_name)
        if os.path.isdir(target) and any(os.scandir(target)):
            box = QtWidgets.QMessageBox(self)
            box.setWindowTitle("Set Render")
            box.setText(f"{folder_name} already has renders.")
            box.setInformativeText("Overwrite them, or render to the next free version?")
            b_over = box.addButton("Overwrite", QtWidgets.QMessageBox.DestructiveRole)
            b_new  = box.addButton("New version", QtWidgets.QMessageBox.AcceptRole)
            box.addButton(QtWidgets.QMessageBox.Cancel)
            box.setDefaultButton(b_new)
            box.exec()
            if box.clickedButton() is b_new:
                folder_name = P.next_free_render_version(d["publish"], prefix, ver, pad)
            elif box.clickedButton() is not b_over:
                self._set_status("Cancelled"); return

        pub_dir = os.path.join(d["publish"], folder_name)
        rev_dir = os.path.join(d["review"], folder_name)
        done, failed, first = [], [], None
        for n in nodes:
            parm = self._output_parm(n)
            review = n.type().name().lower() in REVIEW_TYPES
            folder, ext = (rev_dir, "jpg") if review else (pub_dir, "exr")
            path = _fwd(os.path.join(folder, f"{folder_name}{sep}$F4.{ext}"))
            try:
                os.makedirs(folder, exist_ok=True)
                parm.set(path)
                done.append(n.path()); first = first or path
            except Exception as e:
                failed.append(n.path()); print(f"[STM Render] {n.path()}: {e}")
        print(f"[STM Render] {folder_name}: " + ", ".join(done) + (f"  (failed: {', '.join(failed)})" if failed else ""))
        if not done:
            self._set_status("SET RENDER Error", Q.C_ERR); return
        scope = "selected" if from_sel else "all"
        msg = f"Render set · {len(done)} {'node' if len(done) == 1 else 'nodes'} ({scope})"
        self._set_status(msg if not failed else f"Render set · {len(done)} ok · {len(failed)} failed",
                         Q.C_WARN if failed else Q.C_OK, first)

    # ── setup ─────────────────────────────────────────────────────────────────
    def open_setup(self):
        dlg = Q.PipelineSetupDialog(self, host="Houdini", version=VERSION, scene_label="Hip filename")
        if dlg.exec() == QtWidgets.QDialog.Accepted:
            self._base = P.pipeline_base(_hip_path() or None)
            self._declined_3d.clear()
            self._populate_projects()
            self._set_status("Setup saved", Q.C_OK, _fwd(P.CONFIG_PATH))


# ── entry points ──────────────────────────────────────────────────────────────
_PANELS = []          # weak refs to panel widgets, newest last (used by dock())

def create_panel():
    """Called by the Python Panel (python_panels/StudioToolbar.pypanel)."""
    w = StudioToolbarHoudini()
    _PANELS.append(weakref.ref(w))
    return w

PANEL_NAME = "studio_toolbar"

def _toolbar_tabs(desktop):
    found = []
    for tab in desktop.paneTabs():
        try:
            if tab.type() == hou.paneTabType.PythonPanel and \
               tab.activeInterface() is not None and tab.activeInterface().name() == PANEL_NAME:
                found.append(tab)
        except Exception:
            pass
    return found

def dock():
    """Shelf tool: put the toolbar in a thin strip above the Scene View of the current desktop.
    If this desktop already has it, just shows it. Save the desktop afterwards to keep it."""
    desktop = hou.ui.curDesktop()
    existing = _toolbar_tabs(desktop)
    if existing:
        existing[0].setIsCurrentTab()
        hou.ui.setStatusMessage("Studio Toolbar is already in this desktop.")
        return existing[0]
    viewer = desktop.paneTabOfType(hou.paneTabType.SceneViewer)
    if viewer is None:
        hou.ui.displayMessage("No Scene View in this desktop to dock the toolbar above.\n"
                              "Add Studio Toolbar from a pane's  +  menu instead.")
        return None
    try:
        new_pane = viewer.pane().splitVertically()          # new pane below the viewer
        tab = new_pane.createTab(hou.paneTabType.PythonPanel)
        for t in list(new_pane.tabs()):                      # keep only the toolbar in the strip
            if t != tab:
                try: t.close()
                except Exception: pass
        tab.setActiveInterface(hou.pypanel.interfaceByName(PANEL_NAME))
        for call in (lambda: tab.showToolbar(False),          # no interface chooser row
                     lambda: new_pane.showPaneTabs(False)):   # no tab row
            try: call()
            except Exception as e: print(f"[STM dock] {e}")
        tab.setIsCurrentTab()
    except Exception as e:
        print(f"[STM dock] {e} — opening floating instead")
        return show_floating()
    QtCore.QTimer.singleShot(300, lambda: _fit_strip(new_pane))
    hou.ui.setStatusMessage("Studio Toolbar docked — Windows ▸ Desktops ▸ Save Current Desktop to keep it.")
    return tab

def _fit_strip(pane, step=0):
    """Put the strip above the viewer and shrink it to the toolbar's height.
    Checks the result on screen after each step, so it adapts to how this Houdini
    version orders split panes and measures the split fraction."""
    w = next((r() for r in reversed(_PANELS) if r() is not None), None)
    if w is None or step > 4:
        return
    try:
        main = hou.qt.mainWindow()
        y = w.mapToGlobal(QtCore.QPoint(0, 0)).y() - main.mapToGlobal(QtCore.QPoint(0, 0)).y()
        want = w.sizeHint().height() + Q.S(6)
        if step == 0 and y > main.height() * 0.4:          # strip landed below the viewer
            pane.splitSwap()
        elif w.height() > want * 1.6:
            frac = 0.04 if step < 3 else 0.96             # first/top pane fraction; flip if it grew
            if step >= 2 and hasattr(pane, "getSplitFraction"):
                cur = pane.getSplitFraction()
                total = w.height() / max(0.01, cur if cur < 0.5 else 1 - cur)
                f = max(0.02, want / max(1, total))
                frac = f if cur < 0.5 else 1 - f
            pane.setSplitFraction(frac)
        else:
            return
    except Exception as e:
        print(f"[STM dock] fit: {e}")
        return
    QtCore.QTimer.singleShot(150, lambda: _fit_strip(pane, step + 1))


_floating = None

def show_floating():
    """Shelf tool: the toolbar as a floating window (re-uses the open one)."""
    global _floating
    try:
        if _floating is not None and _floating.isVisible():
            _floating.raise_(); _floating.activateWindow(); return _floating
    except RuntimeError:
        _floating = None
    w = StudioToolbarHoudini(hou.qt.mainWindow())
    w.setWindowFlags(QtCore.Qt.Tool)
    w.setWindowTitle(f"Studio Toolbar {VERSION}")
    w.setAttribute(QtCore.Qt.WA_DeleteOnClose)
    w.show()
    _floating = w
    return w
