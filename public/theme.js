// Runs before the page is drawn, so the wrong theme never flashes.
(() => {
  const KEY = "theme";
  const root = document.documentElement;

  // A browser may refuse storage.
  const kept = () => {
    try {
      return localStorage.getItem(KEY);
    } catch {
      return null;
    }
  };
  const keep = (theme) => {
    try {
      if (theme === "auto") localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, theme);
    } catch {}
  };
  const show = (theme) => {
    if (theme === "auto") delete root.dataset.theme;
    else root.dataset.theme = theme;
  };

  const theme = ["light", "dark"].includes(kept()) ? kept() : "auto";
  show(theme);

  document.addEventListener("DOMContentLoaded", () => {
    const picker = document.querySelector("#theme");
    if (!picker) return;
    picker.querySelector(`[value="${theme}"]`).checked = true;
    picker.hidden = false;
    picker.addEventListener("change", (event) => {
      show(event.target.value);
      keep(event.target.value);
    });
  });
})();
