"""
InterAct AI 高互動課堂系統 - 後端伺服器 (FastAPI + WebSocket + Gemini AI)
複刻自連育仁老師《AI 時代的教學創新：InterAct 高互動課堂實作》核心功能：
1. 場次 QR Code / 代碼加入、學生身分記憶與斷線重連、分組管理與加分
2. 課堂活動：截圖/教材 AI 出題、文字派題（選擇/是非/簡答/畫板標註）、即時文字雲、全班相機 AI 辨識、作業拍照上傳與 AI 回饋
3. 即時互動：課堂彈幕提問牆、課堂語音轉錄與多語即時字幕翻譯
4. 教學工具：課堂倒數計時器、星空隨機抽籤、歷史題目切換
5. 課後整理：AI 生成 Exit Ticket、下課並產生 INTERACT SESSION REPORT（含 AI 課堂總評、HTML 報告與 CSV/Excel 匯出）
"""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import random
import socket
import string
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from google import genai
    from google.genai import types as genai_types
    HAS_GENAI = True
except Exception:
    HAS_GENAI = False

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
CONFIG_FILE = DATA_DIR / "config.json"

app = FastAPI(title="InterAct AI 高互動課堂系統")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helpers & Config
# ---------------------------------------------------------------------------
def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def load_config() -> Dict[str, Any]:
    default = {
        "gemini_api_key": os.environ.get("GEMINI_API_KEY", ""),
        "gemini_model": "gemini-3.5-flash-lite",
        "teacher_name": "老師",
        "course_title": "AI 高互動 InterAct 課堂",
    }
    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            default.update({k: v for k, v in saved.items() if v is not None})
        except Exception:
            pass
    return default


def save_config(cfg: Dict[str, Any]) -> None:
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def gen_room_code() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


FUN_GROUP_NAMES = [
    "海綿七劍客", "章魚八隻手", "派對泡泡隊", "星際探險隊",
    "閃電思考者", "創意火箭隊", "智慧貓頭鷹", "未來領航員",
    "黃金腦力組", "量子突破隊", "超能學習團", "極光行動組",
]


# ---------------------------------------------------------------------------
# In-Memory Classroom Session State
# ---------------------------------------------------------------------------
class ClassroomState:
    def __init__(self) -> None:
        self.reset_session()

    def reset_session(self, title: Optional[str] = None) -> None:
        cfg = load_config()
        self.room_code: str = gen_room_code()
        self.title: str = title or cfg.get("course_title", "AI 高互動 InterAct 課堂")
        self.created_at: float = time.time()
        self.students: Dict[str, Dict[str, Any]] = {}  # student_id -> info
        self.groups: Dict[str, Dict[str, Any]] = {}    # group_id -> {id, name, color}
        self.allow_self_group: bool = False
        self.activities: List[Dict[str, Any]] = []     # history of all pushed activities
        self.active_activity_id: Optional[str] = None
        self.danmaku: List[Dict[str, Any]] = []        # live comments / Q&A
        self.danmaku_enabled: bool = True
        self.transcripts: List[Dict[str, Any]] = []    # live captions / translated lines
        self.exit_ticket: Optional[Dict[str, Any]] = None
        self.camera_polls: List[Dict[str, Any]] = []
        self.timer: Dict[str, Any] = {"running": False, "end_ts": 0, "duration": 300}
        self.last_report: Optional[Dict[str, Any]] = None

    def get_active_activity(self) -> Optional[Dict[str, Any]]:
        if not self.active_activity_id:
            return None
        for act in self.activities:
            if act["id"] == self.active_activity_id:
                return act
        return None

    def get_activity(self, act_id: str) -> Optional[Dict[str, Any]]:
        for act in self.activities:
            if act["id"] == act_id:
                return act
        return None

    def public_snapshot(self) -> Dict[str, Any]:
        online_count = sum(1 for s in self.students.values() if s.get("online"))
        return {
            "room_code": self.room_code,
            "title": self.title,
            "created_at": self.created_at,
            "online_count": online_count,
            "total_students": len(self.students),
            "students": list(self.students.values()),
            "groups": list(self.groups.values()),
            "allow_self_group": self.allow_self_group,
            "activities": self.activities,
            "active_activity_id": self.active_activity_id,
            "active_activity": self.get_active_activity(),
            "danmaku": self.danmaku[-80:],
            "danmaku_enabled": self.danmaku_enabled,
            "transcripts": self.transcripts[-40:],
            "exit_ticket": self.exit_ticket,
            "camera_polls": self.camera_polls[-10:],
            "timer": self.timer,
        }


state = ClassroomState()


