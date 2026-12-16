# Nand2Tetris Jack OS（Project 12）說明

## 概觀
本目錄（`12/`）為 nand2tetris 第 12 章的 Jack 作業系統（OS）API/實作檔案。Jack OS 是一組以 Jack 語言撰寫的標準函式庫，提供程式執行時常見的基礎服務：記憶體管理、數學運算、字串處理、螢幕繪圖、文字輸出、鍵盤輸入與系統啟動/錯誤處理。

Hack 平台沒有硬體層的 OS 支援，因此這些功能由 Jack OS 在軟體層實現，並透過固定的記憶體映射（memory-mapped I/O）存取硬體。

## 記憶體映射與執行環境
- RAM：16K words（`0..16383`），供程式、堆疊、靜態變數與 heap 使用。
- Screen：`16384..24575`（8K words），每個 bit 對應一個像素（512 欄 × 256 列）。
- Keyboard：`24576`，儲存目前按鍵的掃描碼；未按鍵時為 `0`。

常見 heap 配置為 `2048..16383`（由 `Memory` 管理）。

## 模組設計與運作原理

### 1. `Sys.jack`（系統啟動與控制）
- `init()`：OS 進入點。負責依序初始化各模組（通常為 `Memory` → `Math` → `Screen` → `Output` → `Keyboard`），再呼叫 `Main.main()`；`Main.main()` 返回後呼叫 `halt()`。
- `halt()`：以無窮迴圈停止程式執行。
- `wait(duration)`：以忙碌迴圈（busy-wait）延遲約略的毫秒時間；實際延遲需依 Hack 模擬速度校準。
- `error(errorCode)`：顯示錯誤碼（如 `ERR<n>`）後停止執行，供 OS/程式除錯。

設計重點：`Sys.init` 定義了整個 OS 的啟動順序，確保後續模組使用到的基礎服務（尤其是 Memory/Math）已就緒。

### 2. `Memory.jack`（RAM 存取與 heap 管理）
- `peek(address)` / `poke(address, value)`：直接讀寫 RAM。實作上通常建立一個指向 RAM 0 的 `Array` 參照（`let ram = 0;`），再用 `ram[address]` 存取。
- `init()`：初始化 heap 與 free list（可用區塊鏈結串列）。
- `alloc(size)`：從 free list 找到足夠大的區塊（first-fit/best-fit 皆可），切割後回傳可用區塊的基底位址。
- `deAlloc(o)`：將物件區塊回收到 free list（可進一步做相鄰區塊合併以降低碎片）。

設計重點：
- 以 free list 管理可用記憶體區塊；每個區塊通常包含 header（如 size、next）。
- `alloc`/`deAlloc` 是 `Array.new`、`String.new`、物件建構等功能的基礎。

### 3. `Array.jack`（陣列物件）
- `new(size)`：呼叫 `Memory.alloc(size)` 配置連續空間並回傳基底位址。
- `dispose()`：呼叫 `Memory.deAlloc(this)` 釋放。

設計重點：Jack 陣列本質上是 heap 上的一段連續記憶體；`arr[i]` 由編譯器/VM 轉為位址計算後存取。

### 4. `Math.jack`（數學函式庫）
- `init()`：建立 `powersOfTwo`（2^0..2^15）供位元運算/乘除法使用。
- `multiply(x,y)`：以 shift-and-add（位元加總）演算法在 O(n) 完成，n 為位元數（16）。
- `divide(x,y)`：以長除法/遞迴倍增方式在 O(n) 完成，並處理正負號。
- `sqrt(x)`：以二分/逐位試探法求整數平方根。
- `abs/min/max`：基本比較與符號處理。

設計重點：Hack ALU 不提供乘除法指令，Jack 編譯器遇到 `*`、`/` 會轉呼叫 `Math.multiply` / `Math.divide`；因此 Math 是語言運算語意的核心支撐。

