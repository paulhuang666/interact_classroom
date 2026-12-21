# InterAct AI 高互動課堂 — 零費用雲端建置完整教學手冊

> **給其他老師 / 使用者的快速說明**：
> 依照本教學操作（全程約 **8～10 分鐘**），即可擁有自己專屬、完全免費、跨網路即時同步的 **AI 高互動課堂系統**。
> 學生無需下載 App，用手機掃描 QR Code 即可參與選擇題、開放討論、畫板標註、作業拍照 AI 批改、即時文字雲、全班相機辨識、彈幕提問、多語字幕與課後 Exit Ticket！

---

## 一、系統架構與安全原則（先看這張圖！）

![系統架構總覽](docs/guide/images/01_architecture.png)

本系統採用「**零主機費、資料自管**」架構：
- **網頁介面**：免費託管於 **GitHub Pages**（也可以直接共用別人已部署好的網址！）。
- **即時資料庫**：每位老師使用自己免費申請的 **Supabase** 專案，課堂資料完全由自己掌控，支援手機 4G/5G 跨網路即時同步。
- **AI 金鑰安全**：**Gemini API Key 絕對不會寫進 GitHub 程式碼**，只存在老師自己電腦瀏覽器的本機儲存空間（`localStorage`），學生端完全看不到。

> 💡 **懶人捷徑**：如果其他老師**不想自己弄 GitHub**，可以直接略過「步驟三」，直接使用現成的教師端網址（例如 `https://paulhuang666.github.io/interact_classroom/`），只要完成 **步驟一（Supabase）**、**步驟二（Gemini Key）** 與 **步驟四（系統設定）** 就能立刻開課，而且每位老師的資料依然完全獨立存在自己的 Supabase 裡！

---

## 二、步驟一：免費建立 Supabase 專案並建表（約 3 分鐘）

