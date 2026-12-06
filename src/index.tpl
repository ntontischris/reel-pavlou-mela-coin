<!doctype html>
<html lang="el" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"></script>
    <style>
__FONTFACE__
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1080px; height: 1920px; overflow: hidden; background: #FFE3B5; }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #FBC8A2; color: #4B2A23; font-family: "FiraXC", sans-serif; }
      #three { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 1; display: block; }
      .scene { position: absolute; inset: 0; width: 1080px; height: 1920px; overflow: hidden; z-index: 5; }
      .content { position: relative; width: 100%; height: 100%; padding: 250px 140px 600px 80px; display: flex; flex-direction: column; gap: 22px; }
      .hl { font-weight: 800; text-transform: uppercase; line-height: 0.95; color: #4B2A23; text-shadow: 0 4px 0 rgba(255, 244, 226, 0.9), 0 10px 30px rgba(255, 230, 200, 0.8); }
      .coral { color: #F2766B; }
      .mask { display: inline-block; overflow: hidden; vertical-align: bottom; padding: 0 0.05em; }
      .ch { display: inline-block; }
      .chip { align-self: flex-start; padding: 12px 30px; border-radius: 40px; background: #FFF4E2; border: 4px solid #F7B955; color: #4B2A23; font-weight: 800; font-size: 42px; white-space: nowrap; box-shadow: 0 0 0 5px #FFFFFF, 0 12px 20px rgba(75, 42, 35, 0.28); }
      .chip b { color: #F2766B; }
      .big { display: flex; align-items: flex-end; gap: 22px; }
      .num { font-weight: 800; line-height: 0.8; color: #F2766B; font-variant-numeric: tabular-nums; text-shadow: 0 8px 0 #FFF4E2, 0 16px 40px rgba(150, 70, 50, 0.25); }
      .unit { font-weight: 800; font-size: 60px; line-height: 0.95; text-transform: uppercase; padding-bottom: 8px; text-shadow: 0 4px 0 rgba(255, 244, 226, 0.9); }

      /* HUD chips (top-left safe zone) */
      .chip.cold { background: #E4E6E9; border-color: #8D9096; color: #33363B; }
      .chip.cold b { color: #33363B; }
      .chip .ct { font-variant-numeric: tabular-nums; }
      .stack { position: relative; height: 300px; }
      .stack > * { position: absolute; left: 0; top: 0; }
      #first { font-size: 150px; color: #F7B955; text-shadow: 5px 5px 0 #4B2A23, -5px 5px 0 #4B2A23, 5px -5px 0 #4B2A23, -5px -5px 0 #4B2A23, 0 10px 0 #4B2A23, 0 22px 40px rgba(60, 30, 0, 0.6); white-space: nowrap; }
      #c-loan { top: 190px; }
      .sv { align-self: flex-start; display: flex; align-items: baseline; gap: 16px; padding: 10px 30px 14px; border-radius: 40px; background: #FFF4E2; border: 5px solid #6E9C78; box-shadow: 0 0 0 6px #FFFFFF, 0 12px 20px rgba(75, 42, 35, 0.28); white-space: nowrap; }
      .sv .n { font-weight: 800; font-size: 62px; line-height: 1; color: #3E7A4C; font-variant-numeric: tabular-nums; }
      .sv .l { font-weight: 800; font-size: 40px; line-height: 1; text-transform: uppercase; color: #4B2A23; }
      .sv.tot { background: #3E7A4C; border-color: #F7B955; }
      .sv.tot .n, .sv.tot .l { color: #FFF4E2; }
      #yr { align-self: flex-start; display: flex; align-items: center; gap: 22px; padding: 14px 34px; border-radius: 40px; background: #4B2A23; color: #FFF4E2; font-weight: 800; box-shadow: 0 0 0 6px #FFFFFF, 0 14px 24px rgba(75, 42, 35, 0.3); white-space: nowrap; }
      #yr-n { font-size: 110px; line-height: 1; color: #F7B955; font-variant-numeric: tabular-nums; }
      #yr .l { font-size: 44px; line-height: 1.05; text-transform: uppercase; }
      .wk { align-self: flex-start; display: flex; align-items: baseline; gap: 18px; padding: 8px 32px 12px; border-radius: 44px; background: #FFF4E2; border: 5px solid #F7B955; box-shadow: 0 0 0 6px #FFFFFF, 0 12px 20px rgba(75, 42, 35, 0.28); white-space: nowrap; }
      .wk .n { font-weight: 800; font-size: 84px; line-height: 1; color: #F2766B; font-variant-numeric: tabular-nums; }
      .wk .l { font-weight: 800; font-size: 50px; line-height: 1; text-transform: uppercase; color: #4B2A23; }

      #brand { position: absolute; left: 400px; top: 1520px; width: 280px; z-index: 20; filter: drop-shadow(0 0 3px rgba(255, 248, 236, 0.95)) drop-shadow(0 0 10px rgba(255, 244, 226, 0.85)); }
      #brand img, #e-logo img { display: block; width: 100%; height: auto; }
      #track { position: absolute; left: 240px; top: 1650px; width: 600px; height: 6px; border-radius: 4px; background: rgba(255, 244, 226, 0.5); z-index: 20; overflow: hidden; }
      #progress { position: absolute; left: 0; top: 0; width: 600px; height: 8px; border-radius: 4px; background: #F2766B; transform-origin: 0 50%; }
      #caps { position: absolute; left: 70px; right: 70px; top: 1340px; height: 160px; z-index: 20; }
      .cg { position: absolute; inset: 0; display: flex; flex-wrap: wrap; align-content: center; justify-content: center; gap: 0 16px; opacity: 0; visibility: hidden; }
      .cw { display: inline-block; font-weight: 800; font-size: 56px; line-height: 1.12; text-transform: uppercase; color: #FFF4E2; text-shadow: 3px 3px 0 #4B2A23, -3px 3px 0 #4B2A23, 3px -3px 0 #4B2A23, -3px -3px 0 #4B2A23, 0 6px 16px rgba(75, 42, 35, 0.5); }

      #s-end .escrim { position: absolute; left: 40px; width: 940px; top: 280px; height: 1180px; border-radius: 64px; background: linear-gradient(180deg, rgba(255, 244, 226, 0.8) 0%, rgba(255, 236, 206, 0.74) 100%); box-shadow: 0 0 0 6px rgba(255, 255, 255, 0.92), 0 26px 60px rgba(120, 50, 40, 0.38); }
      #s-end .content { padding: 280px 140px 460px 80px; justify-content: center; align-items: center; text-align: center; gap: 30px; }
      #e-logo { width: 600px; padding: 24px 32px; border-radius: 40px; background: #FFFFFF; box-shadow: 0 0 0 6px rgba(255, 244, 226, 0.95), 0 18px 36px rgba(120, 50, 40, 0.3); }
      #e-title { font-size: 84px; }
      #e-lead { font-weight: 800; font-size: 46px; color: #4B2A23; }
      #e-url { padding: 20px 38px; border-radius: 60px; background: #F2766B; color: #FFF4E2; font-weight: 800; font-size: 50px; box-shadow: 0 0 0 6px #FFFFFF, 0 14px 26px rgba(150, 70, 50, 0.3); }
      #e-fund { font-weight: 700; font-size: 34px; line-height: 1.3; max-width: 820px; text-wrap: balance; color: #4B2A23; }
      #e-src { font-weight: 600; font-size: 30px; line-height: 1.3; max-width: 840px; text-wrap: balance; color: #3A1F19; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="__END__" data-width="1080" data-height="1920">
      <canvas id="three" width="1080" height="1920" data-layout-ignore></canvas>

      <section id="hud" class="scene clip" data-start="0" data-duration="__D_hud__" data-track-index="1">
        <div class="content">
          <div class="chip cold" id="c-year">Το <b>2024</b></div>
          <div class="chip cold" id="c-paid"><b class="ct" id="n-paid">0</b> € σε δόσεις</div>
          <div class="stack">
            <div class="hl split" id="first">Πρώτη φορά</div>
            <div class="chip" id="c-loan">Αναπτυξιακό δάνειο · <b>7,69 εκατ. €</b> για έργα</div>
          </div>
        </div>
      </section>

      <section id="s-w" class="scene clip" data-start="__T_S4__" data-duration="__D_s-w__" data-track-index="2">
        <div class="content">
          <div class="wk" id="w-play"><div class="n" id="n-play">0</div><div class="l">παιδικές χαρές</div></div>
          <div class="wk" id="w-road"><div class="n" id="n-road">0</div><div class="l">δρόμοι</div></div>
          <div class="wk" id="w-asph"><div class="n" id="n-asph">0</div><div class="l">τ.μ. άσφαλτος</div></div>
          <div class="wk" id="w-sport"><div class="n" id="n-sport">0</div><div class="l">αθλητικοί χώροι</div></div>
        </div>
      </section>

      <section id="s-sv" class="scene clip" data-start="__T_S5__" data-duration="__D_s-sv__" data-track-index="3">
        <div class="content">
          <div class="sv" id="sv-1"><div class="n">−74.400 €</div><div class="l">/χρόνο οδοστρώματα</div></div>
          <div class="sv" id="sv-2"><div class="n">−111.600 €</div><div class="l">/χρόνο αθλητικοί χώροι</div></div>
          <div class="sv" id="sv-3"><div class="n">+</div><div class="l">παιδικές χαρές</div></div>
          <div class="sv tot" id="sv-t"><div class="n">186.000 €</div><div class="l">/χρόνο εξοικονόμηση</div></div>
          <div id="yr"><div id="yr-n">2026</div><div class="l">αποπληρωμή<br />από 2029</div></div>
          <div class="chip" id="c-today">Τα έργα: <b>από σήμερα</b></div>
        </div>
      </section>

      <section id="s-end" class="scene clip" data-start="__T_CARD__" data-duration="__D_s-end__" data-track-index="4">
        <div class="escrim" data-layout-ignore></div>
        <div class="content">
          <div id="e-logo"><img src="assets/logo.png" alt="Δήμος Παύλου Μελά" /></div>
          <div class="hl split" id="e-title">Δανειζόμαστε για να <span class="coral">χτίσουμε</span></div>
          <div id="e-lead">Δες όλα τα έργα στο</div>
          <div id="e-url">pavlosmelas.gr/erga_daneio</div>
          <div id="e-fund">7,69 εκατ. € από δάνειο · Το υπόλοιπο από ίδιους πόρους του Δήμου</div>
          <div id="e-src">Στοιχεία: απόφαση Δημοτικού Συμβουλίου 18/11/2026 · Δήμος Παύλου Μελά · pavlosmelas.gr</div>
        </div>
      </section>
      <div id="brand"><img src="assets/logo-clear.png" alt="Δήμος Παύλου Μελά" /></div>
      <div id="caps"></div>
      <div id="track" data-layout-ignore><div id="progress"></div></div>
      <audio id="mix" src="audio/mix.wav" data-start="0" data-duration="__END__" data-track-index="10" data-volume="1"></audio>
    </div>
    <script>
      window.REEL_T = __REEL_T__;
      window.REEL_W = __REEL_W__;
      window.REEL_FX = __FX__;
    </script>
__SCRIPTS__
  </body>
</html>
