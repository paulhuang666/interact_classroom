# 🎓 InterAct AI 高互動課堂 — 完全新手 26 步逐動截圖建置手冊

> **專為「零程式基礎、第一次使用 GitHub 與 Supabase」的老師撰寫**
> - **免寫程式、免裝軟體、免綁信用卡、完全免費**
> - **每一個滑鼠點擊動作都有對應的實際畫面紅框截圖**，照著圖上紅框編號 `① → ② → ③` 一步一步點，約 **10～15 分鐘** 就能從零架好您自己專屬的跨網路 AI 互動課堂系統！
> - **安全保證**：您的 AI 金鑰只存在您自己電腦的瀏覽器中，不會公開在網路上，學生端也完全看不到。

---

## 【準備篇】檢查電腦上的程式檔案包

### 動作 01：解壓縮檔案包並確認 `docs` 資料夾
1. 將取得的 `interact_classroom` 壓縮檔解壓縮到電腦**桌面**。
2. 打開資料夾，確認裡面有一個名為 **`docs`** 的資料夾（內含 `index.html`、`student.html`、`app-core.js`、`styles.css`、`supabase_setup.sql`），待會我們只需要把這個 **`docs`** 資料夾拖進網頁即可！

![動作 01：確認桌面 interact_classroom 內的 docs 資料夾](docs/guide/images/step01_folder.png)

---

## 【第一篇】從零註冊 GitHub 並架設您的專屬網站（動作 02 ～ 10）

> **GitHub 用途**：免費幫您託管課堂網頁，產生一組永久免費的專屬網址。

