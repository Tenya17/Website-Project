"""Full-bleed Interactive Liquid Glass Magnifying-Sphere Opening Screen featuring hero_stickers.jpg."""

from __future__ import annotations

import streamlit.components.v1 as components


LIQUID_GLASS_HERO_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Noto+Sans+TC:wght@400;500;600;700&display=swap');

  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }

  html, body {
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: #121212;
    font-family: 'Inter', 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
    user-select: none;
    -webkit-user-select: none;
  }

  .stage-shell {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: #121212;
    cursor: none;
  }

  canvas#liquidCanvas {
    display: block;
    width: 100%;
    height: 100%;
  }

  .lens-hint {
    position: fixed;
    left: 50%;
    bottom: 20px;
    transform: translateX(-50%);
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 8px 18px;
    border-radius: 999px;
    background: rgba(24, 24, 27, 0.72);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #E4E4E7;
    font-size: 12.5px;
    font-weight: 500;
    letter-spacing: 0.02em;
    white-space: nowrap;
    pointer-events: none;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
  }

  .lens-hint .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #34D399;
    flex-shrink: 0;
    box-shadow: 0 0 8px rgba(52, 211, 153, 0.7);
    animation: pulseDot 2.2s ease-in-out infinite;
  }

  .lens-hint kbd {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.1);
    color: #FAFAFA;
    border: 1px solid rgba(255, 255, 255, 0.14);
  }

  @keyframes pulseDot {
    0%, 100% { opacity: 0.5; transform: scale(0.9); }
    50% { opacity: 1; transform: scale(1.22); }
  }
</style>
</head>
<body>
  <div class="stage-shell" id="stageShell">
    <canvas id="liquidCanvas"></canvas>
    <div class="lens-hint">
      <span class="dot"></span>
      <span>移動液態玻璃放大鏡並點擊貼紙圖案進入系統</span>
      <kbd>Click</kbd>
      <span>進入頁面</span>
      <kbd>Scroll</kbd>
      <span>縮放鏡片</span>
    </div>
  </div>

