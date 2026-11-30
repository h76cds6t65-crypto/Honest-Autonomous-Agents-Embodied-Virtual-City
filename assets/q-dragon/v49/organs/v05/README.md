# Q 型龍娘 v49 器官模型 v05

六件既有樣板已精修，各有可獨立開啟的 Blender 檔。整套有 104 個編號，含原登記的 96 件與後來加入的 8 件淚器及耳咽管部件。每個編號在總裝中各有一個對應單體。[104 件索引](Components.md) · [六件獨立模型](models/) · [測試摘要](qa/release.json)

| 開啟內容 | 檔案 |
| --- | --- |
| 穿衣角色與全部器官 | [龍娘與 104 件器官](systems/GPT_Dragon_Q_v49_With_Organs_v05.blend) |
| 只看器官間的位置 | [104 件器官總裝](systems/Q_Organ_Systems_v05.blend) |
| 按系統檢視 | [10 個分系統與兩個總裝](systems/) |
| 比較正、背、左右側及四個斜角 | [12 頁八視角圖錄](views/Tissue_Multiview_v05.pdf) · [六件預覽](views/Tissue_Overview_v05.png) |

單體檔可直接用 Blender 開啟。總裝以相對路徑載入各版模型，請下載整個儲存庫並保留目錄結構。本次實測使用 Blender 5.2.3。單件內名稱以「05」開頭的集合可切換外層與內部組織。圖錄的局部剖視只用於顯示內部。

## 六件單體與首測

| 編號 | 部件與結構 | 工程測試 |
| --- | --- | --- |
| B10 | 組織微血管床。一個連通的中空血管壁含兩條匯流幹、七條交換支路及入口肌環。 | 七條支路皆通。用中心線長及設計半徑計算流阻，封閉中央支路後，該路流量為零，總流量保留 86.45%。 |
| G09 | 汗腺。深部盲端沿盤曲分泌部接上導管，再通到定位於皮膚的汗孔。 | 實測路徑 13.62 mm。無分泌、較低濕度與較高濕度三案分別核對水、鈉、氯與蒸發熱。 |
| H03 | 淋巴結。包膜帶有門部凹陷，三條輸入管、淋巴竇、濾泡、生發中心和髓索通向一條輸出管。 | 三條輸入管及輸出管穿過相應開口，路徑沒有切穿包膜。輸入 8 單位示蹤量後，流出約 6.224、留存約 1.755、在途約 0.021。 |
| H05 | 紅骨髓。左大腿骨髓樣本含相連的小梁、血管竇、造血組織與脂肪單元。 | 同時具備刺激和資源時，第五個模型時間步開始釋出細胞當量。逐步核對儲備、成熟隊列與輸出。 |
| H07 | 肌束與肌腱。兩端肌腱連接肌腹，肌外膜包住七個肌束，每束內有五條代表性纖維。 | 高峰時第一束膜的軸向長度縮短 8.93%，壁體積相對變化約 0.018%，肌腱兩端的軸向位移為零。另用指定外力核對作功及能量支出。 |
| H08 | 肋間肌。雙側外層、內層與最內層的圖譜肌面，配合 204 束代表性肌纖維。每側的外層與內層涵蓋十一個肋間隙，最內層纖維取每側第三至第九肋間隙。 | 三種姿勢各取三個時間格，逐一量測 408 個端點到對應肋骨表面的距離。最大值約 0.000034 mm。 |

## 角色試裝與整套複驗

站姿、坐姿與屈膝 120° 均以實際角色皮膚、肋骨和已連結的器官量測。汗孔追蹤皮膚同一個三角形，孔心到定位點誤差皆低於 0.001 mm。汗孔邊緣與皮膚有預期接觸，最遠接觸點距孔心約 0.112 mm。其餘五件在這三個姿勢皆未檢出穿過角色皮膚的三角面。坐姿以局部形變修正了左右肋間內肌前方的穿出。深屈膝時，另外用五個方向的有向射線檢查肢體內外，以免相鄰的腿部皮面使單一法向判斷失準。[三姿勢、肋骨端點與皮膚接觸量測](qa/tissue_fit.json)

六件共有 290 個工作網格，檢查自交、重複面、非流形邊、繞序衝突、游離頂點、零面積面和開邊。中空管路由唇緣連接內外壁。肌束與肋間肌的致動網格另逐格重測第 1 至 25 格。完整 104 件均重開驗網格，原登記 96 件的 192 個既有功能測試亦重新運算。12 個裝配檔逐一重開，核對每個部件的檔案路徑。[逐檔網格數據](qa/inventory.json) · [12 個裝配](qa/systems.json) · [肌束動態重測](qa/repeat_H07.json) · [肋間肌動態重測](qa/repeat_H08.json)

