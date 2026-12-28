/**
 * InterAct AI 高互動課堂（GitHub Pages + Supabase + Gemini 純靜態版）共用核心模組
 * 所有 AI 呼叫僅由教師端瀏覽器發起，API Key 僅存放於教師本機 localStorage，絕不上傳 GitHub 或暴露給學生端。
 */

window.InterActCore = (() => {
  const FUN_GROUP_NAMES = [
    '海綿七劍客', '章魚八隻手', '派對泡泡隊', '星際探險隊',
    '閃電思考者', '創意火箭隊', '智慧貓頭鷹', '未來領航員',
    '黃金腦力組', '量子突破隊', '超能學習團', '極光行動組',
  ];

  const GROUP_COLORS = [
    '#6366f1', '#ec4899', '#10b981', '#f59e0b',
    '#3b82f6', '#8b5cf6', '#ef4444', '#14b8a6',
  ];

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  function genId(prefix = '') {
    return prefix + Math.random().toString(36).slice(2, 10);
  }

  function genRoomCode() {
    const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    let out = '';
    for (let i = 0; i < 6; i++) out += chars[Math.floor(Math.random() * chars.length)];
    return out;
  }

  function normalizeSupabaseProject(input) {
    const raw = (input || '').trim().replace(/['"\s]+/g, '').replace(/\/+$/, '');
    if (!raw) return { projectId: '', url: '' };
    const dashMatch = raw.match(/supabase\.com\/dashboard\/project\/([a-z0-9-]+)/i);
    if (dashMatch) return { projectId: dashMatch[1], url: `https://${dashMatch[1]}.supabase.co` };
    const apiMatch = raw.match(/^https?:\/\/([a-z0-9-]+)\.supabase\.co/i);
    if (apiMatch) return { projectId: apiMatch[1], url: `https://${apiMatch[1]}.supabase.co` };
    if (/^[a-z0-9-]+$/i.test(raw)) return { projectId: raw, url: `https://${raw}.supabase.co` };
    return { projectId: raw, url: raw };
  }

  function parseJsonFromLlm(text) {
    let cleaned = (text || '').trim();
    if (cleaned.includes('```json')) {
      cleaned = cleaned.split('```json')[1].split('```')[0].trim();
    } else if (cleaned.includes('```')) {
      cleaned = cleaned.split('```')[1].split('```')[0].trim();
    }
    // Extract outermost JSON object if surrounded by extra text
    const firstBrace = cleaned.indexOf('{');
    const lastBrace = cleaned.lastIndexOf('}');
    if (firstBrace !== -1 && lastBrace > firstBrace) {
      cleaned = cleaned.slice(firstBrace, lastBrace + 1);
    }
    try {
      return JSON.parse(cleaned);
    } catch (_) {
      // Repair common LLM JSON glitches: trailing commas & raw control chars inside strings
      const repaired = cleaned
        .replace(/,\s*([}\]])/g, '$1')
        .replace(/[\u0000-\u0019]+/g, ' ');
      return JSON.parse(repaired);
    }
  }

  function dataUrlToInlinePart(item) {
    if (!item) return null;
    if (typeof item === 'object' && item.mime_type && item.data) {
      return { inline_data: { mime_type: item.mime_type, data: item.data } };
    }
    if (typeof item === 'string' && item.includes(',')) {
      const [header, data] = item.split(',', 2);
      const mimeMatch = header.match(/data:([a-zA-Z0-9.+/-]+);base64/);
      return {
        inline_data: {
          mime_type: mimeMatch ? mimeMatch[1] : 'image/jpeg',
          data,
        },
      };
    }
    return null;
  }

  async function callGemini(apiKey, model, promptText, mediaInput = null, options = {}) {
    if (!apiKey || !apiKey.trim()) return null;
    const parts = [{ text: promptText }];
    const mediaList = Array.isArray(mediaInput) ? mediaInput : (mediaInput ? [mediaInput] : []);
    for (const m of mediaList) {
      const part = dataUrlToInlinePart(m);
      if (part) parts.push(part);
    }
    const reqBody = { contents: [{ parts }] };
    if (options && options.jsonMode) {
      reqBody.generationConfig = { responseMimeType: 'application/json' };
    }
    const candidates = [model || 'gemini-3.5-flash-lite', 'gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.0-flash', 'gemini-2.5-pro', 'gemini-2.5-flash'];
    const tried = new Set();
    let lastErr = '';
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

    for (const m of candidates) {
      if (!m || tried.has(m)) continue;
      tried.add(m);
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(m)}:generateContent?key=${encodeURIComponent(apiKey.trim())}`;

      // Retry once on transient 503/500 spikes before failing over to next model
      for (let attempt = 0; attempt < 2; attempt++) {
        const res = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(reqBody),
        });
        if (res.ok) {
          const json = await res.json();
          return json?.candidates?.[0]?.content?.parts?.[0]?.text || '';
        }
        const errText = await res.text();
        lastErr = `Gemini API 錯誤 (${res.status}): ${errText.slice(0, 220)}`;
        if (res.status === 404) break; // model unavailable -> try next candidate immediately
        if (res.status === 503 || res.status === 500 || res.status === 429) {
          if (attempt === 0) {
            await sleep(1600);
            continue;
          }
          break; // still overloaded -> fail over to next candidate model
        }
        throw new Error(lastErr); // auth/bad-request error -> surface immediately
      }
    }
    if (lastErr.includes('(503)')) {
      throw new Error('Google Gemini 伺服器目前暫時尖峰忙碌 (503)，系統已自動重試並切換備援模型仍忙碌中，請稍等 10～20 秒後再點擊一次！');
    }
    throw new Error(lastErr || '找不到可用的 Gemini 模型');
  }

  // ---- Page / Slide Range Parser (e.g. "1-5, 8") ----
  function parsePageRange(rangeStr, totalPages) {
    const total = Math.max(1, totalPages || 1);
    const raw = (rangeStr || '').trim();
    if (!raw) return Array.from({ length: total }, (_, i) => i + 1);
    const set = new Set();
    for (const token of raw.split(/[,，、;\s]+/)) {
      if (!token) continue;
      if (token.includes('-') || token.includes('~') || token.includes('～')) {
        const [aStr, bStr] = token.split(/[-~～]/);
        const a = Math.max(1, Math.min(total, parseInt(aStr, 10) || 1));
        const b = Math.max(1, Math.min(total, parseInt(bStr, 10) || total));
        for (let p = Math.min(a, b); p <= Math.max(a, b); p++) set.add(p);
      } else {
        const p = parseInt(token, 10);
        if (p >= 1 && p <= total) set.add(p);
      }
    }
    const arr = Array.from(set).sort((x, y) => x - y);
    return arr.length ? arr : Array.from({ length: total }, (_, i) => i + 1);
  }

  function arrayBufferToBase64(buffer) {
    const bytes = new Uint8Array(buffer);
    const chunkSize = 0x8000;
    let binary = '';
    for (let i = 0; i < bytes.length; i += chunkSize) {
      binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunkSize));
    }
    return btoa(binary);
  }

  function resizeImageBlobToDataUrl(blob, maxDim = 1024) {
    return new Promise((resolve) => {
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = () => {
        let { width, height } = img;
        if (width > maxDim || height > maxDim) {
          const ratio = Math.min(maxDim / width, maxDim / height);
          width = Math.round(width * ratio);
          height = Math.round(height * ratio);
        }
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, width, height);
        ctx.drawImage(img, 0, 0, width, height);
        URL.revokeObjectURL(url);
        resolve(canvas.toDataURL('image/jpeg', 0.82));
      };
      img.onerror = () => { URL.revokeObjectURL(url); resolve(null); };
      img.src = url;
    });
  }

  function extractXmlParagraphs(xmlStr, pLocalName, tLocalName) {
    const doc = new DOMParser().parseFromString(xmlStr, 'application/xml');
    const allEls = doc.getElementsByTagName('*');
    const lines = [];
    for (let i = 0; i < allEls.length; i++) {
      if (allEls[i].localName === pLocalName) {
        const children = allEls[i].getElementsByTagName('*');
        let line = '';
        for (let j = 0; j < children.length; j++) {
          if (children[j].localName === tLocalName) line += children[j].textContent || '';
        }
        if (line.trim()) lines.push(line.trim());
      }
    }
    return lines.join('\n');
  }

  // ---- Parse PDF / PPTX / DOCX / Image / TXT in Browser ----
  async function extractTeachingDocument(file, onProgress = null) {
    const name = file.name || '未命名教材';
    const ext = name.split('.').pop().toLowerCase();
    const report = (msg) => { if (onProgress) onProgress(msg); };

    if (ext === 'ppt') {
      throw new Error('偵測到舊版 .ppt 格式（Office 97-2003）。請先在 PowerPoint「另存新檔」為 .pptx 或匯出為 .pdf 後再上傳！');
    }

    // 1. Image files
    if (file.type.startsWith('image/') || ['png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp'].includes(ext)) {
      report('正在讀取圖片...');
      const dataUrl = await resizeImageBlobToDataUrl(file, 1400);
      return {
        fileName: name,
        kind: 'image',
        unitLabel: '張圖片',
        totalPages: 1,
        pages: [{ pageNum: 1, text: '', images: dataUrl ? [dataUrl] : [] }],
      };
    }

    // 2. PDF files
    if (ext === 'pdf' || file.type === 'application/pdf') {
      report('正在載入 PDF 檔案...');
      const buf = await file.arrayBuffer();
      let rawPdfPart = null;
      if (file.size <= 14 * 1024 * 1024) {
        rawPdfPart = { mime_type: 'application/pdf', data: arrayBufferToBase64(buf) };
      }

      if (!window.pdfjsLib) {
        return {
          fileName: name,
          kind: 'pdf',
          unitLabel: '頁 PDF',
          totalPages: 1,
          pages: [{ pageNum: 1, text: '（PDF 將直接交由 Gemini 多模態視覺引擎解析）', images: [] }],
          rawPdfPart,
        };
      }

      const pdf = await window.pdfjsLib.getDocument({ data: new Uint8Array(buf.slice(0)) }).promise;
      const pages = [];
      for (let p = 1; p <= pdf.numPages; p++) {
        report(`正在解析 PDF 第 ${p} / ${pdf.numPages} 頁...`);
        const page = await pdf.getPage(p);
        const tc = await page.getTextContent();
        let lastY = null;
        let pageText = '';
        for (const item of tc.items) {
          const y = item.transform ? Math.round(item.transform[5]) : null;
          if (lastY !== null && y !== null && Math.abs(y - lastY) > 6) pageText += '\n';
          else if (pageText && !pageText.endsWith('\n') && !pageText.endsWith(' ')) pageText += ' ';
          pageText += item.str || '';
          if (y !== null) lastY = y;
        }
        pages.push({ pageNum: p, text: pageText.trim(), images: [] });
      }

      // Helper to render specific PDF pages to JPEG (for scanned PDFs or specific page ranges)
      const renderPdfPages = async (pageNums) => {
        const rendered = [];
        for (const pNum of pageNums.slice(0, 6)) {
          const page = await pdf.getPage(pNum);
          const vp = page.getViewport({ scale: 1.35 });
          const canvas = document.createElement('canvas');
          canvas.width = vp.width;
          canvas.height = vp.height;
          await page.render({ canvasContext: canvas.getContext('2d'), viewport: vp }).promise;
          rendered.push(canvas.toDataURL('image/jpeg', 0.82));
        }
        return rendered;
      };

      return {
        fileName: name,
        kind: 'pdf',
        unitLabel: '頁 PDF',
        totalPages: pdf.numPages,
        pages,
        rawPdfPart,
        renderPdfPages,
        pdfDoc: pdf,
      };
    }

    // 3. PPTX Presentation files
    if (ext === 'pptx') {
      if (!window.JSZip) throw new Error('JSZip 元件尚未載入完成，請檢查網路連線後重試');
      report('正在解壓縮並解析 PPTX 投影片...');
      const buf = await file.arrayBuffer();
      const zip = await window.JSZip.loadAsync(buf);

      const slideEntries = [];
      zip.forEach((relPath, entry) => {
        const m = relPath.match(/^ppt\/slides\/slide(\d+)\.xml$/i);
        if (m) slideEntries.push({ num: parseInt(m[1], 10), entry });
      });
      slideEntries.sort((a, b) => a.num - b.num);
      if (!slideEntries.length) throw new Error('在 PPTX 檔案中找不到投影片內容');

      const pages = [];
      let extractedImagesCount = 0;

      for (let idx = 0; idx < slideEntries.length; idx++) {
        const { num, entry } = slideEntries[idx];
        report(`正在讀取第 ${idx + 1} / ${slideEntries.length} 張投影片...`);
        const xml = await entry.async('string');
        let slideText = extractXmlParagraphs(xml, 'p', 't');

        // Extract speaker notes if available
        const noteFile = zip.file(`ppt/notesSlides/notesSlide${num}.xml`);
        if (noteFile) {
          const noteXml = await noteFile.async('string');
          const noteText = extractXmlParagraphs(noteXml, 'p', 't');
          if (noteText && noteText !== String(num)) {
            slideText += `\n[講者備忘稿] ${noteText}`;
          }
        }

        // Extract embedded images on this slide (keep up to 12 across deck for speed)
        const slideImages = [];
        if (extractedImagesCount < 12) {
          const relFile = zip.file(`ppt/slides/_rels/slide${num}.xml.rels`);
          if (relFile) {
            const relXml = await relFile.async('string');
            const relDoc = new DOMParser().parseFromString(relXml, 'application/xml');
            const rels = relDoc.getElementsByTagName('*');
            for (let r = 0; r < rels.length && slideImages.length < 2; r++) {
              const target = rels[r].getAttribute && rels[r].getAttribute('Target');
              if (target && /\.(png|jpe?g|webp)$/i.test(target)) {
                const mediaPath = 'ppt/' + target.replace(/^(\.\.\/)+/, '');
                const imgEntry = zip.file(mediaPath);
                if (imgEntry) {
                  const blob = await imgEntry.async('blob');
                  if (blob.size > 4096) { // skip tiny 1x1 bullet icons
                    const dUrl = await resizeImageBlobToDataUrl(blob, 960);
                    if (dUrl) {
                      slideImages.push(dUrl);
                      extractedImagesCount++;
                    }
                  }
                }
              }
            }
          }
        }

        pages.push({ pageNum: idx + 1, text: slideText.trim(), images: slideImages });
      }

      return {
        fileName: name,
        kind: 'pptx',
        unitLabel: '張投影片',
        totalPages: pages.length,
        pages,
      };
    }

    // 4. DOCX Word Handouts (bonus convenience)
    if (ext === 'docx' && window.JSZip) {
      report('正在解析 Word 講義...');
      const zip = await window.JSZip.loadAsync(await file.arrayBuffer());
      const docEntry = zip.file('word/document.xml');
      if (!docEntry) throw new Error('無法讀取 DOCX 內容');
      const text = extractXmlParagraphs(await docEntry.async('string'), 'p', 't');
      return {
        fileName: name,
        kind: 'docx',
        unitLabel: '份講義',
        totalPages: 1,
        pages: [{ pageNum: 1, text, images: [] }],
      };
    }

    // 5. Plain text / Markdown
    const txt = await file.text();
    return {
      fileName: name,
      kind: 'text',
      unitLabel: '份文字檔',
      totalPages: 1,
      pages: [{ pageNum: 1, text: txt, images: [] }],
    };
  }

  async function buildMaterialPayloadForAI(doc, rangeStr) {
    if (!doc) return { combinedText: '', mediaParts: [], selectedCount: 0 };
    const selectedNums = parsePageRange(rangeStr, doc.totalPages);
    const selectedSet = new Set(selectedNums);
    const selectedPages = doc.pages.filter((p) => selectedSet.has(p.pageNum));
    const isFullDoc = selectedPages.length === doc.totalPages;

    const textBlocks = selectedPages
      .map((p) => {
        const label = doc.kind === 'pptx' ? `【投影片 第 ${p.pageNum} 張】` : (doc.totalPages > 1 ? `【第 ${p.pageNum} 頁】` : '');
        return p.text ? `${label}\n${p.text}`.trim() : '';
      })
      .filter(Boolean);

    const combinedText = textBlocks.join('\n\n');
    let mediaParts = [];

    if (doc.kind === 'pdf') {
      const avgChars = combinedText.length / Math.max(1, selectedPages.length);
      if (isFullDoc && doc.rawPdfPart && selectedPages.length <= 25) {
        // Send native PDF directly to Gemini so charts, tables, formulas & scanned pages are preserved
        mediaParts.push(doc.rawPdfPart);
      } else if (doc.renderPdfPages && (avgChars < 60 || !isFullDoc)) {
        // Specific page range selected OR large/scanned PDF: render selected pages to images
        mediaParts = await doc.renderPdfPages(selectedNums);
      } else if (doc.rawPdfPart) {
        mediaParts.push(doc.rawPdfPart);
      }
    } else {
      for (const p of selectedPages) {
        for (const img of (p.images || [])) {
          if (mediaParts.length < 6) mediaParts.push(img);
        }
      }
    }

    return {
      combinedText,
      mediaParts,
      selectedCount: selectedPages.length,
      selectedNums,
    };
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  function buildCsvContent(report, activities, allResponses) {
    const rows = [
      ['InterAct 課堂互動報告', report.title, report.generated_at],
      [],
      ['學生姓名', '分組', '課堂積分', '題目作答數', '彈幕提問數', 'Exit Ticket', '總互動次數'],
      ...report.student_rows.map((r) => [r.name, r.group, r.points, r.answers, r.danmaku, r.exit_ticket, r.total]),
      [],
      ['=== 題目作答明細 ==='],
      ['題目名稱', '題型', '學生姓名', '作答內容', 'AI 回饋'],
    ];
    for (const a of activities) {
      for (const r of allResponses.filter((x) => x.activity_id === a.id)) {
        rows.push([a.title, a.type, r.student_name || '', r.text || String(r.answer ?? ''), r.ai_feedback || '']);
      }
    }
    const csvEscape = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    return '\ufeff' + rows.map((row) => row.map(csvEscape).join(',')).join('\r\n');
  }

  function openPrintableReportHtml(report) {
    const k = report.kpi;
    const recsHtml = (report.recommendations || []).map((r) => `<li>${esc(r)}</li>`).join('');
    const rowsHtml = (report.student_rows || []).map((r) =>
      `<tr><td>${esc(r.name)}</td><td>${esc(r.group)}</td><td>${r.points}</td><td>${r.answers}</td><td>${r.danmaku}</td><td>${r.total}</td></tr>`
    ).join('');
    const html = `<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><title>InterAct 課堂互動報告 - ${esc(report.title)}</title>
<style>
body{font-family:'Microsoft JhengHei',sans-serif;max-width:960px;margin:32px auto;padding:0 20px;color:#1e293b;line-height:1.7;}
h1{color:#4338ca;margin-bottom:4px;} .sub{color:#64748b;margin-bottom:24px;}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:24px;}
.kpi{background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:16px;text-align:center;}
.kpi .val{font-size:26px;font-weight:700;color:#4f46e5;} .kpi .lbl{font-size:13px;color:#64748b;}
.box{background:#f8fafc;border-left:4px solid #6366f1;padding:18px 22px;border-radius:8px;margin-bottom:24px;}
.badge{display:inline-block;background:#dcfce7;color:#166534;padding:3px 12px;border-radius:99px;font-weight:700;font-size:13px;}
table{width:100%;border-collapse:collapse;margin-top:12px;} th,td{border:1px solid #e2e8f0;padding:10px;text-align:left;} th{background:#f1f5f9;}
@media print{.no-print{display:none;}}
</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center;">
  <div><h1>INTERACT SESSION REPORT 課堂互動報告</h1><div class="sub">${esc(report.title)} ｜ 場次代碼：${esc(report.room_code)} ｜ 產生時間：${esc(report.generated_at)}</div></div>
  <button class="no-print" onclick="window.print()" style="padding:10px 18px;background:#4f46e5;color:#fff;border:none;border-radius:8px;cursor:pointer;font-weight:700;">列印 / 存為 PDF</button>
</div>
<div class="kpis">
  <div class="kpi"><div class="val">${k.participants}</div><div class="lbl">參與人數</div></div>
  <div class="kpi"><div class="val">${k.total_interactions}</div><div class="lbl">總互動次數</div></div>
  <div class="kpi"><div class="val">${k.activities_count} / ${k.responses_count}</div><div class="lbl">題目 / 回應數</div></div>
  <div class="kpi"><div class="val">${k.avg_participation_rate}%</div><div class="lbl">平均參與率</div></div>
  <div class="kpi"><div class="val">${k.duration_minutes} 分</div><div class="lbl">總時長</div></div>
</div>
<div class="box">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;"><strong>AI 課堂總評</strong><span class="badge">互動程度：${esc(k.engagement_level)}</span></div>
  <p>${esc(report.ai_summary)}</p>
  <strong>教學延伸建議：</strong><ul>${recsHtml}</ul>
</div>
<h2>學生參與明細</h2>
<table><thead><tr><th>姓名</th><th>分組</th><th>積分</th><th>題目作答</th><th>彈幕提問</th><th>總互動</th></tr></thead><tbody>${rowsHtml}</tbody></table>
</body></html>`;
    const win = window.open('', '_blank');
    if (win) {
      win.document.write(html);
      win.document.close();
    }
  }

  async function sha256Hex(text) {
    const str = String(text ?? '');
    if (window.crypto && window.crypto.subtle) {
      const buf = new TextEncoder().encode(str);
      const digest = await window.crypto.subtle.digest('SHA-256', buf);
      return Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, '0')).join('');
    }
    // Fallback hash for non-HTTPS file:// preview
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return 'fnv_' + (h >>> 0).toString(16);
  }

  const SLIDE_THEMES = {
    tech_dark: {
      name: '科技深藍（InterAct 經典）',
      bg: '#0f172a',
      cardBg: '#1e293b',
      titleColor: '#f8fafc',
      textColor: '#cbd5e1',
      accent: '#818cf8',
      accentSoft: 'rgba(129, 140, 248, 0.16)',
      pptxBg: '0F172A',
      pptxCard: '1E293B',
      pptxTitle: 'F8FAFC',
      pptxText: 'CBD5E1',
      pptxAccent: '818CF8',
    },
    academic_blue: {
      name: '現代學院藍白',
      bg: '#f8fafc',
      cardBg: '#ffffff',
      titleColor: '#1e3a8a',
      textColor: '#334155',
      accent: '#2563eb',
      accentSoft: '#eff6ff',
      pptxBg: 'F8FAFC',
      pptxCard: 'FFFFFF',
      pptxTitle: '1E3A8A',
      pptxText: '334155',
      pptxAccent: '2563EB',
    },
    clean_mint: {
      name: '簡約清新淺綠',
      bg: '#f0fdf4',
      cardBg: '#ffffff',
      titleColor: '#065f46',
      textColor: '#1f2937',
      accent: '#10b981',
      accentSoft: '#dcfce7',
      pptxBg: 'F0FDF4',
      pptxCard: 'FFFFFF',
      pptxTitle: '065F46',
      pptxText: '1F2937',
      pptxAccent: '10B981',
    },
  };

  async function exportDeckToPptx(deck, themeKey = 'tech_dark') {
    if (!window.PptxGenJS) {
      throw new Error('PptxGenJS 匯出元件尚未載入完成，請檢查網路連線後重試');
    }
    const th = SLIDE_THEMES[themeKey] || SLIDE_THEMES.tech_dark;
    const pptx = new window.PptxGenJS();
    pptx.layout = 'LAYOUT_WIDE'; // 13.33 x 7.5 in (16:9)
    pptx.author = 'InterAct AI Classroom';
    pptx.title = deck.title || 'AI 教學簡報';

    const slides = deck.slides || [];
    slides.forEach((s, idx) => {
      const slide = pptx.addSlide();
      slide.background = { color: th.pptxBg };

      // Top accent bar
      slide.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.33, h: 0.14, fill: { color: th.pptxAccent } });

      if (idx === 0 || s.layout === 'cover') {
        slide.addText(s.title || deck.title || '教學簡報', {
          x: 0.9, y: 2.1, w: 11.5, h: 1.6,
          fontSize: 40, bold: true, color: th.pptxTitle, align: 'center', fontFace: 'Microsoft JhengHei',
        });
        if (s.subtitle) {
          slide.addText(s.subtitle, {
            x: 1.2, y: 3.9, w: 10.9, h: 1.0,
            fontSize: 20, color: th.pptxAccent, align: 'center', fontFace: 'Microsoft JhengHei',
          });
        }
        if ((s.bullets || []).length) {
          slide.addText(s.bullets.join('  ｜  '), {
            x: 1.2, y: 5.2, w: 10.9, h: 0.6,
            fontSize: 15, color: th.pptxText, align: 'center', fontFace: 'Microsoft JhengHei',
          });
        }
      } else {
        // Section tag & Title
        if (s.tag) {
          slide.addText(s.tag, {
            x: 0.7, y: 0.4, w: 4.5, h: 0.38,
            fontSize: 13, bold: true, color: th.pptxAccent, fontFace: 'Microsoft JhengHei',
          });
        }
        slide.addText(s.title || `第 ${idx + 1} 頁`, {
          x: 0.7, y: s.tag ? 0.78 : 0.48, w: 11.9, h: 0.85,
          fontSize: 28, bold: true, color: th.pptxTitle, fontFace: 'Microsoft JhengHei',
        });

        const hasImg = s.images && s.images.length > 0;
        const bulletW = hasImg ? 6.6 : 11.7;
        const bullets = (s.bullets || []).map((b) => ({
          text: String(b),
          options: { bullet: true, breakLine: true, paraSpaceAfter: 10 },
        }));

        if (bullets.length) {
          slide.addText(bullets, {
            x: 0.75, y: 1.8, w: bulletW, h: s.interaction_prompt ? 3.8 : 4.9,
            fontSize: 18, color: th.pptxText, valign: 'top', fontFace: 'Microsoft JhengHei',
          });
        }

        if (hasImg) {
          try {
            slide.addImage({ data: s.images[0], x: 7.65, y: 1.8, w: 5.0, h: 3.6, sizing: { type: 'contain', w: 5.0, h: 3.6 } });
          } catch (_) {}
        }

        if (s.interaction_prompt) {
          slide.addShape(pptx.ShapeType.roundRect, {
            x: 0.7, y: 5.75, w: 11.9, h: 1.05,
            fill: { color: th.pptxCard }, line: { color: th.pptxAccent, width: 1.5 },
          });
          slide.addText(`🎯 課堂互動提問：${s.interaction_prompt}`, {
            x: 0.95, y: 5.9, w: 11.4, h: 0.75,
            fontSize: 16, bold: true, color: th.pptxAccent, fontFace: 'Microsoft JhengHei',
          });
        }
      }

      // Page number footer
      slide.addText(`${idx + 1} / ${slides.length}`, {
        x: 11.6, y: 7.02, w: 1.2, h: 0.3,
        fontSize: 11, color: th.pptxText, align: 'right',
      });

      if (s.speaker_notes) {
        slide.addNotes(s.speaker_notes);
      }
    });

    const safeName = (deck.title || 'InterAct_Slides').replace(/[\\/:*?"<>|]/g, '_').slice(0, 50);
    await pptx.writeFile({ fileName: `${safeName}.pptx` });
  }

  return {
    FUN_GROUP_NAMES,
    GROUP_COLORS,
    SLIDE_THEMES,
    esc,
    genId,
    genRoomCode,
    normalizeSupabaseProject,
    parseJsonFromLlm,
    callGemini,
    downloadFile,
    buildCsvContent,
    openPrintableReportHtml,
    sha256Hex,
    parsePageRange,
    extractTeachingDocument,
    buildMaterialPayloadForAI,
    exportDeckToPptx,
  };
})();
