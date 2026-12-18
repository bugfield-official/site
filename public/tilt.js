// Turns the launcher's picture a little towards the mouse, unless the visitor asked for less motion.
(() => {
  const DEGREES = 9;
  const picture = document.querySelector(".picture");
  const lessMotion = matchMedia("(prefers-reduced-motion: reduce)");

  const turn = (x, y) => {
    picture.style.setProperty("--x", `${-y * DEGREES}deg`);
    picture.style.setProperty("--y", `${x * DEGREES}deg`);
  };

  picture.addEventListener("pointermove", (event) => {
    if (event.pointerType !== "mouse" || lessMotion.matches) return;
    const { left, top, width, height } = picture.getBoundingClientRect();
    turn((event.clientX - left) / width - 0.5, (event.clientY - top) / height - 0.5);
  });
  picture.addEventListener("pointerleave", () => turn(0, 0));
})();
