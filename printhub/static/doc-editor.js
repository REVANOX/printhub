/* PrintHub Smart Document Scanner & Editor (Phase 1+2)
 * - Primary source: high-resolution native photo (<input type="file" accept="image/*" capture="environment">)
 * - Edge detection: OpenCV.js 800px -> Gray -> GaussianBlur(5x5) -> Canny(50,150) -> Dilate(3x3) -> findContours -> approxPolyDP(2%) -> convex quad >= 20%
 * - Alternative engine: jscanify (selectable for side-by-side comparison)
 * - Shadow correction: OpenCV GaussianBlur(sigma=25) + cv.divide(gray, bg, dst, 255)
 * - Modes: original (Farbe), gray (Graustufen, Default), bw (Schwarz-Weiß, adaptives Thresholding)
 * - 100% local in browser; zero external CDNs or cloud APIs
 */
(() => {
  let pages = []; // [{ id, originalCanvas, corners, rotDeg, filterMode, brightness, contrast, editedCanvas }]
  let activeIdx = -1;
  let cropMode = false;
  let dragIdx = -1;
  let dragEdge = -1;
  let dragStartPos = null;
  let dragStartCorners = null;
  let detectEngine = "opencv"; // "opencv" | "jscanify"
  let jscanifyPromise = null;
  let camStream = null;
  let camTimer = null;
  let lastCamCorners = null;
  let camStableFrames = 0;

  const $ = (id) => document.getElementById(id);

  function defaultCorners() {
    return [
      { x: 0.03, y: 0.03 },
      { x: 0.97, y: 0.03 },
      { x: 0.97, y: 0.97 },
      { x: 0.03, y: 0.97 },
    ];
  }

  function currentPage() {
    return activeIdx >= 0 && activeIdx < pages.length ? pages[activeIdx] : null;
  }

  function orderCorners(pts) {
    // Returns [topLeft, topRight, bottomRight, bottomLeft]
    const bySum = pts.slice().sort((a, b) => (a.x + a.y) - (b.x + b.y));
    const tl = bySum[0];
    const br = bySum[3];
    const mid = [bySum[1], bySum[2]].sort((a, b) => (a.y - a.x) - (b.y - b.x));
    const tr = mid[0];
    const bl = mid[1];
    return [tl, tr, br, bl];
  }

  function polyArea(pts) {
    let a = 0;
    for (let i = 0; i < pts.length; i++) {
      const j = (i + 1) % pts.length;
      a += pts[i].x * pts[j].y - pts[j].x * pts[i].y;
    }
    return Math.abs(a) / 2;
  }

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const ex = document.querySelector(`script[src="${src}"]`);
      if (ex) {
        if (ex.dataset.loaded === "1") return resolve();
        ex.addEventListener("load", resolve);
        ex.addEventListener("error", reject);
        return;
      }
      const s = document.createElement("script");
      s.src = src;
      s.async = true;
      s.onload = () => { s.dataset.loaded = "1"; resolve(); };
      s.onerror = () => reject(new Error("Fehler beim Laden von " + src));
      document.head.appendChild(s);
    });
  }

  function ensureOpenCv(statusCb) {
    if (window.cv && window.cv.Mat && window.jscanify) {
      return Promise.resolve({ cv: window.cv, jscanify: new window.jscanify() });
    }
    if (jscanifyPromise) return jscanifyPromise;
    jscanifyPromise = (async () => {
      statusCb?.("Lade lokale OpenCV-Engine (einmalig)...");
      await loadScript("/static/vendor/jscanify.js");
      await loadScript("/static/vendor/opencv.js");
      if (!window.cv || !window.cv.Mat) {
        await new Promise((resolve) => {
          const check = () => {
            if (window.cv && window.cv.Mat) return resolve();
            setTimeout(check, 60);
          };
          if (window.cv) window.cv.onRuntimeInitialized = resolve;
          check();
        });
      }
      return { cv: window.cv, jscanify: new window.jscanify() };
    })().catch((err) => { jscanifyPromise = null; throw err; });
    return jscanifyPromise;
  }

  function detectEdgesOpenCv(cv, canvas) {
    // Pipeline: ~800px -> Grayscale -> GaussianBlur 5x5 -> Canny(50,150) -> Dilate 3x3 -> findContours -> approxPolyDP(2%) -> convex quad >= 20%
    const maxDim = 800;
    const scale = Math.min(1, maxDim / Math.max(canvas.width, canvas.height));
    const dw = Math.max(80, Math.round(canvas.width * scale));
    const dh = Math.max(80, Math.round(canvas.height * scale));
    const work = document.createElement("canvas");
    work.width = dw;
    work.height = dh;
    work.getContext("2d").drawImage(canvas, 0, 0, dw, dh);

    let src = null, gray = null, blurred = null, edges = null, dilated = null, kernel = null, contours = null, hierarchy = null;
    try {
      src = cv.imread(work);
      gray = new cv.Mat();
      cv.cvtColor(src, gray, cv.COLOR_RGBA2GRAY);

      const meanScalar = cv.mean(gray);
      const meanLuma = meanScalar[0];

      blurred = new cv.Mat();
      cv.GaussianBlur(gray, blurred, new cv.Size(5, 5), 0);

      edges = new cv.Mat();
      cv.Canny(blurred, edges, 50, 150);

      kernel = cv.Mat.ones(3, 3, cv.CV_8U);
      dilated = new cv.Mat();
      cv.dilate(edges, dilated, kernel);

      contours = new cv.MatVector();
      hierarchy = new cv.Mat();
      cv.findContours(dilated, contours, hierarchy, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE);

      const frameArea = dw * dh;
      let bestQuad = null;
      let bestArea = 0;

      for (let i = 0; i < contours.size(); i++) {
        const cnt = contours.get(i);
        const area = cv.contourArea(cnt);
        if (area < frameArea * 0.20) {
          cnt.delete();
          continue;
        }
        const peri = cv.arcLength(cnt, true);
        const approx = new cv.Mat();
        cv.approxPolyDP(cnt, approx, 0.02 * peri, true);
        if (approx.rows === 4 && cv.isContourConvex(approx) && area > bestArea) {
          const pts = [];
          for (let r = 0; r < 4; r++) {
            pts.push({ x: approx.data32S[r * 2] / dw, y: approx.data32S[r * 2 + 1] / dh });
          }
          const ordered = orderCorners(pts);
          // Reject degenerate quads hugging < 0.8% outside frame on all edges? Keep plausible docs.
          if (polyArea(ordered) >= 0.20 && polyArea(ordered) <= 0.98) {
            bestArea = area;
            bestQuad = ordered;
          }
        }
        approx.delete();
        cnt.delete();
      }

      return { corners: bestQuad, areaRatio: bestArea / frameArea, meanLuma };
    } catch (_e) {
      return { corners: null, areaRatio: 0, meanLuma: 128 };
    } finally {
      src?.delete(); gray?.delete(); blurred?.delete(); edges?.delete();
      dilated?.delete(); kernel?.delete(); contours?.delete(); hierarchy?.delete();
    }
  }

  function detectEdgesJscanify(cv, jsc, canvas) {
    const maxDim = 640;
    const scale = Math.min(1, maxDim / Math.max(canvas.width, canvas.height));
    const dw = Math.max(80, Math.round(canvas.width * scale));
    const dh = Math.max(80, Math.round(canvas.height * scale));
    const work = document.createElement("canvas");
    work.width = dw;
    work.height = dh;
    work.getContext("2d").drawImage(canvas, 0, 0, dw, dh);
    let mat = null, contour = null;
    try {
      mat = cv.imread(work);
      contour = jsc.findPaperContour(mat);
      if (!contour) return { corners: null, areaRatio: 0, meanLuma: 128 };
      const pts = jsc.getCornerPoints(contour, mat);
      const { topLeftCorner: tl, topRightCorner: tr, bottomRightCorner: br, bottomLeftCorner: bl } = pts || {};
      if (!tl || !tr || !br || !bl) return { corners: null, areaRatio: 0, meanLuma: 128 };
      const ordered = orderCorners([
        { x: Math.max(0.005, Math.min(0.995, tl.x / dw)), y: Math.max(0.005, Math.min(0.995, tl.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, tr.x / dw)), y: Math.max(0.005, Math.min(0.995, tr.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, br.x / dw)), y: Math.max(0.005, Math.min(0.995, br.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, bl.x / dw)), y: Math.max(0.005, Math.min(0.995, bl.y / dh)) },
      ]);
      const ar = polyArea(ordered);
      return { corners: ar >= 0.20 ? ordered : null, areaRatio: ar, meanLuma: 128 };
    } catch (_e) {
      return { corners: null, areaRatio: 0, meanLuma: 128 };
    } finally {
      contour?.delete(); mat?.delete();
    }
  }

  function runDetect(cv, jsc, canvas) {
    if (detectEngine === "jscanify") return detectEdgesJscanify(cv, jsc, canvas);
    return detectEdgesOpenCv(cv, canvas);
  }

  function solveLinear(A, b) {
    const n = b.length;
    const M = A.map((row, i) => row.concat([b[i]]));
    for (let i = 0; i < n; i++) {
      let maxR = i;
      for (let k = i + 1; k < n; k++) if (Math.abs(M[k][i]) > Math.abs(M[maxR][i])) maxR = k;
      [M[i], M[maxR]] = [M[maxR], M[i]];
      const piv = M[i][i];
      if (Math.abs(piv) < 1e-10) return null;
      for (let j = i; j <= n; j++) M[i][j] /= piv;
      for (let k = 0; k < n; k++) {
        if (k === i) continue;
        const f = M[k][i];
        for (let j = i; j <= n; j++) M[k][j] -= f * M[i][j];
      }
    }
    return M.map((r) => r[n]);
  }

  function buildProcessedCanvas(pg) {
    if (!pg || !pg.originalCanvas) return null;
    const srcCanvas = pg.originalCanvas;
    const sw = srcCanvas.width, sh = srcCanvas.height;
    const pts = pg.corners.map((c) => ({ x: c.x * sw, y: c.y * sh }));
    const topW = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
    const botW = Math.hypot(pts[2].x - pts[3].x, pts[2].y - pts[3].y);
    const leftH = Math.hypot(pts[3].x - pts[0].x, pts[3].y - pts[0].y);
    const rightH = Math.hypot(pts[2].x - pts[1].x, pts[2].y - pts[1].y);

    // Keep high original resolution (cap only extreme > 2600px for mobile memory safety)
    let dw = Math.max(120, Math.round(Math.max(topW, botW)));
    let dh = Math.max(120, Math.round(Math.max(leftH, rightH)));
    const maxOut = 2600;
    if (Math.max(dw, dh) > maxOut) {
      const s = maxOut / Math.max(dw, dh);
      dw = Math.round(dw * s);
      dh = Math.round(dh * s);
    }

    const out = document.createElement("canvas");
    out.width = dw;
    out.height = dh;

    // Prefer OpenCV warpPerspective if runtime is loaded (fast & exact)
    if (window.cv && window.cv.Mat) {
      let src = null, dst = null, srcTri = null, dstTri = null, M = null;
      try {
        src = window.cv.imread(srcCanvas);
        dst = new window.cv.Mat();
        srcTri = window.cv.matFromArray(4, 1, window.cv.CV_32FC2, [
          pts[0].x, pts[0].y, pts[1].x, pts[1].y, pts[2].x, pts[2].y, pts[3].x, pts[3].y,
        ]);
        dstTri = window.cv.matFromArray(4, 1, window.cv.CV_32FC2, [0, 0, dw - 1, 0, dw - 1, dh - 1, 0, dh - 1]);
        M = window.cv.getPerspectiveTransform(srcTri, dstTri);
        window.cv.warpPerspective(src, dst, M, new window.cv.Size(dw, dh), window.cv.INTER_LINEAR, window.cv.BORDER_REPLICATE);
        window.cv.imshow(out, dst);
      } catch (_e) {
        out.getContext("2d").drawImage(srcCanvas, 0, 0, dw, dh);
      } finally {
        src?.delete(); dst?.delete(); srcTri?.delete(); dstTri?.delete(); M?.delete();
      }
    } else {
      // Pure JS bilinear homography fallback (before OpenCV finishes loading)
      const A = [], b = [];
      const dstPts = [{ x: 0, y: 0 }, { x: dw - 1, y: 0 }, { x: dw - 1, y: dh - 1 }, { x: 0, y: dh - 1 }];
      for (let i = 0; i < 4; i++) {
        const u = dstPts[i].x, v = dstPts[i].y, x = pts[i].x, y = pts[i].y;
        A.push([u, v, 1, 0, 0, 0, -x * u, -x * v]); b.push(x);
        A.push([0, 0, 0, u, v, 1, -y * u, -y * v]); b.push(y);
      }
      const h = solveLinear(A, b);
      const oCtx = out.getContext("2d");
      if (h) {
        const sData = srcCanvas.getContext("2d").getImageData(0, 0, sw, sh).data;
        const oImg = oCtx.createImageData(dw, dh);
        const od = oImg.data;
        for (let y = 0; y < dh; y++) {
          for (let x = 0; x < dw; x++) {
            const den = h[6] * x + h[7] * y + 1;
            const cx = Math.max(0, Math.min(sw - 1, (h[0] * x + h[1] * y + h[2]) / den));
            const cy = Math.max(0, Math.min(sh - 1, (h[3] * x + h[4] * y + h[5]) / den));
            const x0 = cx | 0, y0 = cy | 0;
            const x1 = Math.min(sw - 1, x0 + 1), y1 = Math.min(sh - 1, y0 + 1);
            const fx = cx - x0, fy = cy - y0;
            const w00 = (1 - fx) * (1 - fy), w10 = fx * (1 - fy), w01 = (1 - fx) * fy, w11 = fx * fy;
            const i00 = (y0 * sw + x0) * 4, i10 = (y0 * sw + x1) * 4, i01 = (y1 * sw + x0) * 4, i11 = (y1 * sw + x1) * 4;
            const di = (y * dw + x) * 4;
            od[di] = sData[i00] * w00 + sData[i10] * w10 + sData[i01] * w01 + sData[i11] * w11;
            od[di + 1] = sData[i00 + 1] * w00 + sData[i10 + 1] * w10 + sData[i01 + 1] * w01 + sData[i11 + 1] * w11;
            od[di + 2] = sData[i00 + 2] * w00 + sData[i10 + 2] * w10 + sData[i01 + 2] * w01 + sData[i11 + 2] * w11;
            od[di + 3] = 255;
          }
        }
        oCtx.putImageData(oImg, 0, 0);
      } else {
        oCtx.drawImage(srcCanvas, 0, 0, dw, dh);
      }
    }

    // Rotate
    let fin = out;
    const normRot = ((pg.rotDeg % 360) + 360) % 360;
    if (normRot !== 0) {
      const rc = document.createElement("canvas");
      const swap = normRot === 90 || normRot === 270;
      rc.width = swap ? dh : dw;
      rc.height = swap ? dw : dh;
      const rCtx = rc.getContext("2d");
      rCtx.translate(rc.width / 2, rc.height / 2);
      rCtx.rotate((normRot * Math.PI) / 180);
      rCtx.drawImage(out, -dw / 2, -dh / 2);
      fin = rc;
    }

    // Shadow removal (OpenCV GaussianBlur sigma=25 + cv.divide scale=255) & modes
    if (pg.filterMode === "gray" || pg.filterMode === "bw") {
      if (window.cv && window.cv.Mat) {
        let m = null, g = null, bg = null, norm = null, bwMat = null;
        try {
          m = window.cv.imread(fin);
          g = new window.cv.Mat();
          window.cv.cvtColor(m, g, window.cv.COLOR_RGBA2GRAY);
          bg = new window.cv.Mat();
          // Shadow correction: divide grayscale by heavily blurred copy (sigma=25), scale=255
          window.cv.GaussianBlur(g, bg, new window.cv.Size(0, 0), 25);
          norm = new window.cv.Mat();
          window.cv.divide(g, bg, norm, 255);
          if (pg.filterMode === "bw") {
            bwMat = new window.cv.Mat();
            window.cv.adaptiveThreshold(norm, bwMat, 255, window.cv.ADAPTIVE_THRESH_GAUSSIAN_C, window.cv.THRESH_BINARY, 31, 14);
            window.cv.imshow(fin, bwMat);
          } else {
            window.cv.imshow(fin, norm);
          }
        } catch (_e) {
          /* fallback below */
        } finally {
          m?.delete(); g?.delete(); bg?.delete(); norm?.delete(); bwMat?.delete();
        }
      }
    }

    // Apply brightness & contrast adjustments
    if (pg.brightness !== 0 || pg.contrast !== 0) {
      const ctx = fin.getContext("2d");
      const img = ctx.getImageData(0, 0, fin.width, fin.height);
      const d = img.data;
      const cf = (259 * (pg.contrast + 255)) / (255 * (259 - pg.contrast));
      for (let i = 0; i < d.length; i += 4) {
        d[i] = Math.max(0, Math.min(255, cf * (d[i] + pg.brightness - 128) + 128));
        d[i + 1] = Math.max(0, Math.min(255, cf * (d[i + 1] + pg.brightness - 128) + 128));
        d[i + 2] = Math.max(0, Math.min(255, cf * (d[i + 2] + pg.brightness - 128) + 128));
      }
      ctx.putImageData(img, 0, 0);
    }

    pg.editedCanvas = fin;
    return fin;
  }

  function renderPagesStrip() {
    const strip = $("edPagesStrip");
    if (!strip) return;
    strip.innerHTML = "";
    pages.forEach((pg, idx) => {
      const thumbCanvas = pg.editedCanvas || pg.originalCanvas;
      const url = thumbCanvas.toDataURL("image/jpeg", 0.65);
      const card = document.createElement("div");
      card.style.cssText = `border:2px solid ${idx === activeIdx ? "var(--accent)" : "var(--border)"};border-radius:10px;padding:4px;background:var(--surface-2);width:88px;cursor:pointer;display:flex;flex-direction:column;gap:4px;`;
      card.innerHTML = `<img src="${url}" style="width:100%;height:96px;object-fit:cover;border-radius:6px;display:block;"><div style="font-size:11px;font-weight:700;text-align:center;">Seite ${idx + 1}</div><div style="display:flex;justify-content:space-between;gap:2px;"></div>`;
      card.querySelector("img").onclick = () => { activeIdx = idx; cropMode = false; syncControls(); render(); };
      const bar = card.lastElementChild;
      const mkBtn = (txt, fn) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "mini-btn"; b.style.cssText = "padding:1px 5px;font-size:10px;"; b.textContent = txt;
        b.onclick = (e) => { e.stopPropagation(); fn(); };
        return b;
      };
      if (idx > 0) bar.appendChild(mkBtn("←", () => { [pages[idx - 1], pages[idx]] = [pages[idx], pages[idx - 1]]; activeIdx = idx - 1; renderPagesStrip(); }));
      bar.appendChild(mkBtn("✕", () => {
        pages.splice(idx, 1);
        activeIdx = Math.min(activeIdx, pages.length - 1);
        if (!pages.length) {
          $("docEditorCard").style.display = "none";
          $("scanPrintBtn").disabled = true;
          $("scanDlBtn").disabled = true;
        }
        renderPagesStrip();
        if (pages.length) { syncControls(); render(); }
      }));
      if (idx < pages.length - 1) bar.appendChild(mkBtn("→", () => { [pages[idx], pages[idx + 1]] = [pages[idx + 1], pages[idx]]; activeIdx = idx + 1; renderPagesStrip(); }));
      strip.appendChild(card);
    });
  }

  function syncControls() {
    const pg = currentPage();
    if (!pg) return;
    if ($("edFilter")) $("edFilter").value = pg.filterMode;
    if ($("edBright")) { $("edBright").value = String(pg.brightness); $("edBrightVal").textContent = String(pg.brightness); }
    if ($("edContrast")) { $("edContrast").value = String(pg.contrast); $("edContrastVal").textContent = String(pg.contrast); }
    if ($("edDetectEngine")) $("edDetectEngine").value = detectEngine;
  }

  function render() {
    const pg = currentPage();
    const cv = $("docEditCanvas");
    if (!cv || !pg) return;
    const cropBtn = $("edCropBtn");
    if (cropBtn) {
      cropBtn.textContent = cropMode ? "Zuschnitt anwenden" : "Ecken / Zuschneiden";
      cropBtn.className = cropMode ? "btn btn-primary" : "btn btn-secondary";
    }
    if (cropMode) {
      const w = pg.originalCanvas.width, h = pg.originalCanvas.height;
      cv.width = w; cv.height = h;
      const ctx = cv.getContext("2d");
      ctx.drawImage(pg.originalCanvas, 0, 0);
      const pts = pg.corners.map((c) => ({ x: c.x * w, y: c.y * h }));
      ctx.save();
      ctx.fillStyle = "rgba(15,23,42,0.58)";
      ctx.beginPath(); ctx.rect(0, 0, w, h);
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath(); ctx.fill("evenodd");
      ctx.restore();
      ctx.strokeStyle = "#22c55e"; ctx.lineWidth = Math.max(4, w * 0.005);
      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath(); ctx.stroke();

      const el = Math.max(24, w * 0.045), et = Math.max(8, w * 0.012);
      for (let e = 0; e < 4; e++) {
        const a = pts[e], b = pts[(e + 1) % 4];
        const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
        ctx.save(); ctx.translate(mx, my); ctx.rotate(Math.atan2(b.y - a.y, b.x - a.x));
        ctx.fillStyle = dragEdge === e ? "#38bdf8" : "#22c55e";
        ctx.strokeStyle = "#fff"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(-el / 2, -et / 2, el, et, et / 2); ctx.fill(); ctx.stroke();
        ctx.restore();
      }
      const r = Math.max(16, w * 0.025);
      pts.forEach((p, i) => {
        ctx.fillStyle = dragIdx === i ? "#38bdf8" : "#22c55e";
        ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = "#fff"; ctx.lineWidth = 3; ctx.stroke();
      });
      // Zoom loupe while dragging a corner
      if (dragIdx !== -1) {
        const dp = pts[dragIdx];
        const lr = Math.max(70, w * 0.12);
        const lx = dp.x < w / 2 ? w - lr - 20 : lr + 20;
        const ly = lr + 20;
        const box = lr * 0.5;
        ctx.save();
        ctx.beginPath(); ctx.arc(lx, ly, lr, 0, Math.PI * 2); ctx.clip();
        ctx.fillStyle = "#000"; ctx.fillRect(lx - lr, ly - lr, lr * 2, lr * 2);
        ctx.drawImage(pg.originalCanvas, dp.x - box, dp.y - box, box * 2, box * 2, lx - lr, ly - lr, lr * 2, lr * 2);
        ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(lx - 14, ly); ctx.lineTo(lx + 14, ly); ctx.moveTo(lx, ly - 14); ctx.lineTo(lx, ly + 14); ctx.stroke();
        ctx.restore();
        ctx.strokeStyle = "#fff"; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(lx, ly, lr, 0, Math.PI * 2); ctx.stroke();
      }
      return;
    }

    const edited = buildProcessedCanvas(pg);
    if (!edited) return;
    cv.width = edited.width; cv.height = edited.height;
    cv.getContext("2d").drawImage(edited, 0, 0);
    renderPagesStrip();
  }

  async function fileToCanvas(file) {
    try {
      if (typeof createImageBitmap === "function") {
        const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
        const c = document.createElement("canvas");
        c.width = bmp.width; c.height = bmp.height;
        c.getContext("2d").drawImage(bmp, 0, 0);
        bmp.close?.();
        return c;
      }
    } catch (_e) {}
    return new Promise((resolve, reject) => {
      const u = URL.createObjectURL(file);
      const im = new Image();
      im.onload = () => {
        const c = document.createElement("canvas");
        c.width = im.naturalWidth || im.width; c.height = im.naturalHeight || im.height;
        c.getContext("2d").drawImage(im, 0, 0);
        URL.revokeObjectURL(u); resolve(c);
      };
      im.onerror = (err) => { URL.revokeObjectURL(u); reject(err); };
      im.src = u;
    });
  }

  async function addImageFiles(files) {
    const imgFiles = Array.from(files || []);
    if (!imgFiles.length) return;
    let engine = null;
    try {
      engine = await ensureOpenCv((msg) => window.toast?.(msg, true));
    } catch (_e) {}

    for (const file of imgFiles) {
      const orig = await fileToCanvas(file);
      let corners = defaultCorners();
      if (engine) {
        const det = runDetect(engine.cv, engine.jscanify, orig);
        if (det.corners) corners = det.corners;
      }
      pages.push({
        id: Date.now() + "_" + Math.random().toString(36).slice(2, 6),
        originalCanvas: orig,
        corners,
        rotDeg: 0,
        filterMode: "gray", // Grayscale + shadow removal as default
        brightness: 0,
        contrast: 0,
        editedCanvas: null,
      });
    }
    activeIdx = pages.length - 1;
    cropMode = false;
    if ($("docEditorCard")) $("docEditorCard").style.display = "block";
    if ($("scanPrintBtn")) $("scanPrintBtn").disabled = false;
    if ($("scanDlBtn")) $("scanDlBtn").disabled = false;
    syncControls();
    render();
    $("docEditorCard")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function autoDetectCurrentEdges() {
    const pg = currentPage();
    if (!pg) return;
    const btn = $("edAutoCropBtn");
    if (btn) btn.textContent = "Suche...";
    try {
      const engine = await ensureOpenCv((msg) => window.toast?.(msg, true));
      const det = runDetect(engine.cv, engine.jscanify, pg.originalCanvas);
      if (det.corners) {
        pg.corners = det.corners;
        cropMode = false;
        render();
        window.toast?.(`Dokumentkanten erkannt (${detectEngine})`, true);
      } else {
        cropMode = true;
        render();
        window.toast?.("Keine sicheren Kanten gefunden – bitte manuell ziehen.", false);
      }
    } catch (err) {
      window.toast?.("OpenCV-Fehler: " + (err.message || err), false);
    } finally {
      if (btn) btn.textContent = "Auto-Kanten";
    }
  }

  async function submitPages(action) {
    if (!pages.length) return false;
    if (cropMode) { cropMode = false; render(); }
    const fd = new FormData();
    for (let i = 0; i < pages.length; i++) {
      const c = pages[i].editedCanvas || buildProcessedCanvas(pages[i]);
      const blob = await new Promise((res) => c.toBlob(res, "image/jpeg", 0.94));
      fd.append("file_" + i, blob, `scan_${i + 1}.jpg`);
    }
    fd.append("autocrop", "0");
    fd.append("enhance", "0");
    fd.append("bw", "0");
    fd.append("action", action);

    const r = await fetch("/scan/process", { method: "POST", body: fd });
    if (action === "download") {
      if (!r.ok) return false;
      const b = await r.blob();
      const u = URL.createObjectURL(b);
      const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click();
      URL.revokeObjectURL(u);
      return true;
    }
    if (action === "archive") {
      const d = await r.json();
      window.toast?.(d.ok ? "Im Dokumentenarchiv gespeichert!" : (d.error || "Fehler"), d.ok);
      if (d.ok && window.loadDocuments) window.loadDocuments();
      return d.ok;
    }
    if (action === "paperless") {
      if (!r.ok) return false;
      const b = await r.blob();
      const pfd = new FormData();
      pfd.append("file", b, "printhub_scan.pdf");
      const pr = await fetch("/api/paperless/send", { method: "POST", body: pfd });
      const pd = await pr.json();
      window.toast?.(pd.ok ? (pd.message || "An Paperless gesendet!") : (pd.error || pd.message || "Paperless-Fehler"), pd.ok);
      return pd.ok;
    }
    const d = await r.json();
    window.toast?.(d.ok ? "Scan gedruckt!" : (d.error || "Fehler"), d.ok);
    if (d.ok && window.loadDashboardAndJobs) window.loadDashboardAndJobs();
    return d.ok;
  }

  function stopCamera() {
    if (camTimer) { clearInterval(camTimer); camTimer = null; }
    if (camStream) { camStream.getTracks().forEach((t) => t.stop()); camStream = null; }
    camStableFrames = 0;
    const wrap = $("jscCamWrap");
    if (wrap) wrap.style.display = "none";
  }

  function drawCamOverlay(normCorners, isStable) {
    const ov = $("jscCamOverlay"), v = $("jscCamVideo");
    if (!ov || !v || !v.videoWidth) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const ow = Math.max(1, Math.round((ov.clientWidth || v.clientWidth || v.videoWidth) * dpr));
    const oh = Math.max(1, Math.round((ov.clientHeight || v.clientHeight || v.videoHeight) * dpr));
    if (ov.width !== ow || ov.height !== oh) { ov.width = ow; ov.height = oh; }
    const ctx = ov.getContext("2d");
    ctx.clearRect(0, 0, ow, oh);
    if (!normCorners) return;
    const vw = v.videoWidth, vh = v.videoHeight;
    const sc = Math.max(ow / vw, oh / vh);
    const ox = (ow - vw * sc) / 2, oy = (oh - vh * sc) / 2;
    const pts = normCorners.map((c) => ({ x: c.x * vw * sc + ox, y: c.y * vh * sc + oy }));
    ctx.fillStyle = isStable ? "rgba(34, 197, 94, 0.24)" : "rgba(34, 197, 94, 0.12)";
    ctx.strokeStyle = isStable ? "#16a34a" : "#22c55e";
    ctx.lineWidth = Math.max(3, ow * 0.006);
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.closePath(); ctx.fill(); ctx.stroke();
    pts.forEach((p) => { ctx.fillStyle = "#22c55e"; ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(6, ow * 0.012), 0, Math.PI * 2); ctx.fill(); });
  }

  async function startCamera() {
    const st = $("jscCamStatus"), wrap = $("jscCamWrap");
    if (!wrap) return;
    stopCamera();
    wrap.style.display = "block";
    const setSt = (t) => { if (st) st.textContent = t; };
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setSt("Kamera erfordert HTTPS oder localhost.");
      return;
    }
    try {
      const engine = await ensureOpenCv(setSt);
      setSt("Starte Live-Vorschau (BETA)...");
      const portrait = window.innerHeight > window.innerWidth;
      camStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", width: { ideal: portrait ? 1080 : 1920 }, height: { ideal: portrait ? 1440 : 1080 } },
        audio: false,
      });
      const v = $("jscCamVideo");
      v.srcObject = camStream;
      await v.play();
      lastCamCorners = null;
      camStableFrames = 0;
      const frame = document.createElement("canvas");
      camTimer = setInterval(() => {
        if (!camStream || !v.videoWidth || v.readyState < 2) return;
        const tw = 480, th = Math.max(160, Math.round((tw * v.videoHeight) / v.videoWidth));
        frame.width = tw; frame.height = th;
        frame.getContext("2d").drawImage(v, 0, 0, tw, th);
        const det = runDetect(engine.cv, engine.jscanify, frame);
        if (det.meanLuma < 65) {
          camStableFrames = 0; drawCamOverlay(null, false); setSt("Zu dunkel – mehr Licht verwenden"); return;
        }
        if (!det.corners) {
          camStableFrames = 0; lastCamCorners = null; drawCamOverlay(null, false);
          setSt(det.areaRatio > 0 && det.areaRatio < 0.2 ? "Näher herangehen" : "Dokument nicht vollständig sichtbar");
          return;
        }
        let moved = 1;
        if (lastCamCorners) {
          moved = Math.max(...det.corners.map((c, i) => Math.hypot(c.x - lastCamCorners[i].x, c.y - lastCamCorners[i].y)));
        }
        lastCamCorners = det.corners;
        camStableFrames = moved < 0.025 ? Math.min(10, camStableFrames + 1) : Math.max(0, camStableFrames - 1);
        const stable = camStableFrames >= 6;
        drawCamOverlay(det.corners, stable);
        setSt(stable ? "Dokument erkannt – jetzt HD-Foto aufnehmen!" : "Kamera ruhig halten (" + camStableFrames + "/6)");
      }, 180);
    } catch (err) {
      setSt("Fehler: " + (err.message || err.name));
    }
  }

  function initDrag() {
    const cv = $("docEditCanvas");
    if (!cv) return;
    const pos = (e) => {
      const r = cv.getBoundingClientRect();
      const p = e.touches ? e.touches[0] : e;
      return {
        x: Math.max(0.005, Math.min(0.995, (p.clientX - r.left) / r.width)),
        y: Math.max(0.005, Math.min(0.995, (p.clientY - r.top) / r.height)),
      };
    };
    const down = (e) => {
      const pg = currentPage();
      if (!cropMode || !pg) return;
      const p = pos(e);
      let bi = -1, bd = 0.11;
      pg.corners.forEach((c, i) => { const d = Math.hypot(c.x - p.x, c.y - p.y); if (d < bd) { bd = d; bi = i; } });
      dragIdx = bi; dragEdge = -1;
      if (dragIdx === -1) {
        let be = -1, bed = 0.09;
        for (let i = 0; i < 4; i++) {
          const a = pg.corners[i], b = pg.corners[(i + 1) % 4];
          const d = Math.hypot((a.x + b.x) / 2 - p.x, (a.y + b.y) / 2 - p.y);
          if (d < bed) { bed = d; be = i; }
        }
        dragEdge = be;
        if (be !== -1) { dragStartPos = p; dragStartCorners = pg.corners.map((c) => ({ x: c.x, y: c.y })); }
      }
      if (dragIdx !== -1 || dragEdge !== -1) { e.preventDefault(); render(); }
    };
    const move = (e) => {
      const pg = currentPage();
      if (!cropMode || !pg || (dragIdx === -1 && dragEdge === -1)) return;
      e.preventDefault();
      const p = pos(e);
      if (dragIdx !== -1) pg.corners[dragIdx] = p;
      else if (dragEdge !== -1 && dragStartPos) {
        const dx = p.x - dragStartPos.x, dy = p.y - dragStartPos.y;
        const i1 = dragEdge, i2 = (dragEdge + 1) % 4;
        pg.corners[i1] = { x: Math.max(0.005, Math.min(0.995, dragStartCorners[i1].x + dx)), y: Math.max(0.005, Math.min(0.995, dragStartCorners[i1].y + dy)) };
        pg.corners[i2] = { x: Math.max(0.005, Math.min(0.995, dragStartCorners[i2].x + dx)), y: Math.max(0.005, Math.min(0.995, dragStartCorners[i2].y + dy)) };
      }
      render();
    };
    const up = () => { if (dragIdx !== -1 || dragEdge !== -1) { dragIdx = -1; dragEdge = -1; dragStartPos = null; dragStartCorners = null; render(); } };
    cv.addEventListener("mousedown", down); cv.addEventListener("touchstart", down, { passive: false });
    window.addEventListener("mousemove", move); window.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("mouseup", up); window.addEventListener("touchend", up);
  }

  window.PrintHubEditor = {
    loadImageFile: (f) => addImageFiles([f]),
    addImageFiles,
    hasActive: () => pages.length > 0,
    submitEdited: submitPages,
    stopCamera,
    init() {
      initDrag();
      $("scanCamInput")?.addEventListener("change", async (e) => {
        const fs = Array.from(e.target.files || []);
        if (fs.length) await addImageFiles(fs);
        e.target.value = "";
      });
      $("jscStartCamBtn")?.addEventListener("click", startCamera);
      $("jscStopCamBtn")?.addEventListener("click", stopCamera);
      $("jscHdPhotoBtn")?.addEventListener("click", () => { stopCamera(); $("scanCamInput")?.click(); });
      $("edDetectEngine")?.addEventListener("change", (e) => { detectEngine = e.target.value; });
      $("edAutoCropBtn")?.addEventListener("click", autoDetectCurrentEdges);
      $("edCropBtn")?.addEventListener("click", () => { cropMode = !cropMode; render(); });
      $("edRotLBtn")?.addEventListener("click", () => { const pg = currentPage(); if (!pg) return; pg.rotDeg = (pg.rotDeg - 90) % 360; cropMode = false; render(); });
      $("edRotRBtn")?.addEventListener("click", () => { const pg = currentPage(); if (!pg) return; pg.rotDeg = (pg.rotDeg + 90) % 360; cropMode = false; render(); });
      $("edResetBtn")?.addEventListener("click", () => {
        const pg = currentPage(); if (!pg) return;
        pg.corners = defaultCorners(); pg.rotDeg = 0; pg.filterMode = "gray"; pg.brightness = 0; pg.contrast = 0; cropMode = false;
        syncControls(); render();
      });
      $("edFilter")?.addEventListener("change", (e) => { const pg = currentPage(); if (!pg) return; pg.filterMode = e.target.value; cropMode = false; render(); });
      $("edBright")?.addEventListener("input", (e) => { const pg = currentPage(); if (!pg) return; pg.brightness = parseInt(e.target.value || "0", 10); $("edBrightVal").textContent = String(pg.brightness); render(); });
      $("edContrast")?.addEventListener("input", (e) => { const pg = currentPage(); if (!pg) return; pg.contrast = parseInt(e.target.value || "0", 10); $("edContrastVal").textContent = String(pg.contrast); render(); });
    },
  };
})();
