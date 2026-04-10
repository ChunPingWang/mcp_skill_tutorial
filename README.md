# mcp4word

一個極簡的 MCP（Model Context Protocol）伺服器，用來把 `templates/` 目錄下的 Word 範本（`.docx`）中的佔位符替換成實際資料，並輸出新的檔案。

目前支援的佔位符：

- `%name%`
- `%mobile%`
- `%email%`

---

## 專案結構

```
mcp4word/
├── server.py                       # MCP 伺服器（FastMCP）
├── templates/                      # 放置 .docx 範本
│   └── Template for MCP Demo.docx
└── output/                         # 產生的檔案會輸出到這裡（執行後自動建立）
```

---

## 環境需求

- macOS / Linux / Windows
- [uv](https://docs.astral.sh/uv/)（推薦，會自動處理 Python 與相依套件）
- Python ≥ 3.10

`server.py` 使用 [PEP 723](https://peps.python.org/pep-0723/) inline script metadata 宣告相依套件（`mcp`、`python-docx`），所以**不需要手動 `pip install`**，只要用 `uv run --script` 執行即可自動安裝到隔離環境。

安裝 uv（若尚未安裝）：

```bash
brew install uv
# 或
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## 在 Claude Code 中註冊

### 方式一：CLI

```bash
claude mcp add mcp4word -- uv run --script /Users/rexwang/workspace/mcp4word/server.py
```

### 方式二：手動編輯設定檔

在 Claude Code 的 MCP 設定（`~/.claude.json` 或專案 `.mcp.json`）中加入：

```json
{
  "mcpServers": {
    "mcp4word": {
      "command": "uv",
      "args": ["run", "--script", "/Users/rexwang/workspace/mcp4word/server.py"]
    }
  }
}
```

註冊完成後重新啟動 Claude Code，輸入 `/mcp` 應該可以看到 `mcp4word` 連線成功，並列出兩個工具：`list_templates`、`fill_template`。

> ⚠️ **重要提醒**
>
> 若想讓 Claude 直接透過 `mcp__mcp4word__fill_template` 工具呼叫（而不是經由 Python 後門），**必須先註冊 MCP**：
>
> ```bash
> claude mcp add mcp4word -- uv run --script /Users/rexwang/workspace/mcp4word/server.py
> ```
>
> 然後重新啟動 Claude Code，輸入 `/mcp` 確認 `mcp4word` 已連線即可。未註冊前，Claude 雖然仍能透過直接執行 `server.py` 產生相同結果，但就不是走 MCP 協定了。

---

## 提供的工具

### `list_templates()`

列出 `templates/` 目錄下所有 `.docx` 檔案。

**回傳：** 檔名陣列，例如：

```json
["Template for MCP Demo.docx"]
```

### `fill_template(name, mobile, email, template?, output_name?)`

把指定範本中的 `%name%` / `%mobile%` / `%email%` 取代為傳入的值，並輸出新檔案。

| 參數 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `name` | string | ✅ | 取代 `%name%` |
| `mobile` | string | ✅ | 取代 `%mobile%` |
| `email` | string | ✅ | 取代 `%email%` |
| `template` | string | ❌ | 範本檔名，預設 `Template for MCP Demo.docx` |
| `output_name` | string | ❌ | 輸出檔名，預設 `<範本檔名>-<name>.docx` |

**回傳：** 產生檔案的絕對路徑字串。

替換範圍涵蓋段落、表格、頁首、頁尾，並且能正確處理 Word 在 XML 中常把同一段文字拆成多個 `run` 的情況。

---

## 在 Claude Code 中使用範例

直接用自然語言請 Claude 呼叫工具即可：

> 幫我用 mcp4word 產生一份履歷，名字叫 Rex Wang，手機 0912-345-678，email rex@example.com

Claude 會呼叫 `fill_template`，並回報輸出檔案路徑，例如：

```
/Users/rexwang/workspace/mcp4word/output/Template for MCP Demo-Rex_Wang.docx
```

打開該檔案即可看到表格中的三個欄位已被填上實際資料。

---

## Skill：`fill-word-template`

專案內附一個 Claude Code 專案級 skill，讓你只要講一句自然語言就能自動填表，不需要記 MCP 工具名稱。

**位置：** `.claude/skills/fill-word-template/SKILL.md`

### 啟用

由於是**專案級 skill**（不是放在 `~/.claude/skills/`），必須在本專案目錄下啟動 Claude Code 才會被載入：

```bash
cd /Users/rexwang/workspace/mcp4word
claude
```

啟動後輸入 `/skills` 應該可以看到 `fill-word-template`。

### 觸發條件

當訊息中包含以下任一情境時，Claude 會自動載入並執行此 skill：

- 提到「產生 word」「填範本」「產生名片」「fill template」等關鍵字
- 同時提供 **姓名 / 電話（手機）/ Email** 三項資料
- 明確指定要使用 `mcp4word`

### 使用方式

直接用自然語言下指令，把三項資料一次給齊即可：

> 幫我產生 word，姓名 Rex Wang，手機 0912-345-678，email rex@example.com

> 用 mcp4word 填一張名片：王小明 / 0987654321 / ming@example.com

Claude 會：

1. 從訊息中擷取姓名、電話、email 三個欄位
2. 自動呼叫 `mcp__mcp4word__fill_template`
3. 以繁體中文回報輸出檔案的絕對路徑與填入內容供核對

回覆範例：

```
已產生 Word 檔案：
/Users/rexwang/workspace/mcp4word/output/Template for MCP Demo-Rex_Wang.docx

- 姓名：Rex Wang
- 電話：0912-345-678
- Email：rex@example.com
```

### 缺欄位時的行為

若訊息只給了一兩項資料，Claude 會用一則訊息把缺少的欄位**一次問完**，蒐集齊全後才呼叫 MCP，不會逐項追問也不會用空值送出。

### 指定其他範本

若 `templates/` 下有多個範本，可在訊息中指定檔名：

> 用 `Resume.docx` 產生：Rex Wang / 0912345678 / rex@example.com

Claude 會把 `template="Resume.docx"` 一併傳給 `fill_template`。

### 前置需求

此 skill 仰賴 `mcp4word` MCP 已註冊並連線成功（見上方〈在 Claude Code 中註冊〉章節）。可用 `claude mcp list` 確認，或在會話中輸入 `/mcp` 檢視。

---

## 直接以 Python 呼叫（不透過 MCP）

也可以把 `server.py` 當成一般模組使用：

```bash
uv run --script server.py  # 以 MCP stdio 模式啟動
```

或在 REPL 中直接呼叫：

```python
from server import fill_template, list_templates

print(list_templates())

path = fill_template(
    name="Rex Wang",
    mobile="0912-345-678",
    email="rex@example.com",
)
print("產生：", path)
```

---

## 新增自己的範本

1. 把 `.docx` 檔放到 `templates/` 目錄。
2. 在 Word 中於想要被取代的位置直接打上 `%name%`、`%mobile%`、`%email%`（建議一次選取整段重打，避免 Word 把佔位符拆成多個 run，雖然本工具已能處理多 run 的情況）。
3. 呼叫 `fill_template` 時用 `template` 參數指定你的檔名即可。

若需要支援更多佔位符，編輯 `server.py` 中 `fill_template` 內的 mapping 字典即可。

---

## 測試

專案附帶 `test_server.py`，同樣以 PEP 723 inline 相依宣告，可直接執行：

```bash
uv run --script test_server.py
```

涵蓋的測試項目：

1. `templates/` 目錄存在
2. `list_templates()` 能列出預設範本
3. `fill_template()` 預設行為：欄位被正確替換、無殘留 `%...%` 佔位符
4. `fill_template()` 自訂 `output_name`（含自動補 `.docx`）
5. `template` 不存在時會丟出 `FileNotFoundError`

### 最近一次執行結果

| # | 測試項目 | 結果 | 備註 |
|---|---|---|---|
| 1 | `test_templates_dir_exists` | ✅ PASS | - |
| 2 | `test_list_templates` | ✅ PASS | - |
| 3 | `test_fill_template_default` | ✅ PASS | - |
| 4 | `test_fill_template_custom_output_name` | ✅ PASS | - |
| 5 | `test_template_not_found` | ✅ PASS | - |

**總計：5/5 通過**

---

## 疑難排解

- **`/mcp` 看不到 mcp4word**：確認 `command` 與 `args` 路徑正確，並重新啟動 Claude Code。
- **`Template not found`**：檢查檔名是否完全相符（含空格、副檔名）。
- **替換沒有生效**：確認 Word 中的佔位符是純文字 `%name%`，沒有被欄位（Field）或註解包住。
- **首次執行較慢**：`uv` 正在下載相依套件並建立隔離環境，之後會走快取。
