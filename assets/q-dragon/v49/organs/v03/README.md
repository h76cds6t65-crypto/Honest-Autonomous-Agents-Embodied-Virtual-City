# Q 型龍娘 v49 器官模型 v03

[開啟 96 件獨立模型清單](Components.md) · [器官總裝](systems/Q_Organ_Systems_v03.blend) · [穿衣角色與器官](systems/GPT_Dragon_Q_v49_With_Organs_v03.blend) · [八視角圖錄](Q_Dragon_v49_Organ_Multiview.pdf)

這是「自成之境」Q 型龍娘的原生器官裝配，可用 Blender 5.2.3 開啟。下載儲存庫並保留資料夾結構後，開啟 `systems` 中的檔案。總裝透過相對路徑載入 96 件單件。v03 有八件新版本，其餘 88 件沿用清單所列的檔案。[原始授權與素材署名](../v01/ATTRIBUTION.md) · [前一版幾何修訂](../v02/)

## 接口與部件

左右腎增修腎盂出口，空腸、迴腸和結腸增加連續的工作內腔，膽囊頸及肝外膽道調整匯流幾何。十二指腸的外壁和內腔一起局部修形，保留幽門套管所接的一端。同時將肝總管末段延入膽總管的起段。站立、坐下與屈膝 120° 都再測了一次。[八件改版單件](models/) · [十二指腸與空腸五視角及接口切片](Q49_Bowel_Junction_Views.png)

| 姿勢 | 修形前空腸起始段共有量 | 修形後共有量 | 共通區取樣內切半徑 |
| --- | ---: | ---: | ---: |
| 站立 | 0.00 mm³ | 17.89 mm³ | 1.03 mm |
| 坐姿 | 0.00 mm³ | 15.32 mm³ | 1.06 mm |
| 屈膝 120° | 0.00 mm³ | 17.89 mm³ | 1.03 mm |

表中使用 0.10 mm 體素。另以 0.16 mm 體素重測，限制到空腸第一段的原始外壁範圍，並從兩側分屬不同內腔的取樣點驗證連通。早前在坐姿全域量到的約 85 mm³ 包含其他腸袢，無法單獨證明起始段接通。原有的事件連接埠與量測實際腔道的位置各有用途，局部檢查座標列在報告中。[修形前](qa/before/proximal_junction.json) · [重開後](qa/repeat/proximal_junction.json)

## 逐件及整合複測

- 依原清單逐件重開 96 件，檢查每件的網格索引、有限座標、三角面積、連接埠和獨立開檔。兩輪重跑各件原有的兩組工程測試，逐件比對檔案指紋與結果。[第一輪](qa/inventory_first.json) · [第二輪](qa/inventory_repeat.json)
- 10 個系統分組、器官總裝和穿衣角色均重開，核對每個實例載入的來源。另在 26 件胸腹器官間，每個條件檢查 325 對代表表面。量得的面交會保留，以便辨認接口、附著和其他接觸。[系統檢查](qa/systems.json) · [部件接觸](qa/after/contacts.json)
- 18 組腔道接口採三個姿勢、第 1 與第 13 幀、兩種體素間距。各相鄰腔域的最大連通交集均達到至少三個體素。血液、氣體與腸道內容物的生理流量需另行校準。[完整逐接口數值](qa/repeat/lumen_overlaps.json)
- 八視角圖錄共 104 頁，含 96 件、4 組區域、4 個結腸分段。每一頁含正背面、左右側面及四個斜角，同一頁採固定倍率。原始清單中的功能樣板與預留件延用原標示。[圖錄](Q_Dragon_v49_Organ_Multiview.pdf) · [各視角取景記錄](qa/multiview_coverage.json)
- 和已發行的 v49 原生器官裝配比對站姿、坐姿、屈膝及原存姿勢。身體 86,274 個求值頂點逐點一致，最大偏差 0 mm。這次的直接比對基準是已發行的 v49。[身體複驗](qa/body_readback.json)

下載素材的胃、橫膈膜、肺和胸膜另有專案試裝版。此倉庫的公開裝配使用上表清單所指的原生幾何。iQeno 的胃部作品頁列出 1,824 個多邊形、1,824 個頂點及約 120 KB 的 FBX。Devden 的橫膈膜作品頁提供 USDZ。CGTrader 的 Royalty Free 條款要求以無法單獨取回模型的方式整合；公開單件與可抽取網格的 Blender 檔沿用可再散布的原生版本。[胃部作品](https://www.cgtrader.com/free-3d-models/science/medical/stomach-human-anatomy) · [橫膈膜作品](https://www.cgtrader.com/free-3d-models/character/human-anatomy/human-diaphragm-free) · [CGTrader 授權說明](https://help.cgtrader.com/hc/en-us/articles/360015124437-Royalty-Free-License)

## 重跑檢查

在本目錄執行。Blender 內含 NumPy；腔道與體素檢查使用 Python、NumPy、SciPy 和 VTK。

```sh
blender -b --python-exit-code 1 -P src/verify_inventory.py -- repeat
blender -b --python-exit-code 1 -P src/body_retest.py
blender -b --python-exit-code 1 -P src/collect.py -- ./posed_cache after
python src/junction_window.py ./posed_cache ./proximal_repeat.json --strict
python src/patency.py ./posed_cache repeat
```
