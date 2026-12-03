# -*- mode: python ; coding: utf-8 -*-
import importlib
import os
import pathlib
import platform
import sysconfig

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules, copy_metadata

THIS_IS_WINDOWS = platform.system().lower().startswith("win")
THIS_IS_MAC = platform.system().lower().startswith("darwin")

ROOT = pathlib.Path(SPECPATH).absolute().parent


keyring_imports = collect_submodules("keyring.backends")

# keyring uses entrypoints to read keyring.backends from metadata file entry_points.txt.
keyring_datas = copy_metadata("keyring")[0]

version_data = [
    copy_metadata(name)[0]
    for name in ["chik-blockchain", "chikpos"]
]

SERVERS = [
    "data_layer",
    "wallet",
    "full_node",
    "harvester",
    "farmer",
    "introducer",
    "timelord",
]

if THIS_IS_WINDOWS:
    hidden_imports_for_windows = ["win32timezone", "win32cred", "pywintypes", "win32ctypes.pywin32"]
else:
    hidden_imports_for_windows = []

hiddenimports = [
    *collect_submodules("chik"),
    *collect_submodules("bitstring"),
    *keyring_imports,
    *hidden_imports_for_windows,
]

binaries = []

if os.path.exists(f"{ROOT}/madmax/chik_plot"):
    binaries.extend([
        (
            f"{ROOT}/madmax/chik_plot",
            "madmax"
        )
    ])

if os.path.exists(f"{ROOT}/madmax/chik_plot_k34",):
    binaries.extend([
        (
            f"{ROOT}/madmax/chik_plot_k34",
            "madmax"
        )
    ])

if os.path.exists(f"{ROOT}/bladebit/bladebit"):
    binaries.extend([
        (
            f"{ROOT}/bladebit/bladebit",
            "bladebit"
        )
    ])

if os.path.exists(f"{ROOT}/bladebit/bladebit_cuda"):
    binaries.extend([
        (
            f"{ROOT}/bladebit/bladebit_cuda",
            "bladebit"
        )
    ])

if THIS_IS_WINDOWS:
    chik_mod = importlib.import_module("chik")
    dll_paths = pathlib.Path(sysconfig.get_path("platlib")) / "*.dll"

    binaries = [
        (
            dll_paths,
            ".",
        ),
        (
            "C:\\Windows\\System32\\msvcp140.dll",
            ".",
        ),
        (
            "C:\\Windows\\System32\\vcruntime140_1.dll",
            ".",
        ),
        (
            f"{ROOT}\\madmax\\chik_plot.exe",
            "madmax"
        ),
        (
            f"{ROOT}\\madmax\\chik_plot_k34.exe",
            "madmax"
        ),
        (
            f"{ROOT}\\bladebit\\bladebit.exe",
            "bladebit"
        ),
        (
            f"{ROOT}\\bladebit\\bladebit_cuda.exe",
            "bladebit"
        ),
    ]
    binaries.extend(collect_dynamic_libs("chikvdf"))
    # chikvdf's Windows wheel uses delvewheel to bundle MPIR under
    # site-packages/chikvdf.libs, which is outside the chikvdf package and
    # therefore isn't found by collect_dynamic_libs(). Place those DLLs beside
    # _chikvdf.pyd so Windows can load them in the frozen application.
    chikvdf_dlls = pathlib.Path(sysconfig.get_path("platlib")) / "chikvdf.libs" / "*.dll"
    binaries.append((chikvdf_dlls, "chikvdf"))


datas = []

datas.append((f"{ROOT}/chik/util/english.txt", "chik/util"))
datas.append((f"{ROOT}/chik/util/initial-config.yaml", "chik/util"))
for path in sorted({path.parent for path in ROOT.joinpath("chik").rglob("*.hex")}):
    datas.append((f"{path}/*.hex", path.relative_to(ROOT)))
datas.append((f"{ROOT}/chik/ssl/*", "chik/ssl"))
datas.extend(version_data)

pathex = []


def add_binary(name, path_to_script, collect_args):
    analysis = Analysis(
        [path_to_script],
        pathex=pathex,
        binaries=binaries,
        datas=datas,
        hiddenimports=hiddenimports,
        hookspath=[],
        runtime_hooks=[],
        excludes=[],
        win_no_prefer_redirects=False,
        win_private_assemblies=False,
        noarchive=False,
    )

    binary_pyz = PYZ(analysis.pure, analysis.zipped_data)

    binary_exe = EXE(
        binary_pyz,
        analysis.scripts,
        [],
        exclude_binaries=True,
        name=name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
    )

    collect_args.extend(
        [
            binary_exe,
            analysis.binaries,
            analysis.zipfiles,
            analysis.datas,
        ]
    )


COLLECT_ARGS = []

add_binary("chik", f"{ROOT}/chik/cmds/chik.py", COLLECT_ARGS)
add_binary("daemon", f"{ROOT}/chik/daemon/server.py", COLLECT_ARGS)

for server in SERVERS:
    add_binary(f"start_{server}", f"{ROOT}/chik/{server}/start_{server}.py", COLLECT_ARGS)

add_binary("start_crawler", f"{ROOT}/chik/seeder/start_crawler.py", COLLECT_ARGS)
add_binary("start_seeder", f"{ROOT}/chik/seeder/dns_server.py", COLLECT_ARGS)
add_binary("start_data_layer_http", f"{ROOT}/chik/data_layer/data_layer_server.py", COLLECT_ARGS)
add_binary("start_data_layer_s3_plugin", f"{ROOT}/chik/data_layer/s3_plugin_service.py", COLLECT_ARGS)
add_binary("timelord_launcher", f"{ROOT}/chik/timelord/timelord_launcher.py", COLLECT_ARGS)
add_binary(f"start_simulator", f"{ROOT}/chik/simulator/start_simulator.py", COLLECT_ARGS)

COLLECT_KWARGS = dict(
    strip=False,
    upx_exclude=[],
    name="daemon",
)

coll = COLLECT(*COLLECT_ARGS, **COLLECT_KWARGS)
