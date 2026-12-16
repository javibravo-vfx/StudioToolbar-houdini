"""Fake `hou`, build the real Houdini toolbar with PySide6 offscreen, test it and save PNGs.
    python dev/build.py      (syncs the core into houdini/scripts/python)
    QT_QPA_PLATFORM=offscreen python dev/test_houdini.py [out_dir]
"""
import os, sys, types, tempfile, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
home = tempfile.mkdtemp(); os.environ["HOME"] = home; os.environ["USERPROFILE"] = home
root = tempfile.mkdtemp(); os.environ["STM_ROOT"] = root
sys.path.insert(0, HERE); import make_tree; make_tree.make(root)
os.makedirs(os.path.join(root, "VFX-NEW", "010", "NEW_010_0010"))          # project without 3D
sys.path.insert(0, os.path.join(HERE, "..", "scripts", "python"))

# ── fake hou ──────────────────────────────────────────────────────────────────
hou = types.ModuleType("hou")
VARS, ENV, CBS, CALLS = {}, {}, [], []
class _E:
    def __init__(self, n): self.n = n
    def name(self): return self.n
class hipFileEventType: AfterLoad = _E("AfterLoad"); AfterSave = _E("AfterSave"); AfterClear = _E("AfterClear")
class OperationInterrupted(Exception): pass
SAVED_VARS = {}                                   # what each saved .hip carries (set -g vars)
class _Hip:
    path_ = ""
    def isNewFile(self): return not self.path_
    def path(self): return self.path_ or "/tmp/untitled.hip"
    def addEventCallback(self, cb): CBS.append(cb)
    def removeEventCallback(self, cb): CBS.remove(cb) if cb in CBS else None
    def load(self, p, suppress_save_prompt=False):
        CALLS.append(("load", p)); self.path_ = p
        VARS.clear(); VARS.update(SAVED_VARS.get(p, {}))
        for cb in list(CBS): cb(hipFileEventType.AfterLoad)
    def save(self, p):
        CALLS.append(("save", p)); open(p, "w").close(); self.path_ = p; SAVED_VARS[p] = dict(VARS)
hou.hipFile = _Hip()
hou.hipFileEventType = hipFileEventType
hou.OperationInterrupted = OperationInterrupted
def hscript(cmd):
    m = re.match(r'set -g (\w+) = "(.*)"$', cmd)
    if m: VARS[m.group(1)] = m.group(2); return ("", "")
    m = re.match(r"set -u (\w+)$", cmd)
    if m: VARS.pop(m.group(1), None)
    return ("", "")
hou.hscript = hscript
hou.putenv = lambda k, v: ENV.__setitem__(k, v)
hou.unsetenv = lambda k: ENV.pop(k, None)
def expand(s):
    if s == "$HIP": return os.path.dirname(hou.hipFile.path())
    return VARS.get(s[1:], s) if s.startswith("$") else s
hou.text = types.SimpleNamespace(expandString=expand)
hou.licenseCategory = lambda: _E("Indie")
hou.fileType = types.SimpleNamespace(Hip="Hip"); hou.fileChooserMode = types.SimpleNamespace(Read="r", Write="w")
UI_RET = {}
hou.ui = types.SimpleNamespace(
    selectFile=lambda **k: (CALLS.append(("selectFile", k)), UI_RET.get("file", ""))[1],
    showInFileBrowser=lambda p: CALLS.append(("browse", p)),
    scaledSize=lambda px: px)
hou.qt = types.SimpleNamespace(mainWindow=lambda: None)

# fake nodes for SET RENDER
class _Parm:
    def __init__(self): self.v = ""
    def set(self, v): self.v = v
class _Type:
    def __init__(self, name, cat): self._n, self._c = name, cat
    def name(self): return self._n
    def category(self): return types.SimpleNamespace(name=lambda: self._c)
class _Node:
    def __init__(self, path, tname, cat, parms):
        self._p, self._t, self.parms_ = path, _Type(tname, cat), {k: _Parm() for k in parms}
    def path(self): return self._p
    def type(self): return self._t
    def parm(self, n): return self.parms_.get(n)
