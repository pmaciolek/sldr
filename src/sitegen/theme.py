from __future__ import annotations


def build_styles_css() -> str:
    return """
:root {
  --bg: #ffffff;
  --surface: #f7f9fc;
  --text: #182230;
  --muted: #556277;
  --accent: #3a7afe;
  --border: #dfe7f3;
  --shadow: 0 20px 40px rgba(33, 50, 79, 0.08);
}

* {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  padding: 0;
  height: 100%;
  background: var(--bg);
  color: var(--text);
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

body {
  overflow: hidden;
}

.site-bg {
  position: fixed;
  inset: 0;
  background:
    radial-gradient(1000px 400px at 80% -30%, rgba(58, 122, 254, 0.07), transparent 60%),
    radial-gradient(600px 360px at 0% 100%, rgba(111, 137, 190, 0.08), transparent 65%);
  pointer-events: none;
}

#slides-root {
  height: 100vh;
  overflow-y: auto;
  scroll-snap-type: y mandatory;
  scroll-behavior: smooth;
}

.slide {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 4rem 1.2rem;
  scroll-snap-align: start;
  transform: scale(0.985);
  opacity: 0.86;
  transition: transform 700ms ease, opacity 700ms ease;
}

.slide.is-active {
  transform: scale(1);
  opacity: 1;
}

.slide-shell {
  width: min(1100px, 94vw);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 24px;
  box-shadow: var(--shadow);
  padding: clamp(1.2rem, 2vw, 2.2rem);
}

.slide-meta {
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 1rem;
}

.slide-content {
  line-height: 1.65;
  font-size: clamp(1.02rem, 1vw + 0.7rem, 1.25rem);
}

.slide-content h1,
.slide-content h2,
.slide-content h3 {
  line-height: 1.2;
  margin-top: 0;
  margin-bottom: 0.9rem;
}

.slide-content p {
  margin-top: 0.2rem;
  margin-bottom: 0.8rem;
}

.slide-assets {
  margin-top: 1rem;
  display: grid;
  gap: 0.8rem;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
}

.asset-card {
  margin: 0;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 14px;
  overflow: hidden;
}

.asset-card img {
  width: 100%;
  display: block;
  height: auto;
}

.slide-notes {
  margin-top: 1rem;
  border-top: 1px dashed var(--border);
  padding-top: 0.9rem;
  color: var(--muted);
  opacity: 0;
  transform: translateY(-10px);
  transition: opacity 500ms ease, transform 500ms ease;
}

.slide.is-notes-visible .slide-notes {
  opacity: 1;
  transform: translateY(0);
}

.layout-columns .slide-shell {
  display: grid;
  gap: 1.2rem;
  grid-template-columns: 1.2fr 1fr;
}

.layout-columns .slide-assets {
  margin-top: 0;
  align-content: start;
}

.layout-hero .slide-content h1,
.layout-hero .slide-content h2 {
  font-size: clamp(2rem, 3vw + 1rem, 3.6rem);
}

.progress {
  position: fixed;
  right: 1rem;
  top: 50%;
  transform: translateY(-50%);
  z-index: 30;
}

.progress-track {
  width: 6px;
  height: 160px;
  border-radius: 100px;
  background: rgba(58, 122, 254, 0.15);
  overflow: hidden;
}

#progress-fill {
  width: 100%;
  height: 0%;
  background: linear-gradient(180deg, #3a7afe, #4ecdc4);
  transition: height 300ms ease;
}

@media (max-width: 900px) {
  .layout-columns .slide-shell {
    display: block;
  }

  .progress {
    display: none;
  }
}
""".strip() + "\n"