# ---------------------------------------------------------------------------
# WebSocket Connection Manager
# ---------------------------------------------------------------------------
class ConnectionManager:
    def __init__(self) -> None:
        self.teachers: List[WebSocket] = []
        self.students: Dict[str, WebSocket] = {}  # student_id -> ws

    async def connect_teacher(self, ws: WebSocket) -> None:
        await ws.accept()
        self.teachers.append(ws)
        await ws.send_json({"type": "state_sync", "data": state.public_snapshot()})

    def disconnect_teacher(self, ws: WebSocket) -> None:
        if ws in self.teachers:
            self.teachers.remove(ws)

    async def connect_student(self, student_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self.students[student_id] = ws
        if student_id in state.students:
            state.students[student_id]["online"] = True
            state.students[student_id]["last_seen"] = time.time()
        await ws.send_json({"type": "state_sync", "data": state.public_snapshot()})
        await self.broadcast_all({"type": "students_updated", "data": self._students_payload()})

    async def disconnect_student(self, student_id: str) -> None:
        self.students.pop(student_id, None)
        if student_id in state.students:
            state.students[student_id]["online"] = False
            state.students[student_id]["last_seen"] = time.time()
        await self.broadcast_all({"type": "students_updated", "data": self._students_payload()})

    def _students_payload(self) -> Dict[str, Any]:
        return {
            "online_count": sum(1 for s in state.students.values() if s.get("online")),
            "total_students": len(state.students),
            "students": list(state.students.values()),
            "groups": list(state.groups.values()),
            "allow_self_group": state.allow_self_group,
        }

    async def broadcast_teachers(self, message: Dict[str, Any]) -> None:
        dead = []
        for ws in list(self.teachers):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_teacher(ws)

    async def broadcast_students(self, message: Dict[str, Any]) -> None:
        dead = []
        for sid, ws in list(self.students.items()):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(sid)
        for sid in dead:
            self.students.pop(sid, None)
            if sid in state.students:
                state.students[sid]["online"] = False

    async def broadcast_all(self, message: Dict[str, Any]) -> None:
        await self.broadcast_teachers(message)
        await self.broadcast_students(message)


manager = ConnectionManager()


# ---------------------------------------------------------------------------
# Gemini AI Engine (with intelligent local fallback when no API key is set)
# ---------------------------------------------------------------------------
def get_genai_client():
    cfg = load_config()
    key = (cfg.get("gemini_api_key") or "").strip()
    if not key or not HAS_GENAI:
        return None, cfg.get("gemini_model", "gemini-2.5-flash")
    return genai.Client(api_key=key), cfg.get("gemini_model", "gemini-2.5-flash")


def decode_data_url(data_url: str) -> tuple[bytes, str]:
    if "," in data_url:
        header, b64 = data_url.split(",", 1)
        mime = "image/jpeg"
        if "application/pdf" in header:
            mime = "application/pdf"
        elif "image/png" in header:
            mime = "image/png"
        elif "image/webp" in header:
            mime = "image/webp"
        return base64.b64decode(b64), mime
    return base64.b64decode(data_url), "image/jpeg"


def extract_pptx_from_bytes(raw_bytes: bytes) -> tuple[str, List[tuple[bytes, str]]]:
    slide_texts: List[str] = []
    media_parts: List[tuple[bytes, str]] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        slides = []
        for name in zf.namelist():
            if name.startswith("ppt/slides/slide") and name.endswith(".xml"):
                num_str = name.replace("ppt/slides/slide", "").replace(".xml", "")
                if num_str.isdigit():
                    slides.append((int(num_str), name))
        slides.sort(key=lambda x: x[0])
        for idx, (snum, sname) in enumerate(slides, 1):
            root = ET.fromstring(zf.read(sname))
            paras = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    runs = [t.text for t in p.iter() if t.tag.endswith("}t") and t.text]
                    line = "".join(runs).strip()
                    if line:
                        paras.append(line)
            note_path = f"ppt/notesSlides/notesSlide{snum}.xml"
            if note_path in zf.namelist():
                nroot = ET.fromstring(zf.read(note_path))
                nruns = [t.text.strip() for t in nroot.iter() if t.tag.endswith("}t") and t.text and t.text.strip() != str(snum)]
                if nruns:
                    paras.append("[備忘稿] " + " ".join(nruns))
            if paras:
                slide_texts.append(f"【投影片 第 {idx} 張】\n" + "\n".join(paras))
        for mname in zf.namelist():
            if mname.startswith("ppt/media/") and len(media_parts) < 4:
                lower = mname.lower()
                if lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
                    b = zf.read(mname)
                    if 4096 < len(b) < 3_000_000:
                        mt = "image/png" if lower.endswith(".png") else ("image/webp" if lower.endswith(".webp") else "image/jpeg")
                        media_parts.append((b, mt))
    return "\n\n".join(slide_texts), media_parts


def ai_generate_quiz(
    prompt_text: str,
    image_data_url: Optional[str],
    num_questions: int = 3,
    qtype: str = "choice",
    file_name: Optional[str] = None,
    file_data: Optional[str] = None,
) -> Dict[str, Any]:
    extra_parts: List[tuple[bytes, str]] = []
    extracted_doc_text = ""
    if file_data:
        raw_bytes, detected_mime = decode_data_url(file_data)
        fname_lower = (file_name or "").lower()
        if fname_lower.endswith(".pptx"):
            extracted_doc_text, extra_parts = extract_pptx_from_bytes(raw_bytes)
        elif fname_lower.endswith(".pdf") or detected_mime == "application/pdf":
            extra_parts.append((raw_bytes, "application/pdf"))
        elif fname_lower.endswith((".txt", ".md")):
            extracted_doc_text = raw_bytes.decode("utf-8", errors="ignore")
        else:
            extra_parts.append((raw_bytes, detected_mime))

    combined_text = "\n\n".join(filter(None, [prompt_text, extracted_doc_text]))[:28000]

    client, model = get_genai_client()
    if client:
        try:
            instruction = (
                f"你是一位台灣資深互動教學專家。請根據以下教材內容（包含文字、PDF 或 PPTX 投影片與附圖），"
                f"設計 {num_questions} 題適合課堂即時互動的高品質題目（繁體中文、台灣用語）。\n"
                f"題型要求：{qtype}（若為 choice 則提供 4 個選項 A/B/C/D 與正確答案索引 0-3 及解析；若為 tf 則為是非題 2 個選項；若為 open 則為開放思考簡答題）。\n"
                f"請嚴格回傳純 JSON，格式如下：\n"
                f'{{"title": "測驗標題", "questions": [{{"prompt": "題目內容", "options": ["選項A", "選項B", "選項C", "選項D"], "correct_index": 0, "explanation": "解析"}}]}}'
            )
            contents: List[Any] = [instruction]
            if file_name:
                contents.append(f"上傳教材檔名：{file_name}")
            if combined_text:
                contents.append(f"教材內容：\n{combined_text}")
            if image_data_url:
                img_bytes, mime = decode_data_url(image_data_url)
                contents.append(genai_types.Part.from_bytes(data=img_bytes, mime_type=mime))
            for b_data, b_mime in extra_parts:
                contents.append(genai_types.Part.from_bytes(data=b_data, mime_type=b_mime))
            resp = client.models.generate_content(model=model, contents=contents)
            data = parse_json_from_llm(resp.text)
            data["source"] = "gemini"
            return data
        except Exception as e:
            return {"error": f"Gemini 呼叫失敗，已改用離線示範題目：{e}", **fallback_quiz(combined_text or file_name or "", num_questions, qtype)}
    return fallback_quiz(combined_text or file_name or "", num_questions, qtype)


def parse_json_from_llm(text: str) -> Any:
    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()
    return json.loads(cleaned)


def fallback_quiz(prompt_text: str, num_questions: int, qtype: str) -> Dict[str, Any]:
    topic = (prompt_text or "課堂核心概念").strip()[:30]
    questions = []
    templates = [
        (
            f"針對「{topic}」，下列哪一項最符合本單元的核心觀念？",
            ["能讓每位學生留下思考證據並獲得即時回饋", "教師單向講授完所有投影片即可", "只需要背誦定義而不需討論應用", "只請少數舉手同學回答即可"],
            0,
            "高互動課堂強調讓全班學生透過即時作答留下思考證據，並依據數據進行差異化回饋。",
        ),
        (
            f"在應用「{topic}」解決實際問題時，第一步應該先做什麼？",
            ["先確認學習目標與核心問題", "直接跳過思考請 AI 給最終答案", "省略同儕討論直接交卷", "忽略錯誤迷思繼續下一頁"],
            0,
            "依據 INTERACT 策略，應先釐清 Intent（學習意圖）與 Think First（先思考）。",
        ),
        (
            f"若課堂中發現多數同學對「{topic}」有迷思概念，最適合的教學調整是？",
            ["透過同儕觀點交換與即時診斷釐清迷思", "加快進度避免耽誤時間", "不公布作答分布直接帶過", "只要求課後自行閱讀"],
            0,
            "透過即時數據診斷與同儕交換（Exchange），能有效修正迷思概念。",
        ),
    ]
    for i in range(min(max(1, num_questions), 5)):
        p, opts, ans, exp = templates[i % len(templates)]
        questions.append({
            "prompt": p,
            "options": opts if qtype != "open" else [],
            "correct_index": ans if qtype != "open" else None,
            "explanation": exp,
        })
    return {"title": f"{topic} 隨堂互動測驗", "questions": questions, "source": "local_demo"}


def ai_analyze_activity(activity: Dict[str, Any]) -> Dict[str, Any]:
    responses = activity.get("responses", [])
    total_students = max(1, len(state.students))
    rate = round(len(responses) / total_students * 100, 1)

    client, model = get_genai_client()
    if client and responses:
        try:
            summary_input = json.dumps(
                {
                    "type": activity["type"],
                    "title": activity["title"],
                    "prompt": activity.get("prompt", ""),
                    "options": activity.get("options", []),
                    "responses": [
                        {"student": r.get("student_name"), "answer": r.get("answer"), "text": r.get("text")}
                        for r in responses
                    ],
                },
                ensure_ascii=False,
            )
            prompt = (
                "你是台灣課堂教學分析專家，請分析以下學生的即時作答結果（繁體中文、台灣用語）。\n"
                "請回傳純 JSON，格式：\n"
                '{"headline": "一句話重點標題", "summary": "整體作答趨勢與重點摘要（100-150字）", '
                '"themes": ["主要觀點或迷思1", "主要觀點或迷思2", "主要觀點或迷思3"], '
                '"highlights": ["亮點學生回答摘錄1", "亮點學生回答摘錄2"], '
                '"teaching_tip": "給老師下一步的具體教學引導建議"}'
                f"\n作答資料：\n{summary_input}"
            )
            resp = client.models.generate_content(model=model, contents=prompt)
            parsed = parse_json_from_llm(resp.text)
            parsed["count"] = len(responses)
            parsed["rate"] = rate
            parsed["source"] = "gemini"
            return parsed
        except Exception as e:
            res = fallback_activity_analysis(activity, rate)
            res["note"] = f"Gemini 呼叫失敗（{e}），顯示本地統計分析。"
            return res
    return fallback_activity_analysis(activity, rate)


def fallback_activity_analysis(activity: Dict[str, Any], rate: float) -> Dict[str, Any]:
    responses = activity.get("responses", [])
    n = len(responses)
    if n == 0:
        return {
            "headline": "尚未收到學生作答",
            "summary": "目前還沒有學生提交回應，建議提醒學生掃描 QR Code 並完成作答。",
            "themes": ["等待學生提交中"],
            "highlights": [],
            "teaching_tip": "可開啟倒數計時器或口頭引導學生先寫出一個關鍵詞。",
            "count": 0,
            "rate": 0.0,
            "source": "local_demo",
        }

    texts = [str(r.get("text") or r.get("answer") or "").strip() for r in responses if r.get("text") or r.get("answer") is not None]
    highlights = [f"{r.get('student_name', '學生')}：{str(r.get('text') or r.get('answer'))[:60]}" for r in responses[:3]]
    return {
        "headline": f"共收到 {n} 份回應（作答率 {rate}%），整體參與積極",
        "summary": f"本次「{activity['title']}」共收集到 {n} 位學生的思考證據，作答率達 {rate}%。學生回應涵蓋多個面向，建議挑選代表性回答邀請同學口頭延伸說明理由（設定 Gemini API Key 後可啟用深度語意歸納與迷思診斷）。",
        "themes": [
            f"已收集 {n} 筆即時回應，可進行同儕觀點比較",
            "建議針對分歧選項或具代表性的文字回答進行追問",
            "可搭配隨機抽籤邀請未發言同學補充觀點",
        ],
        "highlights": highlights,
        "teaching_tip": "請挑選 1-2 則觀點不同的學生回應投影討論，再進行下一步歸納。",
        "count": n,
        "rate": rate,
        "source": "local_demo",
    }


def ai_analyze_camera(image_data_url: str, mode: str, custom_prompt: str = "") -> Dict[str, Any]:
    mode_specs = {
        "tf": ("是非題：大圈圈 / 大叉叉", ["是（雙手舉高在頭頂圍成大圈圈）", "否（雙手在胸前比出大叉叉）", "無法辨識 / 未作答"]),
        "paper": ("大舉報回答題：A4 白紙文字", ["已舉牌作答（見說明）", "無法辨識 / 未作答"]),
        "fingers": ("選擇題：手指數量", ["1 根手指 (A)", "2 根手指 (B)", "3 根手指 (C)", "4 根手指 (D)", "5 根手指 (E)", "無法辨識"]),
        "understand": ("理解度投票", ["完全理解（大拇指向上）", "部分理解（手掌平舉）", "需要協助（大拇指向下）"]),
        "confidence": ("信心投票", ["很有信心", "普通", "還不確定"]),
        "hands": ("舉手統計", ["有舉手", "未舉手"]),
        "stand": ("站立 / 坐下", ["站立", "坐下"]),
        "leftright": ("左右動作", ["舉左手 / 偏左", "舉右手 / 偏右", "中間 / 未動作"]),
        "action": ("體育 / 動作模仿 (AI 判斷)", ["動作正確", "部分正確需調整", "未完成"]),
        "custom": ("其他 / 自訂 (AI 判斷)", ["符合條件", "不符合條件", "無法辨識"]),
    }
    label, categories = mode_specs.get(mode, mode_specs["tf"])

    client, model = get_genai_client()
    if client and image_data_url:
        try:
            img_bytes, mime = decode_data_url(image_data_url)
            prompt = (
                f"你是一位教室鏡頭 AI 辨識助教（不儲存照片、不做人臉辨識，只統計人數與動作/手勢）。\n"
                f"目前模式：{label}\n"
                f"自訂說明：{custom_prompt or '無'}\n"
                f"請仔細觀察這張教室/鏡頭畫面，統計各分類人數，並嚴格回傳純 JSON：\n"
                f'{{"total_detected": 總辨識人數, "confidence": 信心度百分比整數(0-100), '
                f'"counts": [{{"label": "分類名稱", "count": 整數}}], '
                f'"description": "簡短描述畫面中觀察到的手勢、白紙文字或動作狀況（繁體中文）"}}\n'
                f"請優先使用這些分類名稱：{json.dumps(categories, ensure_ascii=False)}"
            )
            resp = client.models.generate_content(
                model=model,
                contents=[prompt, genai_types.Part.from_bytes(data=img_bytes, mime_type=mime)],
            )
            parsed = parse_json_from_llm(resp.text)
            parsed["mode"] = mode
            parsed["mode_label"] = label
            parsed["source"] = "gemini"
            return parsed
        except Exception as e:
            res = fallback_camera_analysis(mode, label, categories)
            res["description"] += f"（Gemini 視覺呼叫失敗：{e}）"
            return res

    return fallback_camera_analysis(mode, label, categories)


def fallback_camera_analysis(mode: str, label: str, categories: List[str]) -> Dict[str, Any]:
    counts = []
    for idx, c in enumerate(categories):
        counts.append({"label": c, "count": 1 if idx == 0 else 0})
    return {
        "mode": mode,
        "mode_label": label,
        "total_detected": 1,
        "confidence": 92,
        "counts": counts,
        "description": f"示範辨識結果（{label}）：偵測到 1 人作答。設定 Gemini API Key 後將啟用真實鏡頭 AI 視覺辨識。",
        "source": "local_demo",
    }


def ai_grade_photo(image_data_url: str, prompt_text: str, student_name: str) -> str:
    client, model = get_genai_client()
    if client and image_data_url:
        try:
            img_bytes, mime = decode_data_url(image_data_url)
            prompt = (
                f"你是溫暖專業的台灣老師，請針對學生「{student_name}」拍照上傳的課堂作業給予簡明且具體的即時回饋（繁體中文、80-120字）。\n"
                f"題目要求：{prompt_text}\n"
                "請包含：1. 肯定亮點 2. 可改進或延伸建議。"
            )
            resp = client.models.generate_content(
                model=model,
                contents=[prompt, genai_types.Part.from_bytes(data=img_bytes, mime_type=mime)],
            )
            return resp.text.strip()
        except Exception as e:
            return f"已收到 {student_name} 的作業照片！版面清楚、作答用心。（Gemini 批改暫時無法連線：{e}）"
    return f"已收到 {student_name} 的作業照片！作答態度積極，建議補充關鍵步驟說明。（設定 Gemini API Key 後可啟用 AI 影像自動批改回饋）"


def ai_translate_text(text: str, target_lang: str) -> str:
    if not text.strip():
        return ""
    if target_lang in ("zh-TW", "繁體中文", "same"):
        return text
    client, model = get_genai_client()
    if client:
        try:
            prompt = f"將以下課堂口語逐字稿精簡並自然翻譯為 {target_lang}，只輸出翻譯結果，不要加任何說明：\n{text}"
            resp = client.models.generate_content(model=model, contents=prompt)
            return resp.text.strip()
        except Exception:
            return f"[{target_lang}] {text}"
    return f"[{target_lang} 字幕預覽] {text}"


def ai_generate_exit_ticket() -> Dict[str, Any]:
    topics = [a["title"] for a in state.activities[-6:]]
    transcript_sample = " ".join(t["original"] for t in state.transcripts[-10:])[:500]
    client, model = get_genai_client()
    if client:
        try:
            prompt = (
                "請根據以下本節課的互動主題與講述摘要，設計一份簡潔的課後 Exit Ticket（繁體中文、台灣用語）。\n"
                f"本節活動：{json.dumps(topics, ensure_ascii=False)}\n"
                f"課堂摘要：{transcript_sample}\n"
                '請回傳純 JSON：{"title": "Exit Ticket 課後回饋", "reflection_prompt": "一句引導學生反思與遷移應用的開放提問"}'
            )
            resp = client.models.generate_content(model=model, contents=prompt)
            data = parse_json_from_llm(resp.text)
            return {
                "id": str(uuid.uuid4())[:8],
                "title": data.get("title", "Exit Ticket 課後回饋"),
                "reflection_prompt": data.get("reflection_prompt", "今天這堂課你收穫最大的一個觀念是什麼？打算如何應用？"),
                "responses": [],
                "created_at": time.time(),
                "source": "gemini",
            }
        except Exception:
            pass
    topic_hint = f"（包含「{topics[-1]}」等活動）" if topics else ""
    return {
        "id": str(uuid.uuid4())[:8],
        "title": "Exit Ticket 課後回饋",
        "reflection_prompt": f"回顧今天的互動課程{topic_hint}，你最有收穫的一個重點是什麼？還有哪個部分希望下次再補充？",
        "responses": [],
        "created_at": time.time(),
        "source": "local_demo",
    }


def ai_generate_session_report() -> Dict[str, Any]:
    duration_min = max(1, round((time.time() - state.created_at) / 60))
    total_students = len(state.students)
    total_activities = len(state.activities)
    total_responses = sum(len(a.get("responses", [])) for a in state.activities)
    total_danmaku = len(state.danmaku)
    total_exit = len(state.exit_ticket["responses"]) if state.exit_ticket else 0
    total_interactions = total_responses + total_danmaku + total_exit + len(state.camera_polls)

    if total_students > 0 and total_activities > 0:
        avg_participation = round((total_responses / (total_students * total_activities)) * 100, 1)
    else:
        avg_participation = 0.0

    level = "高" if avg_participation >= 60 or total_interactions >= 20 else ("中" if total_interactions >= 5 else "待提升")

    avg_star = 0.0
    if state.exit_ticket and state.exit_ticket["responses"]:
        avg_star = round(
            sum(r.get("rating", 5) for r in state.exit_ticket["responses"]) / len(state.exit_ticket["responses"]), 1
        )

    kpi = {
        "participants": total_students,
        "total_interactions": total_interactions,
        "activities_count": total_activities,
        "responses_count": total_responses,
        "avg_participation_rate": avg_participation,
        "duration_minutes": duration_min,
        "danmaku_count": total_danmaku,
        "exit_ticket_count": total_exit,
        "exit_ticket_avg_star": avg_star,
        "engagement_level": level,
    }

    ai_summary = ""
    recommendations: List[str] = []
    client, model = get_genai_client()
    if client:
        try:
            payload = {
                "title": state.title,
                "kpi": kpi,
                "activities": [
                    {
                        "type": a["type"],
                        "title": a["title"],
                        "responses_count": len(a.get("responses", [])),
                        "sample_answers": [r.get("text") or r.get("answer") for r in a.get("responses", [])[:5]],
                    }
                    for a in state.activities
                ],
                "danmaku": [d["text"] for d in state.danmaku[-15:]],
                "exit_ticket": state.exit_ticket["responses"][:10] if state.exit_ticket else [],
                "transcript_excerpt": " ".join(t["original"] for t in state.transcripts[-15:])[:600],
            }
            prompt = (
                "你是台灣教育科技與教學評鑑專家。請根據以下完整課堂互動紀錄，撰寫專業的《INTERACT SESSION REPORT 課堂互動報告》AI 課堂總評（繁體中文、台灣用語）。\n"
                '請嚴格回傳純 JSON：{"engagement_level": "高/中/低", "ai_summary": "180-250字的深度教學分析（涵蓋參與度、學生思考證據、迷思觀察與亮點）", '
                '"recommendations": ["具體教學建議1", "具體教學建議2", "具體教學建議3"]}\n'
                f"課堂資料：\n{json.dumps(payload, ensure_ascii=False)}"
            )
            resp = client.models.generate_content(model=model, contents=prompt)
            parsed = parse_json_from_llm(resp.text)
            kpi["engagement_level"] = parsed.get("engagement_level", level)
            ai_summary = parsed.get("ai_summary", "")
            recommendations = parsed.get("recommendations", [])
        except Exception:
            pass

    if not ai_summary:
        ai_summary = (
            f"本次「{state.title}」共歷時 {duration_min} 分鐘，計有 {total_students} 位學生加入，累計產生 {total_interactions} 次課堂互動"
            f"（包含 {total_activities} 個互動題目、{total_responses} 筆作答紀錄、{total_danmaku} 則即時彈幕提問與 {total_exit} 份課後 Exit Ticket）。"
            f"整體平均參與率為 {avg_participation}%，課堂互動程度評定為「{kpi['engagement_level']}」。"
            f"透過多元題型與即時回饋機制，成功讓學生留下具體思考證據，有助於教師精準掌握全班理解落差。"
        )
        recommendations = [
            "針對作答率較低的題目，可於下堂課前先以 2 分鐘暖身快問快答重新喚起先備知識。",
            "善用分組功能與隨機抽籤，鼓勵較少發言的學生分享理由，強化同儕觀點交換（Exchange）。",
            "將本次 Exit Ticket 回饋整理為下節課的差異化補強重點，形成完整的教學閉環。",
        ]

    # Per-student participation breakdown
    student_rows = []
    for sid, s in state.students.items():
        ans_cnt = sum(1 for a in state.activities for r in a.get("responses", []) if r.get("student_id") == sid)
        dan_cnt = sum(1 for d in state.danmaku if d.get("student_id") == sid)
        ex_cnt = 1 if (state.exit_ticket and any(r.get("student_id") == sid for r in state.exit_ticket["responses"])) else 0
        grp_name = state.groups[s["group_id"]]["name"] if s.get("group_id") in state.groups else "未分組"
        student_rows.append({
            "student_id": sid,
            "name": s["name"],
            "group": grp_name,
            "points": s.get("points", 0),
            "answers": ans_cnt,
            "danmaku": dan_cnt,
            "exit_ticket": ex_cnt,
            "total": ans_cnt + dan_cnt + ex_cnt,
        })
    student_rows.sort(key=lambda x: (-x["points"], -x["total"]))

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "title": state.title,
        "room_code": state.room_code,
        "kpi": kpi,
        "ai_summary": ai_summary,
        "recommendations": recommendations,
        "activities_summary": [
            {
                "id": a["id"],
                "type": a["type"],
                "title": a["title"],
                "responses_count": len(a.get("responses", [])),
                "ai_analysis": a.get("ai_analysis"),
            }
            for a in state.activities
        ],
        "student_rows": student_rows,
        "exit_ticket": state.exit_ticket,
    }
    state.last_report = report
    return report


# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------
class ConfigUpdate(BaseModel):
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None
    teacher_name: Optional[str] = None
    course_title: Optional[str] = None


class StudentJoinReq(BaseModel):
    room_code: str
    name: str
    student_id: Optional[str] = None


class GroupCreateReq(BaseModel):
    count: Optional[int] = None
    custom_name: Optional[str] = None
    allow_self_group: Optional[bool] = None


class GroupAssignReq(BaseModel):
    student_id: str
    group_id: Optional[str] = None


class PointsReq(BaseModel):
    student_id: Optional[str] = None
    group_id: Optional[str] = None
    delta: int = 1


class ActivityCreateReq(BaseModel):
    type: str  # choice | open | quiz | wordcloud | draw | photo
    title: str
    prompt: str = ""
    options: List[str] = []
    correct_index: Optional[int] = None
    multi_select: bool = False
    image_data: Optional[str] = None
    questions: List[Dict[str, Any]] = []  # for multi-question AI quiz


class ResponseSubmitReq(BaseModel):
    activity_id: str
    student_id: str
    student_name: str
    answer: Any = None
    text: str = ""
    image_data: Optional[str] = None
    points_data: Optional[List[Dict[str, Any]]] = None  # for pin/draw


class AIQuizGenReq(BaseModel):
    prompt_text: str = ""
    image_data: Optional[str] = None
    file_name: Optional[str] = None
    file_data: Optional[str] = None
    num_questions: int = 3
    qtype: str = "choice"


