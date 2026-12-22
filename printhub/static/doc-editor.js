/* PrintHub Interactive Document Editor (Crop, Rotate, Filter, Brightness, Contrast) - 100% local */
(() => {
  let srcImg = null; // original HTMLCanvasElement
  let cropMode = false;
  let corners = null; // [{x,y} x4] normalized 0..1 on srcImg
  let dragIdx = -1;
  let dragEdge = -1;
  let dragStartPos = null;
  let dragStartCorners = null;
  let rotDeg = 0;
  let filterMode = "original"; // original | bw | gray | magic
  let brightness = 0; // -60..60
  let contrast = 0;   // -60..80
  let editedBlobCache = null;

  const $ = (id) => document.getElementById(id);

  function resetCorners() {
    corners = [
      { x: 0.02, y: 0.02 },
      { x: 0.98, y: 0.02 },
      { x: 0.98, y: 0.98 },
      { x: 0.02, y: 0.98 },
    ];
  }

  function solveLinear(A, b) {
    const n = b.length;
    const M = A.map((row, i) => row.concat([b[i]]));
    for (let i = 0; i < n; i++) {
      let maxR = i;
      for (let k = i + 1; k < n; k++) {
        if (Math.abs(M[k][i]) > Math.abs(M[maxR][i])) maxR = k;
      }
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

  function homography(dst, src) {
    const A = [], b = [];
    for (let i = 0; i < 4; i++) {
      const u = dst[i].x, v = dst[i].y, x = src[i].x, y = src[i].y;
      A.push([u, v, 1, 0, 0, 0, -x * u, -x * v]); b.push(x);
      A.push([0, 0, 0, u, v, 1, -y * u, -y * v]); b.push(y);
    }
    const h = solveLinear(A, b);
    return h ? [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1] : null;
  }

  function buildEditedCanvas() {
    if (!srcImg) return null;
    const sw = srcImg.width, sh = srcImg.height;
    const pts = corners.map((c) => ({ x: c.x * sw, y: c.y * sh }));
    const topW = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
    const botW = Math.hypot(pts[2].x - pts[3].x, pts[2].y - pts[3].y);
    const leftH = Math.hypot(pts[3].x - pts[0].x, pts[3].y - pts[0].y);
    const rightH = Math.hypot(pts[2].x - pts[1].x, pts[2].y - pts[1].y);

    let dw = Math.max(120, Math.round(Math.max(topW, botW)));
    let dh = Math.max(120, Math.round(Math.max(leftH, rightH)));
    const maxDim = 1800;
    if (Math.max(dw, dh) > maxDim) {
      const s = maxDim / Math.max(dw, dh);
      dw = Math.round(dw * s); dh = Math.round(dh * s);
    }

    const dst = [{ x: 0, y: 0 }, { x: dw - 1, y: 0 }, { x: dw - 1, y: dh - 1 }, { x: 0, y: dh - 1 }];
    const H = homography(dst, pts);
    const out = document.createElement("canvas");
    out.width = dw; out.height = dh;
    const oCtx = out.getContext("2d");

    if (H) {
      const sData = srcImg.getContext("2d").getImageData(0, 0, sw, sh).data;
      const oImg = oCtx.createImageData(dw, dh);
      const od = oImg.data;
      for (let y = 0; y < dh; y++) {
        for (let x = 0; x < dw; x++) {
          const den = H[6] * x + H[7] * y + H[8];
          const cx = Math.max(0, Math.min(sw - 1, (H[0] * x + H[1] * y + H[2]) / den));
          const cy = Math.max(0, Math.min(sh - 1, (H[3] * x + H[4] * y + H[5]) / den));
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
      oCtx.drawImage(srcImg, 0, 0, dw, dh);
    }

    // Rotate
    let fin = out;
    const normRot = ((rotDeg % 360) + 360) % 360;
    if (normRot !== 0) {
      const rc = document.createElement("canvas");
      const swap = normRot === 90 || normRot === 270;
      rc.width = swap ? dh : dw; rc.height = swap ? dw : dh;
      const rCtx = rc.getContext("2d");
      rCtx.translate(rc.width / 2, rc.height / 2);
      rCtx.rotate((normRot * Math.PI) / 180);
      rCtx.drawImage(out, -dw / 2, -dh / 2);
      fin = rc;
    }

    // Brightness, contrast & filter
    if (brightness !== 0 || contrast !== 0 || filterMode !== "original") {
      const ctx = fin.getContext("2d");
      const img = ctx.getImageData(0, 0, fin.width, fin.height);
      const d = img.data;
      const fw = fin.width, fh = fin.height;
      const cf = (259 * (contrast + 255)) / (255 * (259 - contrast));
      for (let i = 0; i < d.length; i += 4) {
        let r = cf * (d[i] + brightness - 128) + 128;
        let g = cf * (d[i + 1] + brightness - 128) + 128;
        let b = cf * (d[i + 2] + brightness - 128) + 128;
        d[i] = Math.max(0, Math.min(255, r));
        d[i + 1] = Math.max(0, Math.min(255, g));
        d[i + 2] = Math.max(0, Math.min(255, b));
      }
      if (filterMode === "gray" || filterMode === "bw" || filterMode === "magic") {
        const lumArr = new Float32Array(fw * fh);
        const intImg = new Float64Array((fw + 1) * (fh + 1));
        for (let y = 0; y < fh; y++) {
          let rowSum = 0;
          const rOff = (y + 1) * (fw + 1), pOff = y * (fw + 1);
          for (let x = 0; x < fw; x++) {
            const j = (y * fw + x) * 4;
            const lum = 0.299 * d[j] + 0.587 * d[j + 1] + 0.114 * d[j + 2];
            lumArr[y * fw + x] = lum;
            rowSum += lum;
            intImg[rOff + x + 1] = intImg[pOff + x + 1] + rowSum;
          }
        }
        const rad = filterMode === "bw" ? Math.max(14, Math.round(fw * 0.022)) : Math.max(24, Math.round(fw * 0.04));
        const st = fw + 1;
        for (let y = 0; y < fh; y++) {
          const y0 = Math.max(0, y - rad), y1 = Math.min(fh - 1, y + rad);
          for (let x = 0; x < fw; x++) {
            const x0 = Math.max(0, x - rad), x1 = Math.min(fw - 1, x + rad);
            const cnt = (x1 - x0 + 1) * (y1 - y0 + 1);
            const mean = (intImg[(y1 + 1) * st + (x1 + 1)] - intImg[y0 * st + (x1 + 1)] - intImg[(y1 + 1) * st + x0] + intImg[y0 * st + x0]) / cnt;
            const lum = lumArr[y * fw + x];
            const j = (y * fw + x) * 4;
            if (filterMode === "magic") {
              const gain = 248 / Math.max(55, mean);
              for (let c = 0; c < 3; c++) {
                let v = d[j + c] * gain;
                if (v > 230 && lum / Math.max(40, mean) > 0.92) v = 255;
                d[j + c] = Math.max(0, Math.min(255, Math.round(v)));
              }
            } else if (filterMode === "bw") {
              const ratio = lum / Math.max(30, mean);
              const val = ratio >= 0.93 || (lum > 180 && ratio >= 0.87) ? 255 : (ratio <= 0.81 ? 0 : Math.round(((ratio - 0.81) / 0.12) * 255));
              d[j] = d[j + 1] = d[j + 2] = val;
            } else {
              const val = Math.max(0, Math.min(255, Math.round((lum * 240) / Math.max(45, mean))));
              d[j] = d[j + 1] = d[j + 2] = val;
            }
          }
        }
      }
      ctx.putImageData(img, 0, 0);
    }
    return fin;
  }

  function render() {
    const cv = $("docEditCanvas");
    if (!cv || !srcImg) return;
    const cropBtn = $("edCropBtn");
    if (cropBtn) {
      cropBtn.textContent = cropMode ? "Zuschnitt anwenden" : "Zuschneiden";
      cropBtn.className = cropMode ? "btn btn-primary" : "btn btn-secondary";
    }
    if (cropMode) {
      const w = srcImg.width, h = srcImg.height;
      cv.width = w; cv.height = h;
      const ctx = cv.getContext("2d");
      ctx.drawImage(srcImg, 0, 0);
      const pts = corners.map((c) => ({ x: c.x * w, y: c.y * h }));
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
      return;
    }
    const edited = buildEditedCanvas();
    if (!edited) return;
    cv.width = edited.width; cv.height = edited.height;
    cv.getContext("2d").drawImage(edited, 0, 0);
    editedBlobCache = null;
  }

  async function loadImageFile(file) {
    let canvas;
    try {
      if (typeof createImageBitmap === "function") {
        const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
        canvas = document.createElement("canvas");
        canvas.width = bmp.width; canvas.height = bmp.height;
        canvas.getContext("2d").drawImage(bmp, 0, 0);
        bmp.close?.();
      }
    } catch (_e) {}
    if (!canvas) {
      canvas = await new Promise((resolve, reject) => {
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
    srcImg = canvas;
    resetCorners();
    rotDeg = 0; filterMode = "original"; brightness = 0; contrast = 0; cropMode = false;
    if ($("edFilter")) $("edFilter").value = "original";
    if ($("edBright")) { $("edBright").value = "0"; $("edBrightVal").textContent = "0"; }
    if ($("edContrast")) { $("edContrast").value = "0"; $("edContrastVal").textContent = "0"; }
    if ($("docEditorCard")) $("docEditorCard").style.display = "block";
    if ($("scanPrintBtn")) $("scanPrintBtn").disabled = false;
    if ($("scanDlBtn")) $("scanDlBtn").disabled = false;
    render();
  }

  async function exportBlob() {
    if (cropMode) { cropMode = false; render(); }
    const cv = $("docEditCanvas");
    if (!cv || !srcImg) return null;
    if (editedBlobCache) return editedBlobCache;
    const blob = await new Promise((res) => cv.toBlob(res, "image/jpeg", 0.94));
    editedBlobCache = blob;
    return blob;
  }

  async function submitEdited(action) {
    const blob = await exportBlob();
    if (!blob) return false;
    const fd = new FormData();
    fd.append("file_0", blob, "edited_scan.jpg");
    fd.append("autocrop", "0");
    fd.append("enhance", "0");
    fd.append("bw", "0");
    fd.append("action", action);
    const r = await fetch("/scan/process", { method: "POST", body: fd });
    if (action === "download") {
      if (!r.ok) return false;
      const b = await r.blob();
      const u = URL.createObjectURL(b);
      const a = document.createElement("a"); a.href = u; a.download = "printhub_bearbeitet.pdf"; a.click();
      URL.revokeObjectURL(u);
      return true;
    }
    const d = await r.json();
    if (window.toast) window.toast(d.ok ? "Bearbeitetes Dokument gedruckt!" : (d.error || "Fehler"), d.ok);
    if (d.ok && window.loadDashboardAndJobs) window.loadDashboardAndJobs();
    return d.ok;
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
      if (!cropMode || !corners) return;
      const p = pos(e);
      let bi = -1, bd = 0.11;
      corners.forEach((c, i) => { const d = Math.hypot(c.x - p.x, c.y - p.y); if (d < bd) { bd = d; bi = i; } });
      dragIdx = bi; dragEdge = -1;
      if (dragIdx === -1) {
        let be = -1, bed = 0.09;
        for (let i = 0; i < 4; i++) {
          const a = corners[i], b = corners[(i + 1) % 4];
          const d = Math.hypot((a.x + b.x) / 2 - p.x, (a.y + b.y) / 2 - p.y);
          if (d < bed) { bed = d; be = i; }
        }
        dragEdge = be;
        if (be !== -1) { dragStartPos = p; dragStartCorners = corners.map((c) => ({ x: c.x, y: c.y })); }
      }
      if (dragIdx !== -1 || dragEdge !== -1) { e.preventDefault(); render(); }
    };
    const move = (e) => {
      if (!cropMode || (dragIdx === -1 && dragEdge === -1)) return;
      e.preventDefault();
      const p = pos(e);
      if (dragIdx !== -1) corners[dragIdx] = p;
      else if (dragEdge !== -1 && dragStartPos) {
        const dx = p.x - dragStartPos.x, dy = p.y - dragStartPos.y;
        const i1 = dragEdge, i2 = (dragEdge + 1) % 4;
        corners[i1] = { x: Math.max(0.005, Math.min(0.995, dragStartCorners[i1].x + dx)), y: Math.max(0.005, Math.min(0.995, dragStartCorners[i1].y + dy)) };
        corners[i2] = { x: Math.max(0.005, Math.min(0.995, dragStartCorners[i2].x + dx)), y: Math.max(0.005, Math.min(0.995, dragStartCorners[i2].y + dy)) };
      }
      render();
    };
    const up = () => { if (dragIdx !== -1 || dragEdge !== -1) { dragIdx = -1; dragEdge = -1; dragStartPos = null; dragStartCorners = null; render(); } };
    cv.addEventListener("mousedown", down); cv.addEventListener("touchstart", down, { passive: false });
    window.addEventListener("mousemove", move); window.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("mouseup", up); window.addEventListener("touchend", up);
  }

  let jscanifyPromise = null;
  let camStream = null;
  let camTimer = null;
  let lastJscCorners = null; // normalized 0..1 [{x,y} x4] TL,TR,BR,BL

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const ex = document.querySelector(`script[src="${src}"]`);
      if (ex) { if (ex.dataset.loaded === "1") return resolve(); ex.addEventListener("load", resolve); ex.addEventListener("error", reject); return; }
      const s = document.createElement("script");
      s.src = src; s.async = true;
      s.onload = () => { s.dataset.loaded = "1"; resolve(); };
      s.onerror = () => reject(new Error("Fehler beim Laden von " + src));
      document.head.appendChild(s);
    });
  }

  function ensureJscanify(statusCb) {
    if (window.jscanify && window.cv && window.cv.Mat) return Promise.resolve(new window.jscanify());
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
      return new window.jscanify();
    })().catch((err) => { jscanifyPromise = null; throw err; });
    return jscanifyPromise;
  }

  function detectCornersOnCanvas(scanner, canvas) {
    const maxW = 360;
    const scale = Math.min(1, maxW / Math.max(1, canvas.width));
    const dw = Math.max(60, Math.round(canvas.width * scale));
    const dh = Math.max(60, Math.round(canvas.height * scale));
    const tmp = document.createElement("canvas");
    tmp.width = dw; tmp.height = dh;
    tmp.getContext("2d").drawImage(canvas, 0, 0, dw, dh);
    let mat = null, contour = null;
    try {
      mat = window.cv.imread(tmp);
      contour = scanner.findPaperContour(mat);
      if (!contour) return null;
      const pts = scanner.getCornerPoints(contour, mat);
      const { topLeftCorner: tl, topRightCorner: tr, bottomRightCorner: br, bottomLeftCorner: bl } = pts || {};
      if (!tl || !tr || !br || !bl) return null;
      const area = Math.abs(
        (tl.x * tr.y - tr.x * tl.y) +
        (tr.x * br.y - br.x * tr.y) +
        (br.x * bl.y - bl.x * br.y) +
        (bl.x * tl.y - tl.x * bl.y)
      ) / 2;
      if (area < dw * dh * 0.12) return null;
      return [
        { x: Math.max(0.005, Math.min(0.995, tl.x / dw)), y: Math.max(0.005, Math.min(0.995, tl.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, tr.x / dw)), y: Math.max(0.005, Math.min(0.995, tr.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, br.x / dw)), y: Math.max(0.005, Math.min(0.995, br.y / dh)) },
        { x: Math.max(0.005, Math.min(0.995, bl.x / dw)), y: Math.max(0.005, Math.min(0.995, bl.y / dh)) },
      ];
    } catch (_e) {
      return null;
    } finally {
      if (contour) contour.delete();
      if (mat) mat.delete();
    }
  }

  function stopCamera() {
    if (camTimer) { clearInterval(camTimer); camTimer = null; }
    if (camStream) { camStream.getTracks().forEach((t) => t.stop()); camStream = null; }
    const wrap = $("jscCamWrap");
    if (wrap) wrap.style.display = "none";
  }

  function drawCamOverlay(normCorners) {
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
    ctx.fillStyle = "rgba(34, 197, 94, 0.16)";
    ctx.strokeStyle = "#22c55e";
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
      const scanner = await ensureJscanify(setSt);
      setSt("Starte Kamera...");
      const portrait = window.innerHeight > window.innerWidth;
      camStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", width: { ideal: portrait ? 1080 : 1920 }, height: { ideal: portrait ? 1440 : 1080 } },
        audio: false,
      });
      const v = $("jscCamVideo");
      v.srcObject = camStream;
      await v.play();
      lastJscCorners = null;
      setSt("Dokument ins Bild halten & Auslöser drücken");
      const frame = document.createElement("canvas");
      camTimer = setInterval(() => {
        if (!camStream || !v.videoWidth || v.readyState < 2) return;
        const tw = 360, th = Math.max(120, Math.round((tw * v.videoHeight) / v.videoWidth));
        frame.width = tw; frame.height = th;
        frame.getContext("2d").drawImage(v, 0, 0, tw, th);
        const found = detectCornersOnCanvas(scanner, frame);
        lastJscCorners = found;
        drawCamOverlay(found);
        setSt(found ? "Dokumentkanten erkannt (OpenCV) – Auslöser drücken" : "Dokument ins Bild halten (Kanten sichtbar)");
      }, 160);
    } catch (err) {
      setSt("Fehler: " + (err.message || err.name));
    }
  }

  function loadCanvasIntoEditor(canvas, initialCorners) {
    srcImg = canvas;
    if (initialCorners && initialCorners.length === 4) {
      corners = initialCorners.map((c) => ({ x: c.x, y: c.y }));
    } else {
      resetCorners();
    }
    rotDeg = 0; filterMode = "original"; brightness = 0; contrast = 0; cropMode = false;
    if ($("edFilter")) $("edFilter").value = "original";
    if ($("edBright")) { $("edBright").value = "0"; $("edBrightVal").textContent = "0"; }
    if ($("edContrast")) { $("edContrast").value = "0"; $("edContrastVal").textContent = "0"; }
    if ($("docEditorCard")) $("docEditorCard").style.display = "block";
    if ($("scanPrintBtn")) $("scanPrintBtn").disabled = false;
    if ($("scanDlBtn")) $("scanDlBtn").disabled = false;
    render();
    $("docEditorCard")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function captureCamera() {
    const v = $("jscCamVideo");
    if (!v || !v.videoWidth) return;
    const raw = document.createElement("canvas");
    raw.width = v.videoWidth; raw.height = v.videoHeight;
    raw.getContext("2d").drawImage(v, 0, 0);
    let detected = lastJscCorners;
    try {
      const scanner = await ensureJscanify();
      detected = detectCornersOnCanvas(scanner, raw) || detected;
    } catch (_e) {}
    stopCamera();
    loadCanvasIntoEditor(raw, detected);
    if ($("scanFname")) $("scanFname").textContent = detected ? "Kamera-Scan mit OpenCV-Kanten" : "Kamera-Scan (Kanten manuell anpassen)";
  }

  async function autoDetectCurrentEdges() {
    if (!srcImg) return;
    const btn = $("edAutoCropBtn");
    if (btn) btn.textContent = "Suche...";
    try {
      const scanner = await ensureJscanify((msg) => window.toast?.(msg, true));
      const found = detectCornersOnCanvas(scanner, srcImg);
      if (found) {
        corners = found;
        cropMode = false;
        render();
        window.toast?.("Dokumentkanten per OpenCV erkannt!", true);
      } else {
        cropMode = true;
        render();
        window.toast?.("Keine klaren Kanten gefunden – bitte manuell ziehen.", false);
      }
    } catch (err) {
      window.toast?.("OpenCV-Fehler: " + (err.message || err), false);
    } finally {
      if (btn) btn.textContent = "Auto-Kanten (OpenCV)";
    }
  }

  window.PrintHubEditor = {
    loadImageFile,
    hasActive: () => !!srcImg,
    submitEdited,
    stopCamera,
    init() {
      initDrag();
      $("jscStartCamBtn")?.addEventListener("click", startCamera);
      $("jscStopCamBtn")?.addEventListener("click", stopCamera);
      $("jscShutterBtn")?.addEventListener("click", captureCamera);
      $("edAutoCropBtn")?.addEventListener("click", autoDetectCurrentEdges);
      $("edCropBtn")?.addEventListener("click", () => { cropMode = !cropMode; render(); });
      $("edRotLBtn")?.addEventListener("click", () => { rotDeg = (rotDeg - 90) % 360; cropMode = false; render(); });
      $("edRotRBtn")?.addEventListener("click", () => { rotDeg = (rotDeg + 90) % 360; cropMode = false; render(); });
      $("edResetBtn")?.addEventListener("click", () => {
        resetCorners(); rotDeg = 0; filterMode = "original"; brightness = 0; contrast = 0; cropMode = false;
        if ($("edFilter")) $("edFilter").value = "original";
        if ($("edBright")) { $("edBright").value = "0"; $("edBrightVal").textContent = "0"; }
        if ($("edContrast")) { $("edContrast").value = "0"; $("edContrastVal").textContent = "0"; }
        render();
      });
      $("edFilter")?.addEventListener("change", (e) => { filterMode = e.target.value; cropMode = false; render(); });
      $("edBright")?.addEventListener("input", (e) => { brightness = parseInt(e.target.value || "0", 10); $("edBrightVal").textContent = String(brightness); render(); });
      $("edContrast")?.addEventListener("input", (e) => { contrast = parseInt(e.target.value || "0", 10); $("edContrastVal").textContent = String(contrast); render(); });
    },
  };
})();
