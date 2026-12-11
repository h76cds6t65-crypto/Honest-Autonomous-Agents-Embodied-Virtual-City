# 資料來源與修改署名

每個編號的網格有物件級的來源和用途。人體基準經非均勻縮放、分側、局部定位及必要的管腔／功能樣板加工，再依 v49 的實際體形裝配。[最初 96 件的逐物件來源表](src/component_geometry.json) · [v04 的修訂與新增部件來源](src/q49_v04_design_records.json)

大型 M 型的外觀起點是 Opus 製作的 Dragon_Large_v12b。專案的 v13 將 Q 型器官配到 M 型身體，v14 再修整白模、服裝、翼及內部配置。[大型模型 v13 的原始交接](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main/assets/m-dragon/v13)

## HuBMAP Human Reference Atlas

以下七項 Visible Human 女性參考器官由 Kristen Browne、Heidi Schlehlein 製作，來源標示 CC BY 4.0。Q 型衍生檔保留有用的原始分區，並加入裝配轉換及專案的功能幾何。[授權全文](https://creativecommons.org/licenses/by/4.0/)

| 參考器官 | 版本 | 原件 |
| --- | --- | --- |
| 3D Reference Organ for Heart, Female | v1.3 | [DOI](https://doi.org/10.48539/HBM449.SHRV.225) · [版本紀錄](https://lod.humanatlas.io/ref-organ/heart-female/v1.3/) |
| 3D Reference Organ for Lung, Female | v1.4 | [DOI](https://doi.org/10.48539/HBM994.HXJP.575) · [版本紀錄](https://lod.humanatlas.io/ref-organ/lung-female/v1.4/) |
| 3D Reference Organ for Kidney, Female, Left | v1.3 | [DOI](https://doi.org/10.48539/HBM449.JPXL.964) · [版本紀錄](https://lod.humanatlas.io/ref-organ/kidney-female-left/v1.3/) |
| 3D Reference Organ for Kidney, Female, Right | v1.3 | [DOI](https://doi.org/10.48539/HBM968.HSNL.854) · [版本紀錄](https://lod.humanatlas.io/ref-organ/kidney-female-right/v1.3/) |
| 3D Reference Organ for Liver, Female | v1.2 | [DOI](https://doi.org/10.48539/HBM599.GZLD.639) · [版本紀錄](https://lod.humanatlas.io/ref-organ/liver-female/v1.2/) |
| 3D Reference Organ for Pancreas, Female | v1.3 | [DOI](https://doi.org/10.48539/HBM866.PNNZ.328) · [版本紀錄](https://lod.humanatlas.io/ref-organ/pancreas-female/v1.3/) |
| 3D Reference Organ for Spleen, Female | v1.3 | [DOI](https://doi.org/10.48539/HBM883.DZCZ.658) · [版本紀錄](https://lod.humanatlas.io/ref-organ/spleen-female/v1.3/) |

## BodyParts3D

BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International.

本版使用 `isa_BP3D_4.0_obj_99.zip` 的 4.0 版細分 OBJ 與部位對照。使用其胃、腸段、部分循環管道、腦分區與其他具名結構，加以組合、縮放並重訂角色座標。資料庫授權頁於 2025-02-27 更新為 CC BY 4.0。2013 年封存 OBJ 檔頭仍保留當年的 CC BY-SA 2.1 Japan 字樣。[現行授權與指定署名](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html) · [原始下載](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

左右淚腺 G12、G13 的腺體分別使用 BodyParts3D FJ1299、FJ1350，加接專案製作的排出管。G14、G15 的淚囊與淚小管、G16、G17 的鼻淚管依原始設計程式建構管壁，截面比例參考 FJ1309、FJ1360、FJ1302、FJ1353。G18、G19 的耳咽管為專案依曲線生成的幾何。M 型沿用這些 Q 型部件進行重新配位。[Q 型 v04 幾何產生程式](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/main/assets/q-dragon/v49/organs/v04/src/design_parts.py)

## 角色、功能幾何與閱讀資料

Q 型龍娘由《自成之境》專案沿用 Opus v48 與後續 v49 工作模型。角色頭部源自 Voogie 的 *[Naked] Anime Female Character #3*，原始下載紀錄為 CC BY 4.0。角色保留先前對臉型、五官與眼部的修改，器官場景新增獨立掛點。皮膚、眼部或翼膜功能層可和角色原有外觀分開檢視。[Voogie 原作](https://sketchfab.com/3d-models/0d7608e97de64db0b2b73e18e6618a18) · [v48 素材署名](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/main/assets/q-dragon/v48/ATTRIBUTION.md)

功能測試另參考 OpenStax *Anatomy and Physiology 2e* 的心血管、呼吸、消化與泌尿章節，以及美國國家心肺血液研究所及國家糖尿病消化與腎臟疾病研究所的解說。兩種氣體的交換係數、心率、腎元倍率、組織剛度等使用專案測試設定。龍族構造及魔力庫存屬專案創作。[OpenStax 教材](https://openstax.org/details/books/anatomy-and-physiology-2e) · [NHLBI 心臟](https://www.nhlbi.nih.gov/health/heart) · [NIDDK 腎臟](https://www.niddk.nih.gov/health-information/kidney-disease/kidneys-how-they-work) · [NIDDK 消化系統](https://www.niddk.nih.gov/health-information/digestive-diseases/digestive-system-how-it-works)

第三方素材各從其所列授權，其餘專案內容依儲存庫的公開範圍與權利說明處理。
