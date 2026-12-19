import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect
from test_files import GITHUB, downloads

LINKS = {a["data-system"]: a for a in downloads()}
WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36"
LINUX = "Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0"
AGENTS = {
    "windows": (WINDOWS, "windows"),
    "linux": (LINUX, "linux"),
    "steam deck": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/143.0", "linux"),
    "android": (
        "Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 Chrome/143.0 Mobile",
        "android",
    ),
    "android firefox": (
        "Mozilla/5.0 (Android 16; Mobile; rv:146.0) Gecko/146.0 Firefox/146.0",
        "android",
    ),
    "chromebook": (
        "Mozilla/5.0 (X11; CrOS x86_64 16000.0.0) AppleWebKit/537.36 Chrome/143.0",
        "windows",
    ),
    "mac": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1",
        "windows",
    ),
    "iphone": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15",
        "windows",
    ),
    "unknown": ("Something else/1.0", "windows"),
}


def offers(page, system):
    button = page.locator("#download")
    expect(button).to_have_text(f"Download for {system.title()}")
    expect(button).to_have_attribute("href", LINKS[system]["href"])
    expect(page.locator("#checksum")).to_have_text(LINKS[system]["data-sha256"])
    expect(page.locator(".version")).to_have_text(f"Version {LINKS[system]['data-version']}")
    current = page.locator("#systems [aria-current]")
    expect(current).to_have_count(1)
    expect(current).to_have_attribute("data-system", system)


@pytest.mark.parametrize("who", AGENTS)
def test_the_button_is_for_the_visitors_system(visit, who):
    agent, system = AGENTS[who]
    offers(visit(user_agent=agent), system)


def test_choosing_a_system_changes_the_button_and_downloads_nothing(visit, site):
    page = visit(user_agent=WINDOWS)
    got = []
    page.on("download", got.append)
    for system in ["linux", "android", "windows", "windows"]:
        page.locator("#systems summary").click()
        page.locator(f'#systems [data-system="{system}"]').click()
        expect(page.locator("#systems ul")).to_be_hidden()
        offers(page, system)
    assert got == [] and page.url == f"{site}/"


def test_the_list_closes_by_a_click_elsewhere(visit):
    page = visit()
    entries = page.locator("#systems ul")
    expect(entries).to_be_hidden()
    page.locator("#systems summary").click()
    expect(entries).to_be_visible()
    page.locator("h1").click()
    expect(entries).to_be_hidden()


def test_the_list_works_from_the_keyboard(visit):
    page = visit(user_agent=WINDOWS)
    arrow = page.locator("#systems summary")
    arrow.focus()
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    expect(page.locator('#systems [data-system="windows"]')).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#systems ul")).to_be_hidden()
    expect(arrow).to_be_focused()
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.locator("#download")).to_be_focused()
    offers(page, "linux")


def test_without_scripts_everything_can_still_be_had(visit):
    page = visit(java_script_enabled=False, user_agent=LINUX)
    offers(page, "windows")
    expect(page.locator("#theme")).to_be_hidden()
    page.locator("#systems summary").click()
    for system, link in LINKS.items():
        entry = page.locator(f'#systems [data-system="{system}"]')
        expect(entry).to_be_visible()
        expect(entry).to_have_attribute("href", link["href"])


def is_dark(page):
    ink = page.evaluate("getComputedStyle(document.body).color")
    return int(re.search(r"\d+", ink)[0]) > 128


def choose_theme(page, name):
    page.get_by_role("radio", name=name).check()


@pytest.mark.parametrize("system", ["light", "dark"])
def test_auto_follows_the_system_also_while_the_page_is_open(visit, system):
    page = visit(color_scheme=system)
    expect(page.get_by_role("radio", name="Auto")).to_be_checked()
    assert is_dark(page) == (system == "dark")
    page.emulate_media(color_scheme="light" if system == "dark" else "dark")
    assert is_dark(page) == (system != "dark")


@pytest.mark.parametrize("system", ["light", "dark"])
@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_a_chosen_theme_wins_and_is_kept_until_auto_is_back(visit, system, theme):
    page = visit(color_scheme=system)
    choose_theme(page, theme)
    assert is_dark(page) == (theme == "Dark")
    page.reload()
    expect(page.get_by_role("radio", name=theme)).to_be_checked()
    assert is_dark(page) == (theme == "Dark")
    choose_theme(page, "Auto")
    assert is_dark(page) == (system == "dark")
    assert page.evaluate("localStorage.length") == 0
    page.reload()
    expect(page.get_by_role("radio", name="Auto")).to_be_checked()


