(() => {
  const BANDS = ["125 Hz", "250 Hz", "500 Hz", "1 kHz", "2 kHz", "4 kHz", "8 kHz"];
  const XS = [65, 165, 265, 365, 465, 565, 665];
  const MIN_DB = -5.0;
  const MAX_DB = 3.0;
  const TOP = 28;
  const BOTTOM = 188;

  const yForDb = (db) => {
    const clamped = Math.max(MIN_DB, Math.min(MAX_DB, db));
    const ratio = (MAX_DB - clamped) / (MAX_DB - MIN_DB);
    return TOP + ratio * (BOTTOM - TOP);
  };

  const fmtDb = (db) => (db > 0 ? `+${db.toFixed(1)}` : db.toFixed(1));

  document.querySelectorAll("[data-eq-viz]").forEach((root) => {
    const dataEl = root.querySelector("script[data-eq-json]");
    if (!dataEl) return;
    const payload = JSON.parse(dataEl.textContent || "{}");
    const tiers = payload.tiers || {};
    const meta = payload.profiles || {};
    const pathEl = root.querySelector("[data-eq-line]");
    const areaEl = root.querySelector("[data-eq-area]");
    const pointsEl = root.querySelector("[data-eq-points]");
    const captionEl = root.querySelector("[data-eq-caption]");
    const tableRows = root.parentElement
      ? root.parentElement.querySelectorAll("tr[data-profile-row]")
      : [];

    let currentTier = payload.defaultTier || Object.keys(tiers)[0];
    let currentProfile = payload.defaultProfile || "classical_orchestral";

    const render = () => {
      const profiles = tiers[currentTier] || {};
      const entry = profiles[currentProfile];
      if (!entry || !pathEl || !areaEl || !pointsEl) return;
      const gains = entry.gains;
      const coords = gains.map((g, i) => [XS[i], yForDb(g)]);
      const line = coords
        .map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`)
        .join(" ");
      const zeroY = yForDb(0);
      const area = `${line} L${XS[XS.length - 1]},${zeroY.toFixed(1)} L${XS[0]},${zeroY.toFixed(1)} Z`;

      pathEl.setAttribute("d", line);
      areaEl.setAttribute("d", area);
      pointsEl.innerHTML = coords
        .map(([x, y], i) => {
          const g = gains[i];
          const labelY = g >= 0 ? y - 10 : y + 16;
          return `<circle cx="${x}" cy="${y.toFixed(1)}" r="5" fill="#ff6b2c"></circle>` +
            `<text x="${x}" y="${labelY.toFixed(1)}" text-anchor="middle" font-size="11" fill="currentColor" font-weight="600">${fmtDb(g)}</text>`;
        })
        .join("");

      if (captionEl && meta[currentProfile]) {
        const smart = entry.smart_mode ? "Smart Mode: ON" : "Smart Mode: OFF";
        const pairs = BANDS.map((b, i) => `${b}: ${fmtDb(gains[i])} dB`).join(" · ");
        captionEl.innerHTML = `<strong>${meta[currentProfile].label}</strong> (${smart}) — ${meta[currentProfile].desc}<br><small>${pairs}</small>`;
      }

      root.querySelectorAll("[data-profile-btn]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.getAttribute("data-profile-btn") === currentProfile);
      });
      root.querySelectorAll("[data-tier-btn]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.getAttribute("data-tier-btn") === currentTier);
      });
      tableRows.forEach((row) => {
        row.classList.toggle("active-row", row.getAttribute("data-profile-row") === currentProfile);
      });
    };

    root.querySelectorAll("[data-profile-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        currentProfile = btn.getAttribute("data-profile-btn") || currentProfile;
        render();
      });
    });

    root.querySelectorAll("[data-tier-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        currentTier = btn.getAttribute("data-tier-btn") || currentTier;
        render();
      });
    });

    render();
  });
})();