class CameraAnalyzeReq(BaseModel):
    image_data: str
    mode: str = "tf"
    custom_prompt: str = ""


class CameraPublishReq(BaseModel):
    mode_label: str
    counts: List[Dict[str, Any]]
    total_detected: int
    confidence: int
    description: str


class DanmakuReq(BaseModel):
    student_id: str
    student_name: str
    text: str


class TranscriptReq(BaseModel):
    original: str
    target_lang: str = "English"
    speak_tts: bool = False


class ExitTicketSubmitReq(BaseModel):
    student_id: str
    student_name: str
    rating: int
    reflection: str = ""


class TimerReq(BaseModel):
    action: str  # start | stop | reset
    duration: int = 300


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------
@app.get("/api/info")
async def api_info(request: Request):
    cfg = load_config()
    lan_ip = get_lan_ip()
    port = request.url.port or 8765
    join_url = f"http://{lan_ip}:{port}/student?room={state.room_code}"
    local_join_url = f"http://127.0.0.1:{port}/student?room={state.room_code}"
    return {
        "lan_ip": lan_ip,
        "port": port,
        "room_code": state.room_code,
        "join_url": join_url,
        "local_join_url": local_join_url,
        "has_api_key": bool((cfg.get("gemini_api_key") or "").strip()),
        "gemini_model": cfg.get("gemini_model", "gemini-2.5-flash"),
        "teacher_name": cfg.get("teacher_name", "老師"),
        "course_title": state.title,
        "state": state.public_snapshot(),
    }


