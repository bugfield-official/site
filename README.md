# Bugfield Site

The website of Bugfield, [bugfield.org](https://bugfield.org): where players download the launcher and the Android app.

## See it

```sh
uv run tools/serve.py
```

Open http://127.0.0.1:8080.

## Test it

```sh
export PLAYWRIGHT_BROWSERS_PATH=target/browsers
uv run playwright install --only-shell chromium firefox   # once
uv run pytest
```

## Put a release on it

1. Upload the packages.
2. Put their version, links, sizes and checksums on the page:
   ```sh
   uv run tools/release.py <folder with the packages>
   ```
3. Check that players get the packages the page describes:
   ```sh
   uv run pytest -m live
   ```
