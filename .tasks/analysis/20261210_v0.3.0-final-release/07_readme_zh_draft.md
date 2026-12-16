# 07 — Draft of `README_zh.md`

The page that Phase E (E2) copies to the repository root. It follows G12 and `02` §5:
- one page, for people in Taiwan who don't program;
- Traditional Chinese, with Windows' own Traditional Chinese names for what the reader clicks;
- English only where the screen shows English.

It was written on 2026-12-11, against the designs of Phases B and D, before either was built. Before committing it,
the implementing session checks each item below against the merged code and the Windows of the day:

| What | Where it comes from |
|---|---|
| The four steps, `install.bat`'s last line, the ffmpeg size | `02` D3, D5 |
| The log path, the message boxes | `02` D5 |
| The checkbox labels *Add tags and cover art* and *Compatible MP4 (H.264)* | `02` B1, B2; use the labels as built |
| *Add python.exe to PATH* and the install manager's first-run questions | python.org's installer of the day (`06` §10) |
| 內容, 解除封鎖, 解壓縮全部, 傳送到, 桌面 (建立捷徑), 顯示其他選項 | Windows 11 in Traditional Chinese |

The draft is inside the fence below. The fence keeps the guide check from reading its links as links of this folder.
Copy what is between the fence lines.

~~~~markdown
# YouTube Media Downloader（YouTube 影音下載工具）

[English](README.md) · 繁體中文

在 Windows 上把 YouTube 影片存成 **MP4 影片**、**MP3 音樂**或 **WAV 音訊**的小程式。貼上網址、勾選格式、按下載就好。

> **狀態：** v0.3.0 是最後一個版本。這個專案已經完成，不會再加入新功能。
> 程式會自己更新「下載引擎」，所以 YouTube 改版後仍然可以下載（見下方〈常見問題〉）。

![程式視窗](docs/images/gui.png)

## 安裝（只需要做一次）

需要：Windows 10 或 11、網路連線，以及幾百 MB 的硬碟空間。

### 步驟 1：安裝 Python

1. 打開 Python 官網的 Windows 下載頁：<https://www.python.org/downloads/windows/>
2. 依照頁面上的建議，安裝 **Python install manager**（Python 安裝管理員）。
   也可以在 Microsoft Store 搜尋「Python Install Manager」安裝。
3. 安裝後如果出現黑色視窗詢問問題（例如是否加入 PATH、是否安裝最新版 Python），都輸入 `Y` 再按 Enter。

已經裝過 Python 的人：版本需要 **3.11 以上**。用傳統安裝程式的話，請記得勾選 **Add python.exe to PATH**。

### 步驟 2：下載本程式，先「解除封鎖」再解壓縮

1. 在本頁上方按綠色的 **Code** 按鈕 → **Download ZIP**。
2. **解壓縮之前：** 在下載的 ZIP 檔上按右鍵 →「內容」→ 在「一般」分頁最下方勾選「解除封鎖」→「確定」。
   沒有看到「解除封鎖」的話，表示不需要，直接下一步。
3. 在 ZIP 檔上按右鍵 →「解壓縮全部」，選一個你找得到的位置，例如「文件」。

為什麼要解除封鎖：Windows 會替網路下載的檔案做記號，「智慧型應用程式控制」可能因此擋下步驟 3、4 要執行的 `.bat` 檔。
先對 ZIP 解除封鎖，解壓縮出來的檔案就不會帶著記號。

### 步驟 3：執行 `install.bat`

在解壓縮出來的資料夾裡，雙擊 **`install.bat`**。

- 它會檢查 Python、準備程式需要的環境，並在找不到 ffmpeg（轉檔工具）時自動下載（約 120 MB）。第一次需要幾分鐘。
- 看到 **Done. Start the app with start.bat.** 就完成了，按任意鍵關閉視窗。
- 已經有 ffmpeg 的人：放在這個資料夾裡的 `ffmpeg.exe`，或已經加入 PATH 的 ffmpeg，都會直接使用，不會重新下載。

### 步驟 4：開啟程式

雙擊 **`start.bat`**，程式視窗就會出現。

