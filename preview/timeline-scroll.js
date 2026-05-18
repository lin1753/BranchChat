document.querySelectorAll(".js-wheel-scroll").forEach((viewport) => {
  viewport.addEventListener(
    "wheel",
    (e) => {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        viewport.scrollLeft += e.deltaY;
      }
    },
    { passive: false }
  );

  let isDown = false;
  let startX = 0;
  let startScrollLeft = 0;

  viewport.addEventListener("mousedown", (e) => {
    isDown = true;
    startX = e.pageX;
    startScrollLeft = viewport.scrollLeft;
    viewport.style.cursor = "grabbing";
  });

  window.addEventListener("mouseup", () => {
    isDown = false;
    viewport.style.cursor = "grab";
  });

  viewport.addEventListener("mouseleave", () => {
    isDown = false;
    viewport.style.cursor = "grab";
  });

  viewport.addEventListener("mousemove", (e) => {
    if (!isDown) return;
    const dx = e.pageX - startX;
    viewport.scrollLeft = startScrollLeft - dx;
  });
});

document.querySelectorAll(".js-branch-wheel-scroll").forEach((viewport) => {
  viewport.addEventListener(
    "wheel",
    (e) => {
      if (Math.abs(e.deltaY) >= Math.abs(e.deltaX)) {
        e.preventDefault();
        viewport.scrollTop += e.deltaY;
      }
    },
    { passive: false }
  );
});