### 動作 02：進入 GitHub 首頁點擊「Sign up」
1. 打開 Chrome 或 Edge 瀏覽器，前往 **[https://github.com](https://github.com)**。
2. 點擊畫面右上角的 **`Sign up`**（註冊）按鈕。

![動作 02：GitHub 首頁點擊 Sign up](docs/guide/images/step02_gh_home.png)

---

### 動作 03：填寫 GitHub 免費帳號註冊資料
1. **① Email**：輸入您常用的電子信箱（例如 Gmail）。
2. **② Password**：設定一組登入密碼（至少 8 碼，需包含英文字母與數字）。
3. **③ Username（使用者名稱）**：自訂一組全英文或英數組合的帳號（例如 `teacher-ming`，不可有空白）。
   - 💡 **請把這個 Username 記下來！** 它會成為您未來課堂網址的一部分（`https://您的Username.github.io/interact_classroom/`）。
4. **④ 點擊下方按鈕 `Create account` / `Continue`** 送出（若出現防機器人拼圖驗證，照提示點選即可）。

![動作 03：填寫 GitHub 註冊表單](docs/guide/images/step03_gh_signup.png)

---

### 動作 04：到信箱收取 8 位數驗證碼並填入
1. 打開您剛才填寫的電子信箱，找到 GitHub 寄來的驗證信。
2. 將信中的 **8 位數驗證碼** 輸入（或直接複製貼上）到網頁的 8 個格子裡，系統驗證成功後會自動登入。

![動作 04：輸入 GitHub 信箱 8 位數驗證碼](docs/guide/images/step04_gh_verify.png)

---

### 動作 05：點擊右上角「＋」建立新網站倉庫
1. 登入 GitHub 後，看畫面右上角頭像左邊的 **`＋`** 按鈕並點一下。
2. 在彈出的選單中，點擊第一個 **`New repository`**（新增倉庫）。

![動作 05：點擊右上角 + 選擇 New repository](docs/guide/images/step05_gh_plus_menu.png)

---

### 動作 06：填寫新倉庫名稱並設為公開（Public）
1. **① Repository name**：輸入 **`interact_classroom`**（全英文小寫加底線）。
2. **② 選擇權限**：務必點選 **`Public`（公開）**！（免費版 GitHub 必須選 Public 才能開啟免費網站功能；您的任何金鑰都不會放在這裡，請安心選 Public）。
3. 下方的 `Add a README file` **請保持不要勾選**（這樣下一頁才能直接看到一鍵上傳檔案的連結）。
4. **③ 點擊右下角綠色按鈕 `Create repository`**。

![動作 06：建立 interact_classroom 公開倉庫](docs/guide/images/step06_gh_new_repo.png)

---

### 動作 07：在空白倉庫頁面點擊「uploading an existing file」
1. 建立完成後會看到藍底的 `Quick setup` 畫面（下方有很多英文指令，**完全不用理會那些指令！**）。
2. 直接點擊藍色框框中間那行藍色底線小字：**`uploading an existing file`**（上傳現有檔案）。

![動作 07：點擊 uploading an existing file](docs/guide/images/step07_gh_empty_repo.png)

---

### 動作 08：把整個 `docs` 資料夾用滑鼠拖曳進網頁並確認上傳
1. **① 打開電腦桌面的 `interact_classroom` 資料夾，用滑鼠按住整個 `docs` 資料夾不放，直接拖曳到網頁中央的虛線框裡放開！**
   - ⚠️ **關鍵細節**：請拖曳**整個 `docs` 資料夾本身**（不要點進 `docs` 裡面只拖單一檔案），這樣上傳清單才會顯示 `docs/index.html`、`docs/student.html` 等完整路徑。
2. 等待網頁下方所有檔案的上傳進度條全部跑完。
3. **② 點擊最下方的綠色按鈕 `Commit changes`**（確認儲存變更）。

![動作 08：拖曳整個 docs 資料夾並按 Commit changes](docs/guide/images/step08_gh_drag_docs.png)

---

### 動作 09：進入倉庫上方的「Settings」→ 左側「Pages」
1. 上傳完成後會看到倉庫裡出現了 `docs` 資料夾。接著點擊上方功能列最右邊的 **① `⚙️ Settings`（設定）**。
2. 進入設定頁後，看左邊選單往下找，點擊 **② `Pages`**。

![動作 09：點擊 Settings 再點左側 Pages](docs/guide/images/step09_gh_settings_tab.png)

---

### 動作 10：將發布資料夾設為 `/docs` 並儲存，取得專屬網址！
1. 在 `Build and deployment` 下方的 `Branch` 區塊：
   - **① 第一個下拉選單**：原本是 `None`，點開改成 **`main`**。
   - **② 第二個資料夾選單**：原本是 `/ (root)`，**務必點開改成 `/docs`**！
   - **③ 點擊右邊的 `Save` 按鈕**。
2. **等待約 1～2 分鐘**（GitHub 正在幫您架站），按鍵盤 **`F5` 重新整理網頁**，上方就會出現綠框網址：
   - `Your site is live at https://您的帳號.github.io/interact_classroom/`
   - 點旁邊的 **`Visit site`** 或把這串網址加入書籤，這就是您永久免費的教師主控台網址！

![動作 10：選擇 main 與 /docs 按 Save 取得專屬網址](docs/guide/images/step10_gh_pages_save.png)

---

## 【第二篇】從零註冊 Supabase 並建立課堂雲端資料庫（動作 11 ～ 18）

> **Supabase 用途**：免費雲端即時資料庫，讓全班學生用手機 4G/5G 掃碼就能跨網即時作答、發彈幕與同步分數。

### 動作 11：進入 Supabase 首頁點擊「Start your project」
1. 開啟新分頁前往 **[https://supabase.com](https://supabase.com)**。
2. 點擊畫面中央或右上角綠色的 **`Start your project`** 按鈕。

![動作 11：Supabase 首頁點擊 Start your project](docs/guide/images/step11_sb_home.png)

---

### 動作 12：使用剛剛辦好的 GitHub 帳號一鍵登入並授權
1. **① 在登入畫面直接點擊 `Continue with GitHub`**（直接用剛辦好的 GitHub 帳號登入，完全不用再填一次註冊表！）。
2. **② 跳出 GitHub 授權畫面時，點擊綠色按鈕 `Authorize supabase`** 允許登入。

![動作 12：點擊 Continue with GitHub 並按 Authorize](docs/guide/images/step12_sb_login.png)

---

### 動作 13：在 Supabase 儀表板點擊「＋ New project」
1. *（若第一次進入跳出建立 Organization 組織畫面：名稱隨意輸入如 `MySchool`，方案選 **Free `$0/month` 免綁卡** 按建立即可）*。
2. 進入 Projects 畫面後，點擊綠色的 **`＋ New project`** 按鈕。

![動作 13：點擊 + New project 建立新專案](docs/guide/images/step13_sb_new_proj_btn.png)

---

### 動作 14：填寫資料庫專案名稱、產生密碼並選擇東京/新加坡主機
1. **① Project name**：輸入 **`interact-classroom`**。
2. **② Database Password**：點擊欄位右邊的 **`Generate a password`** 讓系統自動產生密碼即可。
3. **③ Region（伺服器地區）**：點開下拉選單，選擇離台灣最近的 **`Northeast Asia (Tokyo)`** 或 **`Southeast Asia (Singapore)`**（連線速度最快）。
4. **④ 點擊右下角綠色按鈕 `Create new project`**，接著**等待約 1～2 分鐘**讓雲端資料庫啟動完成。

![動作 14：填寫 Supabase 新專案表單並建立](docs/guide/images/step14_sb_create_form.png)

---

### 動作 15：開啟左側「SQL Editor」並新增查詢
1. 看到畫面顯示 `Project Status: Healthy` 代表啟動完成。
2. **① 點擊最左邊圖示列的 `>_`（SQL Editor）**。
3. **② 點擊左上角的綠色/白色按鈕 `＋ New query`** 開啟空白編輯區。

![動作 15：點擊左側 SQL Editor 與 + New query](docs/guide/images/step15_sb_sql_open.png)

---

### 動作 16：貼上建表 SQL 並按「Run」一鍵建立 6 張課堂資料表
1. 用記事本打開您電腦 `docs` 資料夾裡的 **`supabase_setup.sql`**，按 `Ctrl + A` 全選、`Ctrl + C` 複製（若您正在看線上版教學網頁，可直接點「一鍵複製 SQL」按鈕）。
2. **① 在 Supabase 右側空白編輯區點一下，按 `Ctrl + V` 全部貼上**。
3. **② 點擊右下角綠色按鈕 `▶ Run`**。
4. **③ 檢查最下方出現綠字 `Success. No rows returned`**，即代表 6 張資料表與即時推播權限全部自動建好！

![動作 16：貼上 supabase_setup.sql 按 Run 並確認 Success](docs/guide/images/step16_sb_sql_run.png)

---

### 動作 17：複製第 1 個連線值 — Project ID
1. **① 點擊最左邊圖示列最下方的齒輪 `⚙️ Project Settings`**。
2. **② 點擊子選單第一個 `General`**。
3. **③ 找到 `Project ID` 欄位，點擊右邊的 `Copy` 按鈕複製下來**（先貼到記事本備用）。

![動作 17：到 Project Settings -> General 複製 Project ID](docs/guide/images/step17_sb_project_id.png)

---

### 動作 18：複製第 2 個連線值 — Publishable Key（公開金鑰）
1. **① 點擊左側 `Project Settings` 下的 `API Keys`**。
2. **② 找到 `Publishable key`（若沒有，可切到上方 `Legacy API keys` 分頁找 `anon` `public`），點擊 `Copy` 複製下來**！
   - ⛔ **絕對禁止**：千萬**不要**複製下方紅框標示的 `Secret key` 或 `service_role` 私密金鑰！

![動作 18：到 API Keys 複製 Publishable / anon key](docs/guide/images/step18_sb_anon_key.png)

---

## 【第三篇】申請免費 Google Gemini API 金鑰（動作 19 ～ 20）

> **Gemini API 用途**：讓您的教師端擁有 AI 自動看圖/課文出題、全班作答摘要、全班相機手勢辨識、作業批改、多語翻譯字幕與整節課互動報告的能力。

### 動作 19：登入 Google AI Studio 點擊「Create API key」
1. 開啟新分頁前往 **[https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)**，使用您的 Google 帳號登入（首次進入請勾選同意服務條款並按 `Continue`）。
2. 點擊畫面右上角藍色按鈕 **① `＋ Create API key`**。

![動作 19：Google AI Studio 點擊 Create API key](docs/guide/images/step19_ai_signin.png)

---

### 動作 20：建立金鑰並點擊「Copy」複製
1. 若彈出視窗詢問專案，點選 `Create API key in new project`。
2. 金鑰產生後（以 `AIzaSy...` 開頭），點擊 **② `Copy`（複製金鑰）** 備用。

![動作 20：複製產生的 AIzaSy 開頭金鑰](docs/guide/images/step20_ai_copy_key.png)

---

## 【第四篇】連線設定、密碼保護與手機掃碼開課！（動作 21 ～ 26）

### 動作 21：打開您的教師主控台網址，點擊右上角「⚙️ 系統設定」
1. 打開您在【動作 10】取得的專屬網址（`https://您的帳號.github.io/interact_classroom/`）。
2. 第一次打開時上方會顯示黃燈「本機體驗模式」，請點擊右上角藍色按鈕 **① `⚙️ 系統設定`**。

![動作 21：打開教師主控台點擊右上角系統設定](docs/guide/images/step21_open_teacher.png)

---

### 動作 22：依序貼上 3 個連線值並設定教師密碼鎖
在彈出的「系統設定」視窗中依序填入：
1. **課程名稱**：輸入您的課堂名稱（例如 `高一英文 AI 互動課`）。
2. **Supabase 專案代碼或網址**：貼上【動作 17】複製的 **Project ID**。
3. **Supabase Publishable Key**：貼上【動作 18】複製的 **Publishable / anon key**。
4. **Gemini API Key**：貼上【動作 20】複製的 **`AIzaSy...`** 金鑰（模型維持預設的 `gemini-3.5-flash-lite` 即可）。
5. **🔒 教師端密碼鎖（選填推薦）**：可設定一組密碼，防止學生或他人在您離開座位時亂點教師畫面。
6. 點擊右下角藍色按鈕 **`💾 儲存並連線`**！

![動作 22：於系統設定貼上金鑰並按儲存並連線](docs/guide/images/step22_fill_settings.png)

---

### 動作 23：確認上方「雙綠燈」亮起，並按「🎲 4碼」產生本堂進場密碼！
1. 按下儲存後，請確認畫面最上方同時亮起**兩顆綠燈**：
   - **`☁️ Supabase 即時同步中`**
   - **`✨ Gemini AI 已連線`**
2. 此時右側「📲 加入場次」卡片會自動顯示**高清跨網 QR Code** 與 `✅ 雲端場次已就緒`！
3. 點一下 QR Code 下方的 **`🎲 4碼`** 按鈕，系統會自動產生一組 4 位數進場密碼並放大顯示（例如 `🔑 本堂進場 PIN：5826`），防止校外無關人士掃碼亂闖！

![動作 23：雙綠燈連線成功、顯示跨網 QR Code 與 4 碼進場 PIN](docs/guide/images/step23_green_connected.png)

---

### 動作 24：拿出手機掃描 QR Code 實測進入教室！
1. 直接用手機內建相機（或 LINE 掃描器）掃描教師端右側的 **QR Code**。
2. 手機網頁打開後會自動帶入場次代碼，只需輸入**姓名 / 座號**與畫面上顯示的 **4 碼進場密碼**，點擊 **`🚀 進入互動課堂`** 即可連線成功！
   - 💡 學生進場後若不小心關掉網頁，重掃 QR Code 會自動認出身分並找回原本的積分與分組，無須重輸密碼。

![動作 24：學生手機掃碼輸入姓名與進場密碼加入](docs/guide/images/step24_student_scan_join.png)

---

### 動作 25：發布互動題目並體驗「✨ AI 即時分析」
1. 在教師端右側「🚀 課堂活動」點選 **截圖 / AI 出題**、**文字派題 / 畫板**、**即時文字雲** 或 **全班相機辨識**。
2. 題目一送出，全班手機會在 1 秒內同步跳出作答畫面，教師大螢幕即時統計票數分布。
3. 點擊題目右上角的 **`✨ AI 即時分析`**，Gemini AI 會立刻歸納全班作答趨勢、迷思概念與下一步教學引導建議！

![動作 25：大螢幕即時統計長條圖與 Gemini AI 作答分析](docs/guide/images/step25_live_interaction.png)

---

### 動作 26：下課產生完整 AI 課堂報告 & 公用電腦安全登出
1. 下課前可先點右側 **`✨ AI 生成 Exit Ticket`** 收集學生星等評分與課後反思。
2. 點擊 **`📑 下課並產生報告`**，AI 會自動整合整節課的參與率、作答、彈幕與反思，產出 **INTERACT SESSION REPORT**，可一鍵匯出 **可列印 HTML / PDF 報告** 與 **Excel / CSV 成績明細**！
3. 🧹 **公用電腦必做收尾**：若您使用的是教室講台公用電腦，離開前請打開「⚙️ 系統設定」點擊 **`🧹 公用電腦登出（清除金鑰）`**，即可一鍵徹底清空該電腦瀏覽器裡的所有金鑰！

![動作 26：課後 AI 互動報告與匯出 PDF / Excel](docs/guide/images/step26_report_and_logout.png)

---

## 附錄：常見問題急救包（FAQ）

| 遇到的狀況或錯誤訊息 | 原因與 10 秒解決步驟 |
|---|---|
| 手機掃碼後顯示「目前雲端尚無開啟中的場次」或「找不到場次」 | ① 請先看老師電腦畫面最上方有沒有亮起綠燈 **`☁️ Supabase 即時同步中`**（若還是黃燈，代表還沒連上雲端，請先完成動作 22）。<br>② 若老師剛剛按了「🔄 換新場次」，手機畫面會自動跳出 **「👉 點此直接加入最新場次」** 按鈕，點一下即可直接進場！ |
| 儲存設定時跳出 `Could not find the table 'public.ia_sessions' in the schema cache` | 代表【動作 16】的建表 SQL 還沒執行成功。請回到 Supabase 左側 `SQL Editor` → `+ New query` → 貼上完整 `docs/supabase_setup.sql` 按右下角 **Run**，看到 `Success` 後回教師端點「🔄 重新連線同步」即可。 |
| GitHub Pages 網址打開是 `404 Not Found` | ① 檢查【動作 06】倉庫是否為 **Public**。<br>② 檢查【動作 08】是否拖曳了**整個 `docs` 資料夾**（倉庫內要看得到 `docs/index.html`）。<br>③ 檢查【動作 10】`Settings → Pages` 資料夾是否選了 **`/docs`** 並按 `Save`，存檔後等 1～2 分鐘再重整。 |
| AI 出題或分析跳出模型 404 錯誤 | 請在教師端按 `Ctrl + F5` 強制重新整理，並在「⚙️ 系統設定」確認 Gemini 模型為 **`gemini-3.5-flash-lite`**。 |
