"""What players get: run with `uv run pytest -m live` once a release is uploaded."""

import hashlib
import urllib.request

import pytest
from test_files import downloads

pytestmark = pytest.mark.live


@pytest.mark.parametrize("link", downloads(), ids=lambda a: a["data-system"])
def test_the_package_downloads_with_the_checksum_shown(link):
    request = urllib.request.Request(link["href"], headers={"User-Agent": "bugfield-site-test"})
    with urllib.request.urlopen(request, timeout=300) as reply:
        assert reply.url == link["href"], "no redirect"
        assert hashlib.file_digest(reply, "sha256").hexdigest() == link["data-sha256"]
