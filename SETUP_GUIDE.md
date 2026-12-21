# 🎓 InterAct AI 高互動課堂 — 完全小白從零建置圖文教學手冊

> **專為「完全沒寫過程式、第一次用 GitHub 與 Supabase」的老師設計！**
> 不需安裝任何開發工具、不需打程式指令、**完全免費（免綁信用卡）**，全程滑鼠點一點約 **10～15 分鐘**，即可從零架設出屬於自己的跨網路 AI 高互動課堂系統！

---

## 關卡 0：開始前先搞懂 3 件事（1 分鐘）

![InterAct 系統架構總覽](docs/guide/images/01_architecture.png)

整套系統完全不需要租伺服器，我們只需要依序申請 **3 個免費服務**（全部都可以用您的 **Google 帳號** 註冊）：

| 服務名稱 | 白話用途 | 費用 |
|---|---|---|
| **1. GitHub** | 免費幫您把網頁放上網，產生一組專屬網址 | 免費 |
| **2. Supabase** | 免費雲端資料庫，讓全班手機掃碼跨網路即時同步作答 | 免費（免綁卡） |
| **3. Google AI Studio** | 取得 Gemini AI 金鑰，幫您出題、摘要、鏡頭辨識與寫課堂報告 | 免費額度 |

> 🔐 **安心保證**：您的 Gemini API Key **絕對不會**上傳到 GitHub，只存在您自己電腦的瀏覽器裡，學生端完全看不到！

### 事前準備：先取得程式檔案包
- 請將分享給您的 `interact_classroom` 資料夾解壓縮放到桌面（裡面最重要的就是 **`docs`** 資料夾，包含 `index.html`、`student.html`、`app-core.js`、`styles.css`、`supabase_setup.sql`）。

---

## 關卡 1：從零註冊 GitHub 並架設您的專屬網站（約 4 分鐘）

