(function () {
  const galleryRoot = document.getElementById("gallery-root");
  const filterTabs = document.getElementById("filter-tabs");
  const searchInput = document.getElementById("search-input");
  const statDemos = document.getElementById("stat-demos");
  const statCategories = document.getElementById("stat-categories");

  // Modal elements
  const modal = document.getElementById("video-modal");
  const modalClose = document.getElementById("modal-close");
  const modalTitle = document.getElementById("modal-title");
  const modalCategory = document.getElementById("modal-category");
  const modalDesc = document.getElementById("modal-description");
  const modalPromptBox = document.getElementById("modal-prompt-box");
  const modalPromptText = document.getElementById("modal-prompt-text");
  const modalTags = document.getElementById("modal-tags");
  const modalStage = document.getElementById("modal-stage");
  const primaryVideo = document.getElementById("modal-video-primary");
  const secondaryVideo = document.getElementById("modal-video-secondary");
  const primaryPaneLabel = document.getElementById("primary-pane-label");
  const secondaryPane = document.getElementById("secondary-pane");
  const secondaryPaneLabel = document.getElementById("secondary-pane-label");
  const speedButtons = Array.from(document.querySelectorAll(".speed-btn"));

  let catalog = { categories: [], videos: [] };
  let activeCategory = "all";
  let searchQuery = "";
  let currentPlaybackRate = 1;
  let videoObserver = null;

  function formatDuration(sec) {
    if (!sec || isNaN(sec)) return "";
    const s = Math.round(sec);
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${m}:${rem < 10 ? "0" : ""}${rem}`;
  }

  async function init() {
    try {
      const res = await fetch("./data/videos.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      catalog = await res.json();

      if (catalog.siteTitle) {
        document.getElementById("site-title").textContent = catalog.siteTitle;
        document.title = catalog.siteTitle;
      }
      if (catalog.siteSubtitle) {
        document.getElementById("site-subtitle").innerHTML = catalog.siteSubtitle;
      }

      statDemos.textContent = catalog.videos.length;
      statCategories.textContent = catalog.categories.length;

      renderTabs();
      renderGallery();
      bindEvents();
    } catch (err) {
      galleryRoot.innerHTML = `<div class="empty-state">Unable to load showcase data (${err.message}).</div>`;
    }
  }

  function renderTabs() {
    const allCount = catalog.videos.length;
    let html = `<button class="filter-tab active" data-category="all" role="tab" aria-selected="true">All Demos<span class="tab-count">${allCount}</span></button>`;
    for (const cat of catalog.categories) {
      const count = catalog.videos.filter((v) => v.category === cat.id).length;
      if (count === 0) continue;
      html += `<button class="filter-tab" data-category="${cat.id}" role="tab" aria-selected="false">${cat.shortTitle || cat.title}<span class="tab-count">${count}</span></button>`;
    }
    filterTabs.innerHTML = html;
  }

  function matchesFilter(video) {
    if (activeCategory !== "all" && video.category !== activeCategory) {
      return false;
    }
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    const hay = [
      video.title,
      video.description,
      video.embodiment,
      video.paradigm,
      video.prompt || "",
      ...(video.tags || []),
    ]
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  }

  function renderGallery() {
    const filtered = catalog.videos.filter(matchesFilter);
    if (filtered.length === 0) {
      galleryRoot.innerHTML = `<div class="empty-state">No demonstrations match your current filter.</div>`;
      return;
    }

    const sectionsHtml = catalog.categories
      .map((cat) => {
        const items = filtered.filter((v) => v.category === cat.id);
        if (items.length === 0) return "";
        const cardsHtml = items.map((v) => renderCard(v)).join("");
        return `
          <section class="category-section" data-section="${cat.id}">
            <div class="section-header">
              <div class="section-title-wrap">
                <h2>${cat.title}</h2>
                <p class="section-desc">${cat.description}</p>
              </div>
              <span class="section-count-badge">${items.length} ${items.length === 1 ? "Demo" : "Demos"}</span>
            </div>
            <div class="video-grid">
              ${cardsHtml}
            </div>
          </section>
        `;
      })
      .join("");

    galleryRoot.innerHTML = sectionsHtml;
    attachCardInteractions();
  }

  function renderCard(v) {
    const durBadge = v.duration ? `<span class="badge-chip">${formatDuration(v.duration)}</span>` : "";
    const leftBadges = [];
    if (v.speedBadge) {
      leftBadges.push(`<span class="badge-chip accent-chip">${v.speedBadge}</span>`);
    }
    if (v.secondarySrc) {
      leftBadges.push(`<span class="badge-chip accent-chip">Dual-Cam Sync</span>`);
    }

    const promptHtml = v.prompt
      ? `<div class="card-prompt" title="${escapeAttr(v.prompt)}">&ldquo;${escapeHtml(v.prompt)}&rdquo;</div>`
      : "";

    const pipHtml = v.secondarySrc
      ? `<video class="card-pip-video" data-src="${v.secondarySrc}" poster="${v.secondaryPoster || ""}" autoplay muted loop playsinline webkit-playsinline preload="none"></video>`
      : "";

    return `
      <article class="video-card" data-id="${v.id}" tabindex="0" role="button" aria-label="Expand ${escapeAttr(v.title)}">
        <div class="card-media">
          <video
            class="card-video"
            data-src="${v.src}"
            poster="${v.poster}"
            autoplay
            muted
            loop
            playsinline
            webkit-playsinline
            preload="none"
          ></video>
          ${pipHtml}
          <div class="media-badges-top">
            <div style="display:flex;gap:6px;">${leftBadges.join("")}</div>
            <div>${durBadge}</div>
          </div>
          <div class="expand-overlay" aria-hidden="true">
            <svg width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
              <path d="M10 2h4v4M6 14H2v-4M14 2L9.5 6.5M2 14l4.5-4.5"/>
            </svg>
            <span>${v.secondarySrc ? "Dual-View" : "Expand"}</span>
          </div>
        </div>
        <div class="card-body">
          <div class="card-meta-row">
            <span class="embodiment-tag">${escapeHtml(v.embodiment)}</span>
            <span class="paradigm-tag">${escapeHtml(v.paradigm)}</span>
          </div>
          <h3 class="card-title">${escapeHtml(v.title)}</h3>
          <p class="card-desc">${escapeHtml(v.description)}</p>
          ${promptHtml}
        </div>
      </article>
    `;
  }

  function startInlineVideo(vid, rate) {
    if (!vid) return;
    if (!vid.getAttribute("src")) {
      vid.setAttribute("src", vid.getAttribute("data-src"));
    }
    vid.muted = true;
    vid.defaultMuted = true;
    vid.playbackRate = rate || 1;
    const p = vid.play();
    if (p && typeof p.catch === "function") {
      p.catch(() => {});
    }
  }

  function attachCardInteractions() {
    if (videoObserver) {
      videoObserver.disconnect();
      videoObserver = null;
    }

    const cards = Array.from(galleryRoot.querySelectorAll(".video-card"));

    if ("IntersectionObserver" in window) {
      videoObserver = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            const card = entry.target;
            const vid = card.querySelector("video.card-video");
            const pip = card.querySelector("video.card-pip-video");
            if (!vid) return;
            const id = card.getAttribute("data-id");
            const item = catalog.videos.find((v) => v.id === id);
            const rate = item && item.defaultPlaybackRate ? item.defaultPlaybackRate : 1;

            if (entry.isIntersecting) {
              startInlineVideo(vid, rate);
              if (pip) startInlineVideo(pip, rate);
            } else if (vid.getAttribute("src")) {
              vid.pause();
              if (pip) pip.pause();
            }
          });
        },
        {
          // Pre-start playback 650px before entering the viewport so every visible video is already playing smoothly
          rootMargin: "650px 0px 650px 0px",
          threshold: 0.01,
        }
      );
    }

    cards.forEach((card, idx) => {
      const vid = card.querySelector("video.card-video");
      const pip = card.querySelector("video.card-pip-video");
      const id = card.getAttribute("data-id");
      const item = catalog.videos.find((v) => v.id === id);
      const rate = item && item.defaultPlaybackRate ? item.defaultPlaybackRate : 1;

      // Immediately kick off the top cards on initial load without waiting a frame
      if (idx < 6 || !videoObserver) {
        startInlineVideo(vid, rate);
        if (pip) startInlineVideo(pip, rate);
      }
      if (videoObserver) {
        videoObserver.observe(card);
      }

      card.addEventListener("click", () => openModal(item));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openModal(item);
        }
      });
    });
  }

  function openModal(item) {
    if (!item) return;
    const cat = catalog.categories.find((c) => c.id === item.category);
    modalCategory.textContent = cat ? cat.title : item.category;
    modalTitle.textContent = item.title;
    modalDesc.textContent = item.description;

    if (item.prompt) {
      modalPromptBox.hidden = false;
      modalPromptText.textContent = item.prompt;
    } else {
      modalPromptBox.hidden = true;
    }

    const pills = [item.embodiment, item.paradigm, ...(item.tags || [])].filter(Boolean);
    modalTags.innerHTML = pills.map((t) => `<span class="modal-tag-pill">${escapeHtml(t)}</span>`).join("");

    // Configure primary & optional synchronized secondary camera view
    primaryVideo.src = item.src;
    primaryVideo.poster = item.poster || "";

    if (item.secondarySrc) {
      modalStage.classList.add("dual-view");
      secondaryPane.hidden = false;
      primaryPaneLabel.hidden = false;
      primaryPaneLabel.textContent = item.primaryLabel || "Third-Person Camera";
      secondaryPaneLabel.textContent = item.secondaryLabel || "Egocentric Head Camera";
      secondaryVideo.src = item.secondarySrc;
      secondaryVideo.poster = item.secondaryPoster || "";
    } else {
      modalStage.classList.remove("dual-view");
      secondaryPane.hidden = true;
      primaryPaneLabel.hidden = true;
      secondaryVideo.removeAttribute("src");
      secondaryVideo.load();
    }

    const initRate = item.defaultPlaybackRate || 1;
    setPlaybackRate(initRate);

    modal.hidden = false;
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";

    primaryVideo.play().catch(() => {});
    if (item.secondarySrc) {
      secondaryVideo.play().catch(() => {});
    }
  }

  function closeModal() {
    primaryVideo.pause();
    secondaryVideo.pause();
    primaryVideo.removeAttribute("src");
    secondaryVideo.removeAttribute("src");
    primaryVideo.load();
    secondaryVideo.load();
    modal.hidden = true;
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
  }

  function setPlaybackRate(rate) {
    currentPlaybackRate = rate;
    primaryVideo.playbackRate = rate;
    secondaryVideo.playbackRate = rate;
    speedButtons.forEach((btn) => {
      const r = parseFloat(btn.getAttribute("data-rate"));
      btn.classList.toggle("active", Math.abs(r - rate) < 0.01);
    });
  }

  function bindEvents() {
    filterTabs.addEventListener("click", (e) => {
      const btn = e.target.closest(".filter-tab");
      if (!btn) return;
      activeCategory = btn.getAttribute("data-category");
      filterTabs.querySelectorAll(".filter-tab").forEach((t) => {
        const active = t === btn;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", active ? "true" : "false");
      });
      renderGallery();
    });

    searchInput.addEventListener("input", (e) => {
      searchQuery = e.target.value.trim();
      renderGallery();
    });

    modalClose.addEventListener("click", closeModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !modal.hidden) closeModal();
    });

    speedButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        setPlaybackRate(parseFloat(btn.getAttribute("data-rate")));
      });
    });

    // Synchronize dual-camera playback
    primaryVideo.addEventListener("play", () => {
      if (!secondaryPane.hidden) {
        secondaryVideo.playbackRate = currentPlaybackRate;
        secondaryVideo.play().catch(() => {});
      }
    });
    primaryVideo.addEventListener("pause", () => {
      if (!secondaryPane.hidden) secondaryVideo.pause();
    });
    primaryVideo.addEventListener("seeking", () => {
      if (!secondaryPane.hidden && Math.abs(secondaryVideo.currentTime - primaryVideo.currentTime) > 0.08) {
        secondaryVideo.currentTime = primaryVideo.currentTime;
      }
    });
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, "&#39;");
  }

  init();
})();