def test_a_kept_theme_that_is_none_counts_as_auto(visit):
    page = visit(script="localStorage.setItem('theme', '\"]<b>')", color_scheme="dark")
    expect(page.get_by_role("radio", name="Auto")).to_be_checked()
    assert is_dark(page)


def test_a_browser_that_keeps_nothing_still_changes_the_theme(visit):
    refuse = """Object.defineProperty(window, "localStorage", {
        get() { throw new DOMException("refused", "SecurityError"); } })"""
    page = visit(script=refuse, color_scheme="light")
    choose_theme(page, "Dark")
    assert is_dark(page)


QUESTIONS = {
    "Windows warns me about the launcher. Is it safe?": "checksum matches",
    "Android warns me about unknown apps. Is it safe?": "Allow from this source",
    "How do I open the AppImage on Linux?": "run as a program",
    "Do I need to have the game already?": "the launcher installs it",
    "How much space does it need?": "12 GB on Android",
    "Can I get my old UID back?": "Bugfield Discord",
}


def test_each_question_opens_and_closes_by_itself(visit):
    page = visit()
    items = page.locator(".questions details")
    expect(items.locator("summary")).to_have_text(list(QUESTIONS))
    for question, words in QUESTIONS.items():
        answer = items.filter(has_text=question).locator("p")
        expect(answer).to_be_hidden()
        page.get_by_text(question).click()
        expect(answer).to_be_visible()
        expect(answer).to_contain_text(words)
        expect(page.locator(".questions p:visible")).to_have_count(1)
        page.get_by_text(question).click()
        expect(answer).to_be_hidden()


def test_github_is_the_organizations_page(visit):
    link = visit().get_by_role("link", name="View on GitHub")
    expect(link).to_have_attribute("href", GITHUB)


def test_a_wrong_address_leads_home(visit, site):
    page = visit("/nothing/here")
    expect(page.locator("h1")).to_have_text("Page not found")
    page.get_by_role("link", name="Go to the home page").click()
    expect(page).to_have_url(f"{site}/")


def box(page, selector):
    return page.locator(selector).bounding_box()


def test_wide_the_picture_is_right_of_the_button_and_the_questions_below(visit):
    page = visit(viewport={"width": 1280, "height": 800})
    button, picture = box(page, "#download"), box(page, ".hero img")
    assert button["x"] + button["width"] < picture["x"]
    assert picture["y"] < button["y"] < picture["y"] + picture["height"]
    assert box(page, ".questions")["y"] > picture["y"] + picture["height"]
    logo, theme, github = (box(page, s)["x"] for s in (".logo", "#theme", ".github"))
    assert logo < 640 < theme < github


@pytest.mark.parametrize("width", [360, 390, 1280])
def test_the_top_is_one_line(visit, width):
    page = visit(viewport={"width": width, "height": 800})
    middles = [
        b["y"] + b["height"] / 2 for b in (box(page, s) for s in (".logo", "#theme", ".github"))
    ]
    assert max(middles) - min(middles) < 8


@pytest.mark.parametrize("width", [320, 390, 768, 927, 1280, 2560])
def test_nothing_is_cut_off_at_any_width(visit, width):
    page = visit(viewport={"width": width, "height": 800}, user_agent=WINDOWS)
    page.locator("#systems summary").click()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    for selector in ["#download", "#systems ul", "#checksum", ".github", "#theme", ".hero img"]:
        where = box(page, selector)
        assert where["x"] >= 0 and where["x"] + where["width"] <= width, selector


def test_the_list_lies_over_what_is_under_it(visit):
    page = visit(viewport={"width": 390, "height": 900})
    page.locator("#systems summary").click()
    for entry in page.locator("#systems li a").all():
        where = entry.bounding_box()
        point = [where["x"] + where["width"] / 2, where["y"] + where["height"] / 2]
        assert entry.evaluate("(a, [x, y]) => a.contains(document.elementFromPoint(x, y))", point)


def test_the_fonts_and_pictures_arrive(visit):
    page = visit()
    page.evaluate("document.fonts.ready")
    loaded = page.evaluate(
        "[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replaceAll('\"', ''))"
    )
    assert sorted(loaded) == ["Montserrat", "Noto Sans"]
    assert page.evaluate("[...document.images].every(i => i.complete && i.naturalWidth > 0)")