胃食道接口、氣道分叉、心肺相鄰面、淚器接合處，以及子宮前壁、後壁、宮底和通道已在本版總裝重測。龍娘身體、頭及雙眼與原 v49 器官總裝逐點及逐面索引比對，原存姿、站姿、坐姿及深屈膝下的最大頂點偏差均為 0 mm。[既有接口與包覆檢查](qa/posed_interfaces.json) · [角色外形逐點量測](qa/body_readback.json)

## 已跑過的功能範圍

左右淚膜測試使用各自角膜前表面的三角網格、三個分泌出口及兩個淚點，對照眨眼、無眨眼、堵塞引流及無供液。膜上存量、蒸發與引流逐步對帳。中耳測試讀取已存模型在窄管與吞嚥時的截面積，比較正負初始壓差在開放和阻塞時的變化。胸廓離線試驗對 24 根肋骨施加指定的小角度轉動，並計算 204 束纖維的端點伸縮。此設定下肋骨外包絡體積增加約 18.71 mL。肺潮氣量仍需由氣流、壓力和肺順應性共同驗證。[首測](qa/coupling_first.json) · [獨立重測](qa/coupling_repeat.json)

這些結果適用於 Q 型模型的幾何與指定的工程測試條件。微血管阻力、淚膜輸運、順應性、成熟時間與耗能參數仍待生理校準。全身各區域的樣板實例化與世界模擬器的即時聯動仍是後續工作。

## 資料來源與授權

BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. 肋間外肌沿用 v04 的 FJ1451 和 FJ1451M。肋間內肌取自 FJ1455 和 FJ1455M，最內層取自 FJ1454 和 FJ1454M。本版依 Q 型座標轉換、重建表面及修正內層坐姿。角色與既有器官依原版保留署名。[官方授權](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html) · [圖譜下載](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html) · [既有資產署名](../v01/ATTRIBUTION.md) · [原試裝模型來源紀錄](../v04/Sources.md)

建模參考 OpenStax 的血管、皮膚附件、淋巴組織、造血、骨骼肌及胸壁章節。淚膜與中耳參考 NEI 與 NCBI Bookshelf 的說明。[血管](https://openstax.org/books/anatomy-and-physiology-2e/pages/20-1-structure-and-function-of-blood-vessels) · [汗腺](https://openstax.org/books/anatomy-and-physiology-2e/pages/5-2-accessory-structures-of-the-skin) · [淋巴結](https://openstax.org/books/anatomy-and-physiology-2e/pages/21-1-anatomy-of-the-lymphatic-and-immune-systems) · [造血](https://openstax.org/books/anatomy-and-physiology-2e/pages/18-2-production-of-the-formed-elements) · [骨骼肌](https://openstax.org/books/anatomy-and-physiology-2e/pages/10-2-skeletal-muscle) · [胸壁](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax) · [淚膜](https://www.nei.nih.gov/eye-health-information/healthy-vision/how-eyes-work/how-tears-work) · [中耳](https://www.ncbi.nlm.nih.gov/sites/books/NBK482338/)

## 重建

從本目錄執行。環境需有 Blender 5.2.3、Python、NumPy、SciPy、VTK、Pillow、ReportLab、C 編譯器與 Noto Sans CJK。設定 4.0 圖譜封存檔位置，其 SHA-256 為 `40665852c49f218326590e204db91064a1ecfc3c6f8cbd7bbbcaac62c7cd409e`。

```bash
set -e
B=blender
ATLAS=/path/to/isa_BP3D_4.0_obj_99.zip
STAGE=$(mktemp -d)
"$B" -b --python-exit-code 1 -P src/landmarks.py -- "$STAGE"
python3 src/tissues.py atlas "$ATLAS" "$STAGE/thoracic.npz"
for id in B10 G09 H03 H05 H07 H08; do
    python3 src/tissues.py "$id" "$STAGE"
    "$B" -b --python-exit-code 1 -P src/unit.py -- build "$id" "$STAGE"
done
"$B" -b --python-exit-code 1 -P src/system.py -- assemble
for id in B10 G09 H03 H05 H07 H08; do
    "$B" -b --python-exit-code 1 -P src/unit.py -- repeat "$id" "$STAGE"
done
"$B" -b --python-exit-code 1 -P src/system.py -- inventory
"$B" -b --python-exit-code 1 -P src/fit.py
"$B" -b --python-exit-code 1 -P src/system.py -- oldfits
for pass in first repeat; do
    "$B" -b --python-exit-code 1 -P src/coupling.py -- gather "$STAGE"
    python3 src/coupling.py "$pass" "$STAGE"
done
python3 src/atlas.py "$STAGE"
python3 src/release.py
```