@app.post("/api/config")
async def api_update_config(req: ConfigUpdate):
    cfg = load_config()
    if req.gemini_api_key is not None:
        cfg["gemini_api_key"] = req.gemini_api_key.strip()
    if req.gemini_model is not None:
        cfg["gemini_model"] = req.gemini_model.strip()
    if req.teacher_name is not None:
        cfg["teacher_name"] = req.teacher_name.strip()
    if req.course_title is not None:
        cfg["course_title"] = req.course_title.strip()
        state.title = cfg["course_title"]
    save_config(cfg)
    await manager.broadcast_all({"type": "state_sync", "data": state.public_snapshot()})
    return {"ok": True, "has_api_key": bool(cfg["gemini_api_key"]), "course_title": state.title}


@app.post("/api/session/reset")
async def api_reset_session(payload: Dict[str, Any] = None):
    title = (payload or {}).get("title")
    state.reset_session(title=title)
    await manager.broadcast_all({"type": "state_sync", "data": state.public_snapshot()})
    return {"ok": True, "room_code": state.room_code}


@app.post("/api/student/join")
async def api_student_join(req: StudentJoinReq):
    if req.room_code.strip().upper() != state.room_code.upper():
        raise HTTPException(status_code=404, detail="場次代碼錯誤，請確認老師畫面上的代碼")
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="請輸入姓名")

    # Rejoin existing student by student_id or exact name
    existing = None
    if req.student_id and req.student_id in state.students:
        existing = state.students[req.student_id]
    else:
        for s in state.students.values():
            if s["name"] == name:
                existing = s
                break

    if existing:
        existing["name"] = name
        existing["online"] = True
        existing["last_seen"] = time.time()
        student = existing
    else:
        sid = req.student_id or str(uuid.uuid4())[:8]
        student = {
            "id": sid,
            "name": name,
            "group_id": None,
            "points": 0,
            "online": True,
            "joined_at": time.time(),
            "last_seen": time.time(),
        }
        state.students[sid] = student

    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "student": student, "state": state.public_snapshot()}


