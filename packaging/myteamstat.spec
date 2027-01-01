# Build with: pyinstaller packaging/myteamstat.spec
# A folder, not a single file: a single file unpacks itself on every start,
# which would slow down each Claude Code hook.
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

a = Analysis(
    ["../src/myteamstat/__main__.py"],
    pathex=["../src"],
    datas=collect_data_files("myteamstat") + copy_metadata("apscheduler"),
    hiddenimports=collect_submodules("myteamstat") + collect_submodules("apscheduler.triggers"),
)
pyz = PYZ(a.pure)
programs = [EXE(pyz, a.scripts, exclude_binaries=True, name="myteamstat", console=True)]
if sys.platform == "win32":  # the service uses this one, to avoid an open console window
    programs.append(EXE(pyz, a.scripts, exclude_binaries=True, name="myteamstatw", console=False))
COLLECT(*programs, a.binaries, a.datas, name="myteamstat")
