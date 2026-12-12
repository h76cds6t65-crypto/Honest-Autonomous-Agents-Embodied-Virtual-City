# A04 回彈定位｜第 162–169 格回升與獨立方向試驗

[接續狀態](../../../../RESUME.md) · [第 147、171、195 格交叉追蹤](../v14-a04-recovery/README.md) · [原始 99 格](../../v14/a04/results/extended.json)

2026-12-12。先重跑原設定及全程收回壓頭的對照。只在記憶體把現有節點的欄位保存為點屬性，三份已發布的模型保持不變。觀察接觸前位置、近點、回復狀態、最後餘量修正和分攤後位置。原路徑的 [99 格重播](results/normal.json)已與原結果逐欄比對相同。[壓頭全程收回對照](results/parked.json)99 格完成。已存 [1,100 筆逐點資料](results/points.csv)和[重算誤差](results/series.json)。[方向候選](../../v14/Pressure_A04_direction.blend)減輕了中段殘留，但在部分影格增加自交，沒有取代原總裝。

## 中斷時重跑

使用[原試驗環境](../../v14/a04/README.md)。在本目錄執行，將輸出放到 Git 目錄以外，給壓放、對照和逐點暫存保留至少 3 GB 可用空間。缺格時從第 97 格重新執行對應指令。

```sh
export RUN=$(mktemp -d)
c++ -std=c++17 -O3 -fPIC -shared ../../v14/tests/intersect.cpp -o "$RUN/check.so"
cc -O3 -fPIC -shared ../../v14/tests/cc.c -o "$RUN/components.so"
python3.13 capture.py ../../v14 "$RUN" normal
python3.13 capture.py ../../v14 "$RUN" parked
python3.13 series.py ../../v14 "$RUN" "$RUN/results"
python3.13 switch.py "$RUN" "$RUN/results"
python3 plates.py "$RUN" "$RUN/views"
```

在 normal 與 parked 目錄檢查 replay.json、audit.json 及各個時點的 npz。保留原始第 147 格超過 0.1 mm 的 [21 個頂點編號](../../v14/a04/results/recovery.json)。先查第 159–177 格每格最大值的頂點編號，再獨立比對同一頂點是否回升，記錄接觸查詢與修正前後，而後檢查第 195 格的同塊自交。

## 第一次停止的原因

[首次執行至第 108 格](results/first_attempt.json)即被結果比對攔下。新程式用受壓後的內皮判斷壓頭是否進入原始內皮，`fixture_overlaps_original_skin` 因而為假。該格其他欄位與原量測一致。已修正為保留第 97 格的內皮並從頭重播，另將診斷欄位合併擷取。舊版固定壓頭模式不使用該判斷，保留獨立對照。

## 獨立的方向試驗

在試驗物件壓縮前記錄當格骨架位置。小幅位移時，用同一片內皮同時計算壓縮前與壓縮後的朝向。兩方向夾角小於 90 度時才混合，範圍沿用節點原有局部餘量 1.75 mm。沿用原有壓頭、距離、回復時間、第二次接觸修正與分攤方式。這是幾何候選，尚未正式採用。

第一次[候選建置](first_direction.py)在第 97 格未通過原程式的逐點相等斷言，當時存檔 SHA-256 為 `1bbb1bdc3113b83037c3a54f094037b741be0e82b58421d45a8daff4e9f2d236`。另存[第二次建置程式](build_direction.py)，讓位移嚴格等於零時繞過額外正規化。存檔雜湊為 `2e3bb19d01260be425e0f14433dd6b357d4acde793cba8acdb61682de9a96773`，重開後通過起始格的原始相等斷言。兩次試驗都不覆蓋原檔。第二版另以 `Pressure_A04_direction.blend` 收入下載包。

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


[方向候選的同一檢查](results/sensitivity_direction.json)在第 195 格比純接觸多 4 對同塊自交。差異牽涉的頂點中有 41407、41755 的座標不同。只交換 41755 就能重現這 4 對變化。末位敏感的結論只適用於這次比對發生變化的三角面配對，不能解釋或排除其餘上萬對自交。

## 兩次順播與對照

工作環境中斷後從 GitHub 取回同一輸入，沒有從第 162 格跳播。原場景及方向候選各從第 97 格連續重跑至第 195 格。原場景的 99 筆結果與已發布的原始 JSON 相同。用 [recover.py](recover.py) 另核對 8 個取樣時點的兩組頂點陣列，16 份 SHA-256 都與[中斷前紀錄](results/normal_audit.json)相同。[compare.py](compare.py) 驗證兩場景的控制組和其餘非試驗欄位在 99 格逐欄一致，並對各取樣格逐一核對內皮、控制組幾何、拓撲與相交面數。

