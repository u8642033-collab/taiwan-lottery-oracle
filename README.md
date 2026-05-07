# 台灣彩券推薦與易經占卜助手 MVP

本專案是一個本機可執行的 HTML + Flask 小型產品，用於產生台灣彩券娛樂型推薦號碼與易經占卜報告。支援威力彩、大樂透、今彩539，包含隨機推薦、歷史參考推薦、自選補號、易經占卜、日期時間推薦與角色海報圖資池。

## 安裝

```powershell
cd E:\老婆的資料\台彩\taiwan_lottery_oracle_web
py -3 -m pip install -r requirements.txt
```

## 啟動

```powershell
py -3 app.py
```

開啟：

```text
http://127.0.0.1:5000
```

## 更新資料

```powershell
py -3 scripts/update_lottery_data.py
py -3 scripts/update_lottery_data.py --years 15
py -3 scripts/update_lottery_data.py --start 2011-02-09 --end 2026-05-07
```

輸出檔案：

- `data/latest/lottery_latest.xlsx`
- `data/latest/lottery_latest.json`
- `data/logs/fetch_log.jsonl`
- `status/latest_data_status.json`
- `status/latest_validation_report.json`

資料更新優先使用台灣彩券官方年度下載頁背後的 `ResultDownload` API。若官方下載、SSL 憑證或執行過程失敗，系統不會覆蓋既有可用資料，會保留種子 Excel 或上次成功資料並在 UI 顯示 warning。

## 測試

```powershell
py -3 -m pytest tests -q
```

目前驗證：`10 passed`。

## 功能

- 隨機推薦：依彩種合法規則產生號碼。
- 歷史推薦：支援 hot、cold、mixed；無資料時 fallback random。
- 自選補號：使用者輸入 1-5 個號碼後由系統補齊。
- 易經占卜：支援 3 或 6 個數字起卦，先以本機規則計算本卦、變卦、動爻，再於有 `GEMINI_API_KEY` 時呼叫 Gemini 產生白話解釋、行動建議與風險提醒；若 AI 失敗會自動 fallback 到本機規則式文案。
- 日期時間推薦：依 Asia/Taipei 當下日期、時間、星期與時辰 seed 額外產生今日時運推薦。
- 角色圖資池：已產出 15 份 One Piece 角色正式生圖 prompt、15 張本機生成的正式人物角色海報 PNG 與 `manifest.json`。

## AI 易經解讀設定

AI 解讀為選用功能，預設 provider 為 Gemini。未設定 API key 時，系統仍可完整執行，但會顯示「本機規則式 fallback」。

```powershell
$env:GEMINI_API_KEY="你的 Gemini API key"
$env:GEMINI_MODEL="gemini-3.1-flash-lite"
py -3 app.py
```

若要改用 Gemini 2.5 Flash：

```powershell
$env:GEMINI_MODEL="gemini-2.5-flash"
py -3 app.py
```

若想強制關閉 AI 解讀：

```powershell
$env:AI_ORACLE_ENABLED="0"
py -3 app.py
```

安全設計：
- 卦象計算仍由本機規則完成，避免 AI 任意改卦。
- Gemini 只負責解讀文字，並被要求輸出固定 JSON 欄位。
- AI API 失敗、套件缺少或 JSON 解析失敗時，不會讓頁面 crash，會自動使用本機 fallback。
- 彩票仍是隨機事件，AI 解讀不保證中獎，也不提高中獎率。

## 彩種支援狀態

- 威力彩：1-38 選 6 + 第二區 1-8，單注 100 元，頭獎機率約 1 / 22,085,448。
- 大樂透：1-49 選 6 + 特別號 1-49，單注 50 元，頭獎機率約 1 / 13,983,816。
- 今彩539：規則為 1-39 選 5，不可重複，資料源使用台灣彩券官方年度下載資料中的 `今彩539_YYYY.csv`，API 內部也保留 `daily_cash` / `Daily539Result` 作備援。

## 圖片生成流程

先產生 prompt：

```powershell
py -3 scripts/generate_character_prompts.py
```

產圖後放入：

```text
static/generated/onepiece_posters/images/
```

正式人物角色海報必須有人物主體或半身人物。產圖後放入 `images/`，並將 manifest 中對應角色設為 `asset_type="character_poster"`、`has_character_figure=true`、`is_formal_asset=true`、`available=true`。若未來正式圖遺失，結果頁仍會 fallback 並標示「角色正式圖尚未生成，目前為暫代視覺」。

## 結果頁 UI

結果頁融合羊皮紙命理報告、深藍金色星盤與米白金色解析卡風格。左側顯示結構化資訊與今日時運，中間顯示一句標語、結果判定、白話解釋與行動建議，右側優先挑選正式人物角色海報；若尚未生成正式人物圖，才顯示 placeholder fallback。

## 免責聲明

樂透是高度隨機事件。本系統僅供娛樂與研究參考，不保證中獎；歷史資料、隨機、占卜、日期時間推薦都不能保證提高中獎率。請小額、節制、理性參與。

## 後續擴充

- 串接圖片生成模型，自動產出 15 張角色海報。
- 接資料庫保存歷史資料與使用紀錄。
- 加入排程自動更新。
- 遷入更完整 EV 模型與 anti-split 人氣模型。
- 加入更多資料視覺化與開獎狀態監控。
