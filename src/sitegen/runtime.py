from __future__ import annotations


def build_app_js() -> str:
    return """
(() => {
  const root = document.getElementById("slides-root");
  if (!root) return;

  const slides = Array.from(document.querySelectorAll(".slide"));
  const progressFill = document.getElementById("progress-fill");
  const notesDelayMs = Number(root.dataset.notesDelayMs || 320);
  const transitionMs = Number(root.dataset.transitionMs || 700);
  const total = slides.length;

  let activeIndex = 0;
  let wheelLocked = false;
  let touchStartY = 0;
  const noteTimers = new Map();

  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

  const clearNoteTimers = () => {
    noteTimers.forEach((timerId) => window.clearTimeout(timerId));
    noteTimers.clear();
  };

  const updateProgress = () => {
    if (!progressFill) return;
    if (total <= 1) {
      progressFill.style.height = "100%";
      return;
    }
    const ratio = (activeIndex / (total - 1)) * 100;
    progressFill.style.height = `${ratio}%`;
  };

  const activateSlide = (index) => {
    activeIndex = clamp(index, 0, total - 1);
    clearNoteTimers();

    slides.forEach((slide, idx) => {
      slide.classList.toggle("is-active", idx === activeIndex);
      slide.classList.remove("is-notes-visible");
    });

    const activeSlide = slides[activeIndex];
    if (activeSlide) {
      const timerId = window.setTimeout(() => {
        activeSlide.classList.add("is-notes-visible");
      }, notesDelayMs);
      noteTimers.set(activeSlide, timerId);
    }
    updateProgress();
  };

  const goToSlide = (nextIndex) => {
    const target = clamp(nextIndex, 0, total - 1);
    if (target === activeIndex) return;
    wheelLocked = true;
    slides[target].scrollIntoView({ behavior: "smooth", block: "start" });
    window.setTimeout(() => {
      activateSlide(target);
      wheelLocked = false;
    }, transitionMs);
  };

  root.addEventListener(
    "wheel",
    (event) => {
      if (wheelLocked) return;
      const delta = event.deltaY;
      if (Math.abs(delta) < 8) return;
      event.preventDefault();
      goToSlide(delta > 0 ? activeIndex + 1 : activeIndex - 1);
    },
    { passive: false }
  );

  root.addEventListener("touchstart", (event) => {
    touchStartY = event.touches[0]?.clientY || 0;
  });

  root.addEventListener("touchend", (event) => {
    const endY = event.changedTouches[0]?.clientY || 0;
    const delta = touchStartY - endY;
    if (Math.abs(delta) < 24 || wheelLocked) return;
    goToSlide(delta > 0 ? activeIndex + 1 : activeIndex - 1);
  });

  document.addEventListener("keydown", (event) => {
    if (wheelLocked) return;
    if (event.key === "ArrowDown" || event.key === "PageDown") {
      event.preventDefault();
      goToSlide(activeIndex + 1);
    } else if (event.key === "ArrowUp" || event.key === "PageUp") {
      event.preventDefault();
      goToSlide(activeIndex - 1);
    }
  });

  const observer = new IntersectionObserver(
    (entries) => {
      let bestEntry = null;
      for (const entry of entries) {
        if (!bestEntry || entry.intersectionRatio > bestEntry.intersectionRatio) {
          bestEntry = entry;
        }
      }
      if (!bestEntry || !bestEntry.isIntersecting) return;
      const idx = Number(bestEntry.target.dataset.slideIndex || 0);
      if (idx !== activeIndex) activateSlide(idx);
    },
    { root, threshold: [0.4, 0.6, 0.8] }
  );

  slides.forEach((slide) => observer.observe(slide));
  activateSlide(0);
})();
""".strip() + "\n"
