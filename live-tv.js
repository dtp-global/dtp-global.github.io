(() => {
  const DATA_URL = "data/live_tv.json";
  const SHARE_BASE_URL = "https://dtp-global.github.io/tv.html";
  const ROTATE_INTERVAL_MS = 45000;

  const US_FALLBACK_ITEMS = [
    {
      video_id: "tMeW9wRYUiI",
      title: "ABC News · US Breaking Live",
      channel: "ABC News",
    },
    {
      video_id: "D4WODdR5VsM",
      title: "DTP Global · US Live Desk",
      channel: "DTP Global",
    },
  ];

  let playlist = [...US_FALLBACK_ITEMS];
  let currentIndex = 0;
  let timerId = null;
  let isMuted = true;
  let isExpanded = false;

  function cleanId(raw) {
    const id = String(raw || "")
      .replace(/^yt-/, "")
      .replace(/[^a-zA-Z0-9_-]/g, "")
      .trim();
    return id.length >= 6 ? id : "";
  }

  function normalizeItems(payload) {
    const rawList = Array.isArray(payload?.items)
      ? payload.items
      : Array.isArray(payload?.streams)
      ? payload.streams
      : [];

    const items = rawList
      .map((entry) => {
        const vid = cleanId(entry?.video_id || entry?.youtube_id || entry?.id);
        if (!vid) return null;
        return {
          video_id: vid,
          title: String(entry?.title || entry?.channel || "US Breaking Live").trim(),
          channel: String(entry?.channel || "US Breaking TV").trim(),
        };
      })
      .filter(Boolean);

    const primaryId = cleanId(payload?.video_id || payload?.youtube_id || payload?.id);
    if (primaryId && !items.some((x) => x.video_id === primaryId)) {
      items.unshift({
        video_id: primaryId,
        title: String(payload?.title || payload?.channel || "US Breaking Live").trim(),
        channel: String(payload?.channel || "ABC News").trim(),
      });
    }

    // Ensure rotation always has >= 2 distinct US items even if snapshot is single-item
    for (const fb of US_FALLBACK_ITEMS) {
      if (items.length >= 2) break;
      if (!items.some((x) => x.video_id === fb.video_id)) {
        items.push({ ...fb });
      }
    }

    return items.length ? items : [...US_FALLBACK_ITEMS];
  }

  function getShareUrl(item) {
    const vid = cleanId(item?.video_id);
    return vid
      ? `${SHARE_BASE_URL}?v=${encodeURIComponent(vid)}&utm_source=tv_share&utm_medium=social`
      : SHARE_BASE_URL;
  }

  function findPlayerNodes() {
    const frameEl =
      document.getElementById("dtpTvFrame") ||
      document.querySelector('iframe[src*="youtube-nocookie.com/embed/"], iframe[src*="youtube.com/embed/"]');

    const titleEl =
      document.getElementById("dtpTvTitle") ||
      frameEl?.closest("section, div, article")?.querySelector("[data-tv-title], .tv-title, h2, h3") ||
      null;

    const shareBtn =
      document.getElementById("dtpTvShareBtn") ||
      document.querySelector("[data-tv-share]") ||
      null;

    const muteBtn = document.getElementById("dtpTvMuteBtn") || null;
    const expandBtn = document.getElementById("dtpTvExpandBtn") || null;
    const nextBtn = document.getElementById("dtpTvNextBtn") || null;
    const boxEl =
      document.getElementById("dtpTvBox") ||
      frameEl?.closest("section, div, article") ||
      null;

    return { frameEl, titleEl, shareBtn, muteBtn, expandBtn, nextBtn, boxEl };
  }

  function renderPlayer(item, { lockFromQuery = false } = {}) {
    if (!item) return;
    const vid = cleanId(item.video_id) || "tMeW9wRYUiI";
    const { frameEl, titleEl, shareBtn } = findPlayerNodes();

    if (titleEl) titleEl.textContent = item.title || "US Breaking Live";

    if (frameEl) {
      const muteParam = isMuted ? 1 : 0;
      const nextSrc = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(
        vid
      )}?autoplay=1&mute=${muteParam}&playsinline=1&rel=0`;
      if (frameEl.src !== nextSrc) {
        frameEl.src = nextSrc;
      }
    }

    if (shareBtn) {
      shareBtn.dataset.shareUrl = getShareUrl(item);
      shareBtn.dataset.shareTitle = item.title || "US Breaking Live";
    }

    if (!lockFromQuery) {
      scheduleRotation();
    }
  }

  function rotateNext(manual = false) {
    if (playlist.length <= 1) return;
    currentIndex = (currentIndex + 1) % playlist.length;
    renderPlayer(playlist[currentIndex], { lockFromQuery: false });
    if (manual) scheduleRotation();
  }

  function scheduleRotation() {
    clearInterval(timerId);
    if (playlist.length <= 1) return;
    timerId = setInterval(() => {
      if (!document.hidden) rotateNext(false);
    }, ROTATE_INTERVAL_MS);
  }

  function wireControls() {
    const { muteBtn, expandBtn, nextBtn, shareBtn, boxEl } = findPlayerNodes();

    if (muteBtn) {
      muteBtn.onclick = () => {
        isMuted = !isMuted;
        muteBtn.textContent = isMuted ? "Muted" : "Unmuted";
        renderPlayer(playlist[currentIndex], { lockFromQuery: true });
      };
    }

    if (expandBtn) {
      expandBtn.onclick = () => {
        isExpanded = !isExpanded;
        if (boxEl) boxEl.classList.toggle("is-expanded", isExpanded);
        expandBtn.textContent = isExpanded ? "Collapse" : "Expand";
      };
    }

    if (nextBtn) {
      nextBtn.onclick = () => rotateNext(true);
    }

    if (shareBtn) {
      shareBtn.onclick = async () => {
        const url = shareBtn.dataset.shareUrl || SHARE_BASE_URL;
        const title = shareBtn.dataset.shareTitle || "US Breaking Live";
        if (typeof window.gtag === "function") {
          window.gtag("event", "tv_share_click", {
            event_category: "us_live_tv",
            event_label: title,
          });
        }
        try {
          if (navigator.share) {
            await navigator.share({ title, url });
            return;
          }
        } catch (e) {
          if (e && e.name === "AbortError") return;
        }
        try {
          await navigator.clipboard.writeText(url);
          shareBtn.textContent = "Copied!";
          setTimeout(() => (shareBtn.textContent = "Share"), 1600);
        } catch (_) {
          window.prompt("Copy TV share link:", url);
        }
      };
    }

    window.dtpTvRotateNext = () => rotateNext(true);
  }

  async function init() {
    wireControls();

    try {
      const res = await fetch(`${DATA_URL}?t=${Date.now()}`, { cache: "no-store" });
      if (res.ok) {
        const json = await res.json();
        playlist = normalizeItems(json);
      }
    } catch (_) {
      playlist = [...US_FALLBACK_ITEMS];
    }

    const params = new URLSearchParams(window.location.search);
    const queryVid = cleanId(params.get("tv"));
    if (queryVid) {
      const idx = playlist.findIndex((item) => item.video_id === queryVid);
      if (idx >= 0) {
        currentIndex = idx;
      } else {
        playlist.unshift({
          video_id: queryVid,
          title: "US Breaking Live",
          channel: "DTP Global",
        });
        currentIndex = 0;
      }
      renderPlayer(playlist[currentIndex], { lockFromQuery: true });
      scheduleRotation();
      return;
    }

    currentIndex = 0;
    renderPlayer(playlist[0], { lockFromQuery: false });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
