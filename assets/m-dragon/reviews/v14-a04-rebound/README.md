# A04 回彈定位｜第 162–169 格已核對，延長試驗進行中

[接續狀態](../../../../RESUME.md) · [第 147、171、195 格交叉追蹤](../v14-a04-recovery/README.md) · [原始 99 格](../../v14/a04/results/extended.json)

2026-12-12。先重跑原設定及全程收回壓頭的對照。只在記憶體把現有節點的欄位保存為點屬性，三份已發布的模型保持不變。觀察接觸前位置、近點、回復狀態、最後餘量修正和分攤後位置。正常順播需要與原始 99 格逐欄相符。下列定位已完成。原路徑的 [99 格重播](results/normal.json)已與原結果逐欄比對相同。[壓頭全程收回對照](results/parked.json)99 格完成。已存 [1,100 筆逐點資料](results/points.csv)和[重算誤差](results/series.json)。方向候選測試持續核對。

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

## 第 162–169 格的定位

從第 149 格起，原先在 8053 的最大殘留轉到 4758。第 159–177 格，峰值都在 4758。該點的內皮最近點在第 160、163、170 格切換。第 162 到 163 格，接觸修正前的查詢位置只改變 0.000015 mm，實際落點跳動 1.36428 mm。第 162–169 格殘留由 0.32674 升到 0.68524 mm，主要來自累積接觸修正的方向改變。詳見[原始座標與分解方法](switch.py)與[量測結果](results/switch.json)。

![第 162、169 格相同切面，橫膈膜與內皮最近點](views/section.png)

導出的世界座標是單精度浮點數。兩個對應面編號 11359、99134 由幾何投影回推，沒有從 Blender 內部讀出選面索引。可直接確認最近點切換。兩面距離差小於取樣及座標轉換誤差，尚無依據指認 Blender 的內部選面規則。

## 第 195 格的微小差異

在[原場景](results/sensitivity_distributed.json)中，與接觸對照比較，A04 同一連通塊內多 2 對相交，不同塊間少 3 對。這 5 對面牽涉 15 個頂點。其中只有 25497 的 Y 和 64983、65034 的 X 不同，每個座標相差一個相鄰單精度浮點值，絕對值約 0.000007451 mm。只在記憶體將這三個座標改成另一組的值後，用相同演算法對完整網格複查，能重現所有 5 對變化。反向交換則使這 5 對差異消失。[敏感度檢查](sensitivity.py)沒有改變門檻、網格原檔或實驗結果。

方向試驗第 147 格全體最大殘留約 0.06411 mm，原先為 0.83366 mm。同塊自交卻從 16,980 對增加至 17,007 對。候選仍在檢查中。
