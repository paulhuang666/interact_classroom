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
    return JSON.parse(cleaned);
  }

  async function callGemini(apiKey, model, promptText, imageDataUrl = null) {
    if (!apiKey || !apiKey.trim()) return null;
    const parts = [{ text: promptText }];
    if (imageDataUrl && imageDataUrl.includes(',')) {
      const [header, data] = imageDataUrl.split(',', 2);
      const mimeMatch = header.match(/data:(image\/[a-zA-Z0-9.+-]+);base64/);
      parts.push({
        inline_data: {
          mime_type: mimeMatch ? mimeMatch[1] : 'image/jpeg',
          data,
        },
      });
    }
    const candidates = [model || 'gemini-3.5-flash-lite', 'gemini-3.5-flash-lite', 'gemini-3.0-flash', 'gemini-2.5-flash'];
    const tried = new Set();
    let lastErr = '';
    for (const m of candidates) {
      if (!m || tried.has(m)) continue;
      tried.add(m);
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(m)}:generateContent?key=${encodeURIComponent(apiKey.trim())}`;
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contents: [{ parts }] }),
      });
      if (res.ok) {
        const json = await res.json();
        return json?.candidates?.[0]?.content?.parts?.[0]?.text || '';
      }
      const errText = await res.text();
      lastErr = `Gemini API 錯誤 (${res.status}): ${errText.slice(0, 220)}`;
      if (res.status !== 404) throw new Error(lastErr);
    }
    throw new Error(lastErr || '找不到可用的 Gemini 模型');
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

  return {
    FUN_GROUP_NAMES,
    GROUP_COLORS,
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
  };
})();