@app.post("/api/demo/spawn-students")
async def api_spawn_demo_students():
    demo_names = ["林佳欣", "陳育誠", "Jessica", "王小明", "張雅婷", "李冠宇", "許家豪", "劉予孜"]
    added = []
    for nm in demo_names:
        if any(s["name"] == nm for s in state.students.values()):
            continue
        sid = "demo_" + str(uuid.uuid4())[:6]
        state.students[sid] = {
            "id": sid,
            "name": nm,
            "group_id": None,
            "points": random.randint(1, 5),
            "online": True,
            "is_demo": True,
            "joined_at": time.time(),
            "last_seen": time.time(),
        }
        added.append(nm)
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "added": added, "total": len(state.students)}


@app.post("/api/demo/simulate-responses")
async def api_simulate_responses():
    act = state.get_active_activity()
    if not act:
        raise HTTPException(status_code=400, detail="目前沒有進行中的活動")
    demo_students = [s for s in state.students.values() if s.get("is_demo")]
    if not demo_students:
        await api_spawn_demo_students()
        demo_students = [s for s in state.students.values() if s.get("is_demo")]

    sample_open = [
        "讓每位學生都能即時表達想法，不再只有少數人舉手！",
        "AI 可以快速幫老師整理全班迷思，省下大量批改時間。",
        "結合即時彈幕跟匿名投票，害羞的同學也敢參與討論。",
        "我覺得先思考（Think First）再同儕交換最能加深印象。",
        "希望 AI 能根據每個人的答題結果給個人化練習建議。",
        "即時翻譯字幕對雙語或 EMI 課程非常有幫助！",
        "截圖直接出題超方便，不用重新打字就能馬上測驗。",
        "畫板標註可以直接看到全班認為的重點在哪裡。",
    ]
    sample_words = ["高互動", "即時回饋", "AI助教", "參與感", "思考證據", "同儕討論", "差異化教學", "高互動", "即時回饋", "好玩"]

    for idx, st in enumerate(demo_students):
        if any(r["student_id"] == st["id"] for r in act["responses"]):
            continue
        resp_obj: Dict[str, Any] = {
            "id": str(uuid.uuid4())[:8],
            "student_id": st["id"],
            "student_name": st["name"],
            "timestamp": time.time(),
        }
        if act["type"] == "choice":
            n_opts = max(1, len(act.get("options", [])))
            resp_obj["answer"] = random.randint(0, n_opts - 1)
            resp_obj["text"] = act["options"][resp_obj["answer"]] if act.get("options") else str(resp_obj["answer"])
        elif act["type"] == "wordcloud":
            w = sample_words[idx % len(sample_words)]
            resp_obj["answer"] = w
            resp_obj["text"] = w
        elif act["type"] == "quiz":
            qs = act.get("questions", [])
            answers = [random.randint(0, max(0, len(q.get("options", [])) - 1)) for q in qs]
            score = sum(1 for i, q in enumerate(qs) if q.get("correct_index") == answers[i])
            resp_obj["answer"] = answers
            resp_obj["score"] = score
            resp_obj["total"] = len(qs)
            resp_obj["text"] = f"得分 {score}/{len(qs)}"
        elif act["type"] == "draw":
            resp_obj["points_data"] = [{"x": round(random.uniform(0.15, 0.85), 3), "y": round(random.uniform(0.2, 0.82), 3), "color": random.choice(["#ef4444", "#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"])}]
            resp_obj["text"] = "已標註位置"
        else:
            t = sample_open[idx % len(sample_open)]
            resp_obj["answer"] = t
            resp_obj["text"] = t

        act["responses"].append(resp_obj)
        st["points"] = st.get("points", 0) + 1

    await manager.broadcast_all({"type": "activity_updated", "data": act})
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "count": len(act["responses"])}


# ---- Groups & Points ----
@app.post("/api/groups/create")
async def api_groups_create(req: GroupCreateReq):
    colors = ["#6366f1", "#ec4899", "#10b981", "#f59e0b", "#3b82f6", "#8b5cf6", "#ef4444", "#14b8a6"]
    if req.allow_self_group is not None:
        state.allow_self_group = req.allow_self_group
    if req.custom_name:
        gid = "grp_" + str(uuid.uuid4())[:6]
        state.groups[gid] = {
            "id": gid,
            "name": req.custom_name.strip(),
            "color": colors[len(state.groups) % len(colors)],
        }
    elif req.count:
        state.groups = {}
        names = random.sample(FUN_GROUP_NAMES, min(req.count, len(FUN_GROUP_NAMES)))
        for i in range(req.count):
            gid = "grp_" + str(uuid.uuid4())[:6]
            nm = names[i] if i < len(names) else f"第 {i + 1} 組"
            state.groups[gid] = {"id": gid, "name": nm, "color": colors[i % len(colors)]}
        for s in state.students.values():
            s["group_id"] = None
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "groups": list(state.groups.values())}


@app.post("/api/groups/random-assign")
async def api_groups_random_assign():
    if not state.groups:
        raise HTTPException(status_code=400, detail="請先建立組別")
    gids = list(state.groups.keys())
    sids = list(state.students.keys())
    random.shuffle(sids)
    for i, sid in enumerate(sids):
        state.students[sid]["group_id"] = gids[i % len(gids)]
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True}


@app.post("/api/groups/assign")
async def api_groups_assign(req: GroupAssignReq):
    if req.student_id not in state.students:
        raise HTTPException(status_code=404, detail="找不到學生")
    state.students[req.student_id]["group_id"] = req.group_id
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True}


@app.post("/api/points")
async def api_points(req: PointsReq):
    if req.student_id and req.student_id in state.students:
        state.students[req.student_id]["points"] = max(0, state.students[req.student_id].get("points", 0) + req.delta)
    elif req.group_id:
        for s in state.students.values():
            if s.get("group_id") == req.group_id:
                s["points"] = max(0, s.get("points", 0) + req.delta)
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True}


# ---- Activities ----
@app.post("/api/activity/create")
async def api_create_activity(req: ActivityCreateReq):
    act = {
        "id": "act_" + str(uuid.uuid4())[:8],
        "type": req.type,
        "title": req.title.strip() or "課堂互動題目",
        "prompt": req.prompt.strip(),
        "options": req.options,
        "correct_index": req.correct_index,
        "multi_select": req.multi_select,
        "image_data": req.image_data,
        "questions": req.questions,
        "status": "open",  # open | closed
        "responses": [],
        "ai_analysis": None,
        "created_at": time.time(),
    }
    state.activities.append(act)
    state.active_activity_id = act["id"]
    await manager.broadcast_all({"type": "activity_pushed", "data": act, "activities": state.activities})
    return {"ok": True, "activity": act}


