import hashlib
import shutil

import pytest
import release

OLD = (release.PUBLIC / "index.html").read_text()


@pytest.fixture
def public(tmp_path):
    folder = tmp_path / "public"
    folder.mkdir()
    shutil.copy(release.PUBLIC / "index.html", folder)
    return folder


@pytest.fixture
def made(tmp_path):
    def made(*names, mb=2):
        folder = tmp_path / "packages"
        folder.mkdir(exist_ok=True)
        for name in names:
            (folder / f"Bugfield-Launcher-{name}").write_bytes(
                name.encode() * (mb * 1024**2 // len(name))
            )
        return folder

    return made


def test_a_release_changes_every_place_that_names_it(public, made):
    folder = made("1.10.2-windows.exe", "1.10.2-linux.AppImage")
    assert release.release(folder, public) == "1.10.2"
    page = (public / "index.html").read_text()
    assert "Version 1.10.2<" in page
    for system, ending, kind in [("windows", "exe", "EXE"), ("linux", "AppImage", "AppImage")]:
        name = f"Bugfield-Launcher-1.10.2-{system}.{ending}"
        sha256 = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        href = f"https://updates.bugfield.org/Apps/{system}/{name}"
        times = 2 if system == release.FIRST else 1
        assert page.count(href) == page.count(sha256) == times, "the list, and the button"
        assert f"<b>{system.title()}</b> <small>{kind}, 2.0 MB</small>" in page
    assert "1.0.0" not in page
    assert len(page.splitlines()) == len(OLD.splitlines())
    changed = [a for a, b in zip(OLD.splitlines(), page.splitlines(), strict=True) if a != b]
    assert len(changed) == 5


def test_a_release_put_on_twice_changes_nothing_more(public, made):
    folder = made("1.1.0-windows.exe", "1.1.0-linux.AppImage")
    release.release(folder, public)
    once = (public / "index.html").read_text()
    release.release(folder, public)
    assert (public / "index.html").read_text() == once


@pytest.fixture
def apps(tmp_path):
    def apps(*names):
        folder = tmp_path / "apps"
        folder.mkdir()
        for name in names:
            (folder / name).write_bytes(name.encode() * 300_000)
        return folder

    return apps


def test_the_newest_app_changes_only_its_own_entry(public, apps):
    folder = apps("bugfield-2.apk", "bugfield-10.apk", "bugfield-9.apk", "latest.json")
    assert release.release(folder, public) == "10"
    page = (public / "index.html").read_text()
    sha256 = hashlib.sha256((folder / "bugfield-10.apk").read_bytes()).hexdigest()
    changed = [(a, b) for a, b in zip(OLD.splitlines(), page.splitlines(), strict=True) if a != b]
    assert len(changed) == 1
    for words in [
        'data-system="android" data-version="10"',
        f'data-sha256="{sha256}"',
        'href="https://updates.bugfield.org/Apps/android/bugfield-10.apk"',
        "<b>Android</b> <small>APK, 4.3 MB</small>",
    ]:
        assert words in changed[0][1]


@pytest.mark.parametrize("names", [["bugfield-beta.apk"], ["bugfield-2.apk", "bugfield-.apk"]])
def test_an_app_without_a_version_number_is_refused(public, apps, names):
    with pytest.raises(SystemExit):
        release.release(apps(*names), public)
    assert (public / "index.html").read_text() == OLD


@pytest.mark.parametrize(
    "names",
    [
        [],
        ["1.1.0-windows.exe"],
        ["1.1.0-linux.AppImage"],
        ["1.1.0-windows.exe", "1.2.0-linux.AppImage"],
        ["1.1.0-windows.exe", "1.2.0-windows.exe", "1.1.0-linux.AppImage"],
        ["beta-windows.exe", "beta-linux.AppImage"],
        ['1.1.0"><script>-windows.exe'.replace("/", ""), '1.1.0"><script>-linux.AppImage'],
    ],
)
def test_a_folder_without_one_whole_version_is_refused(public, made, names):
    with pytest.raises(SystemExit):
        release.release(made(*names), public)
    assert (public / "index.html").read_text() == OLD


@pytest.mark.parametrize(
    "gone", ["Version ", 'id="download"', 'data-system="linux"', "<b>Windows</b>"]
)
def test_a_page_that_lost_a_place_is_left_as_it_is(public, made, gone):
    index = public / "index.html"
    index.write_text(OLD.replace(gone, ""))
    before = index.read_text()
    with pytest.raises(SystemExit):
        release.release(made("1.1.0-windows.exe", "1.1.0-linux.AppImage"), public)
    assert index.read_text() == before
