import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
import release
import serve
from PIL import Image

PUBLIC = serve.PUBLIC
PAGES = ["index.html", "404.html"]
GITHUB = "https://github.com/bugfield-official"


class Page(HTMLParser):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        self.feed((PUBLIC / name).read_text())

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def all(self, tag: str) -> list[dict]:
        return [attrs for name, attrs in self.tags if name == tag]

    def links(self) -> list[str]:
        return [a[k] for _, a in self.tags for k in ("href", "src") if k in a]


def downloads() -> list[dict]:
    return [a for a in Page("index.html").all("a") if "data-system" in a]


def test_only_the_sites_own_files_are_published():
    files = {str(p.relative_to(PUBLIC)) for p in PUBLIC.rglob("*") if p.is_file()}
    assert files == {
        "_headers",
        "404.html",
        "index.html",
        "download.js",
        "theme.js",
        "tilt.js",
        "style.css",
        "fonts/OFL-Montserrat.txt",
        "fonts/OFL-NotoSans.txt",
        "fonts/montserrat.woff2",
        "fonts/noto-sans.woff2",
        "images/icon.svg",
        "images/launcher.webp",
        "images/logo.webp",
    }


def test_the_page_is_light():
    size = sum(p.stat().st_size for p in PUBLIC.rglob("*") if p.suffix != ".txt")
    assert size < 200 * 1024


@pytest.mark.parametrize("name", PAGES)
def test_links_stay_on_the_site_or_go_where_they_should(name):
    elsewhere = {a["href"] for a in downloads()} | {GITHUB}
    for link in Page(name).links():
        if link.startswith("/") and not link.startswith("//"):
            assert link == "/" or (PUBLIC / link[1:]).is_file(), link
        else:
            assert link in elsewhere, link


def test_the_style_uses_only_the_sites_files():
    style = (PUBLIC / "style.css").read_text()
    files = re.findall(r'url\("([^"]+)"\)', style)
    assert len(files) == style.count("url(")
    assert "@import" not in style
    for file in files:
        assert file.startswith("/") and (PUBLIC / file[1:]).is_file(), file


@pytest.mark.parametrize("name", PAGES)
def test_no_code_or_style_is_written_into_a_page(name):
    page = Page(name)
    assert page.all("style") == []
    assert all(s.get("src", "").startswith("/") for s in page.all("script"))
    for tag, attrs in page.tags:
        assert not [a for a in attrs if a == "style" or a.startswith("on")], tag
        assert tag not in {"iframe", "object", "embed", "form", "base"}


@pytest.mark.parametrize("name", PAGES)
def test_pages_say_what_browsers_and_readers_need(name):
    page = Page(name)
    assert page.all("html") == [{"lang": "en"}]
    assert len(page.all("h1")) == len(page.all("title")) == 1
    assert any(m.get("name") == "viewport" for m in page.all("meta"))
    for image in page.all("img"):
        assert image["alt"]
        size = Image.open(PUBLIC / image["src"][1:]).size
        assert (int(image["width"]), int(image["height"])) == size


def test_each_system_has_one_download_on_the_update_host():
    found = {a["data-system"]: a for a in downloads()}
    assert found.keys() == release.KINDS.keys()
    assert len(downloads()) == len(found)
    for system, link in found.items():
        name = release.KINDS[system][0].format(link["data-version"])
        assert link["href"] == f"https://updates.bugfield.org/Apps/{system}/{name}"
        assert re.fullmatch(r"[0-9a-f]{64}", link["data-sha256"])


def test_the_button_starts_as_the_first_systems():
    first = next(a for a in downloads() if a["data-system"] == release.FIRST)
    assert [a["data-system"] for a in downloads() if "aria-current" in a] == [release.FIRST]
    button = next(a for a in Page("index.html").all("a") if a.get("id") == "download")
    assert button["href"] == first["href"]
    checksum = re.search(r'id="checksum">(\w+)<', (PUBLIC / "index.html").read_text())
    assert checksum[1] == first["data-sha256"]
    version = re.search(r"Version ([\d.]+)<", (PUBLIC / "index.html").read_text())
    assert version[1] == first["data-version"]


def test_every_page_gets_the_security_headers():
    headers = serve.headers()
    policy = dict(
        rule.strip().partition(" ")[::2] for rule in headers["Content-Security-Policy"].split(";")
    )
    assert policy == {
        "default-src": "'none'",
        "script-src": "'self'",
        "style-src": "'self'",
        "img-src": "'self'",
        "font-src": "'self'",
        "base-uri": "'none'",
        "form-action": "'none'",
        "frame-ancestors": "'none'",
        "require-trusted-types-for": "'script'",
        "trusted-types": "'none'",
    }
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["Strict-Transport-Security"] == "max-age=31536000"


def test_nothing_names_a_folder_of_this_computer():
    private = re.compile(rb"/home/|/mnt/|/Users/")
    for path in PUBLIC.rglob("*"):
        if path.is_file():
            assert not private.search(path.read_bytes()), path


def test_the_pictures_hold_nothing_but_the_picture():
    for path in (PUBLIC / "images").glob("*.webp"):
        assert not {"exif", "xmp", "icc_profile"} & Image.open(path).info.keys(), path


def test_tools_run_from_the_repository():
    assert Path(release.PUBLIC) == PUBLIC
