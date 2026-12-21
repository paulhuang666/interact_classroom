# InterAct AI 高互動課堂（GitHub Pages + Supabase 完整教學，與影片相同架構）

本專案 `docs/` 資料夾為 **100% 純靜態網頁版**，完全復刻連育仁老師影片中的 **「個人 Supabase + Gemini API」** 零伺服器費用架構：
- **不花一毛錢養伺服器**：網頁免費託管在 GitHub Pages，即時資料庫使用老師自己的免費 Supabase。
- **API Key 絕對安全**：Gemini API Key 絕不寫進 GitHub，僅存放於老師自己瀏覽器的 `localStorage`，學生端完全看不到。

---

## Step 1：免費建立 Supabase 專案並建表（只需做一次，約 3 分鐘）
1. 前往 [https://supabase.com](https://supabase.com) 免費註冊並登入，點選 **New Project** 建立一個免費專案（Region 建議選 `Northeast Asia (Tokyo)` 或 `Southeast Asia (Singapore)`）。
2. 專案建立完成後，點選左側選單 **SQL Editor** → **New query**。
3. 複製本專案 [docs/supabase_setup.sql](docs/supabase_setup.sql) 的全部內容，貼上並按下右下角 **Run**（看到 `Success` 即完成建表與 Realtime 推播設定）。
4. 抄下兩組公開連線資訊（就像影片最後示範的）：
   - **Project ID**：`Project Settings` → `General` → `Project ID`
   - **Publishable Key (anon key)**：`Project Settings` → `API Keys` → 複製 `Publishable key`（或 `anon public`），**切勿使用 `service_role` / `secret`**。

---

## Step 2：申請免費 Gemini API Key（只需做一次，約 1 分鐘）
1. 前往 [Google AI Studio](https://aistudio.google.com/apikey) 登入 Google 帳號。
2. 點選 **Create API key**，複製您的 `AIzaSy...` 金鑰備用。

---

## Step 3：推送到 GitHub 並開啟 GitHub Pages
1. 在 GitHub 建立一個新的公開 Repository（例如命名為 `interact-classroom`）。
2. 在本機 `d:\GOOGLE雲端硬碟\antygravity\interact_classroom` 開啟終端機執行：
   ```powershell
   git init
   git add .
   git commit -m "Deploy InterAct AI Classroom"
   git branch -M main
   git remote add origin https://github.com/你的帳號/interact-classroom.git
   git push -u origin main
   ```
   > 註：`.gitignore` 已自動排除 `data/` 與 `.env`，確保不會上傳任何金鑰。
3. 回到 GitHub Repo 頁面 → **Settings** → **Pages**：
   - **Source** 選 `Deploy from a branch`
   - **Branch** 選 `main`，資料夾選 **`/docs`** → 按 **Save**。
4. 等待約 1 分鐘，即可取得您的永久免費網址：
   - 教師主控台：`https://你的帳號.github.io/interact-classroom/`
   - 學生互動端：`https://你的帳號.github.io/interact-classroom/student.html`（系統會自動包進 QR Code）

---

## Step 4：開始上課！
1. 打開您的教師主控台網址，點擊右上角 **⚙️ 系統設定**。
2. 貼上 **Supabase Project ID**、**Supabase Publishable Key**、**Gemini API Key** → 按 **💾 儲存並連線**。
3. 看到上方亮起綠燈 **☁️ Supabase 即時同步中** 與 **✨ Gemini AI 已連線**，學生用手機掃描右側 **QR Code** 即可跨網路（4G/5G/任何 Wi-Fi）即時互動！

### 💡 加碼小技巧：做成跟影片一樣的桌面 App！
在 Chrome 或 Edge 開啟您的 GitHub Pages 教師端網址，點擊網址列右側的 **「安裝應用程式 / 建立捷徑（在視窗中開啟）」**，就能在 Windows / Mac 桌面建立獨立視窗的 InterAct App，搭配投影片上課超方便！
