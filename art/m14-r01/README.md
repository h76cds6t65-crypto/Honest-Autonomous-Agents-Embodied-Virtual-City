# 自成之境 M14｜月光試作 R01、R01b、R01c

## 2026-12-22　R01c 睫毛轉動與交叉檢查

沿用 R01b 的 A 臉型和 132 格無聲試演。依材質重分上、下睫毛，改正四束眼角睫毛的軌跡。上睫毛以每束根部的三角環為軸心，閉眼時用兩個形態鍵沿圓弧轉動。沒有更動頭部、身體、衣服或骨架。影片預覽仍對應 R01b。

同一角度的 Cycles 抽格顯示，第 16 格原有的黑色束狀堆疊減輕，眼角仍有尖翹，半閉眼時部分睫毛埋進眼瞼。19 個有眨眼動作的影格，睫毛自交對數全部降低。第 16 格由 3,687 降至 1,042，睫毛對皮膚由 889 降至 216，末端兩段對皮膚由 75 降至 0。整段有 15 格睫毛對皮膚變多，6 格末端變多，例如第 15 格末端由 0 增到 26。第 14 格總數由 456 增到 656。第 16、17 格與左眼球的交叉各從 18 對減為 16 對，仍需修正根部。R01c 的 132 格都未查出同一束內的嚴格交叉，不同束仍會相交。

上述結果限 A 臉型的固定三角控制網格，不代表細分表面有安全間距。髮根固定點可能與皮膚相交，需分區判斷。仍未通過藝術驗收。下次先處理第 14、15、19 格的瞼緣與末端，維持同角度重測。月光書房接觸工作優先，詳見 main 的接續頁。

前版更正。第 107～109 格的 2.785、2.802、2.808 倍指手臂皮膚局部邊長相對中立姿勢的最大比值。泡袖荷葉邊以貼合前同一四邊面邊線為基準，依序約 1.035、1.108、1.164 倍。固定三角面形變超標數依序為 18、29、38。兩種分母和物件皆不同。

[19 格眨眼數據](blink.json) · [回到主線](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main)

## R01 與 R01b 歷史紀錄

2026-12-22　**原始工程不變。頭部試作可重開，外觀、動作與具身整合仍待驗收。**

[量測摘要](stage.json) · [頭部與表情的重開結果](reopen.json) · [原始 v14 套件](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/5894b612da898a1084aee7c3230f44c2f20bdae8) · [既有右袖實驗](../../validation/20261221-arm.md)

## 這輪變更

重新核對 250 個來源項目和 A04 的 12 項恢復測試。從 v14 外觀物件建立獨立棚拍副本，30 根骨骼保持靜止姿態。保留原工程，棚拍副本去除器官、布林、碰撞和動態節點相依，限制細分。以同一鏡頭、姿勢和棚燈比較基底與兩個頭部方案，檢查正面、左右 45°、左右側面及俯仰。R01b 再收攏側髮、補後髮和背光，另有 24 fps、132 格、10 條曲線、55 個關鍵格的無聲表情試演。

A 的眼尾和臉頰較柔和，暫作構圖預設。B 的下顎較窄，保留作對照。可在場景自訂屬性 M14 Look 切換 0 與 1。兩案最大控制點距離 3.8774 mm。原 Body 控制網格高度跨度 1.80149 m，未重新縮放。測試保護 Z 不高於 1.589 m 的 53,529 點，在兩個臉型和所測表情均未量到位移。這個局部檢查不涵蓋器官、內皮、服裝、動態感測或骨架受力。

## 判讀與未解問題

| 控制網格 | 頭部自交面對 | 相對基底新增 | 相對基底移除 |
|---|---:|---:|---:|
| 基底 | 1,334 | — | — |
| A | 1,338 | 25 | 21 |
| B | 1,331 | 17 | 20 |
| A 完全閉眼 | 1,468 | 178 | 44 |

以固定基底三角面和無序面對比較，僅統計交點高於 1.589 m 的嚴格穿越。測過 13 個閉合幅度，R01b 暫用 0.925，A 單通道自交降至 1,334。相同總數仍有面對替換。眼角睫毛堆疊、瞼緣與角膜接觸、仰視下顎及後髮分界未解。新髮與角飾需接綁定。下一步先分離眼裂內外圈，檢查睫毛根部、淚阜與角膜間隙，再評估臉型。視線為前側形態鍵試驗，嘴型沒有音素同步。

月光書房沿用 v0.6。隔離右袖候選的 90、131、160、107、108、109 格各 44 項交叉計數均重現，沒有擴大樣本。第 90 格蝴蝶結與泡袖從 71 對升至 84 對，身體對泡袖仍有 100 對。131 與 160 格泡袖自交分別增加 3 和 2 對。107–109 格的 archived_max_ratio 是局部皮膚邊長比。48 組局部試驗中，8 組通過計數篩選但有 411–964 個三角形翻面，全數不採用。先分區處理第 90 格上方身體接觸與下緣蝴蝶結。維持 23/147 格全項覆蓋，其餘 124 格、46 組歷史簽章差異與 v0.7 缺件仍待處理。

## 重新檢查

在本倉庫根目錄執行以下命令。摘要測試只查紀錄一致性。

```sh
python3 -B tools/check_license.py
python3 -B art/m14-r01/verify_report.py
```

下列命令另需有權使用的 Blender 檔、固定提交的完整 v14 套件、Blender 5.2.3 LTS 及 C++17。從空白輸出目錄開始，將 BASE 設為套件根目錄，S 設為本目錄。用第一組重建基準棚拍，第二組重測受管候選。

```sh
(cd "$BASE" && sha256sum --strict --quiet -c SHA256SUMS.txt)
mkdir -p rend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/extract.py" -- "$BASE/Dragon_M_v14.blend" dress.blend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 dress.blend -P "$S/lean.py" -- raw.blend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 raw.blend -P "$S/baseline.py"
c++ -O3 -fPIC -std=c++17 -shared "$BASE/tests/intersect.cpp" -o check.so
blender -b --factory-startup --disable-autoexec --python-exit-code 1 M14_Moonlight_R01.blend -P "$S/check.py" -- "$BASE/tests" check.so local.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 M14_Moonlight_R01b.blend -P "$S/verify_take.py" -- animation.json
```

review.py 的參數為輸出目錄和 faces、body、surface 或 poses，分次從 R01 重開。輸出目錄應保持空白以免誤用舊圖。surface 只顯示頭頸白模與三角線，poses 隱藏部分髮束以看清眉眼。verify_take.py 可再傳渲染目錄。mesh_take.py 和 player.cpp 供快速三維檢視，以原控制網格、曲線與頂點色作深度測試，省略折射、透明角膜、細分及間接光。

[授權範圍](../../RIGHTS.md) · [MITNC-1.0](../../LICENSE) · [來源與修改署名](../../assets/m-dragon/v14/credits/ATTRIBUTION.md)。角色檔、造型腳本及圖像由持有人另管，第三方原件各依原授權。未使用外部角色圖片當成貼圖或模型結果。主線與 P-02 均維持，未進行部署或清理。
