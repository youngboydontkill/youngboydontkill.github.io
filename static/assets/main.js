(function () {
  "use strict";

  // 1. Theme Toggle
  const root = document.documentElement;
  const themeBtn = document.getElementById("themeToggle");
  function syncThemeLabel() {
    if (!themeBtn) return;
    const isDark = root.getAttribute("data-theme") === "dark";
    themeBtn.textContent = isDark ? "☀️ 浅色" : "🌙 深色";
  }
  syncThemeLabel();
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("yx-garden-theme", next); } catch (e) {}
      syncThemeLabel();
    });
  }

  // 2. Research / Competition Category Filter
  const expBtns = document.querySelectorAll("[data-exp-filter]");
  const expCards = document.querySelectorAll("[data-exp-cat]");
  expBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      expBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const filter = btn.getAttribute("data-exp-filter");
      expCards.forEach((card) => {
        const cat = card.getAttribute("data-exp-cat");
        card.classList.toggle("hidden", filter !== "all" && cat !== filter);
      });
    });
  });

  // 3. Personal Hobbies Tabs (Photography / Music / Fitness)
  const hobbyBtns = document.querySelectorAll("[data-hobby-tab]");
  const hobbyPanels = document.querySelectorAll("[data-hobby-panel]");
  hobbyBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-hobby-tab");
      hobbyBtns.forEach((b) => b.classList.toggle("active", b === btn));
      hobbyPanels.forEach((p) => {
        p.classList.toggle("hidden", p.getAttribute("data-hobby-panel") !== target);
      });
    });
  });

  // 4. Photography Lightbox
  const lightbox = document.getElementById("lightbox");
  const lightboxStage = document.getElementById("lightboxStage");
  const lightboxCaption = document.getElementById("lightboxCaption");
  document.querySelectorAll(".photo-frame").forEach((frame) => {
    frame.addEventListener("click", () => {
      if (!lightbox || !lightboxStage) return;
      const imgSrc = frame.getAttribute("data-img");
      const caption = frame.getAttribute("data-caption") || "";
      if (imgSrc) {
        lightboxStage.innerHTML = `<img src="${imgSrc}" alt="${caption}">`;
      } else {
        const bg = frame.style.background;
        lightboxStage.innerHTML = `<div style="width:min(760px,86vw);height:min(460px,62vh);background:${bg};display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;padding:24px;text-align:center;">${caption}（将实拍照片放入 static/photos/ 并在 content/profile.json 填入路径即可展示原图）</div>`;
      }
      if (lightboxCaption) lightboxCaption.textContent = caption;
      lightbox.classList.remove("hidden");
    });
  });
  if (lightbox) {
    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox || e.target.id === "lightboxClose") {
        lightbox.classList.add("hidden");
      }
    });
  }

  // 5. KaTeX Rendering & Code Highlighting
  if (typeof window.katex !== "undefined") {
    document.querySelectorAll(".math-display[data-tex]").forEach((el) => {
      try {
        window.katex.render(el.getAttribute("data-tex"), el, { displayMode: true, throwOnError: false });
      } catch (e) {}
    });
    document.querySelectorAll(".math-inline[data-tex]").forEach((el) => {
      try {
        window.katex.render(el.getAttribute("data-tex"), el, { displayMode: false, throwOnError: false });
      } catch (e) {}
    });
  }
  if (typeof window.hljs !== "undefined") {
    document.querySelectorAll("pre code").forEach((el) => {
      try { window.hljs.highlightElement(el); } catch (e) {}
    });
  }

  // 6. Instant Search Modal (Ctrl+K / /)
  const searchModal = document.getElementById("searchModal");
  const searchBtn = document.getElementById("searchTrigger");
  const searchInput = document.getElementById("searchInput");
  const searchResults = document.getElementById("searchResults");
  const basePrefix = document.body.getAttribute("data-base") || "";
  let searchData = null;

  async function ensureIndex() {
    if (searchData) return searchData;
    try {
      const res = await fetch(basePrefix + "assets/search-index.json");
      searchData = await res.json();
    } catch {
      searchData = [];
    }
    return searchData;
  }

  function renderSearch(query) {
    if (!searchResults || !searchData) return;
    const q = (query || "").trim().toLowerCase();
    const list = q
      ? searchData.filter((it) => (it.title + " " + it.desc + " " + it.tags).toLowerCase().includes(q))
      : searchData;
    if (!list.length) {
      searchResults.innerHTML = `<div class="search-item"><strong>未找到匹配内容</strong><small>试试搜索 教育 / 科研 / 摄影 / 音乐 / 健身 / Robotics / Flow Matching</small></div>`;
      return;
    }
    searchResults.innerHTML = list
      .slice(0, 12)
      .map(
        (it) => `<a class="search-item" href="${basePrefix}${it.url}">
          <strong>${it.title}</strong>
          <small>${it.type} · ${it.desc}</small>
        </a>`
      )
      .join("");
  }

  async function openSearch() {
    if (!searchModal) return;
    await ensureIndex();
    searchModal.classList.remove("hidden");
    renderSearch(searchInput ? searchInput.value : "");
    if (searchInput) setTimeout(() => searchInput.focus(), 20);
  }

  if (searchBtn) searchBtn.addEventListener("click", openSearch);
  if (searchInput) searchInput.addEventListener("input", () => renderSearch(searchInput.value));
  if (searchModal) {
    searchModal.addEventListener("click", (e) => {
      if (e.target === searchModal) searchModal.classList.add("hidden");
    });
  }
  document.addEventListener("keydown", (e) => {
    if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") || (e.key === "/" && document.activeElement.tagName !== "INPUT")) {
      e.preventDefault();
      openSearch();
    } else if (e.key === "Escape") {
      if (searchModal) searchModal.classList.add("hidden");
      if (lightbox) lightbox.classList.add("hidden");
    }
  });
})();
