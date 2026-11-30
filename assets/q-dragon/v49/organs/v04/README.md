# Q 型龍娘 v49 的器官模型 v04

本版共有 104 件獨立器官與功能部件，含原登記的 96 件與新增的 8 件。有 32 件使用本版的 Blender 檔，其餘 72 件由原本的公開路徑載入。[104 件模型索引](Components.md) · [本版驗收數字](qa/release.json)

| 要看的內容 | 開啟檔案 |
| --- | --- |
| 器官在龍娘體內的位置與坐姿連動 | [穿衣角色與 104 件器官](systems/GPT_Dragon_Q_v49_With_Organs_v04.blend) |
| 單獨查看體內結構 | [104 件器官總裝](systems/Q_Organ_Systems_v04.blend) |
| 各系統及器官單件 | [10 個分系統與兩種總裝](systems/) · [104 件索引](Components.md) |
| 同一部件的正背面、左右側面、四個斜角 | [36 頁八視角圖錄](views/Organ_Multiview_v04.pdf) · [裝配預覽](views/Organ_Overview_v04.png) |

單件檔可獨立開啟。裝配以相對路徑連回各版單件與角色資料，請下載整個儲存庫，維持原資料夾排列。Blender 5.2.3 的時間軸第 1 至 25 格是本次重測範圍。

## 這一輪修了哪些件

| 工作 | 編號 | 已交付內容 |
| --- | --- | --- |
| 原先的 14 件網格修復 | A01–A04、A06–A07、B07、F01、G01、G07–G08、H06、H08–H09 | 修了 41 個子網格，保留原資料來源、物件角色與時間軸。左右肺在吸氣形變中也做了修正。 |
| 原先的 15 件試裝項目 | A02–A07、A09–A10、D10、R01–R06 | 左右肺和橫膈膜沿用已修的公開原生版。其餘 12 件另建或更新氣道、胸膜、胃壁及生殖器官幾何。 |
| 新增感官部件 | G12–G19 | 左右淚腺及其小導管、左右淚囊與淚小管、左右鼻淚管、左右耳咽管。每件有獨立 Blender 檔、裝配定位與檢查紀錄。 |

兩張舊清單共有 A02、A03、A04、A06、A07 五個相同編號，共涉及 24 件原有部件。另有 8 件是這次在原清單外新增的。

## 裝配與量測

- 胃有中空胃壁、賁門與幽門通路，另有通往十二指腸的中空管套。坐下時，胃入口隨食道末端移動，幽門端保有腹部的定位。以穿衣場景的實際骨架在站姿、坐姿與屈膝各跑 25 格，測量兩端偏差及管壁穿越。[姿勢、距離與測試路徑](qa/posed_interfaces.json)
- 子宮有連續的前壁、後壁與宮底。內腔有左右子宮管口和子宮頸管口。剖面資料收在隱藏參考層，可從場景打開原有參考物件。實際外壁另從內腔向三個方向量厚度。[壁厚與骨盆接口](qa/posed_interfaces.json)
- 淚腺的小導管各自開向眼表；淚小管與淚囊經分支匯合，下接鼻淚管。耳咽管帶有可單獨調整的吞嚥擴張形變。這些測試量管腔截面、接口與眼球及頭部的幾何關係。眼表淚膜流動、中耳壓力平衡及實際分泌量仍待模擬。[幾何量測](qa/posed_interfaces.json)
- 原 96 件以兩組登記的工程條件逐件重跑，另對當前 104 件所有網格重查自交、重複面、超過兩面共邊、繞序、退化面及孤立頂點。邊界另列，可用來追查原本有開口的薄膜和參考曲面。測試有 10 組分系統檔、兩種總裝檔的相對依賴路徑重開。[逐件重測](qa/inventory.json) · [裝配重測](qa/systems.json)
- 頭部皮膚功能層修折疊時，原表面到修後表面的抽樣距離，第 95 百分位為 1.434 mm，最大 3.523 mm。角色外觀另行驗證，和 v49 發行基準逐點比對原存姿勢、站、坐、屈膝的身體、頭及雙眼。[皮膚修形紀錄](qa/repair_G08.json) · [角色外觀逐點複驗](qa/body_readback.json)

組織微血管床 B10、汗腺單元 G09、淋巴結 H03、紅骨髓 H05、肌束與肌腱 H07、肋間肌 H08 都有單件，目前仍按原規格列為樣板。進一步細分其內部結構及驗證功能，屬於後續工作。原 96 件中的部分龍族器官也沿用原規格的候選狀態。

## 來源及可公開的版本

本版的 15 個對應檔使用已註明來源的公開素材與本專案獨立建構的網格。下載的 15 份試裝原檔均保留在原試裝包中。胃、橫膈膜、肺氣管和生殖系統使用的市集來源有獨立散布限制，或缺少足以核實可公開散布該份原檔的授權。[素材與版本說明](Sources.md)

## 重跑

在本版目錄中執行。建置使用 Blender 5.2.3，外部 Python 使用 NumPy、SciPy、VTK、zstandard、Pillow 與 ReportLab。八視角圖錄使用倉庫內附的 C 光柵器和 Noto Sans CJK 字型。

```sh
blender -b --python-exit-code 1 -P src/native_inputs.py -- ./native
python3 src/design_parts.py ./native ./designed
blender -b --python-exit-code 1 -P src/repair_batch.py -- build
blender -b --python-exit-code 1 -P src/fittings.py -- build ./designed
blender -b --python-exit-code 1 -P src/repair_batch.py -- repeat
blender -b --python-exit-code 1 -P src/fittings.py -- repeat ./designed
blender -b --python-exit-code 1 -P src/assembly.py
blender -b --python-exit-code 1 -P src/pose_checks.py
blender -b --python-exit-code 1 -P src/body.py
blender -b --python-exit-code 1 -P src/inventory.py -- ./render_cache
python3 src/views.py ./render_cache
```
