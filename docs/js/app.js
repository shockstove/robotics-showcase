(function () {
  const galleryRoot = document.getElementById("gallery-root");
  const filterTabs = document.getElementById("filter-tabs");
  const searchInput = document.getElementById("search-input");

  let catalog = { categories: [], videos: [] };
  let activeCategory = "all";
  let searchQuery = "";
  let videoObserver = null;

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

      renderTabs();
      renderGallery();
      bindEvents();
    } catch (err) {
      galleryRoot.innerHTML = `<div class="empty-state">Unable to load showcase data (${err.message}).</div>`;
    }
  }

  function renderTabs() {
    const allCount = catalog.videos.length;
    let html = `<button class="filter-tab active" data-category="all" role="tab" aria-selected="true">All<span class="tab-count">${allCount}</span></button>`;
    for (const cat of catalog.categories) {
      const count = catalog.videos.filter((v) => v.category === cat.id).length;
      if (count === 0) continue;
      html += `<button class="filter-tab" data-category="${cat.id}" role="tab" aria-selected="false">${escapeHtml(cat.shortTitle || cat.title)}<span class="tab-count">${count}</span></button>`;
    }
    filterTabs.innerHTML = html;
  }

  function matchesFilter(video) {
    if (activeCategory !== "all" && video.category !== activeCategory) {
      return false;
    }
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return `${video.title} ${video.description} ${video.speedBadge || ""}`
      .toLowerCase()
      .includes(q);
  }

  function renderGallery() {
    const filtered = catalog.videos.filter(matchesFilter);
    if (filtered.length === 0) {
      galleryRoot.innerHTML = `<div class="empty-state">No matching demonstrations.</div>`;
      return;
    }

    galleryRoot.innerHTML = catalog.categories
      .map((cat) => {
        const items = filtered.filter((v) => v.category === cat.id);
        if (items.length === 0) return "";
        // Use 3-column grid for sections with 3 or 6 items (like PCGA), 2-column for 2 or 4 items so every block forms a neat filled rectangle!
        const matrixClass = items.length % 3 === 0 ? "video-matrix cols-3" : "video-matrix";
        return `
          <section class="category-block" data-section="${cat.id}">
            <div class="block-header">
              <h2>${escapeHtml(cat.title)}</h2>
              <p class="block-desc">${escapeHtml(cat.description)}</p>
            </div>
            <div class="${matrixClass}">
              ${items.map(renderVideoItem).join("")}
            </div>
          </section>
        `;
      })
      .join("");

    attachVideoLifecycle();
  }

  function renderVideoItem(v) {
    const pipHtml = v.secondarySrc
      ? `<video class="pip-video" data-src="${v.secondarySrc}" poster="${v.secondaryPoster || ""}" muted loop playsinline webkit-playsinline preload="none"></video>`
      : "";
    const speedHtml = v.speedBadge
      ? `<span class="item-speed">${escapeHtml(v.speedBadge)}</span>`
      : "";

    return `
      <div class="video-item" data-id="${v.id}">
        <div class="video-frame">
          <video
            class="main-video"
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
        </div>
        <div class="item-caption">
          <div class="caption-top">
            <h3 class="item-title">${escapeHtml(v.title)}</h3>
            ${speedHtml}
          </div>
          <p class="item-sub">${escapeHtml(v.description)}</p>
        </div>
      </div>
    `;
  }

  function startVideo(vid) {
    if (!vid) return;
    if (!vid.getAttribute("src")) {
      vid.setAttribute("src", vid.getAttribute("data-src"));
    }
    vid.muted = true;
    vid.defaultMuted = true;
    const p = vid.play();
    if (p && typeof p.catch === "function") {
      p.catch(() => {});
    }
  }

  function attachVideoLifecycle() {
    if (videoObserver) {
      videoObserver.disconnect();
      videoObserver = null;
    }

    const items = Array.from(galleryRoot.querySelectorAll(".video-item"));

    if ("IntersectionObserver" in window) {
      videoObserver = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            const el = entry.target;
            const mainVid = el.querySelector("video.main-video");
            const pipVid = el.querySelector("video.pip-video");
            if (!mainVid) return;

            if (entry.isIntersecting) {
              startVideo(mainVid);
              if (pipVid) startVideo(pipVid);
            } else if (mainVid.getAttribute("src")) {
              mainVid.pause();
              if (pipVid) pipVid.pause();
            }
          });
        },
        {
          rootMargin: "650px 0px 650px 0px",
          threshold: 0.01,
        }
      );
    }

    items.forEach((el, idx) => {
      const mainVid = el.querySelector("video.main-video");
      const pipVid = el.querySelector("video.pip-video");
      const frame = el.querySelector(".video-frame");

      // Show native scrubbable progress bar & playback controls strictly on hover/touch
      frame.addEventListener("mouseenter", () => {
        mainVid.setAttribute("controls", "controls");
      });
      frame.addEventListener("mouseleave", () => {
        mainVid.removeAttribute("controls");
      });
      frame.addEventListener("touchstart", () => {
        mainVid.setAttribute("controls", "controls");
      }, { passive: true });

      // Keep optional PiP secondary camera synchronized when user scrubs or pauses main video
      if (pipVid) {
        mainVid.addEventListener("play", () => pipVid.play().catch(() => {}));
        mainVid.addEventListener("pause", () => pipVid.pause());
        mainVid.addEventListener("ratechange", () => {
          pipVid.playbackRate = mainVid.playbackRate;
        });
        mainVid.addEventListener("seeking", () => {
          if (Math.abs(pipVid.currentTime - mainVid.currentTime) > 0.08) {
            pipVid.currentTime = mainVid.currentTime;
          }
        });
      }

      if (idx < 6 || !videoObserver) {
        startVideo(mainVid);
        if (pipVid) startVideo(pipVid);
      }
      if (videoObserver) {
        videoObserver.observe(el);
      }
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
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  init();
})();
