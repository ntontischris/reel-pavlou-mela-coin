// GSAP master timeline: drives the 3D world on one clock, the HUD (grey act chips, "first time" slam,
// works counters, savings cards, repayment year), karaoke captions and the end card.
(function () {
  window.__timelines = window.__timelines || {};
  const T = window.REEL_T,
    TR = window.REEL_W;
  const END = T.END;
  const tl = gsap.timeline({ paused: true });
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const W = (seg, i) => TR[seg][i][1];

  // Greek capitals drop the tonos; per-char spans would otherwise render "Ή" as "'Η".
  const caps = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase();
  $$(".split").forEach((el) => {
    const words = [];
    el.childNodes.forEach((n) => {
      const cls = n.nodeType === 1 ? n.className : "";
      caps(n.textContent)
        .split(/\s+/)
        .filter(Boolean)
        .forEach((w) => words.push([w, cls]));
    });
    el.innerHTML = words
      .map(
        ([w, cls]) =>
          `<span class="mask ${cls}">${w
            .split("")
            .map((c) => `<span class="ch">${c}</span>`)
            .join("")}</span>`,
      )
      .join(" ");
  });
  const rise = (sel, at) =>
    tl.fromTo(
      $$(`${sel} .ch`),
      { yPercent: 110 },
      { yPercent: 0, duration: 0.42, stagger: 0.016, ease: "power3.out" },
      at,
    );
  const pop = (sel, at) =>
    tl.fromTo(
      sel,
      { scale: 0.3, opacity: 0 },
      { scale: 1, opacity: 1, duration: 0.5, ease: "back.out(2.2)" },
      at,
    );
  const out = (sel, at) =>
    tl.to(sel, { opacity: 0, y: -20, duration: 0.3, ease: "power2.in" }, at);
  const fmt = (v) => Math.round(v).toLocaleString("el-GR");
  const count = (id, to, at, dur, suffix) => {
    const node = document.getElementById(id);
    const c = { v: 0 };
    tl.to(
      c,
      {
        v: to,
        duration: dur,
        ease: "power2.out",
        onUpdate: () => (node.textContent = fmt(c.v) + (suffix || "")),
      },
      at,
    );
  };

  // World clock with optional motion-blur shutter samples (shutter centre last).
  const FX = window.REEL_FX || { mb: 1, shutter: 1 / 60 };
  const samples = (t) => {
    const n = Math.max(1, FX.mb | 0);
    if (n === 1) return t;
    const offs = Array.from(
      { length: n },
      (_, k) => (k / (n - 1) - 0.5) * FX.shutter,
    );
    const mid = offs.reduce(
      (m, o, k) => (Math.abs(o) < Math.abs(offs[m]) ? k : m),
      0,
    );
    return offs
      .filter((_, k) => k !== mid)
      .concat(offs[mid])
      .map((o) => Math.max(0, t + o));
  };
  const renderAll = (t) => window.World.render(samples(t));
  const clock = { t: 0 };
  tl.to(
    clock,
    { t: END, duration: END, ease: "none", onUpdate: () => renderAll(clock.t) },
    0,
  );
  window.addEventListener("hf-seek", (e) => renderAll(e.detail.time));
  renderAll(0);

  // ---------- grey act: what the loans used to pay for ----------
  gsap.set(["#c-year", "#c-paid", "#c-loan", "#first"], { opacity: 0 });
  pop("#c-year", W(1, 10) - 0.1);
  pop("#c-paid", W(1, 12) - 0.15);
  count("n-paid", 612000, W(1, 12) - 0.1, 1.0);
  out(["#c-year", "#c-paid"], T.SIL - 0.2);

  // ---------- the flip: first time ----------
  tl.set("#first", { opacity: 1 }, T.FLIP - 0.05);
  tl.fromTo(
    "#first",
    { scale: 2.4, rotation: -6 },
    { scale: 1, rotation: -3, duration: 0.35, ease: "back.out(2.6)" },
    T.FLIP - 0.05,
  );
  rise("#first", T.FLIP - 0.05);
  pop("#c-loan", W(2, 8) - 0.15);
  out(["#first", "#c-loan"], T.S3 + 1.2);

  // ---------- the works ----------
  gsap.set(".wk", { opacity: 0 });
  pop("#w-play", W(4, 0) - 0.1);
  count("n-play", 18, W(4, 0) - 0.05, 0.8);
  pop("#w-road", W(4, 5) - 0.1);
  count("n-road", 80, W(4, 5) - 0.05, 0.8, "+");
  pop("#w-asph", W(4, 7) - 0.1);
  count("n-asph", 180000, W(4, 7) - 0.05, 1.1);
  pop("#w-sport", W(4, 14) - 0.1);
  count("n-sport", 11, W(4, 14) - 0.05, 0.8, "+");

  // ---------- savings, repayment year, "from today" ----------
  gsap.set([".sv", "#yr", "#c-today"], { opacity: 0 });
  pop("#sv-1", W(5, 8) - 0.1);
  pop("#sv-2", W(5, 10) - 0.1);
  pop("#sv-3", W(5, 12) - 0.1);
  pop("#sv-t", W(5, 12) + 0.6);
  out(".sv", T.S6 - 0.15);
  pop("#yr", W(6, 1) - 0.1);
  const yr = $("#yr-n");
  const y = { v: 2026 };
  tl.to(
    y,
    {
      v: 2029,
      duration: 0.9,
      ease: "steps(3)",
      onUpdate: () => (yr.textContent = String(Math.round(y.v))),
    },
    W(6, 4) - 0.9,
  );
  tl.fromTo(
    "#yr-n",
    { scale: 1.3 },
    { scale: 1, duration: 0.4, ease: "back.out(3)" },
    W(6, 4),
  );
  pop("#c-today", W(6, 9) - 0.1);
  out(["#yr", "#c-today"], T.S7 - 0.15);

  // ---------- end card ----------
  tl.from("#s-end", { opacity: 0, duration: 0.6, ease: "sine.out" }, T.CARD);
  pop("#e-logo", T.CARD + 0.1);
  rise("#e-title", T.CARD + 0.3);
  tl.from(
    "#e-lead",
    { y: 30, opacity: 0, duration: 0.45, ease: "power2.out" },
    T.CARD + 1.2,
  );
  pop("#e-url", T.CARD + 1.4);
  tl.from(
    ["#e-fund", "#e-src"],
    { opacity: 0, duration: 0.4, stagger: 0.2, ease: "none" },
    T.CARD + 1.8,
  );

  window.Captions.build(tl, TR, caps);

  tl.fromTo(
    "#progress",
    { scaleX: 0 },
    { scaleX: 1, duration: END, ease: "none" },
    0,
  );
  tl.from(
    ["#brand", "#track"],
    { opacity: 0, duration: 0.6, ease: "none" },
    0.2,
  );
  tl.to("#track", { opacity: 0, duration: 0.4, ease: "none" }, T.CARD - 0.6);
  tl.to("#brand", { opacity: 0, duration: 0.3, ease: "none" }, T.CARD + 0.1);

  window.__timelines["main"] = tl;
})();