<script>
(() => {
  const HERO_IMG_SRC = "data:image/jpeg;base64,__HERO_B64__";

  const shell = document.getElementById('stageShell');
  const canvas = document.getElementById('liquidCanvas');
  const ctx = canvas.getContext('2d', { alpha: false });

  // Persistent offscreen canvases (zero per-frame allocation)
  const bgCanvas = document.createElement('canvas');
  const bgCtx = bgCanvas.getContext('2d', { willReadFrequently: true });
  const lensCanvas = document.createElement('canvas');
  const lensCtx = lensCanvas.getContext('2d');

  let cssW = window.innerWidth || 1280;
  let cssH = window.innerHeight || 760;
  let dpr = Math.min(window.devicePixelRatio || 1, 2);
  let bgImageData = null;
  let heroLoaded = false;

  const heroImg = new Image();

  // Clickable sticker hotspots mapped directly to hero_stickers.jpg regions
  let hotspots = [];
  let hoveredHotspot = null;

  // Liquid Glass Sphere Physics State
  let lensRadiusCss = 118;
  let targetRadiusCss = 118;
  let lensX = cssW * 0.5;
  let lensY = cssH * 0.54;
  let targetX = lensX;
  let targetY = lensY;
  let vx = 0;
  let vy = 0;
  let userActive = false;
  let lastMoveTime = 0;
  let startTime = performance.now();

  // Precomputed optical refraction lookup table
  let lutRadiusPx = 0;
  let lutSize = 0;
  let lutDxR = null, lutDyR = null;
  let lutDxG = null, lutDyG = null;
  let lutDxB = null, lutDyB = null;
  let lutInside = null;
  let lutFresnel = null;
  let lensImageData = null;

  function triggerStreamlitNavigation(actionKey) {
    try {
      const parentDoc = window.parent && window.parent.document;
      if (!parentDoc) return;
      const keyedBtn = parentDoc.querySelector(`.st-key-nav_trigger_${actionKey} button`);
      if (keyedBtn) {
        keyedBtn.click();
        return;
      }
      const labelMap = {
        upload: 'NAV_TRIGGER_UPLOAD',
        sample: 'NAV_TRIGGER_SAMPLE',
        anova: 'NAV_TRIGGER_ANOVA',
        correlation: 'NAV_TRIGGER_CORRELATION',
        chisquare: 'NAV_TRIGGER_CHISQUARE',
      };
      const expected = labelMap[actionKey] || 'NAV_TRIGGER_UPLOAD';
      const allBtns = parentDoc.querySelectorAll('button');
      for (const btn of allBtns) {
        if ((btn.textContent || '').trim() === expected) {
          btn.click();
          return;
        }
      }
    } catch (err) {
      console.error('Navigation bridge error:', err);
    }
  }

  function buildRefractionLUT(radiusPx) {
    const rInt = Math.max(46, Math.round(radiusPx));
    if (rInt === lutRadiusPx && lutInside) return;
    lutRadiusPx = rInt;
    lutSize = rInt * 2 + 1;
    const total = lutSize * lutSize;

    lutDxR = new Float32Array(total);
    lutDyR = new Float32Array(total);
    lutDxG = new Float32Array(total);
    lutDyG = new Float32Array(total);
    lutDxB = new Float32Array(total);
    lutDyB = new Float32Array(total);
    lutInside = new Uint8Array(total);
    lutFresnel = new Float32Array(total);
    lensCanvas.width = lutSize;
    lensCanvas.height = lutSize;
    lensImageData = lensCtx.createImageData(lutSize, lutSize);

    for (let j = 0; j < lutSize; j++) {
      const dy = j - rInt;
      for (let i = 0; i < lutSize; i++) {
        const dx = i - rInt;
        const idx = j * lutSize + i;
        const dist = Math.sqrt(dx * dx + dy * dy);
        const rn = dist / rInt;

        if (rn <= 1.0) {
          lutInside[idx] = 1;
          const rimCurve = Math.pow(rn, 3.1);
          const factorG = Math.max(0.18, 0.68 - 0.42 * rimCurve);
          const disp = 0.052 * Math.pow(rn, 2.3);
          const factorR = Math.max(0.14, factorG - disp);
          const factorB = Math.max(0.14, factorG + disp);

          lutDxR[idx] = dx * factorR;
          lutDyR[idx] = dy * factorR;
          lutDxG[idx] = dx * factorG;
          lutDyG[idx] = dy * factorG;
          lutDxB[idx] = dx * factorB;
          lutDyB[idx] = dy * factorB;
          lutFresnel[idx] = Math.pow(rn, 3.8);
        } else {
          lutInside[idx] = 0;
        }
      }
    }
  }

  function roundRect(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y);
    c.arcTo(x + w, y, x + w, y + h, r);
    c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r);
    c.arcTo(x, y, x + w, y, r);
    c.closePath();
  }

  function drawHeroBaseScene(c, w, h) {
    // 1. Deep matte charcoal canvas matching hero_stickers.jpg (#121212)
    c.fillStyle = '#121212';
    c.fillRect(0, 0, w, h);

    // Subtle soft studio top luminance
    const topGlow = c.createRadialGradient(w * 0.5, h * 0.08, 10, w * 0.5, h * 0.25, w * 0.58);
    topGlow.addColorStop(0, 'rgba(255, 255, 255, 0.055)');
    topGlow.addColorStop(1, 'rgba(18, 18, 18, 0)');
    c.fillStyle = topGlow;
    c.fillRect(0, 0, w, h);

    // 2. Website Name & Subtitle cleanly positioned at top (ZERO overlap with stickers)
    const headerZoneH = Math.max(108, Math.min(138, h * 0.175));
    const footerZoneH = 74;
    const cx = w * 0.5;

    c.save();
    c.textAlign = 'center';
    c.textBaseline = 'middle';

    // Crisp Brand Title
    const titleSize = Math.max(28, Math.min(44, w * 0.032));
    c.font = `800 ${titleSize}px "Inter", sans-serif`;
    c.fillStyle = '#FAFAFA';
    c.fillText('ClarityBio Studio', cx, headerZoneH * 0.42);

    // Clean Chinese Subtitle cleanly spaced below (zero overlap!)
    const subSize = Math.max(13.5, Math.min(17.5, w * 0.013));
    c.font = `500 ${subSize}px "Noto Sans TC", "Inter", sans-serif`;
    c.fillStyle = '#A1A1AA';
    c.fillText('生統視覺化與可投稿繪圖工作站  ·  Interactive Biostatistics', cx, headerZoneH * 0.42 + titleSize * 0.88);
    c.restore();

    // 3. Draw hero_stickers.jpg centered & seamlessly blended into #121212
    const availW = Math.min(w * 0.88, 1180);
    const availH = Math.max(240, h - headerZoneH - footerZoneH - 18);
    const imgRatio = heroLoaded && heroImg.naturalHeight > 0
      ? (heroImg.naturalWidth / heroImg.naturalHeight)
      : (16 / 9);

    let drawW = availW;
    let drawH = drawW / imgRatio;
    if (drawH > availH) {
      drawH = availH;
      drawW = drawH * imgRatio;
    }

    const imgX = (w - drawW) * 0.5;
    const imgY = headerZoneH + (availH - drawH) * 0.5;

    if (heroLoaded) {
      c.save();
      roundRect(c, imgX, imgY, drawW, drawH, 24);
      c.clip();
      // Draw with lighten blend so dark charcoal corners fuse invisibly into #121212
      c.globalCompositeOperation = 'lighten';
      c.drawImage(heroImg, imgX, imgY, drawW, drawH);
      c.globalCompositeOperation = 'source-over';

      // Soft feathered edge vignette melting the outer 10% smoothly into #121212
      const edgeMask = c.createRadialGradient(
        imgX + drawW * 0.5, imgY + drawH * 0.5, Math.min(drawW, drawH) * 0.38,
        imgX + drawW * 0.5, imgY + drawH * 0.5, Math.max(drawW, drawH) * 0.62
      );
      edgeMask.addColorStop(0, 'rgba(18, 18, 18, 0)');
      edgeMask.addColorStop(0.75, 'rgba(18, 18, 18, 0.25)');
      edgeMask.addColorStop(1, 'rgba(18, 18, 18, 0.96)');
      c.fillStyle = edgeMask;
      c.fillRect(imgX, imgY, drawW, drawH);
      c.restore();

      // Delicate frosted glass outer hairline frame (24px radius)
      c.save();
      roundRect(c, imgX, imgY, drawW, drawH, 24);
      c.strokeStyle = 'rgba(255, 255, 255, 0.11)';
      c.lineWidth = 1.2;
      c.stroke();
      c.restore();
    }

    // 4. Map exact clickable sticker hotspots on hero_stickers.jpg (normalized [u, v] coords)
    const mapBox = (u1, v1, u2, v2, action, hint) => ({
      x: imgX + drawW * u1,
      y: imgY + drawH * v1,
      w: drawW * (u2 - u1),
      h: drawH * (v2 - v1),
      action,
      hint,
    });

    hotspots = [
      // Center Erlenmeyer Flask ("SAMPLE SIZE N > 30 · TENYA'S BIOLAB") -> Upload Data
      mapBox(0.45, 0.11, 0.66, 0.58, 'upload', '點擊進入 · 01 上傳原始資料'),
      // Bottom-Right Workstation Ticket ("TENYASTAT | INPUT → ANALYZE → PUBLISH") -> Upload Data
      mapBox(0.68, 0.53, 0.90, 0.74, 'upload', '點擊進入 · 01 上傳原始資料'),
      // Center-Bottom DNA Emblem ("TENYASTAT") -> Upload Data
      mapBox(0.32, 0.54, 0.53, 0.90, 'upload', '點擊進入 · 01 上傳原始資料'),
      // Bottom-Left Mini Window ("Streamlit · SciPy · Seaborn") -> Upload Data
      mapBox(0.17, 0.68, 0.34, 0.88, 'upload', '點擊進入 · 01 上傳原始資料'),
      // Middle-Left Ribbon ("ANOVA & t-TEST") -> One-way ANOVA Example
      mapBox(0.09, 0.42, 0.41, 0.69, 'anova', '點擊進入 · ANOVA & t 檢定範例'),
      // Top-Right Stamp ("CORRELATION & REGRESSION") -> Correlation Example
      mapBox(0.65, 0.12, 0.88, 0.52, 'correlation', '點擊進入 · 相關與迴歸分析範例'),
      // Top-Left Stamp ("TENYASTAT Normal Curve") -> Load Sample Studio
      mapBox(0.11, 0.14, 0.36, 0.46, 'sample', '點擊進入 · 載入範例直接體驗'),
      // Bottom-Center Stamp ("p < 0.01 α = 0.05 BIO-METRIC DATA") -> Chi-square Example
      mapBox(0.52, 0.60, 0.71, 0.86, 'chisquare', '點擊進入 · 卡方與精確檢定範例'),
      // Top-Center Circle ("REJECT THE NULL HYPOTHESIS") -> Sample Studio
      mapBox(0.34, 0.12, 0.51, 0.43, 'sample', '點擊進入 · 統計檢定工作站'),
    ];
  }

  function findHotspotAt(px, py) {
    for (const hs of hotspots) {
      if (px >= hs.x && px <= hs.x + hs.w && py >= hs.y && py <= hs.y + hs.h) {
        return hs;
      }
    }
    return null;
  }

  function resize() {
    cssW = Math.max(320, window.innerWidth);
    cssH = Math.max(360, window.innerHeight);
    dpr = Math.min(window.devicePixelRatio || 1, 2);

    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    bgCanvas.width = canvas.width;
    bgCanvas.height = canvas.height;

    bgCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawHeroBaseScene(bgCtx, cssW, cssH);
    bgImageData = bgCtx.getImageData(0, 0, bgCanvas.width, bgCanvas.height);

    if (!userActive) {
      lensX = cssW * 0.52;
      lensY = cssH * 0.52;
      targetX = lensX;
      targetY = lensY;
    }
    buildRefractionLUT(lensRadiusCss * dpr);
  }

  function sampleChannel(src, w, h, fx, fy, chOffset) {
    const ix = fx < 0 ? 0 : (fx >= w - 1 ? w - 2 : fx | 0);
    const iy = fy < 0 ? 0 : (fy >= h - 1 ? h - 2 : fy | 0);
    const tx = fx - ix;
    const ty = fy - iy;
    const row0 = (iy * w + ix) * 4 + chOffset;
    const row1 = row0 + w * 4;
    const c00 = src[row0];
    const c10 = src[row0 + 4];
    const c01 = src[row1];
    const c11 = src[row1 + 4];
    return (c00 * (1 - tx) + c10 * tx) * (1 - ty) + (c01 * (1 - tx) + c11 * tx) * ty;
  }

  function render(now) {
    const idleSec = (now - lastMoveTime) / 1000;
    if (!userActive || idleSec > 6.5) {
      const t = (now - startTime) * 0.00052;
      targetX = cssW * 0.5 + Math.sin(t) * (cssW * 0.23);
      targetY = cssH * 0.54 + Math.sin(t * 2.0) * (cssH * 0.14);
    }

    const stiffness = 0.15;
    const damping = 0.72;
    vx = (vx + (targetX - lensX) * stiffness) * damping;
    vy = (vy + (targetY - lensY) * stiffness) * damping;
    lensX += vx;
    lensY += vy;

    if (Math.abs(targetRadiusCss - lensRadiusCss) > 0.2) {
      lensRadiusCss += (targetRadiusCss - lensRadiusCss) * 0.18;
      buildRefractionLUT(lensRadiusCss * dpr);
    }

    hoveredHotspot = userActive ? findHotspotAt(lensX, lensY) : null;

    // 1. Base hero canvas
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(bgCanvas, 0, 0);

    const cxPx = lensX * dpr;
    const cyPx = lensY * dpr;
    const rPx = lutRadiusPx;

    // 2. Soft dark ambient shadow beneath floating glass sphere
    ctx.save();
    ctx.beginPath();
    ctx.arc(cxPx + 3 * dpr, cyPx + 14 * dpr, rPx * 0.96, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 0, 0, 0.45)';
    ctx.filter = `blur(${Math.round(16 * dpr)}px)`;
    ctx.fill();
    ctx.restore();

    // 3. Real-time optical refraction + subtle RGB dispersion of hero_stickers.jpg
    if (bgImageData && lensImageData) {
      const src = bgImageData.data;
      const dst = lensImageData.data;
      const bw = bgImageData.width;
      const bh = bgImageData.height;
      const total = lutSize * lutSize;

      for (let idx = 0; idx < total; idx++) {
        const p = idx * 4;
        if (!lutInside[idx]) {
          dst[p + 3] = 0;
          continue;
        }
        const rx = cxPx + lutDxR[idx];
        const ry = cyPx + lutDyR[idx];
        const gx = cxPx + lutDxG[idx];
        const gy = cyPx + lutDyG[idx];
        const bx = cxPx + lutDxB[idx];
        const by = cyPx + lutDyB[idx];

        const rVal = sampleChannel(src, bw, bh, rx, ry, 0);
        const gVal = sampleChannel(src, bw, bh, gx, gy, 1);
        const bVal = sampleChannel(src, bw, bh, bx, by, 2);

        const fresnel = lutFresnel[idx] * 34;
        dst[p]     = rVal + fresnel > 255 ? 255 : rVal + fresnel;
        dst[p + 1] = gVal + fresnel > 255 ? 255 : gVal + fresnel;
        dst[p + 2] = bVal + fresnel > 255 ? 255 : bVal + fresnel;
        dst[p + 3] = 255;
      }

      lensCtx.putImageData(lensImageData, 0, 0);

      ctx.save();
      ctx.beginPath();
      ctx.arc(cxPx, cyPx, rPx - 0.5, 0, Math.PI * 2);
      ctx.clip();
      ctx.drawImage(lensCanvas, Math.round(cxPx - rPx), Math.round(cyPx - rPx));

      // Subtle inner glass luminance
      const innerTint = ctx.createRadialGradient(
        cxPx - rPx * 0.34, cyPx - rPx * 0.34, rPx * 0.08,
        cxPx, cyPx, rPx
      );
      innerTint.addColorStop(0, 'rgba(255, 255, 255, 0.16)');
      innerTint.addColorStop(0.6, 'rgba(255, 255, 255, 0.01)');
      innerTint.addColorStop(1, 'rgba(255, 255, 255, 0.24)');
      ctx.fillStyle = innerTint;
      ctx.fillRect(cxPx - rPx, cyPx - rPx, rPx * 2, rPx * 2);

      // Curved top-left specular arc
      ctx.beginPath();
      ctx.ellipse(cxPx - rPx * 0.30, cyPx - rPx * 0.34, rPx * 0.36, rPx * 0.15, -Math.PI / 4.2, 0, Math.PI * 2);
      const specGrad = ctx.createLinearGradient(cxPx - rPx * 0.55, cyPx - rPx * 0.55, cxPx - rPx * 0.05, cyPx - rPx * 0.10);
      specGrad.addColorStop(0, 'rgba(255, 255, 255, 0.45)');
      specGrad.addColorStop(1, 'rgba(255, 255, 255, 0.0)');
      ctx.fillStyle = specGrad;
      ctx.fill();

      // Delicate bottom-right caustic arc
      ctx.beginPath();
      ctx.arc(cxPx, cyPx, rPx * 0.90, 0.15 * Math.PI, 0.48 * Math.PI);
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.42)';
      ctx.lineWidth = 2.2 * dpr;
      ctx.lineCap = 'round';
      ctx.stroke();

      ctx.restore();

      // 4. Crisp outer Liquid Glass rim border (turns luminous mint-white when hovering a clickable sticker)
      ctx.save();
      ctx.beginPath();
      ctx.arc(cxPx, cyPx, rPx - 0.8 * dpr, 0, Math.PI * 2);
      ctx.strokeStyle = hoveredHotspot ? 'rgba(52, 211, 153, 0.92)' : 'rgba(255, 255, 255, 0.62)';
      ctx.lineWidth = (hoveredHotspot ? 2.4 : 1.5) * dpr;
      ctx.stroke();

      // Floating subtle action caption right below the magnifying glass when hovering a sticker
      if (hoveredHotspot) {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        const tagText = hoveredHotspot.hint;
        ctx.font = '600 12.5px "Noto Sans TC", "Inter", sans-serif';
        const tw = ctx.measureText(tagText).width + 28;
        const th = 30;
        let tx = lensX - tw / 2;
        tx = Math.max(16, Math.min(cssW - tw - 16, tx));
        let ty = lensY + lensRadiusCss + 14;
        if (ty + th > cssH - 68) ty = lensY - lensRadiusCss - th - 14;

        roundRect(ctx, tx, ty, tw, th, 15);
        ctx.fillStyle = 'rgba(244, 244, 245, 0.95)';
        ctx.fill();
        ctx.fillStyle = '#121212';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(tagText, tx + tw / 2, ty + th / 2);
      }
      ctx.restore();
    }

    requestAnimationFrame(render);
  }

  function updatePointer(clientX, clientY) {
    const rect = shell.getBoundingClientRect();
    targetX = Math.max(30, Math.min(cssW - 30, clientX - rect.left));
    targetY = Math.max(30, Math.min(cssH - 30, clientY - rect.top));
    userActive = true;
    lastMoveTime = performance.now();
  }

  shell.addEventListener('pointermove', (e) => updatePointer(e.clientX, e.clientY));

  shell.addEventListener('pointerdown', (e) => {
    updatePointer(e.clientX, e.clientY);
    const rect = shell.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const clickY = e.clientY - rect.top;
    const hit = findHotspotAt(clickX, clickY) || findHotspotAt(lensX, lensY);
    if (hit) {
      triggerStreamlitNavigation(hit.action);
      return;
    }
    // Gentle glass pulse when clicking dark background outside stickers
    targetRadiusCss = Math.min(165, targetRadiusCss + 12);
    setTimeout(() => { targetRadiusCss = Math.max(88, targetRadiusCss - 12); }, 170);
  });

  shell.addEventListener('wheel', (e) => {
    e.preventDefault();
    targetRadiusCss = Math.max(76, Math.min(172, targetRadiusCss - Math.sign(e.deltaY) * 10));
    userActive = true;
    lastMoveTime = performance.now();
  }, { passive: false });

  heroImg.onload = () => {
    heroLoaded = true;
    resize();
  };
  heroImg.src = HERO_IMG_SRC;

  const init = () => {
    resize();
    requestAnimationFrame(render);
  };

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(init);
  } else {
    init();
  }
  window.addEventListener('resize', resize);
})();
</script>
</body>
</html>
""".strip()


def render_liquid_glass_hero_intro(hero_b64: str) -> None:
    """Render the full-bleed Liquid Glass magnifying-sphere opening screen over hero_stickers.jpg."""
    html_doc = LIQUID_GLASS_HERO_TEMPLATE.replace("__HERO_B64__", hero_b64)
    components.html(html_doc, height=900, scrolling=False)