### 步驟 1-1：註冊免費 GitHub 帳號
1. 打開瀏覽器前往 **[https://github.com](https://github.com)**。
2. 點擊右上角 **Sign up（註冊）**。
3. 依序輸入：
   - **Email**：您的電子郵件信箱（例如 Gmail）。
   - **Password**：設定一組密碼（至少 8 碼含英數）。
   - **Username**：自訂一組英文帳號（例如 `teacherwang2026`），⚠️ **請記下來，這會成為您以後網址的一部分！**
4. 到信箱收 8 位數驗證碼並輸入，即可完成免費帳號註冊並登入。

### 步驟 1-2：從零建立一個全新的空白倉庫（Repository）
1. 登入 GitHub 後，點選畫面右上角的 **`+`** 號 → 選擇 **New repository**（或直接開啟 [https://github.com/new](https://github.com/new)）。

![從零建立 GitHub 新倉庫](docs/guide/images/05a_github_new_repo.png)

2. 依照上圖紅框標註填寫：
   - **① Repository name**：輸入 `interact_classroom`（全英文小寫與底線）。
   - **② 選擇 Public（公開）**：⚠️ **務必選 Public**，免費帳號才能開啟 GitHub Pages 網址。
   - **③ 按下綠色按鈕 Create repository**。

### 步驟 1-3：把 `docs` 資料夾上傳到 GitHub（免裝軟體、滑鼠直接拖曳！）
1. 建立完成後會看到一個空白倉庫畫面，找到畫面中間的藍色小字 **`uploading an existing file`** 並點進去。

![滑鼠拖曳上傳 docs 資料夾](docs/guide/images/05b_github_upload.png)

2. **② 打開您電腦裡的 `interact_classroom` 資料夾，直接把整個 `docs` 資料夾用滑鼠拖曳進網頁虛線框中！**
   - 等待所有檔案（`docs/index.html`、`docs/student.html`、`docs/app-core.js`、`docs/styles.css`、`docs/supabase_setup.sql` 等）進度條跑完。
3. **③ 拉到網頁最下方，按下綠色按鈕 Commit changes（確認上傳）**，等幾秒鐘上傳就完成了！

> *(進階選用：若您電腦有安裝 Git，也可用 `git init` → `git add .` → `git commit` → `git push` 推送)*

### 步驟 1-4：開啟 GitHub Pages 變成公開網址
1. 點選您倉庫上方的 **① Settings（設定）** → 左側選單往下找 **Pages**。

![開啟 GitHub Pages 設定](docs/guide/images/05_github_pages.png)

2. 在 **Build and deployment** 區塊依序選擇：
   - **Source**：`Deploy from a branch`
   - **② Branch**：選 **`main`**
   - **③ 資料夾**：選 **`/docs`**（⚠️ 預設是 `/ (root)`，**一定要改成 `/docs`**！）
   - **④ 按下 Save**。
3. 等待約 **1～2 分鐘** 後按 **F5 重新整理**，畫面最上方就會出現您的永久免費網址：
   - **教師主控台網址**：`https://您的GitHub帳號.github.io/interact_classroom/`

---

## 關卡 2：從零註冊 Supabase 並建立課堂資料庫（約 4 分鐘）

### 步驟 2-1：註冊 Supabase 並建立免費專案
1. 打開瀏覽器前往 **[https://supabase.com](https://supabase.com)**，點擊綠色按鈕 **Start your project**。
2. 推薦直接點選 **Continue with GitHub**（用剛剛辦好的 GitHub 帳號一鍵登入，最快最方便！），授權登入後點 **New Project**。

![建立免費 Supabase 專案](docs/guide/images/02a_supabase_create.png)

3. 依照上圖紅框填寫：
   - **① Project name**：輸入 `interact-classroom`。
   - **② Database Password**：點旁邊的 `Generate a password` 自動產生一組強密碼（隨手記下即可，之後很少用到）。
   - **③ Region（地區）**：選擇離台灣最近的 **Northeast Asia (Tokyo)** 或 **Southeast Asia (Singapore)**，學生連線最快。
   - 確認方案是 **Free (\$0/month)**，按下 **④ Create new project**，等待約 1～2 分鐘建立完成。

### 步驟 2-2：貼上 SQL 一鍵建立 6 張課堂資料表
1. 專案建立完成後，點選左側選單 **① SQL Editor** → 右上角 **② + New query**。

![Supabase SQL Editor 建表步驟](docs/guide/images/02_supabase_sql.png)

2. 用記事本打開您電腦裡的 **`docs/supabase_setup.sql`**，按 `Ctrl+A` 全選、`Ctrl+C` 複製，貼到編輯區 **③**。
3. 按下右下角綠色按鈕 **④ Run**。
4. 確認下方出現 **`Success. No rows returned`** 即大功告成！（可點左側 `Table Editor` 檢查是否已出現 `ia_sessions`、`ia_students`、`ia_activities`、`ia_responses`、`ia_danmaku`、`ia_exit_responses` 共 6 張表）。

### 步驟 2-3：抄下 2 組公開連線金鑰
![Supabase 取得 Project ID 與 Publishable Key](docs/guide/images/03_supabase_keys.png)

1. 點選左側最下方的齒輪 **Project Settings** → **① General**，複製 **Project ID**（一串約 20 碼的小寫英文字母，例如 `tvogrfkvfastsbpnpdhx`）。
2. 點選左側 **② API Keys**，複製 **Publishable key**（開頭為 `sb_publishable_...` 或 `anon public` 的 `eyJhbGci...`）。
3. ⚠️ **重要提醒**：**絕對不要複製下方的 `service_role` 或 `secret key`**！

---

## 關卡 3：從零申請免費 Google Gemini API Key（約 1 分鐘）

![Google AI Studio 申請 Gemini API Key](docs/guide/images/04_gemini_key.png)

1. 前往 **[https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)**，使用您的 **Google 帳號** 登入。
2. 第一次進入請勾選同意服務條款，點選右上角 **① Create API key**（若跳出視窗要求選擇專案，請選 `Create API key in new project`）。
3. 產生完成後，點選 **② 複製金鑰**（開頭為 `AIzaSy...`），稍後貼到系統設定即可！

---

## 關卡 4：打開自己的網站填入設定，立刻開課！（約 2 分鐘）

### 步驟 4-1：開啟您的教師主控台
用瀏覽器打開關卡 1 取得的專屬網址：`https://您的GitHub帳號.github.io/interact_classroom/`

![InterAct 教師主控台真實畫面](docs/guide/images/06_teacher_console.png)

### 步驟 4-2：貼上 Supabase 與 Gemini 金鑰
點擊右上角藍色按鈕 **⚙️ 系統設定**，依序貼上剛剛準備好的 3 項資料：

![系統設定視窗填寫範例](docs/guide/images/07_system_settings.png)

1. **課程名稱**：改成您自己的課程名稱。
2. **Supabase 專案代碼或網址**：貼上關卡 2 複製的 **Project ID**。
3. **Supabase Publishable Key**：貼上關卡 2 複製的 **Publishable / anon key**。
4. **Gemini API Key**：貼上關卡 3 複製的 **`AIzaSy...`** 金鑰（模型維持預設的 **`gemini-3.5-flash-lite`** 即可）。
5. 按下 **💾 儲存並連線**！看到畫面最上方亮起兩顆綠燈：
   - **`☁️ Supabase 即時同步中`**
   - **`✨ Gemini AI 已連線`**
   就代表您已經 100% 建置成功！

### 步驟 4-3：設定「教師密碼鎖」與「學生進場密碼 / 鎖定教室」（保護隱私與防亂闖！）
1. **🔒 教師端密碼鎖**：在「⚙️ 系統設定」最下方可設定一組 **教師端密碼**，之後打開教師網址就必須輸入密碼才能進入控制介面；上課中途離開座位也可按右上角 **🔒 鎖定畫面** 一鍵上鎖。
2. **🧹 公用電腦登出**：若是在教室公用電腦上課，下課後記得按「⚙️ 系統設定 → **🧹 公用電腦登出（清除金鑰）**」，會瞬間清空瀏覽器裡的全部 Supabase 與 Gemini 金鑰。
3. **🔑 學生進場密碼與鎖定教室**：在右側「📲 加入場次」卡片下方，可自行輸入進場密碼或直接按 **「🎲 4碼」** 一鍵隨機產生 4 位數密碼（會放大顯示 `🔑 本堂進場 PIN` 給全班看，每次開新場次會自動重置）；全班進場後也可按 **🔒 鎖定教室**，防止校外路人闖入發彈幕（已進場的學生斷線重連不受影響）。

### 步驟 4-4：拿出手機掃描 QR Code 親自測試！
用您自己的手機相機掃描教師端右側的 **QR Code**，網頁打開後會自動帶入場次代碼，輸入姓名按 **🚀 進入互動課堂**：

![學生手機互動端真實畫面](docs/guide/images/08_student_mobile.png)

- 試著在教師端按「📝 文字派題」出一題選擇題，您的手機 1 秒內就會同步跳出題目！
- 學生若不小心關掉瀏覽器，**重掃同一個 QR Code** 會自動找回原來的名字、組別與積分。

### 💡 加碼技巧：變成桌面獨立 App（像教學影片一樣浮動上課）
在 Chrome 或 Edge 打開您的教師主控台網址，點擊網址列最右側的 **「安裝應用程式」** 圖示（或右上角 `⋮` → `投放、儲存並分享` → `建立捷徑` → 勾選「以視窗開啟」），桌面就會多出一個 **InterAct 獨立視窗 App**，搭配 PowerPoint 上課超順手！

---

## 關卡 5：完全小白常見卡關急救包（FAQ）

| 遇到的狀況或錯誤訊息 | 白話原因與 10 秒解法 |
|---|---|
| GitHub Pages 網址打開顯示 **404 Not Found** | ① 檢查剛才建立倉庫時是否有選 **Public**。<br>② 檢查 `Settings → Pages` 的資料夾有沒有改成 **`/docs`**。<br>③ 確認上傳時是把整個 `docs` 資料夾拖進去（倉庫裡看得到 `docs/index.html`）。<br>④ 剛設定完需等 1～2 分鐘讓 GitHub 自動發布。 |
| 跳出 `Could not find the table 'public.ia_sessions' in the schema cache` | 尚未在 Supabase 執行建表 SQL，或剛執行完快取還沒更新。請回到 Supabase **SQL Editor** 貼上完整 `docs/supabase_setup.sql`（確認最後一行有 `notify pgrst, 'reload schema';`）按下 **Run**，再回教師端按 **F5 重新整理** 即可！ |
| 跳出 `This model models/gemini-2.5-flash is no longer available` | Google 新申請的金鑰改用 **`gemini-3.5-flash-lite`**。請在教師端按 **`Ctrl + F5`** 強制重新整理，並於「⚙️ 系統設定」確認模型為 `gemini-3.5-flash-lite`。 |
| Supabase 連線出現權限錯誤（401 / 403） | 可能不小心貼到了 `service_role` 或多複製了空白字元。請回 Supabase `Project Settings → API Keys` 重新複製 **Publishable / anon key** 貼上。 |
| 學生掃 QR Code 後說「找不到此場次代碼」 | 請先確認教師端上方已亮起綠燈 **`☁️ Supabase 即時同步中`**，再讓學生掃描右側最新的 QR Code。 |
| 還沒申請金鑰前想先試玩可以嗎？ | 可以！直接在教師端點擊上方 **「+ 模擬學生」** 與 **「⚡ 模擬作答」**，不用任何金鑰也能體驗全套互動與離線示範 AI。 |
