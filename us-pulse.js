(() => {
  const STORAGE_SAVED_KEY = "dtp_saved_articles_v1";

  const TOPICS = [
    { id: "all", label: "All Topics", keywords: [] },
    {
      id: "tech_ai",
      label: "AI & Tech",
      keywords: ["ai", "artificial intelligence", "tech", "apple", "google", "openai", "chip", "cyber", "software", "app", "meta", "microsoft"]
    },
    {
      id: "markets",
      label: "Markets & Business",
      keywords: ["market", "stock", "wall street", "fed", "economy", "inflation", "dollar", "billion", "million", "trade", "business", "oil", "tanker"]
    },
    {
      id: "politics",
      label: "US Politics & Courts",
      keywords: ["us", "u.s.", "washington", "white house", "congress", "senate", "supreme court", "trump", "biden", "election", "court", "law"]
    },
    {
      id: "world",
      label: "World",
      keywords: ["global", "world", "europe", "uk", "britain", "russia", "ukraine", "middle east", "israel", "iran", "china", "africa", "nigeria", "djibouti"]
    },
    {
      id: "football",
      label: "Sports & Football",
      keywords: ["football", "soccer", "premier league", "champions league", "la liga", "serie a", "bundesliga", "sport", "cup", "match", "league", "transfer"]
    }
  ];

  let activeTopic = "all";
  let searchQuery = "";
  let savedOnly = false;

  function loadSavedSet() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_SAVED_KEY) || "[]");
      return new Set(Array.isArray(raw) ? raw : []);
    } catch {
      return new Set();
    }
  }

  function persistSavedSet(set) {
    try {
      localStorage.setItem(STORAGE_SAVED_KEY, JSON.stringify([...set]));
    } catch {
      // Ignore storage quota errors
    }
  }

  let savedSet = loadSavedSet();

  function injectStyles() {
    if (document.getElementById("dtp-us-pulse-styles")) return;
    const style = document.createElement("style");
    style.id = "dtp-us-pulse-styles";
    style.textContent = `
      .dtp-pulse-wrap {
        margin: 10px 0 14px;
        padding: 12px;
        border-radius: 14px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
      }
      .dtp-pulse-top {
        display: flex;
        gap: 8px;
        align-items: center;
        margin-bottom: 10px;
      }
      .dtp-pulse-search {
        flex: 1;
        min-width: 0;
        padding: 9px 12px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.14);
        background: rgba(15, 23, 42, 0.75);
        color: #f8fafc;
        font-size: 14px;
        outline: none;
      }
      .dtp-pulse-search::placeholder {
        color: #94a3b8;
      }
      .dtp-pulse-saved-btn {
        padding: 9px 12px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.16);
        background: rgba(255, 255, 255, 0.06);
        color: #e2e8f0;
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        white-space: nowrap;
      }
      .dtp-pulse-saved-btn.active {
        background: #2563eb;
        border-color: #3b82f6;
        color: #ffffff;
      }
      .dtp-pulse-chips {
        display: flex;
        gap: 8px;
        overflow-x: auto;
        padding-bottom: 4px;
        scrollbar-width: none;
      }
      .dtp-pulse-chips::-webkit-scrollbar {
        display: none;
      }
      .dtp-pulse-chip {
        padding: 6px 12px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.14);
        background: rgba(255, 255, 255, 0.04);
        color: #cbd5e1;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
        white-space: nowrap;
      }
      .dtp-pulse-chip.active {
        background: #1d4ed8;
        border-color: #60a5fa;
        color: #ffffff;
      }
      .dtp-pulse-actions {
        display: inline-flex;
        gap: 8px;
        align-items: center;
        margin-top: 8px;
        flex-wrap: wrap;
      }
      .dtp-pulse-mini-btn {
        padding: 5px 10px;
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.14);
        background: rgba(255, 255, 255, 0.05);
        color: #e2e8f0;
        font-size: 12px;
        cursor: pointer;
      }
      .dtp-pulse-mini-btn.saved {
        border-color: #60a5fa;
        color: #93c5fd;
      }
      .dtp-pulse-brief {
        margin-top: 10px;
        padding: 10px 12px;
        border-radius: 10px;
        background: rgba(37, 99, 235, 0.12);
        border: 1px solid rgba(96, 165, 250, 0.3);
        color: #e2e8f0;
        font-size: 13px;
        line-height: 1.45;
      }
      .dtp-pulse-brief strong {
        display: block;
        margin-bottom: 4px;
        color: #93c5fd;
      }
      .dtp-pulse-brief ul {
        margin: 0;
        padding-left: 18px;
      }
      .dtp-pulse-brief li {
        margin-bottom: 4px;
      }
    `;
    document.head.appendChild(style);
  }

  function buildTakeaways(card) {
    const titleEl = card.querySelector("h1, h2, h3, h4, [class*='title']");
    const bodyEl = card.querySelector("p, [class*='summary'], [class*='excerpt'], [class*='desc']");
    const title = (titleEl ? titleEl.textContent : "").trim();
    const summary = (bodyEl ? bodyEl.textContent : "").trim();

    const sentences = summary
      .split(/(?<=[.!?])\s+/)
      .map((s) => s.trim())
      .filter(Boolean);

    const bullets = [];
    if (title) {
      bullets.push(`Core story: ${title}`);
    }
    if (sentences[0]) {
      bullets.push(`Key development: ${sentences[0]}`);
    }
    if (sentences[1]) {
      bullets.push(`Context: ${sentences[1]}`);
    } else {
      bullets.push("Why it matters: Track follow-up updates across regions and lanes as details develop.");
    }
    return bullets.slice(0, 3);
  }

  function getCardKey(card, idx) {
    const link = card.querySelector("a[href^='http']");
    const titleEl = card.querySelector("h1, h2, h3, h4, [class*='title']");
    return (link && link.href) || (titleEl && titleEl.textContent.trim()) || `card-${idx}`;
  }

  function findFeedCards() {
    const pulseBar = document.getElementById("dtp-us-pulse-bar");
    const candidates = Array.from(document.querySelectorAll("article, [class*='card'], [class*='post'], [class*='feed-item']"));
    return candidates.filter((el) => {
      if (!el || el.closest("#dtp-us-pulse-bar")) return false;
      if (pulseBar && el.contains(pulseBar)) return false;
      const text = (el.textContent || "").trim();
      const hasHeading = Boolean(el.querySelector("h1, h2, h3, h4"));
      return hasHeading && text.length > 40;
    });
  }

  function matchesTopicAndSearch(textLower) {
    if (searchQuery) {
      const terms = searchQuery.toLowerCase().split(/\s+/).filter(Boolean);
      if (!terms.every((t) => textLower.includes(t))) return false;
    }
    if (activeTopic !== "all") {
      const topicObj = TOPICS.find((t) => t.id === activeTopic);
      if (topicObj && topicObj.keywords.length > 0) {
        if (!topicObj.keywords.some((kw) => textLower.includes(kw))) return false;
      }
    }
    return true;
  }

  function applyFiltersAndEnhance() {
    const cards = findFeedCards();
    cards.forEach((card, idx) => {
      const key = getCardKey(card, idx);
      card.dataset.dtpKey = key;

      if (!card.querySelector(".dtp-pulse-actions")) {
        const actions = document.createElement("div");
        actions.className = "dtp-pulse-actions";

        const saveBtn = document.createElement("button");
        saveBtn.type = "button";
        saveBtn.className = "dtp-pulse-mini-btn";
        const updateSaveLabel = () => {
          const isSaved = savedSet.has(key);
          saveBtn.textContent = isSaved ? "Saved" : "Save";
          saveBtn.classList.toggle("saved", isSaved);
        };
        updateSaveLabel();
        saveBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          if (savedSet.has(key)) {
            savedSet.delete(key);
          } else {
            savedSet.add(key);
          }
          persistSavedSet(savedSet);
          updateSaveLabel();
          refreshSavedCounter();
          applyFiltersAndEnhance();
        });

        const briefBtn = document.createElement("button");
        briefBtn.type = "button";
        briefBtn.className = "dtp-pulse-mini-btn";
        briefBtn.textContent = "Why It Matters";
        briefBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          const existing = card.querySelector(".dtp-pulse-brief");
          if (existing) {
            existing.remove();
            return;
          }
          const bullets = buildTakeaways(card);
          const box = document.createElement("div");
          box.className = "dtp-pulse-brief";
          box.innerHTML =
            "<strong>Quick Takeaways</strong><ul>" +
            bullets.map((b) => `<li>${b.replace(/</g, "&lt;")}</li>`).join("") +
            "</ul>";
          card.appendChild(box);
        });

        actions.appendChild(saveBtn);
        actions.appendChild(briefBtn);
        card.appendChild(actions);
      } else {
        const saveBtn = card.querySelector(".dtp-pulse-mini-btn");
        if (saveBtn) {
          const isSaved = savedSet.has(key);
          saveBtn.textContent = isSaved ? "Saved" : "Save";
          saveBtn.classList.toggle("saved", isSaved);
        }
      }

      const textLower = (card.textContent || "").toLowerCase();
      const passesSaved = !savedOnly || savedSet.has(key);
      const passesFilter = passesSaved && matchesTopicAndSearch(textLower);
      card.style.display = passesFilter ? "" : "none";
    });
  }

  function refreshSavedCounter() {
    const btn = document.getElementById("dtp-pulse-saved-btn");
    if (!btn) return;
    btn.textContent = `Saved (${savedSet.size})`;
    btn.classList.toggle("active", savedOnly);
  }

  function renderBar() {
    const host = document.getElementById("dtp-us-pulse-bar");
    if (!host) return;

    injectStyles();

    const wrap = document.createElement("div");
    wrap.className = "dtp-pulse-wrap";

    const topRow = document.createElement("div");
    topRow.className = "dtp-pulse-top";

    const input = document.createElement("input");
    input.type = "search";
    input.className = "dtp-pulse-search";
    input.placeholder = "Search headlines, markets, AI, regions...";
    input.value = searchQuery;
    input.addEventListener("input", (e) => {
      searchQuery = e.target.value.trim();
      applyFiltersAndEnhance();
    });

    const savedBtn = document.createElement("button");
    savedBtn.type = "button";
    savedBtn.id = "dtp-pulse-saved-btn";
    savedBtn.className = "dtp-pulse-saved-btn";
    savedBtn.textContent = `Saved (${savedSet.size})`;
    savedBtn.addEventListener("click", () => {
      savedOnly = !savedOnly;
      refreshSavedCounter();
      applyFiltersAndEnhance();
    });

    topRow.appendChild(input);
    topRow.appendChild(savedBtn);

    const chipsRow = document.createElement("div");
    chipsRow.className = "dtp-pulse-chips";

    TOPICS.forEach((topic) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "dtp-pulse-chip" + (topic.id === activeTopic ? " active" : "");
      chip.textContent = topic.label;
      chip.addEventListener("click", () => {
        activeTopic = topic.id;
        chipsRow.querySelectorAll(".dtp-pulse-chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        applyFiltersAndEnhance();
      });
      chipsRow.appendChild(chip);
    });

    wrap.appendChild(topRow);
    wrap.appendChild(chipsRow);
    host.replaceChildren(wrap);
  }

  function init() {
    renderBar();
    applyFiltersAndEnhance();

    const observer = new MutationObserver(() => {
      applyFiltersAndEnhance();
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
