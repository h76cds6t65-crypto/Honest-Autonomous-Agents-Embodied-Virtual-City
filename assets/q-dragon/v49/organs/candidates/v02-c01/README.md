# v02 候選 01　A03 右肺與 A01 心臟的局部裝配

此候選供單獨開啟、試裝及比較。對照器官為 [v01 A01 心臟](../../v01/models/Q_Heart_v01.blend)。候選從 v01 右肺原件製作，以實際 v49 掛點座標調整右心房旁的右肺前段。相鄰網格和吸氣形狀鍵使用同一個連續局部位移場，4 個連接埠周圍設有保留區。實測 10 個肺段在 25 格的最大頂點位移為 3.00 mm。[獨立右肺 Blender 檔](Q_Lung_R_v02_Candidate01.blend) · [v01 完整模型的逐件複驗](../../audits/v01-mesh/)

![同一切面顯示 v01 與候選修正版的原網格輪廓](Heart_Right_Lung_Comparison.png)

## 重開候選檔的結果

| 項目 | v01 基準 | 候選 01 |
| --- | --- | --- |
| 右肺與心臟在站姿、坐姿、雙膝彎 120° 各 25 格 | 75 格皆有表面穿越 | 75 格均為 0 對 |
| 右肺與右胸膜壁層 | 各姿勢第 6–20 格交叉 | 各姿勢第 6–20 格仍交叉 |
| 其餘器官的鄰接 | 四種姿勢／動畫格分別檢測右肺與另外 95 件 | 四種條件均未增加新相交部件，心臟從原相交清單移除 |
| 原角色身體與頭部外表面 | 四種裝配條件檢查 | 四種條件均未測得與右肺穿越 |
| 右肺的網格 | 37 個具名網格及 4 個埠 | 拓撲索引、形狀鍵名稱、來源與材質均核對；第 1 格的重面、多面共邊、零面積與孤立點計數相同 |
| 單件自交 | v01 已知自交仍列在複驗報告 | 25 格沒有新增面對；部分原有自交仍存在 |
| 兩組既有肺部數值試驗 | 原始輸出 | 簡化數值模型重跑一致，實際換氣容量需另校準 |

大組掃描的四個條件是站姿第 1 格、坐姿第 1 格、雙膝彎 120° 第 1 格及站姿第 13 格。逐格心肺檢測以原實際掛點套用候選右肺，使用來源欄精確選出全部 10 個肺段；逐格求值、連接埠誤差、各鄰居前後數值與雜湊都列在機讀紀錄。此候選尚未替換 v01 正式總裝的外部連結。下一件優先處理 A10 右胸膜隨同側肺擴張的形變，並以 A09 左胸膜作對照。[原始逐格結果](fit_replay.json)

## 重建

先解開 [測量與重跑程式](../../audits/v01-mesh/Q_Dragon_v49_Organ_Audit_Evidence.zip)，依其 README 重建 v01 的 cache 與 evidence。將本目錄的兩個 Python 檔放在解開證據 ZIP 的 `checks` 旁邊。Blender 檔的內部序列化會隨存檔環境改變，幾何比較以重開量測為準。

```bash
blender -b --disable-autoexec --python-exit-code 1 -P build_candidate.py -- "$release" "$out/Q_Lung_R_v02_Candidate01.blend"
blender -b --disable-autoexec --python-exit-code 1 -P verify_candidate.py -- "$run_dir" "$out/Q_Lung_R_v02_Candidate01.blend" "$out/fit_replay.json" "$release"
```

原 v01 右肺 SHA-256 為 `a2d0295581e4a87400ec4953a4328e5f09539e74254a2876bdef23ecdf07e90a`。本候選 SHA-256 為 `4a8b4dd2158d666fe59979b41057b4d07ab6636669de4aa16c7c6b493906235b`。參考心、肺來自 HuBMAP HRA，作者 Kristen Browne、Heidi Schlehlein，依 CC BY 4.0 署名使用。本版於 v49 縮放與裝配之上加入局部修形及切面比較。[完整來源與授權](../../v01/ATTRIBUTION.md)