NODES = [_Node("/out/mantra1", "ifd", "Driver", ["vm_picture"]),
         _Node("/out/redshift1", "Redshift_ROP", "Driver", ["RS_outputFileNamePrefix"]),
         _Node("/out/opengl1", "opengl", "Driver", ["picture"]),
         _Node("/stage/karma1", "karma", "Lop", ["picture"]),
         _Node("/out/geo1", "geometry", "Driver", ["sopoutput"])]
SELECTED = []
class _Root:
    def __init__(self, prefix): self.prefix = prefix
    def allSubChildren(self, recurse_in_locked_nodes=True): return [n for n in NODES if n.path().startswith(self.prefix)]
hou.node = lambda p: _Root(p + "/") if p in ("/out", "/stage") else None
hou.selectedNodes = lambda: list(SELECTED)
sys.modules["hou"] = hou

from PySide6 import QtWidgets, QtGui, QtCore
app = QtWidgets.QApplication([])
app.setStyle("Fusion")
f = app.font(); f.setPointSizeF(9); app.setFont(f)
# dialogs answer by themselves
QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.Yes)
QtWidgets.QMessageBox.exec = lambda self: QtWidgets.QMessageBox.Ok

import studiotoolbar_houdini as S
import stm_pipeline as _P; _P.PIPELINE_DEFAULTS["project_prefix"] = "VFX-"   # the test tree uses Wanka's prefix
P, Q = S.P, S.Q
ok = 0
def check(c, msg):
    global ok
    assert c, msg; ok += 1

# every function the shelf tools call must exist
import xml.etree.ElementTree as ET
shelf = ET.parse(os.path.join(HERE, "..", "toolbar", "studio_toolbar.shelf"))
for scr in shelf.iter("script"):
    for fn in re.findall(r"studiotoolbar_houdini\.(\w+)\(", scr.text):
        check(callable(getattr(S, fn, None)), f"shelf calls missing function {fn}")

w = S.create_panel(); w.resize(1500, 34); w.show(); app.processEvents()
check(w.project_cb.count() == 3 and w.shot_cb.count() == 4, "dropdowns filled")
check("notashot" in [w.shot_cb.itemText(i) for i in range(w.shot_cb.count())], "default filters list every folder")
check(VARS["JOB"] == f"{root}/VFX-MOR/3D".replace("\\", "/"), ("project sets $JOB to 3D", VARS.get("JOB")))

# project without 3D → asks, creates, sets JOB
w.project_cb.setCurrentText("NEW")
check(os.path.isdir(os.path.join(root, "VFX-NEW", "3D")) and VARS["JOB"].endswith("VFX-NEW/3D"), "creates 3D")
w.project_cb.setCurrentText("MOR")
check(VARS["JOB"].endswith("VFX-MOR/3D"), "back to MOR")

# open a pipeline file → GET
f1 = os.path.join(root, "VFX-MOR", "010", "MOR_010_0020", "3D", "7_fx", "1_projects", "a.hip")
hou.hipFile.load(f1)
check(w.sel() == ("MOR", "010", "MOR_010_0020", "7_fx"), w.sel())
w._update_attention(); check(not w.get_btn.property("attention"), "no attention when matching")
w.shot_cb.setCurrentText("MOR_010_0030"); w._update_attention()
check(w.get_btn.property("attention"), "GET glows on mismatch")
w.get_from_file(); w._update_attention()
check(not w.get_btn.property("attention") and w.sel()[2] == "MOR_010_0020", "GET restores")

# PATHS like Max: scene/image/preview/render/export (+cache for fx, no import)
w.shot_cb.setCurrentText("MOR_010_0010"); w.task_cb.setCurrentText("7_fx")
w.set_paths()
base = f"{root}/VFX-MOR/010/MOR_010_0010/3D/7_fx".replace("\\", "/")
check(VARS["STM_SCENE"] == base + "/1_projects" and VARS["STM_IMAGE"] == base + "/1_projects/textures"
      and VARS["STM_PREVIEW"] == base + "/2_review" and VARS["STM_RENDER"] == base + "/3_publish"
      and VARS["STM_EXPORT"] == base + "/3_publish", VARS)
check(VARS["STM_CACHE"] == base + "/1_projects/cache" and "STM_IMPORT" not in VARS, "fx: cache, no import")
check(VARS["JOB"].endswith("VFX-MOR/3D"), "PATHS keeps $JOB on the project")