CONTRAST = """() => {
  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgba = (colour) => {
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = colour;
    canvas.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = (top, under) => under.map((u, i) => top[i] * top[3] + u * (1 - top[3]));
  const light = (colour) => {
    const [r, g, b] = colour.map((c) => (c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  const found = [];
  for (const element of document.querySelectorAll("body *")) {
    const words = [...element.childNodes].some((n) => n.nodeType === 3 && n.data.trim());
    if (!words || element.closest(".unseen") || !element.checkVisibility()) continue;
    const layers = [];
    for (let e = element; e; e = e.parentElement) {
      layers.unshift(rgba(getComputedStyle(e).backgroundColor));
    }
    const style = getComputedStyle(element);
    const size = parseFloat(style.fontSize);
    const large = size >= 24 || (size >= 18.66 && style.fontWeight >= 700);
    const behind = layers.reduce((under, top) => over(top, under), [255, 255, 255]);
    const text = over(rgba(style.color), behind);
    found.push([element.textContent.trim().slice(0, 30), ratio(light(text), light(behind)), large]);
  }
  return found;
}"""


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_text_is_easy_to_read(visit, theme):
    page = visit(color_scheme=theme)
    page.locator("#systems summary").click()
    for question in QUESTIONS:
        page.get_by_text(question).click()
    page.locator("#systems summary").click()
    found = page.evaluate(CONTRAST)
    assert len(found) >= 20
    weak = [
        (text, round(ratio, 2)) for text, ratio, large in found if ratio < (3 if large else 4.5)
    ]
    assert weak == []


def turned(page):
    """How far the picture is turned around its upright and its level axis, once it rests."""
    style = "getComputedStyle(document.querySelector('.picture img')).transform"
    page.evaluate("""async () => {
        for (let i = 0; i < 2; i++) await new Promise(requestAnimationFrame);
        await Promise.allSettled(document.getAnimations().map((a) => a.finished));
    }""")
    found = re.search(r"matrix3d\((.*)\)", page.evaluate(style))
    if not found:
        return 0, 0
    matrix = [float(n) for n in found[1].split(",")]
    return round(matrix[8], 3), round(matrix[9], 3)


def hover(page, across, down):
    where = box(page, ".picture")
    page.mouse.move(where["x"] + where["width"] * across, where["y"] + where["height"] * down)


def test_the_picture_turns_to_the_mouse_and_back(visit):
    page = visit(viewport={"width": 1280, "height": 800})
    assert turned(page) == (0, 0)
    for across, down in [(0.05, 0.05), (0.95, 0.05), (0.05, 0.95), (0.95, 0.95)]:
        hover(page, across, down)
        right, low = turned(page)
        assert (right > 0.05) == (across > 0.5) and (low > 0.05) == (down > 0.5)
        assert 0.05 < abs(right) < 0.09 and 0.05 < abs(low) < 0.09, "a little"
    page.mouse.move(5, 5)
    assert turned(page) == (0, 0)


def test_the_picture_stays_still_for_less_motion(visit):
    page = visit(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    hover(page, 0.9, 0.9)
    assert turned(page) == (0, 0)
    page.emulate_media(reduced_motion="no-preference")
    hover(page, 0.8, 0.8)
    assert turned(page) != (0, 0)


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_accessibility_checker_finds_nothing(visit, theme, width):
    page = visit(color_scheme=theme, viewport={"width": width, "height": 900})
    for state in ["closed", "open"]:
        if state == "open":
            for question in QUESTIONS:
                page.get_by_text(question).click()
            page.locator("#systems summary").click()
        found = Axe().run(page).response
        assert len(found["passes"]) > 20
        assert [(v["id"], v["nodes"][0]["target"]) for v in found["violations"]] == [], state


def test_the_accessibility_checker_finds_nothing_on_the_lost_page(visit):
    assert Axe().run(visit("/nothing")).response["violations"] == []


def test_everything_is_reached_by_the_keyboard_in_order(visit):
    page = visit(user_agent=WINDOWS)
    stops = [".logo", "#theme [value=auto]", ".github", "#download", "#systems summary"]
    stops += [f".questions details:nth-of-type({n + 1}) summary" for n in range(len(QUESTIONS))]
    for stop in stops:
        page.keyboard.press("Tab")
        expect(page.locator(stop)).to_be_focused()
        outlined = page.locator("#theme label:has(:focus)" if "#theme" in stop else stop)
        expect(outlined).to_have_css("outline-style", "solid")


def test_high_contrast_still_shows_the_logo_and_the_chosen_theme(visit, browser):
    if browser.browser_type.name != "chromium":
        pytest.skip("only Chromium can be told to use forced colours")
    page = visit(forced_colors="active")
    chosen = "getComputedStyle(document.querySelector('#theme label:has(:checked)')).outlineStyle"
    logo = "getComputedStyle(document.querySelector('.logo'), '::before').backgroundColor"
    ground = "getComputedStyle(document.body).backgroundColor"
    assert page.evaluate(chosen) == "solid"
    assert page.evaluate(logo) != page.evaluate(ground)