| 影格 | 原分攤最大位移 mm | 方向候選最大位移 mm | 原分攤同塊自交 | 方向候選同塊自交 |
| ---: | ---: | ---: | ---: | ---: |
| 97 | 0.000000 | 0.000000 | 17023 | 17023 |
| 108 | 26.545150 | 26.545150 | 11944 | 11929 |
| 114 | 26.533499 | 26.533499 | 13184 | 13176 |
| 119 | 26.531249 | 26.531249 | 13441 | 13439 |
| 120 | 20.417976 | 20.417976 | 13368 | 13375 |
| 147 | 0.833662 | 0.064111 | 16980 | 17007 |
| 162 | 0.326743 | 0.057312 | 未掃描 | 未掃描 |
| 169 | 0.685240 | 0.057282 | 未掃描 | 未掃描 |
| 171 | 0.420108 | 0.057280 | 17020 | 17023 |
| 195 | 0.043933 | 0.043933 | 17025 | 17027 |

[方向候選逐格輸出](results/direction.json) · [三組交叉、殘留、頂點與時序比較](results/compare.json)

兩組的位移均相對第 97 格各頂點原位。第 108–119 格持壓，壓頭前端的世界座標 Y 約為 36 mm，第 120 格開始放開。原試驗內皮從第 121 格、壓頭從第 147 格起，取樣雜湊與初始一致。壓頭全程收回時最大位移約 0.000122 mm。原試驗與候選的共同退讓組在 99 個整格均未測得穿越內皮或整個連通塊在外，純接觸組在第 105 至 119 格共 15 格有穿越。

第 147 格的最大殘留減少約 92.31%，超過 0.1 mm 的點從 21 個降至 0 個，同塊自交卻多了 27 對。第 162–169 格原組上升 0.358497 mm，沿固定端點分解，累積回復項貢獻約 0.325095 mm，末次修正約 0.033428 mm，其餘分項及捨入見[分解表](results/switch.json)。候選同期淨變化約 −0.000030 mm。兩組最終最大殘留相同。原分攤與方向候選最後一次超過 0.1 mm 分別在第 176 與 143 格，這僅說明中段有改善，仍需查自交，不能推出力、壓力或材料已得到驗證。

### 固定鄰件

[對 103 件鄰件的 8 格篩檢](results/neighbors.json)把鄰件固定在第 97 格，逐件核對網格雜湊。三組均與 B01、B11、D09、F03、H01、H04、H06、H07、H08 存在交叉。原分攤和方向候選在這 824 次同位置篩檢中，交叉總數及相對純接觸新增、消失的三角面配對數都相同。第 147 格 H08 兩組均為 12,153 對，較純接觸新增 9 對、消失 7 對。F03 均為 8,376 對，新增和消失各 2 對。這些數量相同尚不能保證每對三角面都一樣，亦未模擬相鄰器官的受力與雙向退讓。[計算程式](neighbors.py)保留固定鄰件的範圍與對照。

## 已存檔模型的重跑方法

若只補驗比較，不需要重新建置存檔。在本目錄另設空白工作目錄，用下列方式重跑。程式沿用原檔名讀入試驗，僅把副本放在工作目錄，無須變動下載包或原有逐點資料。每個時序完成後先檢查第 195 格，資料缺格時重跑該時序。以下命令對應這次中斷後採用的方式。

```sh
RUN=$(mktemp -d)
mkdir -p "$RUN/normal" "$RUN/candidate" "$RUN/results"
c++ -std=c++17 -O3 -fPIC -shared ../../v14/tests/intersect.cpp -o "$RUN/check.so"
cc -O3 -fPIC -shared ../../v14/tests/cc.c -o "$RUN/components.so"
cp -R ../../v14/base "$RUN/candidate/"
cp ../../v14/Pressure_A04_direction.blend "$RUN/candidate/Pressure_A04.blend"
python3.13 ../../v14/a04/measure_fixture.py -- ../../v14/Pressure_A04.blend "$RUN" "$RUN/normal/replay.json" "$RUN/normal/cache" --extend
python3.13 ../../v14/a04/measure_fixture.py -- "$RUN/candidate/Pressure_A04.blend" "$RUN" "$RUN/candidate/extended.json" "$RUN/candidate/cache" --extend
python3.13 recover.py "$RUN"
python3.13 compare.py ../../v14 "$RUN" "$RUN/results"
python3.13 sensitivity.py ../../v14 "$RUN" "$RUN/results" distributed
python3.13 sensitivity.py ../../v14 "$RUN" "$RUN/results" direction
python3.13 neighbors.py ../../v14 "$RUN" "$RUN/results"
```