# + task with import folder → PATHS sets STM_IMPORT
w._create_task("8_lighting")
check(w.task_cb.currentText() == "8_lighting", "new task selected")
w.set_paths()
check(VARS["STM_IMPORT"].endswith("8_lighting/1_projects/import"), "lighting: import")

# SAVE: next version with license extension; paths travel inside the .hip
w.task_cb.setCurrentText("7_fx"); w.set_paths()
w.quick_save(); saved = CALLS[-1][1]
check("Saved v003" in w.status_lbl.text(), w.status_lbl.text())
check(saved.endswith("MOR_010_0010_fx_v003.hiplc"), saved)
check(w._next_path().endswith("_v004.hiplc"), "next after save")
hou.hipFile.load(saved)
check(w.status_lbl.text().endswith("Paths restored"), w.status_lbl.text())

# copied .hip into another shot → stale paths
f2 = os.path.join(root, "VFX-MOR", "010", "MOR_010_0030", "3D", "7_fx", "1_projects", "copy.hip")
SAVED_VARS[f2] = dict(SAVED_VARS[saved]); hou.hipFile.load(f2)
w._update_attention()
check(w.paths_btn.property("attention") and "another shot" in w.status_lbl.text(), "stale paths warned")
w.set_paths(); w._update_attention()
check(not w.paths_btn.property("attention"), "PATHS clears the warning")

# RESET → back to defaults (no STM path vars), JOB stays
w.reset_paths()
check(not any(k.startswith("STM_") for k in VARS) and VARS["JOB"].endswith("VFX-MOR/3D"), VARS)

# menus
hou.hipFile.load(saved)
w._fill_open_menu(); acts = [a.text() for a in w._open_menu.actions()]
check(any("v003.hiplc" in a for a in acts) and not any(".blend" in a for a in acts), acts)
w._fill_save_menu(); check("v004.hiplc" in w._save_menu.actions()[0].text(), "save menu")

# save dialog
UI_RET["file"] = os.path.join(P.scenes_dir("MOR", "010", "MOR_010_0010", "7_fx"), "custom_name")
w.save_dialog(); check(CALLS[-1] == ("save", UI_RET["file"] + ".hiplc"), CALLS[-1])

# SET RENDER (Max rules): version from the .hip, name from the .hip or the dropdowns
hou.hipFile.load(saved)                                   # MOR_010_0010_fx_v003.hiplc
w.shot_cb.setCurrentText("MOR_010_0010"); w.task_cb.setCurrentText("7_fx")
w.shotname_chk.setChecked(False)
w.set_render()
pub = f"{base}/3_publish/MOR_010_0010_fx_v003"
check(NODES[0].parms_["vm_picture"].v == f"{pub}/MOR_010_0010_fx_v003_$F4.exr", NODES[0].parms_["vm_picture"].v)
check(NODES[1].parms_["RS_outputFileNamePrefix"].v.startswith(pub) and NODES[3].parms_["picture"].v.startswith(pub), "redshift + karma")
check(NODES[2].parms_["picture"].v == f"{base}/2_review/MOR_010_0010_fx_v003/MOR_010_0010_fx_v003_$F4.jpg", "opengl → review jpg")
check(NODES[4].parms_["sopoutput"].v == "", "geometry ROP untouched")
check("4 nodes (all)" in w.status_lbl.text(), w.status_lbl.text())
# existing renders → New version / Overwrite / Cancel
open(os.path.join(pub, "MOR_010_0010_fx_v003_0001.exr"), "w").close()
CHOICE = {"btn": "New version"}
_box_exec = QtWidgets.QMessageBox.exec
def _exec(self):
    if self.windowTitle() == "Set Render":
        for b in self.buttons():
            if b.text().replace("&", "") == CHOICE["btn"]: self._clicked = b
        return 0
    return QtWidgets.QMessageBox.Ok
