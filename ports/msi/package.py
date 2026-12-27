"""Build an offline, current-user x64 MSI with WiX 3.14.1 on Windows."""
from pathlib import Path
import argparse
from hashlib import sha256
import os
import shutil
import subprocess
import sys
import tempfile
from uuid import UUID, uuid5
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
UPGRADE = UUID("00b236ff-9297-450a-bb79-dc20413ed999")
PYTHON = "7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50"
VERSION = "1.0.0"


def ident(name):
    return "_" + sha256(name.encode()).hexdigest()[:24]


def guid(key):
    return str(uuid5(UPGRADE, key)).upper()


def prepare(folder, archive):
    if sha256(archive.read_bytes()).hexdigest() != PYTHON:
        sys.exit("Expected official Python 3.15.3 Windows x64 embeddable zip")
    with zipfile.ZipFile(archive) as z:
        z.extractall(folder / "python")
    (folder / "python/python315._pth").write_bytes(b"python315.zip\n.\n..\n")
    for pattern in ("core/*.py", "core/schema.sql", "backend/*.py", "frontend/assets/*",
                    "schemas/*.schema.json", "samples/**/*.json", "examples/*.json",
                    "examples/*/README.md", "taylor/protocols.csv", "taylor/ports.csv", "taylor/strata.csv", "runtime/LICENSE-Humboldt",
                    "backend/checked/LICENSE-Canary", "LICENSE", "lattice", "docs/Lattice-*.pdf",
                    "build/humboldt.exe", "backend/build/lattice.dll", "build/*.hb"):
        files = list(ROOT.glob(pattern))
        if not files:
            sys.exit(f"Missing input {pattern}")
        for source in files:
            dest = folder / source.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    launcher = folder / "lattice"
    launcher.write_bytes(launcher.read_bytes().replace(b"import sys\n", b"import sys\nsys.dont_write_bytecode = True\n"))
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())


def author(folder, paths, version):
    add = ET.SubElement
    root = ET.Element("Wix", xmlns="http://schemas.microsoft.com/wix/2006/wi")
    app = add(root, "Product", Id=guid("release-" + version), Name="Lattice", Language="1033",
              Manufacturer="Kirtus Justus", Version=version, UpgradeCode=str(UPGRADE).upper())
    add(app, "Package", InstallerVersion="500", Compressed="yes", InstallScope="perUser",
        InstallPrivileges="limited", Platform="x64", Description="Lattice local workbench")
    add(app, "MajorUpgrade", Schedule="afterInstallInitialize",
        DowngradeErrorMessage="A newer Lattice is installed.")
    add(app, "MediaTemplate", EmbedCab="yes", CompressionLevel="high")
    # Windows Installer can expose WindowsBuild=9600 even on Windows 11.
    add(add(app, "Property", Id="HOSTBUILD", Secure="yes"), "RegistrySearch",
        Id="ReadBuild", Root="HKLM", Key=r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
        Name="CurrentBuildNumber", Type="raw", Win64="yes")
    add(app, "Condition", Message="Lattice needs 64-bit Windows 10 or later.").text = (
        "Installed OR (VersionNT64 AND HOSTBUILD >= 10240 AND NOT ALLUSERS)")
    add(app, "Icon", Id="Lattice.ico", SourceFile=str(ROOT / "ports/msi/Lattice.ico"))
    add(app, "Property", Id="ARPPRODUCTICON", Value="Lattice.ico")
    add(app, "Property", Id="ARPURLINFOABOUT", Value="https://github.com/KirtusJ/Lattice")
    add(app, "UIRef", Id="WixUI_Minimal")
    add(app, "WixVariable", Id="WixUILicenseRtf", Value=str(folder.parent / "license.rtf"))
    feature = add(app, "Feature", Id="Workbench", Title="Lattice", Level="1")
    target = add(app, "Directory", Id="TARGETDIR", Name="SourceDir")
    local = add(target, "Directory", Id="LocalAppDataFolder")
    programs = add(local, "Directory", Id="UserPrograms", Name="Programs")
    tree = {"": add(programs, "Directory", Id="APPROOT", Name="Lattice")}
    menu = add(target, "Directory", Id="ProgramMenuFolder")

    def component(directory, key):
        cid = ident("component/" + key)
        node = add(directory, "Component", Id=cid, Guid=guid(key), Win64="yes")
        add(node, "RegistryValue", Root="HKCU", Key=r"Software\Lattice\Components", Name=cid,
            Type="integer", Value="1", KeyPath="yes")
        add(feature, "ComponentRef", Id=cid)
        return node

    for path in paths:
        rel = ""
        for part in path.split("/")[:-1]:
            parent = tree[rel]
            rel += part + "/"
            if rel not in tree:
                tree[rel] = add(parent, "Directory", Id=ident(rel), Name=part)
        node = component(tree[rel], path)
        add(node, "File", Id=ident(path), Source=str(folder / path))
    housekeeping = component(tree[""], "cleanup")
    for directory in [*tree.values(), programs]:
        add(housekeeping, "RemoveFolder", Id="Remove" + directory.get("Id"),
            Directory=directory.get("Id"), On="uninstall")
    shortcut = component(menu, "start")
    add(shortcut, "Shortcut", Id="LatticeStart", Name="Lattice", Icon="Lattice.ico",
        Description="Open your local Lattice workbench. Ctrl+C stops the server.",
        Target="[APPROOT]python\\python.exe", Arguments='"[APPROOT]lattice" serve --port 0 --open',
        WorkingDirectory="APPROOT")
    return ET.ElementTree(root)


def build(args):
    if os.name != "nt":
        sys.exit("Run on Windows")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
        work = Path(tmp).resolve()
        paths = prepare(work / "app", args.python)
        license_text = (ROOT / "LICENSE").read_text("utf8").replace("\n", "\\par\n")
        (work / "license.rtf").write_text(
            r"{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\fs20 " + license_text +
            r"\par Additional runtime, data and font notices are included in the installation.}", "ascii")
        author(work / "app", paths, args.version).write(work / "package.wxs", encoding="utf-8")
        wix = args.wix.resolve()
        subprocess.run([wix / "candle.exe", "-nologo", "-arch", "x64", "package.wxs"], cwd=work, check=True)
        subprocess.run([wix / "light.exe", "-nologo", "-ext", "WixUIExtension", "-spdb",
                        "package.wixobj", "-out", args.output.resolve()], cwd=work, check=True)
        print(len(paths), "files", args.version, guid("release-" + args.version),
              sha256(args.output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("wix", "python", "output", "scratch"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--version", default=VERSION)
    build(parser.parse_args())
