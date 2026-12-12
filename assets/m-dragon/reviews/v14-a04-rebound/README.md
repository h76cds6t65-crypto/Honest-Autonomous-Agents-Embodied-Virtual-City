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

## 獨立的方向試驗

在試驗物件壓縮前記錄當格骨架位置。小幅位移時，用同一片內皮同時計算壓縮前與壓縮後的朝向。兩方向夾角小於 90 度時才混合，範圍沿用節點原有局部餘量 1.75 mm。沿用原有壓頭、距離、回復時間、第二次接觸修正與分攤方式。這是幾何候選，尚未正式採用。

第一次[候選建置](first_direction.py)在第 97 格未通過原程式的逐點相等斷言，當時存檔 SHA-256 為 `1bbb1bdc3113b83037c3a54f094037b741be0e82b58421d45a8daff4e9f2d236`。另存[第二次建置程式](build_direction.py)，讓位移嚴格等於零時繞過額外正規化。存檔雜湊為 `2e3bb19d01260be425e0f14433dd6b357d4acde793cba8acdb61682de9a96773`，重開後通過起始格的原始相等斷言。兩次試驗都不覆蓋原檔。仍在連續檢驗。

```sh
mkdir -p "$RUN/candidate"
cp -R ../../v14/base "$RUN/candidate/"
python3.13 build_direction.py ../../v14 "$RUN/candidate"
python3.13 ../../v14/a04/measure_fixture.py -- "$RUN/candidate/Pressure_A04.blend" "$RUN" "$RUN/candidate/extended.json" "$RUN/candidate/cache" --extend
```
