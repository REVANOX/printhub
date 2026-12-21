/* PrintHub Smart Document Scanner - 100% local browser CV (MediaDevices + Canvas + Homography) */
(() => {
  const AN_W = 240;
  let stream = null;
  let rafId = null;
  let autoCapture = true;
  let stableCount = 0;
  let lastCorners = null;
  let peakSharpness = 0;
  let capturedRawCanvas = null; // full-res raw photo
  let editMode = false;
  let editCorners = null; // normalized 0..1 on capturedRawCanvas
  let dragIdx = -1;
  let dragEdge = -1; // 0:top, 1:right, 2:bottom, 3:left
  let dragStartPos = null;
  let dragStartCorners = null;
  let scanMode = "bw"; // "color" | "gray" | "bw"
  let scanRot = 0; // 0, 90, 180, 270
  let scannedPages = []; // array of { dataUrl, blob }

  const $ = (id) => document.getElementById(id);

  function setStatus(txt, tone = "neutral") {
    const el = $("liveScanStatus");
    if (!el) return;
    el.textContent = txt;
    el.dataset.tone = tone;
  }

  function orderCorners(pts) {
    // pts: [{x,y}, ...] -> [TL, TR, BR, BL]
    const sum = pts.map((p) => ({ p, s: p.x + p.y })).sort((a, b) => a.s - b.s);
    const diff = pts.map((p) => ({ p, d: p.y - p.x })).sort((a, b) => a.d - b.d);
    return [sum[0].p, diff[0].p, sum[3].p, diff[3].p];
  }

  function polyArea(pts) {
    let a = 0;
    for (let i = 0; i < pts.length; i++) {
      const j = (i + 1) % pts.length;
      a += pts[i].x * pts[j].y - pts[j].x * pts[i].y;
    }
    return Math.abs(a) / 2;
  }

  function convexHull(points) {
    if (points.length < 3) return points;
    const pts = points.slice().sort((a, b) => (a.x === b.x ? a.y - b.y : a.x - b.x));
    const cross = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
    const lower = [];
    for (const p of pts) {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
      lower.push(p);
    }
    const upper = [];
    for (let i = pts.length - 1; i >= 0; i--) {
      const p = pts[i];
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
      upper.push(p);
    }
    upper.pop();
    lower.pop();
    return lower.concat(upper);
  }

  function rdpSimplify(pts, eps) {
    if (pts.length <= 4) return pts;
    let maxD = 0, idx = 0;
    const a = pts[0], b = pts[pts.length - 1];
    const dx = b.x - a.x, dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    for (let i = 1; i < pts.length - 1; i++) {
      const d = Math.abs(dy * pts[i].x - dx * pts[i].y + b.x * a.y - b.y * a.x) / len;
      if (d > maxD) { maxD = d; idx = i; }
    }
    if (maxD > eps) {
      const left = rdpSimplify(pts.slice(0, idx + 1), eps);
      const right = rdpSimplify(pts.slice(idx), eps);
      return left.slice(0, -1).concat(right);
    }
    return [a, b];
  }

  function simplifyToQuad(hull) {
    if (hull.length < 4) return null;
    if (hull.length === 4) return orderCorners(hull);
    // Try Ramer-Douglas-Peucker along closed convex hull perimeter
    let perim = 0;
    for (let i = 0; i < hull.length; i++) {
      const j = (i + 1) % hull.length;
      perim += Math.hypot(hull[j].x - hull[i].x, hull[j].y - hull[i].y);
    }
    for (let factor = 0.015; factor <= 0.08; factor += 0.01) {
      const closed = hull.concat([hull[0]]);
      const simp = rdpSimplify(closed, perim * factor);
      const uniq = simp.slice(0, -1);
      if (uniq.length === 4) return orderCorners(uniq);
    }
    // Fallback: 4 extreme corners via rotated projections (TL, TR, BR, BL)
    let tl = hull[0], tr = hull[0], br = hull[0], bl = hull[0];
    for (const p of hull) {
      if (p.x + p.y < tl.x + tl.y) tl = p;
      if (p.x - p.y > tr.x - tr.y) tr = p;
      if (p.x + p.y > br.x + br.y) br = p;
      if (p.y - p.x > bl.y - bl.x) bl = p;
    }
    const unique = new Set([tl, tr, br, bl]);
    if (unique.size < 4) return null;
    return [tl, tr, br, bl];
  }

  function quadAnglesValid(q) {
    for (let i = 0; i < 4; i++) {
      const a = q[(i + 3) % 4], b = q[i], c = q[(i + 1) % 4];
      const v1x = a.x - b.x, v1y = a.y - b.y;
      const v2x = c.x - b.x, v2y = c.y - b.y;
      const m1 = Math.hypot(v1x, v1y), m2 = Math.hypot(v2x, v2y);
      if (m1 < 10 || m2 < 10) return false;
      const cos = (v1x * v2x + v1y * v2y) / (m1 * m2);
      if (cos < -0.75 || cos > 0.75) return false; // angle must be ~41°..139°
    }
    return true;
  }

  function otsuThreshold(hist, total) {
    let sum = 0;
    for (let i = 0; i < 256; i++) sum += i * hist[i];
    let sumB = 0, wB = 0, maxVar = 0, thresh = 128;
    for (let t = 0; t < 256; t++) {
      wB += hist[t];
      if (!wB) continue;
      const wF = total - wB;
      if (!wF) break;
      sumB += t * hist[t];
      const mB = sumB / wB;
      const mF = (sum - sumB) / wF;
      const between = wB * wF * (mB - mF) * (mB - mF);
      if (between > maxVar) { maxVar = between; thresh = t; }
    }
    return thresh;
  }

  function morphDilate(src, w, h, r) {
    const tmp = new Uint8Array(w * h);
    const out = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      let last = -99999;
      for (let x = 0; x < w; x++) {
        if (src[row + x]) last = x;
        if (x - last <= r) tmp[row + x] = 1;
      }
      last = 99999;
      for (let x = w - 1; x >= 0; x--) {
        if (src[row + x]) last = x;
        if (last - x <= r) tmp[row + x] = 1;
      }
    }
    for (let x = 0; x < w; x++) {
      let last = -99999;
      for (let y = 0; y < h; y++) {
        if (tmp[y * w + x]) last = y;
        if (y - last <= r) out[y * w + x] = 1;
      }
      last = 99999;
      for (let y = h - 1; y >= 0; y--) {
        if (tmp[y * w + x]) last = y;
        if (last - y <= r) out[y * w + x] = 1;
      }
    }
    return out;
  }

  function morphErode(src, w, h, r) {
    const inv = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) inv[i] = src[i] ? 0 : 1;
    const dil = morphDilate(inv, w, h, r);
    for (let i = 0; i < w * h; i++) dil[i] = dil[i] ? 0 : 1;
    return dil;
  }

  function expandQuad(quad, pad) {
    const cx = (quad[0].x + quad[1].x + quad[2].x + quad[3].x) / 4;
    const cy = (quad[0].y + quad[1].y + quad[2].y + quad[3].y) / 4;
    return quad.map((p) => {
      const dx = p.x - cx, dy = p.y - cy;
      const len = Math.hypot(dx, dy) || 1;
      return {
        x: Math.max(0.005, Math.min(0.995, p.x + (dx / len) * pad)),
        y: Math.max(0.005, Math.min(0.995, p.y + (dy / len) * pad)),
      };
    });
  }

  function hasBoundaryContrast(gray, w, h, quad) {
    // Reject any quad that cuts through the middle of the paper (e.g. clipped top edge).
    // Along all 4 edges, inside pixels should average brighter than outside pixels.
    const cx = (quad[0].x + quad[1].x + quad[2].x + quad[3].x) / 4;
    const cy = (quad[0].y + quad[1].y + quad[2].y + quad[3].y) / 4;
    const step = Math.max(4, Math.round(Math.min(w, h) * 0.03));
    let strongEdges = 0;
    for (let e = 0; e < 4; e++) {
      const a = quad[e], b = quad[(e + 1) % 4];
      const ex = b.x - a.x, ey = b.y - a.y;
      const elen = Math.hypot(ex, ey) || 1;
      // Outward normal away from quad centroid
      let nx = -ey / elen, ny = ex / elen;
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      if (nx * (mx - cx) + ny * (my - cy) < 0) { nx = -nx; ny = -ny; }

      let inSum = 0, outSum = 0, cnt = 0;
      for (let k = 1; k <= 7; k++) {
        const t = k / 8;
        const px = a.x + ex * t, py = a.y + ey * t;
        const ix = Math.round(px - nx * step), iy = Math.round(py - ny * step);
        const ox = Math.round(px + nx * step), oy = Math.round(py + ny * step);
        if (ix >= 0 && ix < w && iy >= 0 && iy < h && ox >= 0 && ox < w && oy >= 0 && oy < h) {
          inSum += gray[iy * w + ix];
          outSum += gray[oy * w + ox];
          cnt++;
        }
      }
      if (!cnt) return false;
      const diff = (inSum - outSum) / cnt;
      if (diff >= 12) strongEdges++;
      else return false; // Every edge must sit on a real paper-to-background boundary
    }
    return strongEdges === 4;
  }

  function detectDocument(imgData, w, h) {
    const d = imgData.data;
    const n = w * h;
    const gray = new Float32Array(n);
    const satArr = new Float32Array(n);
    const hist = new Uint32Array(256);

    for (let i = 0; i < n; i++) {
      const idx = i * 4;
      const r = d[idx], g = d[idx + 1], b = d[idx + 2];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      gray[i] = lum;
      hist[Math.min(255, lum | 0)]++;
      const maxC = Math.max(r, g, b), minC = Math.min(r, g, b);
      satArr[i] = maxC > 0 ? (maxC - minC) / maxC : 0;
    }

    // 2D Laplacian variance in center 60% for autofocus lock gate
    let lapSum = 0, lapSq = 0, lapCnt = 0;
    const xStart = (w * 0.2) | 0, xEnd = (w * 0.8) | 0;
    const yStart = (h * 0.2) | 0, yEnd = (h * 0.8) | 0;
    for (let y = yStart; y < yEnd; y++) {
      for (let x = xStart; x < xEnd; x++) {
        const i = y * w + x;
        const lap = 4 * gray[i] - gray[i - 1] - gray[i + 1] - gray[i - w] - gray[i + w];
        lapSum += lap;
        lapSq += lap * lap;
        lapCnt++;
      }
    }
    const lapMean = lapCnt ? lapSum / lapCnt : 0;
    const sharpness = lapCnt ? Math.sqrt(Math.max(0, lapSq / lapCnt - lapMean * lapMean)) : 0;

    // Otsu bright-paper mask (white or cream document)
    const otsu = Math.max(92, Math.min(182, otsuThreshold(hist, n)));
    const rawMask = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      if (gray[i] >= otsu && satArr[i] < 0.36) rawMask[i] = 1;
    }

    // jscanify/OpenCV-style Morphological Closing (dilate -> erode):
    // Bridges across dark barcodes, text lines, and borders so the ENTIRE sheet
    // (including the top header!) stays ONE connected component!
    const closeR = Math.max(4, Math.round(Math.min(w, h) * 0.028));
    const closed = morphErode(morphDilate(rawMask, w, h, closeR), w, h, closeR);

    // Find largest 4-connected component (stride 2 for speed)
    const visited = new Uint8Array(n);
    let bestPts = [];
    const queue = new Int32Array(n);
    for (let y = 4; y < h - 4; y += 2) {
      for (let x = 4; x < w - 4; x += 2) {
        const start = y * w + x;
        if (!closed[start] || visited[start]) continue;
        let head = 0, tail = 0;
        queue[tail++] = start;
        visited[start] = 1;
        const comp = [];
        while (head < tail) {
          const cur = queue[head++];
          const cx = cur % w, cy = (cur / w) | 0;
          comp.push({ x: cx, y: cy });
          const nbs = [cur - 2, cur + 2, cur - 2 * w, cur + 2 * w];
          for (const nb of nbs) {
            if (nb >= 0 && nb < n && closed[nb] && !visited[nb]) {
              visited[nb] = 1;
              queue[tail++] = nb;
            }
          }
        }
        if (comp.length > bestPts.length) bestPts = comp;
      }
    }

    if (bestPts.length < 40) return { corners: null, sharpness };

    const hull = convexHull(bestPts);
    const quad = simplifyToQuad(hull);
    if (!quad || !quadAnglesValid(quad)) return { corners: null, sharpness };

    const area = polyArea(quad);
    const frameArea = w * h;
    if (area < frameArea * 0.12 || area > frameArea * 0.94) return { corners: null, sharpness };

    const padX = w * 0.015, padY = h * 0.015;
    for (const c of quad) {
      if (c.x < padX || c.x > w - padX || c.y < padY || c.y > h - padY) {
        return { corners: null, sharpness };
      }
    }

    // Verify all 4 edges sit on a real paper-to-background boundary (prevents clipped tops)
    if (!hasBoundaryContrast(gray, w, h, quad)) {
      return { corners: null, sharpness };
    }

    // Tiny inward inset (~0.5%) so dark desk background is never pulled into scan edges
    const normQuad = quad.map((c) => ({ x: c.x / w, y: c.y / h }));
    return {
      corners: expandQuad(normQuad, -0.005),
      sharpness,
    };
  }

  function solveLinearSystem(A, b) {
    const n = b.length;
    const M = A.map((row, i) => row.concat([b[i]]));
    for (let i = 0; i < n; i++) {
      let maxRow = i;
      for (let k = i + 1; k < n; k++) {
        if (Math.abs(M[k][i]) > Math.abs(M[maxRow][i])) maxRow = k;
      }
      [M[i], M[maxRow]] = [M[maxRow], M[i]];
      const piv = M[i][i];
      if (Math.abs(piv) < 1e-10) return null;
      for (let j = i; j <= n; j++) M[i][j] /= piv;
      for (let k = 0; k < n; k++) {
        if (k === i) continue;
        const f = M[k][i];
        for (let j = i; j <= n; j++) M[k][j] -= f * M[i][j];
      }
    }
    return M.map((row) => row[n]);
  }

  function computeHomography(dstPts, srcPts) {
    // Maps dst(u,v) -> src(x,y) for inverse warping
    const A = [];
    const b = [];
    for (let i = 0; i < 4; i++) {
      const u = dstPts[i].x, v = dstPts[i].y;
      const x = srcPts[i].x, y = srcPts[i].y;
      A.push([u, v, 1, 0, 0, 0, -x * u, -x * v]);
      b.push(x);
      A.push([0, 0, 0, u, v, 1, -y * u, -y * v]);
      b.push(y);
    }
    const h = solveLinearSystem(A, b);
    if (!h) return null;
    return [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1];
  }

  function warpPerspective(srcCanvas, normCorners, mode, rotDeg) {
    const sw = srcCanvas.width, sh = srcCanvas.height;
    const srcPts = normCorners.map((c) => ({ x: c.x * sw, y: c.y * sh }));

    const topW = Math.hypot(srcPts[1].x - srcPts[0].x, srcPts[1].y - srcPts[0].y);
    const botW = Math.hypot(srcPts[2].x - srcPts[3].x, srcPts[2].y - srcPts[3].y);
    const leftH = Math.hypot(srcPts[3].x - srcPts[0].x, srcPts[3].y - srcPts[0].y);
    const rightH = Math.hypot(srcPts[2].x - srcPts[1].x, srcPts[2].y - srcPts[1].y);

    let dw = Math.max(200, Math.round(Math.max(topW, botW)));
    let dh = Math.max(200, Math.round(Math.max(leftH, rightH)));
    const maxDim = 2200;
    if (Math.max(dw, dh) > maxDim) {
      const s = maxDim / Math.max(dw, dh);
      dw = Math.round(dw * s);
      dh = Math.round(dh * s);
    }

    const dstPts = [
      { x: 0, y: 0 },
      { x: dw - 1, y: 0 },
      { x: dw - 1, y: dh - 1 },
      { x: 0, y: dh - 1 },
    ];
    const H = computeHomography(dstPts, srcPts);
    const sCtx = srcCanvas.getContext("2d");
    const srcData = sCtx.getImageData(0, 0, sw, sh).data;

    const outCanvas = document.createElement("canvas");
    outCanvas.width = dw;
    outCanvas.height = dh;
    const oCtx = outCanvas.getContext("2d");
    const outImg = oCtx.createImageData(dw, dh);
    const od = outImg.data;

    if (H) {
      for (let y = 0; y < dh; y++) {
        for (let x = 0; x < dw; x++) {
          const denom = H[6] * x + H[7] * y + H[8];
          const sx = (H[0] * x + H[1] * y + H[2]) / denom;
          const sy = (H[3] * x + H[4] * y + H[5]) / denom;
          const cx = Math.max(0, Math.min(sw - 1, sx));
          const cy = Math.max(0, Math.min(sh - 1, sy));
          const x0 = cx | 0, y0 = cy | 0;
          const x1 = Math.min(sw - 1, x0 + 1);
          const y1 = Math.min(sh - 1, y0 + 1);
          const fx = cx - x0, fy = cy - y0;
          const w00 = (1 - fx) * (1 - fy);
          const w10 = fx * (1 - fy);
          const w01 = (1 - fx) * fy;
          const w11 = fx * fy;
          const i00 = (y0 * sw + x0) * 4;
          const i10 = (y0 * sw + x1) * 4;
          const i01 = (y1 * sw + x0) * 4;
          const i11 = (y1 * sw + x1) * 4;
          const di = (y * dw + x) * 4;
          od[di] = srcData[i00] * w00 + srcData[i10] * w10 + srcData[i01] * w01 + srcData[i11] * w11;
          od[di + 1] = srcData[i00 + 1] * w00 + srcData[i10 + 1] * w10 + srcData[i01 + 1] * w01 + srcData[i11 + 1] * w11;
          od[di + 2] = srcData[i00 + 2] * w00 + srcData[i10 + 2] * w10 + srcData[i01 + 2] * w01 + srcData[i11 + 2] * w11;
          od[di + 3] = 255;
        }
      }
      oCtx.putImageData(outImg, 0, 0);
    } else {
      oCtx.drawImage(srcCanvas, 0, 0, dw, dh);
    }

    // Apply rotation if requested
    let finalCanvas = outCanvas;
    if (rotDeg % 360 !== 0) {
      const rc = document.createElement("canvas");
      const swap = rotDeg === 90 || rotDeg === 270;
      rc.width = swap ? dh : dw;
      rc.height = swap ? dw : dh;
      const rCtx = rc.getContext("2d");
      rCtx.translate(rc.width / 2, rc.height / 2);
      rCtx.rotate((rotDeg * Math.PI) / 180);
      rCtx.drawImage(outCanvas, -dw / 2, -dh / 2);
      finalCanvas = rc;
    }

    // Apply document enhancement / color mode via 2D Integral Image (pdf_enhancer / CamScanner style)
    if (mode === "gray" || mode === "bw" || mode === "magic") {
      const fCtx = finalCanvas.getContext("2d");
      const fImg = fCtx.getImageData(0, 0, finalCanvas.width, finalCanvas.height);
      const fd = fImg.data;
      const fw = finalCanvas.width, fh = finalCanvas.height;
      const lumRaw = new Float32Array(fw * fh);
      for (let i = 0; i < fw * fh; i++) {
        const j = i * 4;
        lumRaw[i] = 0.299 * fd[j] + 0.587 * fd[j + 1] + 0.114 * fd[j + 2];
      }
      // Subtle unsharp mask on luminance for razor-sharp text & barcodes
      const lumArr = new Float32Array(fw * fh);
      const intImg = new Float64Array((fw + 1) * (fh + 1));
      const amt = mode === "bw" ? 0.85 : 0.45;
      for (let y = 0; y < fh; y++) {
        let rowSum = 0;
        const rowOff = (y + 1) * (fw + 1);
        const prevOff = y * (fw + 1);
        for (let x = 0; x < fw; x++) {
          const idx = y * fw + x;
          let lum = lumRaw[idx];
          if (x > 0 && x < fw - 1 && y > 0 && y < fh - 1) {
            const avg4 = (lumRaw[idx - 1] + lumRaw[idx + 1] + lumRaw[idx - fw] + lumRaw[idx + fw]) * 0.25;
            lum = Math.max(0, Math.min(255, lum + (lum - avg4) * amt));
          }
          lumArr[idx] = lum;
          rowSum += lum;
          intImg[rowOff + x + 1] = intImg[prevOff + x + 1] + rowSum;
        }
      }

      const rad = mode === "bw" ? Math.max(15, Math.round(fw * 0.022)) : Math.max(28, Math.round(fw * 0.045));
      const stride = fw + 1;
      for (let y = 0; y < fh; y++) {
        const y0 = Math.max(0, y - rad), y1 = Math.min(fh - 1, y + rad);
        for (let x = 0; x < fw; x++) {
          const x0 = Math.max(0, x - rad), x1 = Math.min(fw - 1, x + rad);
          const count = (x1 - x0 + 1) * (y1 - y0 + 1);
          const sum = intImg[(y1 + 1) * stride + (x1 + 1)]
            - intImg[y0 * stride + (x1 + 1)]
            - intImg[(y1 + 1) * stride + x0]
            + intImg[y0 * stride + x0];
          const localMean = sum / count;
          const lum = lumArr[y * fw + x];
          const i = (y * fw + x) * 4;
          if (mode === "magic") {
            // Magic Color: whiten uneven paper background while keeping logos/stamps vivid
            const gain = 248 / Math.max(60, localMean);
            for (let c = 0; c < 3; c++) {
              let v = fd[i + c] * gain;
              if (v > 232 && lum / Math.max(40, localMean) > 0.92) v = 255;
              else if (v < 45) v = v * 0.7;
              fd[i + c] = Math.max(0, Math.min(255, Math.round(v)));
            }
          } else {
            let outVal;
            if (mode === "bw") {
              const ratio = lum / Math.max(30, localMean);
              if (ratio >= 0.93 || (lum > 180 && ratio >= 0.87)) {
                outVal = 255;
              } else if (ratio <= 0.81) {
                outVal = 0;
              } else {
                outVal = Math.round(((ratio - 0.81) / 0.12) * 255);
              }
            } else {
              // Smooth shadow flattening for grayscale
              const norm = (lum * 240) / Math.max(45, localMean);
              outVal = Math.max(0, Math.min(255, Math.round(norm)));
            }
            fd[i] = fd[i + 1] = fd[i + 2] = outVal;
          }
        }
      }
      fCtx.putImageData(fImg, 0, 0);
    }

    // Trim any residual dark desk strips along the 4 edges (prevents black side bars)
    const tw = finalCanvas.width, th = finalCanvas.height;
    const tCtx = finalCanvas.getContext("2d");
    const tData = tCtx.getImageData(0, 0, tw, th).data;
    const maxTrimX = Math.floor(tw * 0.06);
    const maxTrimY = Math.floor(th * 0.06);
    const colLum = (x) => {
      let s = 0, c = 0;
      for (let y = 0; y < th; y += 4) {
        const i = (y * tw + x) * 4;
        s += 0.299 * tData[i] + 0.587 * tData[i + 1] + 0.114 * tData[i + 2];
        c++;
      }
      return c ? s / c : 255;
    };
    const rowLum = (y) => {
      let s = 0, c = 0;
      for (let x = 0; x < tw; x += 4) {
        const i = (y * tw + x) * 4;
        s += 0.299 * tData[i] + 0.587 * tData[i + 1] + 0.114 * tData[i + 2];
        c++;
      }
      return c ? s / c : 255;
    };
    let left = 0, right = tw - 1, top = 0, bottom = th - 1;
    while (left < maxTrimX && colLum(left) < 120) left++;
    while (right > tw - 1 - maxTrimX && colLum(right) < 120) right--;
    while (top < maxTrimY && rowLum(top) < 120) top++;
    while (bottom > th - 1 - maxTrimY && rowLum(bottom) < 120) bottom--;
    if (left > 0 || top > 0 || right < tw - 1 || bottom < th - 1) {
      const cw = Math.max(100, right - left + 1);
      const ch = Math.max(100, bottom - top + 1);
      const cropped = document.createElement("canvas");
      cropped.width = cw;
      cropped.height = ch;
      cropped.getContext("2d").drawImage(finalCanvas, left, top, cw, ch, 0, 0, cw, ch);
      return cropped;
    }

    return finalCanvas;
  }

  function updateEditBtnUI() {
    const btn = $("liveEditCornersBtn");
    if (!btn) return;
    btn.textContent = editMode ? "Zuschnitt anwenden" : "Kanten / Zuschnitt";
    btn.className = editMode ? "btn btn-primary" : "btn btn-secondary";
  }

  function renderPreview() {
    if (!capturedRawCanvas) return;
    const prevCanvas = $("liveScanResultCanvas");
    if (!prevCanvas) return;
    updateEditBtnUI();

    if (editMode) {
      const w = capturedRawCanvas.width, h = capturedRawCanvas.height;
      prevCanvas.width = w;
      prevCanvas.height = h;
      const ctx = prevCanvas.getContext("2d");
      ctx.drawImage(capturedRawCanvas, 0, 0);
      const pts = editCorners.map((c) => ({ x: c.x * w, y: c.y * h }));

      // Darken area outside the crop polygon (PDF-crop style)
      ctx.save();
      ctx.fillStyle = "rgba(15, 23, 42, 0.55)";
      ctx.beginPath();
      ctx.rect(0, 0, w, h);
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.fill("evenodd");
      ctx.restore();

      // Crop border
      ctx.strokeStyle = "#22c55e";
      ctx.lineWidth = Math.max(4, w * 0.005);
      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.stroke();

      // Edge-midpoint handles (bars)
      const edgeLen = Math.max(24, w * 0.04);
      const edgeThick = Math.max(8, w * 0.012);
      for (let e = 0; e < 4; e++) {
        const a = pts[e], b = pts[(e + 1) % 4];
        const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
        const ang = Math.atan2(b.y - a.y, b.x - a.x);
        ctx.save();
        ctx.translate(mx, my);
        ctx.rotate(ang);
        ctx.fillStyle = dragEdge === e ? "#38bdf8" : "#22c55e";
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = Math.max(2, w * 0.003);
        ctx.beginPath();
        ctx.roundRect(-edgeLen / 2, -edgeThick / 2, edgeLen, edgeThick, edgeThick / 2);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }

      // Corner handles
      const r = Math.max(16, w * 0.024);
      pts.forEach((p, idx) => {
        ctx.fillStyle = dragIdx === idx ? "#38bdf8" : "#22c55e";
        ctx.beginPath();
        ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = Math.max(3, w * 0.004);
        ctx.stroke();
      });

      // Magnifier loupe while dragging a corner
      if (dragIdx !== -1) {
        const dp = pts[dragIdx];
        const lr = Math.max(68, w * 0.12);
        const lx = dp.x < w / 2 ? w - lr - 20 : lr + 20;
        const ly = lr + 20;
        const srcBox = lr * 0.55;
        ctx.save();
        ctx.beginPath();
        ctx.arc(lx, ly, lr, 0, Math.PI * 2);
        ctx.clip();
        ctx.fillStyle = "#000";
        ctx.fillRect(lx - lr, ly - lr, lr * 2, lr * 2);
        ctx.drawImage(
          capturedRawCanvas,
          dp.x - srcBox, dp.y - srcBox, srcBox * 2, srcBox * 2,
          lx - lr, ly - lr, lr * 2, lr * 2
        );
        ctx.strokeStyle = "#22c55e";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(lx - 14, ly); ctx.lineTo(lx + 14, ly);
        ctx.moveTo(lx, ly - 14); ctx.lineTo(lx, ly + 14);
        ctx.stroke();
        ctx.restore();
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.arc(lx, ly, lr, 0, Math.PI * 2);
        ctx.stroke();
      }
      return;
    }

    const warped = warpPerspective(capturedRawCanvas, editCorners, scanMode, scanRot);
    prevCanvas.width = warped.width;
    prevCanvas.height = warped.height;
    prevCanvas.getContext("2d").drawImage(warped, 0, 0);
  }

  async function captureFrame(detectedCorners) {
    const video = $("liveScanVideo");
    if (!video || !video.videoWidth) return;
    const raw = document.createElement("canvas");
    let gotStill = false;
    // Prefer full-sensor still photo via ImageCapture when available (Android/Chrome)
    if (stream && typeof ImageCapture === "function") {
      try {
        const track = stream.getVideoTracks()[0];
        if (track) {
          const ic = new ImageCapture(track);
          const blob = await ic.takePhoto();
          const bmp = await createImageBitmap(blob, { imageOrientation: "from-image" });
          raw.width = bmp.width;
          raw.height = bmp.height;
          raw.getContext("2d").drawImage(bmp, 0, 0);
          bmp.close?.();
          gotStill = true;
        }
      } catch (_icErr) { /* Safari falls back to video frame */ }
    }
    if (!gotStill) {
      raw.width = video.videoWidth;
      raw.height = video.videoHeight;
      raw.getContext("2d").drawImage(video, 0, 0);
    }
    capturedRawCanvas = raw;
    editCorners = detectedCorners
      ? detectedCorners.map((c) => ({ x: c.x, y: c.y }))
      : [{ x: 0.08, y: 0.08 }, { x: 0.92, y: 0.08 }, { x: 0.92, y: 0.92 }, { x: 0.08, y: 0.92 }];
    scanRot = 0;
    editMode = false;
    stopCamera();
    $("liveCamWrap").style.display = "none";
    $("liveReviewWrap").style.display = "block";
    if ($("liveScanExportBtns")) $("liveScanExportBtns").style.display = "flex";
    renderPreview();
  }

  function drawOverlay(corners, progress) {
    const overlay = $("liveScanOverlay");
    const video = $("liveScanVideo");
    if (!overlay || !video || !video.videoWidth) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const ow = Math.max(1, Math.round((overlay.clientWidth || video.clientWidth || video.videoWidth) * dpr));
    const oh = Math.max(1, Math.round((overlay.clientHeight || video.clientHeight || video.videoHeight) * dpr));
    if (overlay.width !== ow || overlay.height !== oh) {
      overlay.width = ow;
      overlay.height = oh;
    }
    const ctx = overlay.getContext("2d");
    ctx.clearRect(0, 0, ow, oh);
    if (!corners) return;

    // Map normalized video coords (0..1) through CSS object-fit: cover
    const vw = video.videoWidth, vh = video.videoHeight;
    const scale = Math.max(ow / vw, oh / vh);
    const ox = (ow - vw * scale) / 2;
    const oy = (oh - vh * scale) / 2;
    const pts = corners.map((c) => ({ x: c.x * vw * scale + ox, y: c.y * vh * scale + oy }));

    ctx.fillStyle = progress > 0.5 ? "rgba(34, 197, 94, 0.22)" : "rgba(34, 197, 94, 0.12)";
    ctx.strokeStyle = "#22c55e";
    ctx.lineWidth = Math.max(3, ow * 0.006);
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    pts.forEach((p) => {
      ctx.fillStyle = "#22c55e";
      ctx.beginPath();
      ctx.arc(p.x, p.y, Math.max(6, ow * 0.012), 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function loop() {
    const video = $("liveScanVideo");
    if (!stream || !video || video.readyState < 2) {
      rafId = requestAnimationFrame(loop);
      return;
    }
    const vw = video.videoWidth, vh = video.videoHeight;
    const ah = Math.max(120, Math.round((AN_W * vh) / vw));
    const an = loop._c || (loop._c = document.createElement("canvas"));
    if (an.width !== AN_W || an.height !== ah) { an.width = AN_W; an.height = ah; }
    const actx = an.getContext("2d", { willReadFrequently: true });
    actx.drawImage(video, 0, 0, AN_W, ah);
    const { corners, sharpness } = detectDocument(actx.getImageData(0, 0, AN_W, ah), AN_W, ah);

    const STABLE_FRAMES = 28;
    if (corners && sharpness >= 12.0) {
      peakSharpness = Math.max(peakSharpness * 0.97, sharpness);
      let moved = 1;
      let smoothCorners = corners;
      if (lastCorners) {
        moved = Math.max(...corners.map((c, i) => Math.hypot(c.x - lastCorners[i].x, c.y - lastCorners[i].y)));
        if (moved < 0.08) {
          smoothCorners = corners.map((c, i) => ({
            x: lastCorners[i].x * 0.55 + c.x * 0.45,
            y: lastCorners[i].y * 0.55 + c.y * 0.45,
          }));
        }
      }
      lastCorners = smoothCorners;
      const inFocus = sharpness >= peakSharpness * 0.85;
      if (moved < 0.015 && inFocus) {
        stableCount++;
      } else if (moved < 0.035) {
        stableCount = Math.max(0, stableCount - 1);
      } else {
        stableCount = Math.max(0, stableCount - 3);
      }
      const prog = Math.min(1, stableCount / STABLE_FRAMES);
      drawOverlay(smoothCorners, prog);
      if (!inFocus) {
        setStatus("Autofokus stellt scharf – bitte ruhig halten", "neutral");
      } else {
        setStatus(autoCapture ? `Dokument erkannt – bitte ruhig halten (${Math.round(prog * 100)}%)` : "Dokument erkannt – Auslöser drücken", "ok");
      }
      if (autoCapture && stableCount >= STABLE_FRAMES && inFocus) {
        stableCount = 0;
        peakSharpness = 0;
        captureFrame(smoothCorners);
        return;
      }
    } else {
      stableCount = 0;
      lastCorners = null;
      peakSharpness = 0;
      drawOverlay(null, 0);
      setStatus(corners ? "Bild noch unscharf – etwas Abstand oder Licht" : "Dokument ins Bild halten (Kanten klar sichtbar)", "neutral");
    }

    rafId = requestAnimationFrame(loop);
  }

  async function startCamera() {
    stopCamera();
    $("liveReviewWrap").style.display = "none";
    $("liveCamWrap").style.display = "block";
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("Live-Kamera erfordert HTTPS oder localhost. Nutze alternativ den Datei-Upload unten.", "err");
      return;
    }
    const isPortrait = window.innerHeight > window.innerWidth;
    const idealW = isPortrait ? 1080 : 1920;
    const idealH = isPortrait ? 1440 : 1080;
    try {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { exact: "environment" }, width: { ideal: idealW }, height: { ideal: idealH } },
          audio: false,
        });
      } catch (_exactErr) {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment", width: { ideal: idealW }, height: { ideal: idealH } },
          audio: false,
        });
      }
      const track = stream.getVideoTracks()[0];
      if (track && track.applyConstraints) {
        try {
          await track.applyConstraints({ advanced: [{ focusMode: "continuous" }] });
        } catch (_afErr) {
          // Safari ignores focusMode; native continuous AF is active by default
        }
      }
      const v = $("liveScanVideo");
      v.srcObject = stream;
      await v.play();
      stableCount = 0;
      lastCorners = null;
      peakSharpness = 0;
      setStatus("Kamera aktiv – Dokument ins Bild halten", "neutral");
      rafId = requestAnimationFrame(loop);
    } catch (err) {
      setStatus("Kamerazugriff fehlgeschlagen: " + (err.message || err.name), "err");
    }
  }

  function stopCamera() {
    if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
    if (stream) { stream.getTracks().forEach((t) => t.stop()); stream = null; }
  }

  function renderPagesStrip() {
    const strip = $("liveScanPages");
    if (!strip) return;
    strip.innerHTML = "";
    $("liveScanExportBtns").style.display = scannedPages.length ? "flex" : "none";
    scannedPages.forEach((pg, idx) => {
      const card = document.createElement("div");
      card.style.cssText = "position:relative;border:1px solid var(--border);border-radius:10px;overflow:hidden;width:90px;background:#fff;";
      card.innerHTML = `<img src="${pg.dataUrl}" style="width:100%;height:115px;object-fit:cover;display:block;"><button type="button" class="mini-btn" style="position:absolute;top:4px;right:4px;padding:2px 6px;">✕</button><div style="font-size:11px;text-align:center;padding:3px;color:#0f172a;font-weight:600;">Seite ${idx + 1}</div>`;
      card.querySelector("button").onclick = () => { scannedPages.splice(idx, 1); renderPagesStrip(); };
      strip.appendChild(card);
    });
  }

  async function acceptCurrentScan() {
    if (editMode) { editMode = false; renderPreview(); }
    const canvas = $("liveScanResultCanvas");
    const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
    const blob = await new Promise((res) => canvas.toBlob(res, "image/jpeg", 0.92));
    scannedPages.push({ dataUrl, blob });
    renderPagesStrip();
    $("liveReviewWrap").style.display = "none";
    $("liveCamWrap").style.display = "block";
    startCamera();
  }

  async function submitScannedPages(action) {
    if (!scannedPages.length) return;
    const fd = new FormData();
    scannedPages.forEach((pg, i) => fd.append("file_" + i, pg.blob, `scan_${i + 1}.jpg`));
    fd.append("autocrop", "0");
    fd.append("enhance", "0");
    fd.append("bw", "0");
    fd.append("action", action);

    const r = await fetch("/scan/process", { method: "POST", body: fd });
    if (action === "download") {
      if (!r.ok) return;
      const b = await r.blob();
      const u = URL.createObjectURL(b);
      const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click();
      URL.revokeObjectURL(u);
    } else {
      const d = await r.json();
      if (window.toast) window.toast(d.ok ? "✅ Scan gedruckt!" : ("❌ " + (d.error || "Fehler")), d.ok);
      if (d.ok && window.loadDashboardAndJobs) window.loadDashboardAndJobs();
    }
  }

  function initCornerDrag() {
    const c = $("liveScanResultCanvas");
    if (!c) return;
    const getPos = (e) => {
      const rect = c.getBoundingClientRect();
      const pt = e.touches ? e.touches[0] : e;
      return {
        x: Math.max(0.01, Math.min(0.99, (pt.clientX - rect.left) / rect.width)),
        y: Math.max(0.01, Math.min(0.99, (pt.clientY - rect.top) / rect.height)),
      };
    };
    const down = (e) => {
      if (!editMode || !editCorners) return;
      const p = getPos(e);
      let best = -1, bestD = 0.11;
      editCorners.forEach((pt, i) => {
        const d = Math.hypot(pt.x - p.x, pt.y - p.y);
        if (d < bestD) { bestD = d; best = i; }
      });
      dragIdx = best;
      dragEdge = -1;
      if (dragIdx === -1) {
        let bestE = -1, bestED = 0.09;
        for (let i = 0; i < 4; i++) {
          const a = editCorners[i], b = editCorners[(i + 1) % 4];
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
          const d = Math.hypot(mx - p.x, my - p.y);
          if (d < bestED) { bestED = d; bestE = i; }
        }
        dragEdge = bestE;
        if (dragEdge !== -1) {
          dragStartPos = p;
          dragStartCorners = editCorners.map((c) => ({ x: c.x, y: c.y }));
        }
      }
      if (dragIdx !== -1 || dragEdge !== -1) {
        e.preventDefault();
        renderPreview();
      }
    };
    const move = (e) => {
      if (!editMode || (dragIdx === -1 && dragEdge === -1)) return;
      e.preventDefault();
      const p = getPos(e);
      if (dragIdx !== -1) {
        editCorners[dragIdx] = p;
      } else if (dragEdge !== -1 && dragStartPos && dragStartCorners) {
        const dx = p.x - dragStartPos.x;
        const dy = p.y - dragStartPos.y;
        const i1 = dragEdge, i2 = (dragEdge + 1) % 4;
        editCorners[i1] = {
          x: Math.max(0.01, Math.min(0.99, dragStartCorners[i1].x + dx)),
          y: Math.max(0.01, Math.min(0.99, dragStartCorners[i1].y + dy)),
        };
        editCorners[i2] = {
          x: Math.max(0.01, Math.min(0.99, dragStartCorners[i2].x + dx)),
          y: Math.max(0.01, Math.min(0.99, dragStartCorners[i2].y + dy)),
        };
      }
      renderPreview();
    };
    const up = () => {
      if (dragIdx !== -1 || dragEdge !== -1) {
        dragIdx = -1;
        dragEdge = -1;
        dragStartPos = null;
        dragStartCorners = null;
        renderPreview();
      }
    };
    c.addEventListener("mousedown", down); c.addEventListener("touchstart", down, { passive: false });
    window.addEventListener("mousemove", move); window.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("mouseup", up); window.addEventListener("touchend", up);
  }

  async function fileToCanvas(file) {
    try {
      if (typeof createImageBitmap === "function") {
        const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
        const c = document.createElement("canvas");
        c.width = bmp.width;
        c.height = bmp.height;
        c.getContext("2d").drawImage(bmp, 0, 0);
        bmp.close?.();
        return c;
      }
    } catch (_e) { /* fallback to Image */ }
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(file);
      const img = new Image();
      img.onload = () => {
        const c = document.createElement("canvas");
        c.width = img.naturalWidth || img.width;
        c.height = img.naturalHeight || img.height;
        c.getContext("2d").drawImage(img, 0, 0);
        URL.revokeObjectURL(url);
        resolve(c);
      };
      img.onerror = (err) => { URL.revokeObjectURL(url); reject(err); };
      img.src = url;
    });
  }

  function detectCornersOnCanvas(rawCanvas) {
    const rw = rawCanvas.width, rh = rawCanvas.height;
    const ah = Math.max(120, Math.round((AN_W * rh) / rw));
    const an = document.createElement("canvas");
    an.width = AN_W;
    an.height = ah;
    const actx = an.getContext("2d", { willReadFrequently: true });
    actx.drawImage(rawCanvas, 0, 0, AN_W, ah);
    const { corners } = detectDocument(actx.getImageData(0, 0, AN_W, ah), AN_W, ah);
    return corners || [{ x: 0.04, y: 0.04 }, { x: 0.96, y: 0.04 }, { x: 0.96, y: 0.96 }, { x: 0.04, y: 0.96 }];
  }

  function isImageFile(f) {
    if (!f) return false;
    if (f.type && f.type.startsWith("image/")) return true;
    return /\.(jpe?g|png|webp|bmp|gif|tiff?)$/i.test(f.name || "");
  }

  async function processUploadedImages(files) {
    const imgFiles = Array.from(files || []).filter(isImageFile);
    if (!imgFiles.length) return false;
    try {
      stopCamera();
      for (let i = 0; i < imgFiles.length - 1; i++) {
        const raw = await fileToCanvas(imgFiles[i]);
        const corners = detectCornersOnCanvas(raw);
        const warped = warpPerspective(raw, corners, scanMode, 0);
        const dataUrl = warped.toDataURL("image/jpeg", 0.94);
        const blob = await new Promise((res) => warped.toBlob(res, "image/jpeg", 0.94));
        scannedPages.push({ dataUrl, blob });
      }
      const lastRaw = await fileToCanvas(imgFiles[imgFiles.length - 1]);
      capturedRawCanvas = lastRaw;
      editCorners = detectCornersOnCanvas(lastRaw);
      scanRot = 0;
      editMode = false;
      renderPagesStrip();
      $("liveCamWrap").style.display = "none";
      $("liveReviewWrap").style.display = "block";
      if ($("liveScanExportBtns")) $("liveScanExportBtns").style.display = "flex";
      renderPreview();
      $("liveReviewWrap").scrollIntoView({ behavior: "smooth", block: "nearest" });
      return true;
    } catch (err) {
      if (window.toast) window.toast("Bild konnte nicht verarbeitet werden: " + (err.message || err), false);
      return false;
    }
  }

  async function submitActiveOrPages(action) {
    if (!scannedPages.length && capturedRawCanvas) {
      if (editMode) { editMode = false; renderPreview(); }
      const canvas = $("liveScanResultCanvas");
      const fd = new FormData();
      const blob = await new Promise((res) => canvas.toBlob(res, "image/jpeg", 0.94));
      if (!blob) return;
      fd.append("file_0", blob, "scan_1.jpg");
      fd.append("autocrop", "0");
      fd.append("enhance", "0");
      fd.append("bw", "0");
      fd.append("action", action);
      const r = await fetch("/scan/process", { method: "POST", body: fd });
      if (action === "download") {
        if (!r.ok) return;
        const b = await r.blob();
        const u = URL.createObjectURL(b);
        const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click();
        URL.revokeObjectURL(u);
      } else {
        const d = await r.json();
        if (window.toast) window.toast(d.ok ? "Scan gedruckt!" : (d.error || "Fehler"), d.ok);
        if (d.ok && window.loadDashboardAndJobs) window.loadDashboardAndJobs();
      }
      return;
    }
    return submitScannedPages(action);
  }

  window.PrintHubScanner = {
    start: startCamera,
    stop: stopCamera,
    processUploadedImages,
    hasActiveScan: () => !!(scannedPages.length || capturedRawCanvas),
    submitActiveOrPages,
    init() {
      initCornerDrag();
      $("liveAutoChk")?.addEventListener("change", (e) => { autoCapture = e.target.checked; stableCount = 0; });
      $("liveShutterBtn")?.addEventListener("click", () => captureFrame(lastCorners));
      $("liveRetakeBtn")?.addEventListener("click", startCamera);
      $("liveEditCornersBtn")?.addEventListener("click", () => { editMode = !editMode; renderPreview(); });
      $("liveRotateBtn")?.addEventListener("click", () => { scanRot = (scanRot + 90) % 360; editMode = false; renderPreview(); });
      $("liveColorMode")?.addEventListener("change", (e) => { scanMode = e.target.value; editMode = false; renderPreview(); });
      $("liveAcceptBtn")?.addEventListener("click", acceptCurrentScan);
      $("liveScanDlBtn")?.addEventListener("click", () => submitActiveOrPages("download"));
      $("liveScanPrintBtn")?.addEventListener("click", () => submitActiveOrPages("print"));
    },
  };
})();
