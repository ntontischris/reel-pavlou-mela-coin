// Story clock for «Το ταξίδι ενός κέρματος»: beat anchors (from src/timing.py), world layout, the hero coin's
// path, mood weights and the camera keys. Every export is a pure function of t.
(function () {
  const T = window.REEL_T;
  const WD = window.REEL_W;
  const W = (s, i) => WD[s][i][1];
  const WE = (s, i) => WD[s][i][2];
  const { seg, smooth, clamp01, easeOutBounce, lerp } = window.KIT;

  // ---------- layout (world units, main street along +x at z = 0) ----------
  const L = {
    letters: [0, 0, -5.2],
    hole: [14, 0, 0.8],
    hang: [22, 2.2, 0],
    tower: [36, 0, -9.5],
    bars: [40, 0, -5.8],
    plaza: [66, 0, 0],
    hall: [66, 0, -8.5],
    gold: [66, 0, -13],
    park: [59, 0, 10],
    hoods: {
      S: [40, 0, -36],
      P: [94, 0, 0],
      E: [40, 0, 36],
    },
  };

  // ---------- beats ----------
  const B = {
    slam: W(0, 0) - 0.02,
    crack: W(0, 4),
    whip: 3.62,
    lightsOn: 3.95,
    year: W(1, 10),
    count: W(1, 12),
    dive: W(1, 15) - 0.05,
    sil: T.SIL,
    flip: T.FLIP,
    drop: W(2, 5) + 0.05,
    land: W(2, 5) + 0.45,
    ramp: W(2, 8) - 0.1,
    tower: W(3, 1) - 0.05,
    bars: W(3, 5) - 0.05,
    trees: W(3, 10) - 0.05,
    play: W(4, 0),
    roads: W(4, 5),
    asphalt: W(4, 7),
    courts: W(4, 14),
    save: T.S5,
    cut: [W(5, 8), W(5, 10), W(5, 12)],
    years: W(6, 4),
    today: W(6, 10),
    finale: T.S7,
    goldWord: W(7, 5),
    why: W(7, 7),
  };

  // ---------- the hero coin ----------
  const COIN_ROLL = {
    t0: B.land,
    t1: T.S4 - 0.1,
    x0: L.hang[0],
    x1: L.plaza[0] - 1.2,
  };
  const R_COIN = 0.7;
  // eases in and out so it passes each work as it is narrated
  const rollProgress = (t) => {
    const u = seg(t, COIN_ROLL.t0, COIN_ROLL.t1);
    return smooth(u);
  };
  const coinX = (t) =>
    lerp(COIN_ROLL.x0, COIN_ROLL.x1, clamp01(rollProgress(t)));

  // { p, rx, ry, rz, gold (0..1), glow }
  function coin(t) {
    const [hx, hy, hz] = L.hang;
    if (t < B.sil - 0.05) return null;
    const g = smooth(seg(t, B.flip - 0.02, B.flip + 0.28));
    if (t < B.drop) {
      const bob = Math.sin((t - B.sil) * 1.7) * 0.06;
      const flip = Math.PI * 2 * smooth(seg(t, B.flip - 0.08, B.flip + 0.5));
      return {
        p: [hx, hy + bob, hz],
        rx: flip,
        ry: (t - B.sil) * 0.35 - 0.2,
        rz: 0,
        gold: g,
        glow: g,
      };
    }
    if (t < B.land) {
      const s = seg(t, B.drop, B.land);
      const y = lerp(hy, R_COIN, easeOutBounce(s));
      return {
        p: [hx, y, hz],
        rx: 0,
        ry: lerp(0.33, 0, s),
        rz: 0,
        gold: 1,
        glow: 1 - s * 0.6,
      };
    }
    const x = coinX(t);
    const settle = smooth(seg(t, COIN_ROLL.t1 - 0.4, COIN_ROLL.t1 + 0.35));
    const wob =
      settle > 0 && settle < 1
        ? Math.sin(settle * 18) * (1 - settle) * 0.25
        : 0;
    return {
      p: [x, lerp(R_COIN, 0.07, settle), hz],
      rx: lerp(0, -Math.PI / 2, settle) + wob,
      ry: 0,
      rz: -(x - COIN_ROLL.x0) / R_COIN,
      gold: 1,
      glow: 0.4 * (1 - settle),
    };
  }

  // the steamroller rolls fresh asphalt down the main street from the asphalt beat on
  const STEAM = { t0: B.asphalt - 0.3, x0: 6 };
  const rollerX = (t) => STEAM.x0 + Math.max(0, t - STEAM.t0) * 1.15;

  // ---------- moods ----------
  // void: black stage with a spotlight (opening, and the silence before the flip)
  const voidW = (t) =>
    t < B.lightsOn + 0.15
      ? 1 - smooth(seg(t, B.lightsOn - 0.05, B.lightsOn + 0.15))
      : t < B.flip
        ? smooth(seg(t, B.sil - 0.2, B.sil + 0.05))
        : 0;
  // warm: golden hour after the flip (0 = overcast grey act)
  const warm = (t) => smooth(seg(t, B.flip - 0.05, B.flip + 1.4));
  // blackout envelope over the cut from the pothole dive to the hanging coin
  const lit = (t) =>
    1 -
    clamp01(seg(t, B.sil - 0.32, B.sil - 0.08)) +
    clamp01(seg(t, B.sil + 0.02, B.sil + 0.4));
  // global greyness (colour returns hood by hood, then everywhere on the finale)
  const grey = (t) => 1 - smooth(seg(t, B.finale + 0.3, B.goldWord + 0.3));

  // ---------- camera keys: [t, pos, target, fov, aperture, tilt] ----------
  // One calm shot per chapter: each subject is held whole in frame while it is narrated, with slow glides between.
  const cam = [];
  const k = (t, p, q, fov, ap, tilt) =>
    cam.push([t, p, q, fov, ap || 0, tilt || 0]);
  // 0 · void title: the whole word, slow push in
  k(0.0, [0, 3.0, 22.0], [0, 1.2, -5], 36, 0.8);
  k(3.3, [0, 2.6, 19.5], [0, 1.1, -5], 36, 0.8);
  // 1 · grey street: the pothole from a high three-quarter, coins rain in, slow push
  k(4.8, [8.0, 10.0, 10.5], [14, 0.3, 0.8], 36, 0.6);
  k(B.sil - 0.08, [10.5, 8.5, 8.8], [14, 0.2, 0.8], 36, 0.6);
  // silence (cut hidden by the blackout): the hanging coin, held while it flips
  k(B.sil + 0.02, [22.0, 2.5, 7.0], [22, 2.15, 0], 32, 1.2);
  k(B.flip + 0.4, [22.0, 2.35, 5.8], [22, 2.15, 0], 32, 1.2);
  // reveal the colour wave, then follow the rolling coin from behind-side at a fixed offset
  k(B.land, [16.6, 6.2, 5.8], [23.4, 0.3, -0.3], 48, 0.8);
  // asphalt-roller read: low three-quarter from behind, fresh black stroke in the foreground, the cracked street
  // and its potholes ahead, the coin between them
  const follow = (t, y, ty) =>
    k(t, [coinX(t) - 5.2, y, 4.6], [coinX(t) + 1.4, ty, -0.3], 48, 0.8);
  [18.7, 19.3, 19.9, 20.5].forEach((t) => follow(t, 5.6, 0.0));
  // 3 · each work centred and whole while it is narrated: tower, coin bars, saplings
  k(21.5, [35.0, 7.0, 9.5], [36, 3.8, -9.5], 38, 0.6);
  k(22.3, [35.6, 7.0, 9.3], [36.4, 3.8, -9.5], 38, 0.6);
  k(23.3, [39.6, 5.5, 8.5], [39.8, 1.4, -5.8], 38, 0.6);
  k(25.2, [40.2, 5.5, 8.3], [40.4, 1.4, -5.8], 38, 0.6);
  k(26.3, [50.0, 13.0, 15.0], [50, 0.5, 0], 38, 0.6);
  k(T.S4 - 0.4, [51.0, 13.5, 15.5], [51, 0.5, 0], 38, 0.6);
  // 4 · aerial, one neighbourhood at a time (always seen from the south, so the frame never spins)
  const hood = (t, h, dx, dz) =>
    k(t, [h[0] + dx, 72, h[2] + 42 + dz], [h[0], 0, h[2] - 9], 50, 0, 0.2);
  hood(28.8, L.hoods.S, 0, 0);
  hood(30.0, L.hoods.S, 2, 1);
  hood(31.9, L.hoods.P, -2, 0);
  hood(33.8, L.hoods.P, 0, 2);
  hood(35.7, L.hoods.E, -2, 0);
  hood(37.4, L.hoods.E, 0, 2);
  // 5 · the town hall and the growing coin stacks
  k(39.0, [69.0, 8.0, 20.0], [66, 2.8, -3], 40, 0.6);
  k(T.S6 - 0.4, [64.0, 7.5, 19.5], [66, 2.8, -3], 40, 0.6);
  // 6 · the park, kids and mascot
  k(T.S6 + 1.2, [60.0, 5.5, 30.0], [60, 1.4, 11], 38, 0.6);
  k(T.S7 - 0.2, [61.5, 5.8, 29.0], [60, 1.4, 11], 38, 0.6);
  // 7 · finale: a drone rises straight up off the park until all three neighbourhoods and the plaza are in frame
  k(B.goldWord + 0.6, [68.0, 196, 116], [68, 0, -2], 52, 0, 0);
  k(T.END, [68.0, 208, 123], [68, 0, -2], 52, 0, 0);
  cam.sort((a, b) => a[0] - b[0]);

  const shakes = [
    [B.slam, 0.08],
    [B.flip, 0.06],
  ];
  const flashes = [
    [B.slam, 0.25],
    [B.flip, 0.5],
    [B.goldWord + 0.3, 0.15],
  ];

  window.REEL_CUES = { cam, shakes, flashes };
  window.Story = {
    T,
    W,
    WE,
    L,
    B,
    R_COIN,
    COIN_ROLL,
    coin,
    coinX,
    voidW,
    warm,
    lit,
    grey,
    ROLL: STEAM,
    rollerX,
  };
})();
