// The timeline with videos on the front page. Nothing is loaded from YouTube until
// somebody starts a video.
(() => {
  const SECONDS_PER_VIDEO = 6;
  const timeline = document.querySelector(".video-timeline");
  const slides = [...timeline.querySelectorAll(".video-slide")];
  const labels = [...timeline.querySelectorAll(".video-labels a")];
  const previous = timeline.querySelector(".video-prev");
  const next = timeline.querySelector(".video-next");
  const axis = timeline.querySelector(".video-axis");
  let current;

  function show(index, behavior = "smooth") {
    // Removing the player stops the video.
    timeline.querySelector("iframe")?.remove();
    current = index;
    slides.forEach((slide, i) => { slide.hidden = i !== index; });
    labels.forEach((label, i) => {
      if (i === index) label.setAttribute("aria-current", "true");
      else label.removeAttribute("aria-current");
    });
    previous.disabled = index === 0;
    next.disabled = index === slides.length - 1;
    const label = labels[index];
    axis.scrollTo({
      left: label.offsetLeft - (axis.clientWidth - label.offsetWidth) / 2,
      behavior,
    });
  }

  previous.addEventListener("click", () => show(current - 1));
  next.addEventListener("click", () => show(current + 1));
  labels.forEach((label, i) => label.addEventListener("click", (event) => {
    event.preventDefault();
    show(i);
  }));

  slides.forEach((slide) => {
    const link = slide.querySelector(".video-play");
    link.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      const url = new URL(link.href);
      url.searchParams.set("autoplay", "1");
      const player = document.createElement("iframe");
      player.src = url;
      player.title = slide.querySelector(".video-title").textContent;
      player.allow = "autoplay; fullscreen; encrypted-media; picture-in-picture";
      // YouTube refuses to play without a referrer.
      player.referrerPolicy = "strict-origin-when-cross-origin";
      link.append(player);
    });
  });

  show(Math.floor(Math.random() * slides.length), "instant");

  // Move on automatically while the timeline is visible. Pause while the mouse or the
  // keyboard focus is on it, and stop for good after a click.
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let visible = false;
  let timer;

  function restart() {
    clearInterval(timer);
    const paused = !visible || document.hidden || timeline.matches(":hover, :focus-within");
    if (!paused) {
      timer = setInterval(() => show((current + 1) % slides.length), SECONDS_PER_VIDEO * 1000);
    }
  }

  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    restart();
  }, { threshold: 0.3 });
  observer.observe(timeline);
  const events = ["mouseenter", "mouseleave", "focusin", "focusout"];
  // The focus has moved only after the event.
  const update = () => setTimeout(restart);
  events.forEach((name) => timeline.addEventListener(name, update));
  document.addEventListener("visibilitychange", restart);
  timeline.addEventListener("click", () => {
    clearInterval(timer);
    observer.disconnect();
    events.forEach((name) => timeline.removeEventListener(name, update));
    document.removeEventListener("visibilitychange", restart);
  });
})();