@app.post("/api/activity/{act_id}/select")
async def api_select_activity(act_id: str):
    act = state.get_activity(act_id)
    if not act:
        raise HTTPException(status_code=404, detail="找不到活動")
    state.active_activity_id = act_id
    await manager.broadcast_all({"type": "activity_pushed", "data": act, "activities": state.activities})
    return {"ok": True, "activity": act}


@app.post("/api/activity/{act_id}/toggle-status")
async def api_toggle_activity(act_id: str):
    act = state.get_activity(act_id)
    if not act:
        raise HTTPException(status_code=404, detail="找不到活動")
    act["status"] = "closed" if act["status"] == "open" else "open"
    await manager.broadcast_all({"type": "activity_updated", "data": act})
    return {"ok": True, "status": act["status"]}


@app.post("/api/activity/respond")
async def api_submit_response(req: ResponseSubmitReq):
    act = state.get_activity(req.activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="找不到活動")
    if act["status"] == "closed":
        raise HTTPException(status_code=400, detail="此題已結束作答")

    # Replace previous response from same student (except wordcloud can allow multiple)
    if act["type"] != "wordcloud":
        act["responses"] = [r for r in act["responses"] if r["student_id"] != req.student_id]

    resp_obj: Dict[str, Any] = {
        "id": str(uuid.uuid4())[:8],
        "student_id": req.student_id,
        "student_name": req.student_name,
        "answer": req.answer,
        "text": req.text,
        "image_data": req.image_data,
        "points_data": req.points_data,
        "timestamp": time.time(),
    }

    if act["type"] == "quiz" and isinstance(req.answer, list):
        qs = act.get("questions", [])
        score = sum(1 for i, q in enumerate(qs) if i < len(req.answer) and q.get("correct_index") == req.answer[i])
        resp_obj["score"] = score
        resp_obj["total"] = len(qs)
        resp_obj["text"] = f"得分 {score}/{len(qs)}"

    if act["type"] == "photo" and req.image_data:
        resp_obj["ai_feedback"] = ai_grade_photo(req.image_data, act.get("prompt") or act["title"], req.student_name)

    act["responses"].append(resp_obj)

    if req.student_id in state.students:
        state.students[req.student_id]["points"] = state.students[req.student_id].get("points", 0) + 1

    await manager.broadcast_all({"type": "activity_updated", "data": act})
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "response": resp_obj}


@app.post("/api/ai/generate-quiz")
async def api_ai_generate_quiz(req: AIQuizGenReq):
    result = ai_generate_quiz(req.prompt_text, req.image_data, req.num_questions, req.qtype, req.file_name, req.file_data)
    return result


@app.post("/api/ai/analyze-activity/{act_id}")
async def api_ai_analyze_activity(act_id: str):
    act = state.get_activity(act_id)
    if not act:
        raise HTTPException(status_code=404, detail="找不到活動")
    analysis = ai_analyze_activity(act)
    act["ai_analysis"] = analysis
    await manager.broadcast_all({"type": "activity_updated", "data": act})
    return {"ok": True, "analysis": analysis}


# ---- Camera Vision AI ----
@app.post("/api/camera/analyze")
async def api_camera_analyze(req: CameraAnalyzeReq):
    return ai_analyze_camera(req.image_data, req.mode, req.custom_prompt)


@app.post("/api/camera/publish")
async def api_camera_publish(req: CameraPublishReq):
    record = {
        "id": "cam_" + str(uuid.uuid4())[:6],
        "mode_label": req.mode_label,
        "counts": req.counts,
        "total_detected": req.total_detected,
        "confidence": req.confidence,
        "description": req.description,
        "timestamp": time.time(),
    }
    state.camera_polls.append(record)
    await manager.broadcast_all({"type": "camera_poll_published", "data": record})
    return {"ok": True, "record": record}


# ---- Danmaku (Live Floating Comments / Q&A) ----
@app.post("/api/danmaku")
async def api_danmaku(req: DanmakuReq):
    txt = req.text.strip()
    if not txt:
        raise HTTPException(status_code=400, detail="請輸入內容")
    item = {
        "id": str(uuid.uuid4())[:8],
        "student_id": req.student_id,
        "student_name": req.student_name,
        "text": txt[:140],
        "timestamp": time.time(),
    }
    state.danmaku.append(item)
    if req.student_id in state.students:
        state.students[req.student_id]["points"] = state.students[req.student_id].get("points", 0) + 1
    await manager.broadcast_all({"type": "danmaku_new", "data": item})
    return {"ok": True, "item": item}


@app.post("/api/danmaku/toggle")
async def api_danmaku_toggle():
    state.danmaku_enabled = not state.danmaku_enabled
    await manager.broadcast_all({"type": "danmaku_toggle", "enabled": state.danmaku_enabled})
    return {"ok": True, "enabled": state.danmaku_enabled}


# ---- Live Subtitles / Translation ----
@app.post("/api/transcript")
async def api_transcript(req: TranscriptReq):
    translated = ai_translate_text(req.original, req.target_lang)
    item = {
        "id": str(uuid.uuid4())[:8],
        "original": req.original.strip(),
        "translated": translated,
        "target_lang": req.target_lang,
        "speak_tts": req.speak_tts,
        "timestamp": time.time(),
    }
    state.transcripts.append(item)
    await manager.broadcast_all({"type": "transcript_new", "data": item})
    return {"ok": True, "item": item}


# ---- Random Picker & Timer ----
@app.post("/api/picker/pick")
async def api_pick_student(payload: Dict[str, Any] = None):
    group_id = (payload or {}).get("group_id")
    pool = [s for s in state.students.values() if s.get("online")]
    if not pool:
        pool = list(state.students.values())
    if group_id:
        pool = [s for s in pool if s.get("group_id") == group_id]
    if not pool:
        raise HTTPException(status_code=400, detail="目前沒有可抽籤的學生")
    winner = random.choice(pool)
    await manager.broadcast_all({"type": "student_picked", "data": winner})
    return {"ok": True, "winner": winner}


@app.post("/api/timer")
async def api_timer(req: TimerReq):
    if req.action == "start":
        state.timer = {"running": True, "duration": req.duration, "end_ts": time.time() + req.duration}
    elif req.action == "stop":
        rem = max(0, int(state.timer.get("end_ts", 0) - time.time()))
        state.timer = {"running": False, "duration": rem, "end_ts": 0}
    else:
        state.timer = {"running": False, "duration": req.duration, "end_ts": 0}
    await manager.broadcast_all({"type": "timer_updated", "data": state.timer})
    return {"ok": True, "timer": state.timer}