想從桌面開啟：在 `start.bat` 上按右鍵 →（Windows 11 先按「顯示其他選項」）→「傳送到」→「桌面 (建立捷徑)」。

## 使用方式

1. 在 **YouTube URL** 欄位按 `Ctrl` + `V` 貼上影片網址。程式會讀取影片資訊，並把影片標題填進 **Filename**。
2. 在 **Format(s)** 勾選要的格式，可以同時勾選多個。
3. 需要的話，調整畫質、音質或存放位置。
4. 按 **Download**。完成時會跳出 **Download Complete**。

**下載的檔案在哪裡：** 預設存在程式資料夾裡的 `downloads` 資料夾。可以用 **Browse** 改到別的地方。

### 視窗上的英文是什麼意思

| 視窗上的文字 | 意思 |
|---|---|
| YouTube URL | 影片網址 |
| Filename | 檔名（預設是影片標題，可以修改） |
| Format(s)：WAV / MP3 / MP4 | 格式：WAV 無壓縮音訊（檔案大）/ MP3 音樂 / MP4 影片 |
| Video quality | 影片畫質（MP4 用） |
| Audio quality | 音質（MP3 用；WAV 一律無損） |
| Add tags and cover art | 寫入歌名、上傳者等資訊與封面圖（預設勾選） |
| Compatible MP4 (H.264) | 相容模式：舊手機、電視或剪輯軟體播不了 MP4 時勾選，最高約 1080p |
| Output Folder / Browse | 存放位置 / 瀏覽 |
| Proxy (optional) | 代理伺服器，一般不用填 |
| Download | 下載 |
| Help → Update download engine | 說明 → 更新下載引擎 |
| Help → Update channel：Stable / Nightly | 更新管道：穩定版（建議）/ 每日版（最新修正） |

## 常見問題

**下載失敗，出現 403 或 Forbidden。**
通常是 YouTube 改版了。按 **Help → Update download engine**：程式會先告訴你視窗將關閉，更新完成後自動重新開啟，通常一分鐘內。然後再下載一次。

**影片在手機、電視或剪輯軟體上播不了。**
勾選 **Compatible MP4 (H.264)** 後再下載一次。

**`.bat` 檔無法執行，或出現「智慧型應用程式控制已封鎖」。**
刪除解壓縮出來的資料夾，回到步驟 2：先對 ZIP 檔「解除封鎖」，再解壓縮。

**`install.bat` 說需要 Python 3.11 以上，或找不到 Python。**
回到步驟 1 安裝 Python，再執行一次 `install.bat`。剛裝好卻還是找不到時，請登出或重新開機後再試。

**說找不到 ffmpeg。**
再執行一次 `install.bat`，問到 **Recreate it [Y,N]?** 時按 `Y`。它會重建環境並下載 ffmpeg。
也可以自己下載 `ffmpeg.exe`，放進程式資料夾。

**按了 `start.bat` 卻沒有出現視窗。**
程式的記錄檔在 `%LOCALAPPDATA%\ytmd\logs\ytmd.log`：把 `%LOCALAPPDATA%\ytmd\logs` 貼到檔案總管的網址列，按 Enter 就能找到。
程式意外結束時，也會跳出視窗告訴你記錄檔的位置。

**Windows on ARM 的電腦。**
需要另外安裝 Deno 或 Node.js 22 以上的版本，YouTube 下載才會完整。其他電腦不用，`install.bat` 已經處理好。

## 更新與移除

- **更新：** 程式本身不會再有新版本。下載出問題時，用 **Help → Update download engine** 更新下載引擎即可。
- **移除：** 刪除整個程式資料夾。也可以刪除 `%LOCALAPPDATA%\ytmd`（記錄檔與引擎狀態）。
  Python 可以在「設定 → 應用程式」移除。

## 請合法使用

YouTube 的服務條款限制下載。請只下載你有權保存的內容，並僅供個人使用。

## 更多說明（英文）

完整說明、命令列（CLI）、設定與開發文件只有英文版：[README.md](README.md)、[使用說明](docs/usage.md)、[疑難排解](docs/troubleshooting.md)。

授權：MIT，見 [LICENSE](LICENSE)。
~~~~