### 1-1. 建立免費專案
1. 前往 [https://supabase.com](https://supabase.com)，使用 Google 或 GitHub 帳號免費註冊登入。
2. 點選 **New Project**：
   - **Name**：輸入專案名稱（例如 `interact-classroom`）。
   - **Database Password**：隨意設定一組強密碼（記下來即可）。
   - **Region**：建議選擇離台灣最近的 **Northeast Asia (Tokyo)** 或 **Southeast Asia (Singapore)**。
3. 按下 **Create new project**，等待約 1～2 分鐘初始化完成。

### 1-2. 執行 SQL 建表腳本（建立 6 張資料表與開啟即時推播）
![Supabase SQL Editor 操作步驟](docs/guide/images/02_supabase_sql.png)

1. 點選左側選單 **① SQL Editor** → 右上角 **② + New query**。
2. 完整複製 [docs/supabase_setup.sql](docs/supabase_setup.sql) 的全部 SQL 內容，貼到編輯區 **③**。
3. 按下右下角綠色按鈕 **④ Run**。
4. 確認下方顯示 **`Success. No rows returned`** 即完成！（可點左側 `Table Editor` 確認已出現 `ia_sessions`、`ia_students`、`ia_activities`、`ia_responses`、`ia_danmaku`、`ia_exit_responses` 共 6 張表）。

### 1-3. 複製 2 組公開連線金鑰
![Supabase 取得 Project ID 與 Publishable Key](docs/guide/images/03_supabase_keys.png)

1. 點選左側最下方 **Project Settings** → **① General**，複製 **Project ID**（例如 `tvogrfkvfastsbpnpdhx`）。
2. 點選左側 **② API Keys**，複製 **Publishable key**（`sb_publishable_...` 或 `anon public` 的 `eyJhbGci...`）。
3. ⚠️ **安全提醒**：**切勿複製 `service_role` 或 `secret key`**！

---

## 三、步驟二：申請免費 Gemini API Key（約 1 分鐘）

![Google AI Studio 申請 Gemini API Key](docs/guide/images/04_gemini_key.png)

1. 前往 [Google AI Studio (https://aistudio.google.com/apikey)](https://aistudio.google.com/apikey) 並登入 Google 帳號。
2. 點選 **① Create API key** 建立一組新金鑰。
3. 點選 **② 複製金鑰**（開頭為 `AIzaSy...`），稍後貼到系統設定即可。
   - 系統預設已採用最新免費額度支援之 **`gemini-3.5-flash-lite`** 模型，並具備自動備援機制。

---

## 四、步驟三：部署到自己的 GitHub Pages（約 2 分鐘，選做）

> 若想擁有自己專屬的網址（`https://你的帳號.github.io/interact_classroom/`），可透過 Fork 一鍵複製！

1. 開啟本專案 GitHub 頁面：`https://github.com/paulhuang666/interact_classroom`
2. 點選右上角 **Fork**，將專案複製一份到自己的 GitHub 帳號下。
3. 進入您自己 Repo 的 **Settings → Pages**：

![GitHub Pages 部署設定](docs/guide/images/05_github_pages.png)

4. 依序設定：
   - **Source**：選擇 **Deploy from a branch**
   - **Branch**：選擇 **`main`**
   - **資料夾**：選擇 **`/docs`**
   - 按下 **Save**。
5. 等待約 **1 分鐘** 重新整理頁面，上方就會出現您的專屬免費網址：
   - 教師主控台：`https://你的GitHub帳號.github.io/interact_classroom/`

---

## 五、步驟四：連線設定並開始上課！

### 4-1. 進入教師主控台
打開教師主控台網址後，會看到如下介面（右側為 QR Code、4 大課堂活動、工具列與課後整理）：

![InterAct 教師主控台真實畫面](docs/guide/images/06_teacher_console.png)

### 4-2. 填入 Supabase 與 Gemini 金鑰
點擊右上角 **⚙️ 系統設定**，將前面步驟複製的 3 項資料依序貼上：

![系統設定視窗填寫範例](docs/guide/images/07_system_settings.png)

1. **課程名稱**：輸入本節課名稱。
2. **Supabase 專案代碼或網址**：貼上步驟 1-3 的 **Project ID**。
3. **Supabase Publishable Key**：貼上步驟 1-3 的 **Publishable / anon key**。
4. **Gemini API Key**：貼上步驟二的 **`AIzaSy...`** 金鑰。
5. 按下 **💾 儲存並連線**！看到上方兩個標籤都變成綠燈：**`☁️ Supabase 即時同步中`** 與 **`✨ Gemini AI 已連線`** 就大功告成！

### 4-3. 學生手機掃碼加入
請學生用手機相機掃描右側 **QR Code**（自動帶入場次代碼與連線資訊），輸入姓名即可進入互動課堂：

![學生手機互動端真實畫面](docs/guide/images/08_student_mobile.png)

- 學生若不小心關掉網頁，**重新掃描同一個 QR Code** 會自動找回原本的姓名、分組與課堂積分！

---

## 六、進階小技巧：安裝成桌面獨立 App（像影片一樣浮動上課）
在 Chrome 或 Edge 瀏覽器開啟教師主控台網址後：
- 點擊網址列右側的 **「安裝應用程式」**（或右上角 `⋮` → `投放、儲存並分享` → `建立捷徑` → 勾選「以視窗開啟」）。
- 即可在桌面建立獨立視窗的 **InterAct App**，方便與 PowerPoint / 教材並排使用。

---

## 七、常見問題排除（FAQ）

| 錯誤訊息 / 狀況 | 原因與 10 秒解法 |
|---|---|
| `Could not find the table 'public.ia_sessions' in the schema cache` | 尚未在 Supabase 執行建表 SQL，或快取未刷新。請到 Supabase **SQL Editor** 貼上完整 `docs/supabase_setup.sql`（含最後一行 `notify pgrst, 'reload schema';`）並按 **Run**，再重新整理教師端網頁即可。 |
| `This model models/gemini-2.5-flash is no longer available` | Google 新申請金鑰需改用 **`gemini-3.5-flash-lite`**。請按 **`Ctrl + F5`** 強制重新整理網頁，並在「⚙️ 系統設定」確認模型已切換為 `gemini-3.5-flash-lite`。 |
| 學生掃 QR Code 後顯示「找不到場次代碼」 | 請確認教師端上方已亮起綠燈 **`☁️ Supabase 即時同步中`** 後，再讓學生掃描新的 QR Code。 |
| 電腦沒網路或還沒申請 API Key 可以先試用嗎？ | 可以！直接點擊教師端上方 **「+ 模擬學生」** 與 **「⚡ 模擬作答」**，即可在本機完整體驗所有互動與示範 AI 流程。 |
