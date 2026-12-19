"""Puts a release on the page: its version, and each package's link, size and checksum.

    uv run tools/release.py <folder with the packages>

The folder holds one version of the launcher, as its tools/package.sh makes it, or the Android
app, whose newest version is taken. The packages are only read: upload them to the update host
first.
"""

import hashlib
import re
import sys
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"
HOST = "https://updates.bugfield.org/Apps"
KINDS = {
    "windows": ("Bugfield-Launcher-{}-windows.exe", "EXE"),
    "linux": ("Bugfield-Launcher-{}-linux.AppImage", "AppImage"),
    "android": ("bugfield-{}.apk", "APK"),
}
LAUNCHER = ("windows", "linux")

# The system on the button before the page's script runs.
FIRST = "windows"


def versions_of(system: str, folder: Path) -> dict[str, Path]:
    """The packages for `system` in `folder`, by the version in their name."""
    before, after = KINDS[system][0].split("{}")
    return {
        path.name.removeprefix(before).removesuffix(after): path
        for path in folder.glob(f"{before}*{after}")
    }


def packages(folder: Path) -> tuple[str, dict[str, Path]]:
    """The version in `folder`, and each system's package of it."""
    if apps := versions_of("android", folder):
        numbers = [int(version) for version in apps if version.isdecimal()]
        if len(numbers) != len(apps):
            sys.exit(f"{folder} holds an app without a version number: {', '.join(apps)}")
        version = str(max(numbers))
        return version, {"android": apps[version]}
    found, versions = {}, set()
    for system in LAUNCHER:
        files = versions_of(system, folder)
        if len(files) != 1:
            sys.exit(f"{folder} holds {len(files)} packages for {system}, not one")
        versions |= files.keys()
        found[system] = files.popitem()[1]
    version = versions.pop()
    if versions or not re.fullmatch(r"\d+(\.\d+){1,3}", version):
        sys.exit(f"{folder} does not hold one version: {version}, {', '.join(versions)}")
    return version, found


def swap(page: str, pattern: str, text: str) -> str:
    """`page` with the one place `pattern` matches replaced by `text`."""
    page, count = re.subn(pattern, lambda _: text, page)
    if count != 1:
        sys.exit(f"the page has {count} places like {pattern}, not one")
    return page


def release(folder: Path, public: Path = PUBLIC) -> str:
    version, found = packages(folder)
    index = public / "index.html"
    page = index.read_text()
    for system, path in found.items():
        with path.open("rb") as file:
            sha256 = hashlib.file_digest(file, "sha256").hexdigest()
        href = f'href="{HOST}/{system}/{path.name}"'
        size = f"{KINDS[system][1]}, {path.stat().st_size / 1024**2:.1f} MB"
        link = rf'data-system="{system}" data-version="[\d.]*" data-sha256="\w*" href="[^"]*"'
        named = f'data-system="{system}" data-version="{version}" data-sha256="{sha256}" {href}'
        page = swap(page, link, named)
        page = swap(
            page, rf"(?<=<b>{system.title()}</b> )<small>[^<]*</small>", f"<small>{size}</small>"
        )
        if system == FIRST:
            page = swap(page, r"Version [\d.]+", f"Version {version}")
            page = swap(page, r'id="download" href="[^"]*"', f'id="download" {href}')
            page = swap(
                page, r'<code id="checksum">\w*</code>', f'<code id="checksum">{sha256}</code>'
            )
    index.write_text(page)
    return version


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(f"the page offers {release(Path(sys.argv[1]))}")