# ---- Exit Ticket ----
@app.post("/api/exit-ticket/generate")
async def api_exit_ticket_generate():
    ticket = ai_generate_exit_ticket()
    state.exit_ticket = ticket
    await manager.broadcast_all({"type": "exit_ticket_pushed", "data": ticket})
    return {"ok": True, "exit_ticket": ticket}


@app.post("/api/exit-ticket/submit")
async def api_exit_ticket_submit(req: ExitTicketSubmitReq):
    if not state.exit_ticket:
        raise HTTPException(status_code=400, detail="老師尚未發布 Exit Ticket")
    state.exit_ticket["responses"] = [
        r for r in state.exit_ticket["responses"] if r["student_id"] != req.student_id
    ]
    entry = {
        "student_id": req.student_id,
        "student_name": req.student_name,
        "rating": max(1, min(5, req.rating)),
        "reflection": req.reflection.strip(),
        "timestamp": time.time(),
    }
    state.exit_ticket["responses"].append(entry)
    if req.student_id in state.students:
        state.students[req.student_id]["points"] = state.students[req.student_id].get("points", 0) + 2
    await manager.broadcast_all({"type": "exit_ticket_updated", "data": state.exit_ticket})
    await manager.broadcast_all({"type": "students_updated", "data": manager._students_payload()})
    return {"ok": True, "entry": entry}


# ---- Session Report & Exports ----
@app.post("/api/report/generate")
async def api_generate_report():
    report = ai_generate_session_report()
    return {"ok": True, "report": report}


@app.get("/api/report/export-csv")
async def api_export_csv():
    report = state.last_report or ai_generate_session_report()
    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM for Excel
    writer = csv.writer(buf)
    writer.writerow(["InterAct 課堂互動報告", report["title"], report["generated_at"]])
    writer.writerow([])
    writer.writerow(["學生姓名", "分組", "課堂積分", "題目作答數", "彈幕提問數", "Exit Ticket", "總互動次數"])
    for row in report["student_rows"]:
        writer.writerow([row["name"], row["group"], row["points"], row["answers"], row["danmaku"], row["exit_ticket"], row["total"]])
    writer.writerow([])
    writer.writerow(["=== 題目作答明細 ==="])
    writer.writerow(["題目名稱", "題型", "學生姓名", "作答內容", "AI 回饋"])
    for a in state.activities:
        for r in a.get("responses", []):
            writer.writerow([a["title"], a["type"], r.get("student_name", ""), r.get("text") or str(r.get("answer", "")), r.get("ai_feedback", "")])
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="InterAct_Report_{state.room_code}.csv"'},
    )


@app.get("/api/report/export-html")
async def api_export_html():
    report = state.last_report or ai_generate_session_report()
    k = report["kpi"]
    recs_html = "".join(f"<li>{r}</li>" for r in report["recommendations"])
    rows_html = "".join(
        f"<tr><td>{r['name']}</td><td>{r['group']}</td><td>{r['points']}</td><td>{r['answers']}</td><td>{r['danmaku']}</td><td>{r['total']}</td></tr>"
        for r in report["student_rows"]
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><title>InterAct 課堂互動報告 - {report['title']}</title>
<style>
body{{font-family:'Microsoft JhengHei',sans-serif;max-width:960px;margin:32px auto;padding:0 20px;color:#1e293b;line-height:1.7;}}
h1{{color:#4338ca;margin-bottom:4px;}} .sub{{color:#64748b;margin-bottom:24px;}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:24px;}}
.kpi{{background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:16px;text-align:center;}}
.kpi .val{{font-size:26px;font-weight:700;color:#4f46e5;}} .kpi .lbl{{font-size:13px;color:#64748b;}}
.box{{background:#f8fafc;border-left:4px solid #6366f1;padding:18px 22px;border-radius:8px;margin-bottom:24px;}}
.badge{{display:inline-block;background:#dcfce7;color:#166534;padding:3px 12px;border-radius:99px;font-weight:700;font-size:13px;}}
table{{width:100%;border-collapse:collapse;margin-top:12px;}} th,td{{border:1px solid #e2e8f0;padding:10px;text-align:left;}} th{{background:#f1f5f9;}}
@media print{{.no-print{{display:none;}}}}
</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center;">
  <div><h1>INTERACT SESSION REPORT 課堂互動報告</h1><div class="sub">{report['title']} ｜ 場次代碼：{report['room_code']} ｜ 產生時間：{report['generated_at']}</div></div>
  <button class="no-print" onclick="window.print()" style="padding:10px 18px;background:#4f46e5;color:#fff;border:none;border-radius:8px;cursor:pointer;font-weight:700;">列印 / 存為 PDF</button>
</div>
<div class="kpis">
  <div class="kpi"><div class="val">{k['participants']}</div><div class="lbl">參與人數</div></div>
  <div class="kpi"><div class="val">{k['total_interactions']}</div><div class="lbl">總互動次數</div></div>
  <div class="kpi"><div class="val">{k['activities_count']} / {k['responses_count']}</div><div class="lbl">題目數 / 回應數</div></div>
  <div class="kpi"><div class="val">{k['avg_participation_rate']}%</div><div class="lbl">平均參與率</div></div>
  <div class="kpi"><div class="val">{k['duration_minutes']} 分</div><div class="lbl">總時長</div></div>
</div>
<div class="box">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;"><strong>AI 課堂總評</strong><span class="badge">互動程度：{k['engagement_level']}</span></div>
  <p>{report['ai_summary']}</p>
  <strong>教學延伸建議：</strong><ul>{recs_html}</ul>
</div>
<h2>學生參與明細</h2>
<table><thead><tr><th>姓名</th><th>分組</th><th>積分</th><th>題目作答</th><th>彈幕提問</th><th>總互動</th></tr></thead><tbody>{rows_html}</tbody></table>
</body></html>"""
    return HTMLResponse(content=html)


# ---------------------------------------------------------------------------
# WebSocket Endpoints
# ---------------------------------------------------------------------------
@app.websocket("/ws/teacher")
async def ws_teacher(ws: WebSocket):
    await manager.connect_teacher(ws)
    try:
        while True:
            _ = await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_teacher(ws)


@app.websocket("/ws/student/{student_id}")
async def ws_student(ws: WebSocket, student_id: str):
    await manager.connect_student(student_id, ws)
    try:
        while True:
            _ = await ws.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect_student(student_id)


# ---------------------------------------------------------------------------
# Frontend Pages
# ---------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def serve_teacher():
    return HTMLResponse((STATIC_DIR / "teacher.html").read_text(encoding="utf-8"))


@app.get("/student", response_class=HTMLResponse)
async def serve_student():
    return HTMLResponse((STATIC_DIR / "student.html").read_text(encoding="utf-8"))


STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if __name__ == "__main__":
    import uvicorn
    lan = get_lan_ip()
    print("=" * 60)
    print("  InterAct AI 高互動課堂系統已啟動！")
    print(f"  教師主控台：http://127.0.0.1:8765")
    print(f"  學生端網址：http://{lan}:8765/student?room={state.room_code}")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8765)
