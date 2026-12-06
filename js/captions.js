// Karaoke captions for the narrated segments 0..7.
(function () {
  const LEAD = 0.3;
  const CAPTIONED = [0, 1, 2, 3, 4, 5, 6, 7];

  // Short phrases: break after punctuation, at 4 words, or before the line gets too long.
  const chunk = (words) =>
    words.reduce((out, w) => {
      const cur = out[out.length - 1];
      const len = cur ? cur.reduce((n, x) => n + x[0].length + 1, 0) : 0;
      const isFull =
        !cur ||
        cur.length === 4 ||
        len + w[0].length > 24 ||
        /[.,;:!]$/.test(cur[cur.length - 1][0]);
      return isFull ? [...out, [w]] : [...out.slice(0, -1), [...cur, w]];
    }, []);

  const wordPop = (tl, el, at) =>
    tl.fromTo(
      el,
      { scale: 1.1, y: -14 },
      {
        scale: 1,
        y: 0,
        duration: 0.28,
        ease: "back.out(3)",
        immediateRender: false,
      },
      at,
    );

  function build(tl, TR, caps) {
    const box = document.getElementById("caps");
    const groups = CAPTIONED.flatMap((si) => chunk(TR[si]));
    groups.forEach((g, gi) => {
      const el = document.createElement("div");
      el.className = "cg";
      el.innerHTML = g
        .map(
          (w) =>
            `<span class="cw">${caps(w[0].replace(/[.,;:!]$/, ""))}</span>`,
        )
        .join("");
      box.appendChild(el);
      const start = g[0][1] - LEAD - 0.1;
      const next = groups[gi + 1];
      const end = Math.min(
        g[g.length - 1][2] + 0.45,
        next ? next[0][1] - LEAD - 0.1 : 99,
      );
      tl.set(el, { opacity: 1, visibility: "visible" }, start);
      tl.fromTo(
        el,
        { y: 20, scale: 0.95 },
        { y: 0, scale: 1, duration: 0.25, ease: "back.out(1.8)" },
        start,
      );
      Array.from(el.children).forEach((s, wi) => {
        tl.set(s, { color: "#F7B955" }, g[wi][1] - LEAD);
        wordPop(tl, s, g[wi][1] - LEAD);
        if (wi < g.length - 1)
          tl.set(s, { color: "#FFF4E2" }, g[wi + 1][1] - LEAD);
      });
      tl.set(el, { opacity: 0, visibility: "hidden" }, end);
    });
  }

  window.Captions = { build };
})();
