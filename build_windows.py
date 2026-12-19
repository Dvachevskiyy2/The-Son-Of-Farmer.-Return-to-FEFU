"""Сборка автономного приложения Windows x64 в каталоге dist."""

import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
NAME = "SonOfFarmer-1.0.0-win64"


def archive(exe):
    path = exe.with_suffix(".zip")
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as bundle:
        bundle.write(exe, exe.name)
        bundle.write(ROOT / "PLAY.txt", "PLAY.txt")
    with ZipFile(path) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("Ошибка проверки ZIP")
    return path


def build():
    if os.name != "nt" or sys.maxsize <= 2**32:
        raise SystemExit("Для сборки нужен 64-разрядный Python под Windows.")
    work = ROOT / "build" / "windows"
    work.mkdir(parents=True, exist_ok=True)
    icon = work / "player.ico"
    # ICO хранит оригинальный PNG героя без пересжатия.
    png = (ROOT / "assets" / "sprites" / "player_1.png").read_bytes()
    w, h = struct.unpack(">II", png[16:24])
    icon.write_bytes(struct.pack("<HHHBBBBHHII", 0, 1, 1, w, h, 0, 0, 1, 32, len(png), 22) + png)
    version = work / "version.txt"
    version.write_text("""VSVersionInfo(
        ffi=FixedFileInfo(filevers=(1,0,0,0), prodvers=(1,0,0,0),
            mask=63, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
        kids=[StringFileInfo([StringTable('040904B0', [
            StringStruct('FileDescription', 'The Son of Farmer. Return to FEFU'),
            StringStruct('FileVersion', '1.0.0'),
            StringStruct('ProductName', 'The Son of Farmer'),
            StringStruct('ProductVersion', '1.0.0'),
            StringStruct('OriginalFilename', 'SonOfFarmer-1.0.0-win64.exe')
        ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])""", encoding="utf-8")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noupx",
        "--noconfirm", "--name", NAME, "--specpath", str(work),
        "--workpath", str(work / "cache"), "--distpath", str(ROOT / "dist"),
        "--icon", str(icon), "--version-file", str(version),
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets", str(ROOT / "main.py"),
    ], cwd=ROOT, check=True)
    exe = ROOT / "dist" / (NAME + ".exe")
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([exe, "--self-test"], cwd=folder, check=True, timeout=90)
    print("OK", exe, archive(exe))


if __name__ == "__main__":
    build()