QtWidgets.QMessageBox.exec = _exec
QtWidgets.QMessageBox.clickedButton = lambda self: getattr(self, "_clicked", None)
SELECTED[:] = [NODES[0]]
w.set_render()
check(NODES[0].parms_["vm_picture"].v.endswith("MOR_010_0010_fx_v004/MOR_010_0010_fx_v004_$F4.exr"), "new version → v004")
check(NODES[1].parms_["RS_outputFileNamePrefix"].v.endswith("_v003_$F4.exr") and "(selected)" in w.status_lbl.text(), "only selected")
CHOICE["btn"] = "Cancel"; before = NODES[0].parms_["vm_picture"].v
w.set_render(); check(NODES[0].parms_["vm_picture"].v == before and "Cancelled" in w.status_lbl.text(), "cancel")
CHOICE["btn"] = "Overwrite"; w.set_render()
check(NODES[0].parms_["vm_picture"].v.endswith("_v003_$F4.exr"), "overwrite keeps v003")
# SHOT NAME + dot separator: render a .hip named differently
SELECTED[:] = []
other = os.path.join(P.scenes_dir("MOR", "010", "MOR_010_0010", "7_fx"), "lookdev_v012.hip"); open(other, "w").close()
hou.hipFile.load(other); w.shot_cb.setCurrentText("MOR_010_0020"); w.task_cb.setCurrentText("7_fx")
w.set_render()
check(NODES[0].parms_["vm_picture"].v.endswith("/7_fx/3_publish/lookdev_v012/lookdev_v012_$F4.exr")
      and "MOR_010_0020" in NODES[0].parms_["vm_picture"].v, NODES[0].parms_["vm_picture"].v)
w.shotname_chk.setChecked(True)
check(P.load_state()["render_shot_name"] is True, "SHOT NAME remembered (shared with Max)")
json.dump({"render_sep": "."}, open(P.CONFIG_PATH, "w"))
w.set_render()
check(NODES[0].parms_["vm_picture"].v.endswith("/MOR_010_0020_fx_v012/MOR_010_0020_fx_v012.$F4.exr"), NODES[0].parms_["vm_picture"].v)
os.remove(P.CONFIG_PATH); w.shotname_chk.setChecked(False)
QtWidgets.QMessageBox.exec = lambda self: QtWidgets.QMessageBox.Ok

# Setup dialog: shared file, keeps keys only Max knows, presets shared
json.dump({"vp_color_presets": ["#123456"], "tasks": "1_matchmove,7_fx"}, open(P.CONFIG_PATH, "w"))
dlg = Q.PipelineSetupDialog(w, host="Houdini", version=S.VERSION)
check(dlg.task_list.count() == 2, "dialog reads the shared config")
dlg.task_list.addItem("9_comp"); dlg._save_and_accept()
saved_cfg = json.load(open(P.CONFIG_PATH))
check(saved_cfg["tasks"] == "1_matchmove,7_fx,9_comp" and saved_cfg["vp_color_presets"] == ["#123456"], saved_cfg)
check(saved_cfg["root_drive"] == "T:", "STM_ROOT override never written to the shared file")
check(P.tasks_template()[-1] == "9_comp", "core sees the new config")

# status keeps a fixed width; long text is elided, full text in the tooltip
wbefore = w.status_lbl.width()
w._set_status("Paths skipped — another shot because something very long happened", Q.C_WARN)
app.processEvents()
check(w.status_lbl.width() == wbefore and "…" in w.status_lbl.text() and "very long" in w.status_lbl.toolTip(), "elided")

# ── PNGs ──────────────────────────────────────────────────────────────────────
hou.hipFile.load(saved)
w.shot_cb.setCurrentText("MOR_010_0010"); w.task_cb.setCurrentText("7_fx"); SELECTED[:] = []
w._set_status('Render set · 4 nodes (all)', Q.C_OK); w._update_attention(); app.processEvents()
w.resize(w.sizeHint().width() + 20, w.sizeHint().height() + 8); app.processEvents()
w.grab().save(os.path.join(OUT, "houdini_bar.png"))
w.shot_cb.setCurrentText("MOR_010_0010"); w.task_cb.setCurrentText("7_fx")
grabs = []
_Real = QtWidgets.QMenu
for fill, menu in ((w._fill_open_menu, w._open_menu), (w._fill_save_menu, w._save_menu)):
    fill(); menu.adjustSize(); menu.show(); app.processEvents(); grabs.append(menu.grab()); menu.hide()
for i, g in enumerate(grabs): g.save(os.path.join(OUT, f"houdini_menu{i}.png"))
dlg = Q.PipelineSetupDialog(w, host="Houdini", version=S.VERSION); dlg.show(); app.processEvents()
for i in range(4):
    dlg.nav.setCurrentRow(i); app.processEvents(); dlg.grab().save(os.path.join(OUT, f"houdini_setup{i}.png"))
print(f"houdini: {ok} checks passed")