### 5. `String.jack`（字串物件）
- 內部以字元陣列保存內容，並維護 `length` 與 `maxLength`。
- `new/dispose`：配置/釋放字元緩衝區。
- `charAt/setCharAt/appendChar/eraseLastChar`：基本字元操作。
- `intValue()`：將字串解析為整數（處理正負號與連續數字）。
- `setInt(val)`：將整數轉為字串表示（可用遞迴先產生高位再 append）。
- `newLine/backSpace/doubleQuote`：回傳特殊字元碼。

設計重點：字串是可變長（受 maxLength 限制）的字元容器，供輸出與輸入模組使用。

### 6. `Screen.jack`（螢幕繪圖）
- `init()`：初始化繪圖狀態（目前顏色等）。
- `clearScreen()`：清空螢幕記憶體區段。
- `setColor(b)`：設定後續繪圖顏色（`true`=黑、`false`=白）。
- `drawPixel(x,y)`：對應到 `SCREEN + (y*32) + (x/16)` 的 word，對特定位元做 set/clear。
- `drawLine(x1,y1,x2,y2)`：處理水平/垂直/斜線（Bresenham/差分累積誤差）逐點繪製。
- `drawRectangle(x1,y1,x2,y2)`：以逐列水平線（word 對齊時可整 word 填充）提高效率。
- `drawCircle(x,y,r)`：以對稱水平線填充圓形。

設計重點：所有圖形最終都落到對 screen memory word 的位元操作；word 對齊的批次寫入可顯著減少操作次數。

### 7. `Output.jack`（文字輸出）
- `init()` / `initMap()` / `create()`：建立字元點陣表（11 列 × 8 欄字框，含間距）。
- `moveCursor(i,j)`：移動游標並清除該字格。
- `printChar(c)`：依字元 bitmap 將對應像素寫入螢幕記憶體，並前進游標。
- `printString(s)` / `printInt(i)`：逐字元輸出字串或數字。
- `println()` / `backSpace()`：換行與退格。

設計重點：文字顯示建立在 `Screen` 的像素/記憶體操作之上；游標位置對應到螢幕字格座標（23 列 × 64 欄）。

### 8. `Keyboard.jack`（鍵盤輸入）
- `keyPressed()`：讀取 `RAM[24576]`，回傳目前按鍵碼（無按鍵回 0）。
- `readChar()`：等待「按下→放開」完整事件，回傳字元並視需要 echo 到螢幕。
- `readLine(message)`：顯示提示字串，持續讀字元直到 newline；支援 backspace 編輯，回傳輸入字串。
- `readInt(message)`：讀取一行並轉成整數。

設計重點：鍵盤為 memory-mapped 裝置，輸入邏輯以輪詢（polling）方式實作；高階輸入 API（readLine/readInt）建立在 readChar 與 String 之上。

## 模組間依賴關係
- `Memory`：最底層基礎（幾乎所有物件配置都依賴它）。
- `Math`：提供乘除法等運算，被編譯器產生的程式與其他 OS 模組使用。
- `Screen`：依賴 Memory-mapped I/O；`Output` 依賴 `Screen`。
- `String`：依賴 `Memory`/`Array`；`Keyboard`/`Output`/`Sys.error` 會使用字串。
- `Sys`：統籌初始化並提供執行控制。

整體分層可視為：硬體記憶體映射 → Memory/Math → Screen/String → Output/Keyboard → Sys（啟動整合）。

## 執行流程（Boot）
1. VM/執行環境啟動後進入 `Sys.init()`。
2. `Sys.init()` 初始化 OS 各模組。
3. 呼叫 `Main.main()` 執行使用者程式。
4. `Main.main()` 結束後進入 `Sys.halt()` 停止系統。

## 本目錄檔案
- `Sys.jack`, `Memory.jack`, `Array.jack`, `Math.jack`, `String.jack`, `Screen.jack`, `Output.jack`, `Keyboard.jack`：OS 各模組。
- `*Test/`：對應模組的測試程式與測試腳本。
