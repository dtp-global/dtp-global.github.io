(() => {
  const SUPABASE_URL = "https://pzaavnfswisvosgdfbgl.supabase.co";
  const SUPABASE_KEY = "sb_publishable_He61GsY9EO5I6Pf8D8pUZw_jgscYPNp";
  const SHARE_BASE_URL = "https://dtp-global.github.io/tv.html";
  const MAX_DISPLAY = 2;

  const MAJOR_KEYWORDS = [
    "chelsea",
    "manchester united",
    "man united",
    "man utd",
    "liverpool",
    "arsenal",
    "manchester city",
    "man city",
    "tottenham",
    "spurs",
    "newcastle",
    "aston villa",
    "real madrid",
    "barcelona",
    "atletico madrid",
    "bayern",
    "dortmund",
    "psg",
    "paris saint",
    "inter",
    "ac milan",
    "juventus",
    "napoli",
    "premier league",
    "epl",
    "champions league",
    "ucl",
    "europa league",
    "la liga",
    "serie a",
    "bundesliga",
    "fa cup",
    "carabao cup",
  ];

  const BLOCKED_WORDS = [
    "acl",
    "afc",
    "adivasi",
    "ngtc",
    "nashik",
    "lumbini",
    "cricket",
    "t10",
    "t20",
    "ipl",
    "bbl",
    "psl",
    "wicket",
    "kabaddi",
    "viettel",
    "persib",
    "karanjia",
    "ranchi",
    "ratu",
    "clicnscores",
    "live score",
    "[live score]",
    "scores 24/7",
    "stats & tables",
    "bekazzone",
    "u18",
    "u19",
    "u21",
    "women",
  ];

  let streamsList = [];
  let isHiddenByUser = false;
  let isModalOpen = false;
  let currentShareUrl = SHARE_BASE_URL;
  let currentShareTitle = "European Football TV";

  function isLandscape() {
    return window.innerWidth > window.innerHeight;
  }

  function applyOrientationLayout() {
    const modal = document.getElementById("dtpWatchLiveModal");
    if (!modal || !isModalOpen) return;

    const box = modal.querySelector("#dtpWatchBox");
    const header = modal.querySelector("#dtpWatchHeader");
    const footer = modal.querySelector("#dtpWatchFooter");
    const stage = modal.querySelector("#dtpWatchStage");
    if (!box || !stage) return;

    if (isLandscape()) {
      modal.style.padding = "0";
      modal.style.background = "#000000";
      box.style.width = "100vw";
      box.style.height = "100vh";
      box.style.maxWidth = "100vw";
      box.style.borderRadius = "0";
      box.style.border = "none";
      box.style.display = "flex";
      box.style.flexDirection = "column";
      if (header) header.style.display = "none";
      if (footer) footer.style.display = "none";
      stage.style.width = "100%";
      stage.style.height = "100%";
      stage.style.flex = "1";
      stage.style.aspectRatio = "auto";

      const target = box.requestFullscreen ? box : modal;
      if (!document.fullscreenElement && target.requestFullscreen) {
        target.requestFullscreen().catch(() => {});
      }
    } else {
      modal.style.padding = "10px";
      modal.style.background = "rgba(4,7,13,0.9)";
      box.style.width = "100%";
      box.style.height = "auto";
      box.style.maxWidth = "560px";
      box.style.borderRadius = "12px";
      box.style.border = "1px solid rgba(148,163,184,0.2)";
      box.style.display = "block";
      box.style.flexDirection = "";
      if (header) header.style.display = "flex";
      if (footer) footer.style.display = "flex";
      stage.style.width = "100%";
      stage.style.height = "auto";
      stage.style.flex = "";
      stage.style.aspectRatio = "16 / 9";

      if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
      }
    }
  }

  function getTvShareUrl(ytId) {
    return ytId ? `${SHARE_BASE_URL}?v=${encodeURIComponent(ytId)}` : SHARE_BASE_URL;
  }

  async function shareCurrentStream(btn) {
    const url = currentShareUrl || SHARE_BASE_URL;
    const title = currentShareTitle || "European Football TV";

    if (typeof window.gtag === "function") {
      window.gtag("event", "tv_share_click", {
        event_category: "live_tv",
        event_label: title,
      });
    }

    try {
      if (navigator.share) {
        await navigator.share({ title, url });
        return;
      }
    } catch (err) {
      if (err && err.name === "AbortError") return;
    }

    try {
      await navigator.clipboard.writeText(url);
      if (btn) {
        const prev = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => {
          btn.textContent = prev || "📤 Share";
        }, 1800);
      }
    } catch (_) {
      window.prompt("Copy TV share link:", url);
    }
  }

  function ensurePlayerModal() {
    let modal = document.getElementById("dtpWatchLiveModal");
    if (modal) return modal;

    modal = document.createElement("div");
    modal.id = "dtpWatchLiveModal";
    modal.style.cssText = [
      "position:fixed",
      "inset:0",
      "z-index:10000",
      "display:none",
      "align-items:center",
      "justify-content:center",
      "background:rgba(4,7,13,0.9)",
      "backdrop-filter:blur(4px)",
      "padding:10px",
    ].join(";");

    modal.innerHTML = `
      <div id="dtpWatchBox" style="width:100%;max-width:560px;background:#0d131f;color:#f8fafc;border:1px solid rgba(148,163,184,0.2);border-radius:12px;overflow:hidden;box-shadow:0 20px 50px rgba(0,0,0,0.8);">
        <div id="dtpWatchHeader" style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 12px;background:#131c2e;border-bottom:1px solid rgba(148,163,184,0.14);">
          <div style="min-width:0;flex:1;">
            <div style="display:flex;align-items:center;gap:6px;">
              <span style="width:7px;height:7px;border-radius:50%;background:#ef4444;display:inline-block;flex-shrink:0;"></span>
              <span id="dtpWatchTitle" style="font-size:13px;font-weight:700;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">Major Football Live</span>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:6px;flex-shrink:0;">
            <button id="dtpWatchFullBtn" type="button" style="background:#1d4ed8;color:#fff;border:none;border-radius:7px;padding:5px 9px;font-size:11px;font-weight:700;cursor:pointer;">Full</button>
            <button id="dtpWatchClose" type="button" aria-label="Close" style="background:#1e293b;color:#f8fafc;border:1px solid rgba(148,163,184,0.22);border-radius:7px;padding:5px 9px;font-size:12px;font-weight:700;cursor:pointer;">✕</button>
          </div>
        </div>
        <div id="dtpWatchStage" style="position:relative;width:100%;aspect-ratio:16/9;background:#000;display:flex;align-items:center;justify-content:center;"></div>
        <div id="dtpWatchFooter" style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 12px;background:#090d16;border-top:1px solid rgba(148,163,184,0.12);font-size:11px;color:#94a3b8;">
          <span id="dtpWatchSub" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1;">Rotate for full screen</span>
          <div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">
            <button id="dtpWatchShareBtn" type="button" style="background:#1e293b;color:#f8fafc;border:1px solid rgba(148,163,184,0.25);border-radius:6px;padding:4px 8px;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap;">📤 Share</button>
            <a id="dtpWatchExternal" href="#" target="_blank" rel="noopener noreferrer" style="color:#60a5fa;font-weight:700;text-decoration:none;white-space:nowrap;">YouTube ↗</a>
          </div>
        </div>
      </div>
    `;

    document.body.appendChild(modal);
    modal.querySelector("#dtpWatchClose").addEventListener("click", closePlayer);
    modal.querySelector("#dtpWatchShareBtn").addEventListener("click", (e) => {
      shareCurrentStream(e.currentTarget);
    });
    modal.querySelector("#dtpWatchFullBtn").addEventListener("click", () => {
      const box = modal.querySelector("#dtpWatchBox");
      const target = box?.requestFullscreen ? box : modal;
      if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
      } else if (target?.requestFullscreen) {
        target.requestFullscreen().catch(() => {});
      }
    });
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closePlayer();
    });

    window.addEventListener("orientationchange", () => {
      setTimeout(applyOrientationLayout, 120);
    });
    window.addEventListener("resize", applyOrientationLayout);

    return modal;
  }

  function closePlayer() {
    isModalOpen = false;
    if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
    const modal = document.getElementById("dtpWatchLiveModal");
    if (!modal) return;
    const stage = modal.querySelector("#dtpWatchStage");
    if (stage) stage.innerHTML = "";
    modal.style.display = "none";
  }

  function getYouTubeId(stream) {
    if (!stream) return "";
    if (typeof stream.youtube_id === "string" && stream.youtube_id.trim()) {
      return stream.youtube_id.trim();
    }
    if (typeof stream.id === "string" && stream.id.startsWith("yt-")) {
      return stream.id.slice(3).trim();
    }
    return "";
  }

  function isMajorMatch(stream) {
    const text = `${stream?.title || ""} ${stream?.competition || ""}`.toLowerCase();
    if (BLOCKED_WORDS.some((w) => text.includes(w))) return false;
    return MAJOR_KEYWORDS.some((kw) => text.includes(kw));
  }

  function openPlayer(stream) {
    const modal = ensurePlayerModal();
    const titleEl = modal.querySelector("#dtpWatchTitle");
    const subEl = modal.querySelector("#dtpWatchSub");
    const stageEl = modal.querySelector("#dtpWatchStage");
    const extEl = modal.querySelector("#dtpWatchExternal");

    const title = (stream?.title || "Major Football Live").trim();
    const competition = (stream?.competition || "European Leagues").trim();
    const ytId = getYouTubeId(stream);
    const ytWatchUrl = ytId
      ? `https://www.youtube.com/watch?v=${encodeURIComponent(ytId)}`
      : `https://www.youtube.com/results?search_query=${encodeURIComponent(title + " live")}`;

    currentShareTitle = title;
    currentShareUrl = getTvShareUrl(ytId);

    titleEl.textContent = title;
    subEl.textContent = `${competition} • Rotate for full screen`;
    extEl.href = ytWatchUrl;

    if (ytId) {
      stageEl.innerHTML = `
        <iframe
          src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(ytId)}?autoplay=1&playsinline=1&rel=0"
          title="${title.replace(/"/g, "&quot;")}"
          referrerpolicy="strict-origin-when-cross-origin"
          style="width:100%;height:100%;border:0;"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowfullscreen
        ></iframe>
      `;
    } else {
      stageEl.innerHTML = `
        <div style="padding:18px;text-align:center;color:#e2e8f0;font-size:13px;">
          <p style="margin:0 0 12px;">Open stream directly on YouTube.</p>
          <a href="${ytWatchUrl}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:9px 15px;background:#2563eb;color:#ffffff;border-radius:8px;font-weight:700;text-decoration:none;">Watch on YouTube ↗</a>
        </div>
      `;
    }

    isModalOpen = true;
    modal.style.display = "flex";
    applyOrientationLayout();
  }

  function findMatchCenterCard() {
    const candidates = Array.from(document.querySelectorAll("section, div, article, aside"));
    for (const el of candidates) {
      if (el.id === "dtpLiveTvHub" || el.id === "dtpWatchLiveModal") continue;
      const text = (el.innerText || el.textContent || "").toUpperCase();
      if (text.includes("MATCH CENTER") && text.length < 700) {
        return el;
      }
    }
    return null;
  }

  function placeHubUnderMatchCenter(hub) {
    const matchCenterCard = findMatchCenterCard();
    if (matchCenterCard && matchCenterCard.parentElement) {
      if (matchCenterCard.nextSibling !== hub) {
        matchCenterCard.parentElement.insertBefore(hub, matchCenterCard.nextSibling);
      }
      return;
    }

    const mainFeed = document.querySelector("main") || document.body;
    if (mainFeed && hub.parentElement !== mainFeed) {
      mainFeed.appendChild(hub);
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderTvHub() {
    if (isHiddenByUser) return;

    let hub = document.getElementById("dtpLiveTvHub");
    if (!hub) {
      hub = document.createElement("section");
      hub.id = "dtpLiveTvHub";
    }

    placeHubUnderMatchCenter(hub);

    hub.style.cssText = [
      "margin:10px 0",
      "padding:12px",
      "border-radius:14px",
      "background:#0d131f",
      "border:1px solid rgba(148,163,184,0.16)",
      "color:#f8fafc",
      "box-shadow:0 8px 20px rgba(0,0,0,0.35)",
    ].join(";");

    const visibleStreams = streamsList.slice(0, MAX_DISPLAY);

    const rowsHtml = visibleStreams
      .map((stream, idx) => {
        const title = escapeHtml(stream.title || "Major Football Live");
        const comp = escapeHtml((stream.competition || "EUROPEAN LEAGUES").toUpperCase());
        const ytId = escapeHtml(getYouTubeId(stream));
        return `
          <div style="margin-top:8px;padding:10px 12px;border-radius:11px;background:#131c2e;border:1px solid rgba(148,163,184,0.12);display:flex;align-items:center;justify-content:space-between;gap:10px;">
            <div style="min-width:0;flex:1;">
              <div style="display:flex;align-items:center;gap:6px;">
                <span style="font-size:10px;font-weight:800;letter-spacing:0.05em;color:#93c5fd;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:165px;">${comp}</span>
                <span style="font-size:9px;font-weight:800;padding:1px 6px;border-radius:999px;background:rgba(239,68,68,0.16);color:#f87171;">LIVE</span>
              </div>
              <div style="margin-top:3px;font-size:13px;font-weight:700;line-height:1.3;color:#f8fafc;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;">${title}</div>
            </div>
            <button
              type="button"
              data-dtp-watch-idx="${idx}"
              data-youtube-id="${ytId}"
              style="flex-shrink:0;padding:8px 12px;border:none;border-radius:9px;background:#16a34a;color:#ffffff;font-size:12px;font-weight:700;cursor:pointer;white-space:nowrap;"
            >⚡ Watch</button>
          </div>
        `;
      })
      .join("");

    hub.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
        <div style="display:flex;align-items:center;gap:7px;">
          <span style="width:7px;height:7px;border-radius:50%;background:#ef4444;display:inline-block;"></span>
          <span style="font-size:12px;font-weight:800;letter-spacing:0.05em;text-transform:uppercase;color:#f1f5f9;">European Football TV</span>
        </div>
        <button
          id="dtpHideTvHubBtn"
          type="button"
          style="padding:4px 10px;border-radius:7px;border:1px solid rgba(148,163,184,0.2);background:#1a2438;color:#cbd5e1;font-size:11px;font-weight:700;cursor:pointer;"
        >Hide</button>
      </div>
      ${
        rowsHtml ||
        `<div style="margin-top:8px;padding:10px 12px;border-radius:10px;background:#131c2e;border:1px solid rgba(148,163,184,0.1);font-size:12px;color:#94a3b8;">
          No major club live streams on YouTube right now.
        </div>`
      }
    `;

    const hideBtn = hub.querySelector("#dtpHideTvHubBtn");
    if (hideBtn) {
      hideBtn.onclick = () => {
        isHiddenByUser = true;
        hub.remove();
      };
    }

    hub.querySelectorAll("[data-dtp-watch-idx]").forEach((btn) => {
      btn.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        const idx = Number(btn.getAttribute("data-dtp-watch-idx"));
        openPlayer(
          visibleStreams[idx] || {
            title: "Major Football Live",
            youtube_id: btn.getAttribute("data-youtube-id"),
          }
        );
      };
    });
  }

  async function fetchLiveStreams() {
    try {
      const res = await fetch(
        `${SUPABASE_URL}/rest/v1/live_streams?is_live=eq.true&order=sort_order.asc`,
        {
          headers: {
            apikey: SUPABASE_KEY,
            Authorization: `Bearer ${SUPABASE_KEY}`,
          },
        }
      );
      if (res.ok) {
        const rows = await res.json();
        if (Array.isArray(rows)) {
          streamsList = rows.filter((r) => Boolean(getYouTubeId(r)) && isMajorMatch(r));
        }
      }
    } catch (_) {}
    renderTvHub();
  }

  function init() {
    renderTvHub();
    fetchLiveStreams();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  let obsTimer = null;
  const observer = new MutationObserver(() => {
    if (isHiddenByUser || isModalOpen) return;
    clearTimeout(obsTimer);
    obsTimer = setTimeout(() => {
      const hub = document.getElementById("dtpLiveTvHub");
      if (!hub) renderTvHub();
      else placeHubUnderMatchCenter(hub);
    }, 250);
  });

  if (document.body) {
    observer.observe(document.body, { childList: true, subtree: true });
  }
})();
