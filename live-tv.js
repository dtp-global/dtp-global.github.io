(() => {
  const DATA_URL = "data/live_tv.json";
  const SHARE_BASE_URL = "https://dtp-global.github.io/tv.html";
  const ROTATE_INTERVAL_MS = 45000; // 45s per item when multiple US streams exist

  // Safe US breaking news fallback pool (used only if snapshot has 1 item or fetch fails)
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
    const id = String(raw || "").replace(/^yt-/, "").replace(/[^a-zA-Z0-9_-]/g, "").trim();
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

    return items.length ? items : [...US_FALLBACK_ITEMS];
  }

  function getShareUrl(item) {
    const vid = cleanId(item?.video_id);
    return vid
      ? `${SHARE_BASE_URL}?v=${encodeURIComponent(vid)}&utm_source=tv_share&utm_medium=social`
      : SHARE_BASE_URL;
  }

  function renderPlayer(item, { lockFromQuery = false } = {}) {
    if (!item) return;
    const vid = cleanId(item.video_id) || "tMeW9wRYUiI";
    const titleEl = document.getElementById("dtpTvTitle");
    const frameEl = document.getElementById("dtpTvFrame");
    const shareBtn = document.getElementById("dtpTvShareBtn");

    if (titleEl) titleEl.textContent = item.title || "US Breaking Live";

    if (frameEl) {
      const muteParam = isMuted ? 1 : 0;
      frameEl.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(
        vid
      )}?autoplay=1&mute=${muteParam}&playsinline=1&rel=0`;
    }

    if (shareBtn) {
      shareBtn.dataset.shareUrl = getShareUrl(item);
      shareBtn.dataset.shareTitle = item.title || "US Breaking Live";
    }

    // Only pin on initial shared-link visit; allow manual/timer rotation afterward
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
    const muteBtn = document.getElementById("dtpTvMuteBtn");
    const expandBtn = document.getElementById("dtpTvExpandBtn");
    const nextBtn = document.getElementById("dtpTvNextBtn");
    const shareBtn = document.getElementById("dtpTvShareBtn");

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
        const box = document.getElementById("dtpTvBox");
        if (box) box.classList.toggle("is-expanded", isExpanded);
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
      // Start rotating after one interval so visitors aren't stuck forever on a shared link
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
