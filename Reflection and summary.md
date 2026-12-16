# 本課程總結（Reflection and Summary）

## 我從這門課學到什麼
- 理解電腦不是「一次做出來」的，而是由多層抽象堆疊而成：高階語言、編譯器、虛擬機、組譯器、CPU/記憶體、再到底層邏輯閘。
- 學會用「介面/規約」思考系統：每一層只要遵守規格（如 VM 指令、Hack 指令集、晶片 I/O），就能獨立實作並正確串接。
- 體會軟體與硬體的對應關係：程式語法、函式呼叫、記憶體配置、I/O 操作，最終都會轉成機器碼與電路訊號。
- 建立由上而下與由下而上的除錯能力：能從高階程式追到 VM/ASM/二進位，也能從 gate 行為理解整台電腦的運作。

## 整條流程（Compiler => Gate）

### 1. Jack Compiler（高階語言 → VM）
- 輸入：`*.jack`
- 輸出：`*.vm`
- 工作：進行 tokenizing / parsing，建立符號表（class/subroutine scope），將類別、方法、運算式、控制流程（if/while）、陣列與物件呼叫轉成 stack-based VM 指令。

### 2. VM Translator（VM → Assembly）
- 輸入：`*.vm`（單檔或整個目錄）
- 輸出：`*.asm`
- 工作：把 VM 抽象機對映到 Hack 組語：
  - `push/pop` 對映到記憶體區段（local/argument/this/that/temp/pointer/static/constant）
  - 算術邏輯指令對映到 A/D 指令序列
  - `label/goto/if-goto` 對映到跳躍
  - `function/call/return` 實作堆疊框架（stack frame）、回傳位址與狀態還原
  - 目錄模式下加入 bootstrap（初始化 SP，呼叫 `Sys.init`）

### 3. Assembler（Assembly → Machine Code）
- 輸入：`*.asm`
- 輸出：`*.hack`
- 工作：解析 A-instruction / C-instruction，處理預定義符號、標籤（label）與變數配置，將組語轉成 16-bit 二進位機器碼。

### 4. Computer / CPU（Machine Code → 硬體執行）
- 輸入：Hack machine code
- 工作：
  - CPU 進行取指（fetch）、解碼（decode）、執行（execute）
  - 使用 A/D 暫存器、ALU、PC 控制資料流與控制流
  - 透過 RAM 執行程式與資料存取
  - 透過 memory-mapped I/O 存取 Screen 與 Keyboard

### 5. Chips / Gates（硬體邏輯基礎）
- 由最基本的 `Nand` 開始，逐步組出：
  - 基本邏輯閘（Not/And/Or/Xor...）
  - 選擇與運算元件（Mux/DMux/Adders/ALU）
  - 時序元件（Bit/Register/RAM/PC）
- 最終組成 CPU 與 Hack Computer，讓上層機器碼能真正被執行。

## 補充：Jack OS 的角色（軟體與硬體之間）
- Jack OS（如 `Sys/Memory/Array/Math/String/Screen/Output/Keyboard`）提供程式執行所需的基礎服務。
- 它讓高階 Jack 程式不必直接處理底層記憶體映射與硬體細節，形成完整的系統分層。

## 一句話總結
這門課讓我看見「從一行 Jack 程式碼，到 Nand 邏輯閘」的完整路徑，真正理解電腦系統是如何一層層被建構起來的。
