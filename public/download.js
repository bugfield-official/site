// Without this script, the button is for Windows and the list's links download.
(() => {
  const button = document.querySelector("#download");
  const checksum = document.querySelector("#checksum");
  const version = document.querySelector(".version");
  const systems = document.querySelector("#systems");
  const links = systems.querySelectorAll("[data-system]");

  const offer = (link) => {
    button.href = link.href;
    button.querySelector("span").textContent = link.querySelector("b").textContent;
    checksum.textContent = link.dataset.sha256;
    version.textContent = `Version ${link.dataset.version}`;
    for (const other of links) other.removeAttribute("aria-current");
    link.setAttribute("aria-current", "true");
  };
  // Android and ChromeOS name Linux too.
  const agent = navigator.userAgent;
  if (/Android/.test(agent)) {
    offer(systems.querySelector('[data-system="android"]'));
  } else if (/Linux/.test(agent) && !/CrOS/.test(agent)) {
    offer(systems.querySelector('[data-system="linux"]'));
  }

  for (const link of links) {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      offer(link);
      systems.open = false;
      button.focus();
    });
  }
  document.addEventListener("click", (event) => {
    if (!systems.contains(event.target)) systems.open = false;
  });
  systems.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !systems.open) return;
    systems.open = false;
    systems.querySelector("summary").focus();
  });
})();
