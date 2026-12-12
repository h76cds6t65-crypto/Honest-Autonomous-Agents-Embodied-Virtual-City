# A04 回彈定位｜量測中

[接續狀態](../../../../RESUME.md) · [第 147、171、195 格交叉追蹤](../v14-a04-recovery/README.md) · [原始 99 格](../../v14/a04/results/extended.json)

2026-12-12。先重跑原設定及全程收回壓頭的對照。只在記憶體把現有節點的欄位保存為點屬性，三份已發布的模型保持不變。觀察接觸前位置、近點、回復狀態、最後餘量修正和分攤後位置。正常順播需要與原始 99 格逐欄相符。完整的兩份輸出尚待核實。

## 中斷時重跑

使用[原試驗環境](../../v14/a04/README.md)。在本目錄執行，將輸出放到 Git 目錄以外，給壓放、對照和逐點暫存保留至少 3 GB 可用空間。缺格時從第 97 格重新執行對應指令。

```sh
export RUN=../../../../../a04-rebound
mkdir -p "$RUN"
c++ -std=c++17 -O3 -fPIC -shared ../../v14/tests/intersect.cpp -o "$RUN/check.so"
cc -O3 -fPIC -shared ../../v14/tests/cc.c -o "$RUN/components.so"
python3.13 capture.py ../../v14 "$RUN" normal
python3.13 capture.py ../../v14 "$RUN" parked
```

在 normal 與 parked 目錄檢查 replay.json、audit.json 及各個時點的 npz。保留原始第 147 格超過 0.1 mm 的 [21 個頂點編號](../../v14/a04/results/recovery.json)。先查第 159–177 格每格最大值的頂點編號，再獨立比對同一頂點是否回升，記錄接觸查詢與修正前後，而後檢查第 195 格的同塊自交。

## 第一次停止的原因

[首次執行至第 108 格](results/first_attempt.json)即被結果比對攔下。新程式用受壓後的內皮判斷壓頭是否進入原始內皮，`fixture_overlaps_original_skin` 因而為假。該格其他欄位與原量測一致。已修正為保留第 97 格的內皮並從頭重播，另將診斷欄位合併擷取。舊版固定壓頭模式不使用該判斷，保留獨立對照。
