# 課程：計算機結構 -- 學生作業與專案

欄位 | 內容
-----|--------
學期 | 115 學年上學期
教師 | [陳鍾誠](https://www.nqu.edu.tw/educsie/index.php?act=blog&code=list&ids=4)
學校 | [金門大學資訊工程系](https://www.nqu.edu.tw/educsie/index.php)
學生 | 楊宜勛
學號 | 53

## 本課程總結（Reflection and Summary）

### 我從這門課學到什麼
- 理解電腦不是一次做出來的，而是由多層抽象堆疊而成：高階語言、編譯器、虛擬機、組譯器、CPU/記憶體，再到底層邏輯閘。
- 學會用「介面/規約」思考系統：每一層只要遵守規格（如 VM 指令、Hack 指令集、晶片 I/O），就能獨立實作並正確串接。
- 體會軟體與硬體的對應關係：程式語法、函式呼叫、記憶體配置、I/O 操作，最終都會轉成機器碼與電路訊號。
- 建立由上而下與由下而上的除錯能力：能從高階程式追到 VM/ASM/二進位，也能從 gate 行為理解整台電腦的運作。

### 整條流程（Compiler => Gate）

#### 1. Jack Compiler（高階語言 → VM）
- 輸入：`*.jack`；輸出：`*.vm`
- 進行 tokenizing/parsing，建立符號表（class/subroutine scope），將類別、方法、運算式、控制流程（if/while）、陣列與物件呼叫轉成 stack-based VM 指令。

#### 2. VM Translator（VM → Assembly）
- 輸入：`*.vm`（單檔或目錄）；輸出：`*.asm`
- 將 VM 指令對映到 Hack 組語：
  - `push/pop` 對映到記憶體區段（local/argument/this/that/temp/pointer/static/constant）
  - 算術邏輯指令對映到 A/D 指令序列
  - `label/goto/if-goto` 對映到跳躍
  - `function/call/return` 實作堆疊框架、回傳位址與狀態還原
  - 目錄模式加入 bootstrap（初始化 `SP`，呼叫 `Sys.init`）

#### 3. Assembler（Assembly → Machine Code）
- 輸入：`*.asm`；輸出：`*.hack`
- 解析 A/C 指令，處理預定義符號、標籤與變數配置，產生 16-bit Hack 二進位機器碼。

#### 4. Computer / CPU（Machine Code → 硬體執行）
- CPU 執行取指、解碼、執行，透過 A/D 暫存器、ALU、PC 控制資料流與控制流。
- 以 RAM 存放程式與資料，並透過 memory-mapped I/O 存取 Screen 與 Keyboard。

#### 5. Chips / Gates（硬體邏輯基礎）
- 從 `Nand` 開始，逐步組出基本邏輯閘（Not/And/Or/Xor...）、運算/選擇元件（Mux/DMux/Adders/ALU）、時序元件（Bit/Register/RAM/PC）。
- 最終組成 CPU 與 Hack Computer，讓機器碼能在硬體上被執行。

### 一句話總結
這門課讓我看見「從一行 Jack 程式碼，到 Nand 邏輯閘」的完整路徑，真正理解電腦系統如何一層層被建構起來。
