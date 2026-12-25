"""Create a reproducible source-only prototype archive (no Unity binaries)."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0"
PREFIX = f"tiny-theme-park-{VERSION}"
FILES = (
    ".github/workflows/ci.yml",
    ".github/workflows/unity-core.yml",
    ".gitignore",
    "Assets/Scripts/ParkBootstrap.cs",
    "Assets/Scripts/ParkEconomy.cs",
    "LICENSE",
    "Packages/manifest.json",
    "ProjectSettings/ProjectVersion.txt",
    "README.md",
    "Tests/ParkEconomy.Tests.csproj",
    "Tests/Program.cs",
    "core.py",
    "docs/DISTRIBUICAO.md",
    "docs/ENGENHARIA_REVERSA.md",
    "docs/VALIDACAO_UNITY.md",
    "docs/specs/001-ride-operating-status.md",
    "docs/specs/002-mapa-textual.md",
    "docs/specs/003-ordem-de-atendimento.md",
    "scripts/package_candidate.py",
    "tests/test_core.py",
    "tests/test_package.py",
    "tests/test_snapshot.py",
)


def build():
    files = {}
    for name in sorted(FILES):
        source = ROOT / name
        if source.resolve() != source or not source.is_file():
            raise ValueError(f"invalid package input: {name}")
        files[name] = source.read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()
    ).encode("utf-8")
    result = io.BytesIO()
    with ZipFile(result, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            item = ZipInfo(f"{PREFIX}/{name}", date_time=(2026, 12, 24, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data)
    return result.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    data = build()
    with args.destination.open("xb") as output:
        output.write(data)
    print(f"{len(data)} bytes; SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
