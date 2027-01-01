# 來源、署名與權利

沿用 [README 的公開範圍](README.md) 和 [v2.09 公開說明](docs/v2.09/PUBLICATION_SCOPE.md)。自 2027-01-01 起，具備權利的現行公開原創部分採 [MITNC-1.1](LICENSE)。已按 [1.0](LICENSES/LicenseRef-MITNC-1.0.txt) 發布的副本保留原條款，另見[原始碼逐檔索引](rights/legacy-1.0.json)。涉及新版涵蓋的衍生成果，請一併核對第 1 節的通知及下游義務。請依[權利範圍](RIGHTS.md)與[機讀清冊](rights/inventory.json)核對。本表索引儲存庫原有的來源記錄，未逐件重新取得上游許可。私人保全、工程使用與公開散布分別追蹤。

| 素材或程式 | 來源、版本與修改記錄 | 處理 |
| --- | --- | --- |
| Q v48 頭部衍生網格 | Voogie 的 Anime Female Character #3，原始下載記錄標示 CC BY 4.0。v20 匯入、臉部與眼部修改見 [署名與原作連結](assets/q-dragon/v48/ATTRIBUTION.md)。 | 署名連同模型保存，不延伸至整套角色。 |
| 器官及衍生組裝 | HuBMAP Human Reference Atlas，Kristen Browne、Heidi Schlehlein，七件女性參考器官。版本、DOI、CC BY 4.0 與修改見 [Q 型來源](assets/q-dragon/v49/organs/v01/ATTRIBUTION.md) 與 [M 型來源](assets/m-dragon/v14/credits/ATTRIBUTION.md)。 | 保留各版本物件級對照，區分功能代理與原始幾何。 |
| BodyParts3D | The Database Center for Life Science。資料庫 4.0 版，現行署名頁所載 CC BY 4.0 與舊 OBJ 檔頭 CC BY-SA 2.1 Japan 並存，詳見 [原登錄](assets/m-dragon/v13/credits/ATTRIBUTION.md)。 | 保留兩者和修改史，再散布前釐清適用版本。 |
| 外部教材、模型、心臟貼圖、圖片、房間及其他下載 | 教材與研究參考依原引用回溯。部分候選原下載頁未能找回。 | `LICENSE_PENDING`，只保留在授權的私人位置。免費取得或含在 ZIP 中均不足以推定可公開。 |
| 歷史角色美術 | [29 件登錄與公開模型補充](ASSETS.md)，獨立記錄歷史稿、補繪與裁圖。 | 不因參考圖、其他版本已公開而批次放行。 |
| 程式、套件與測試資料 | 原始碼依各來源聲明。歷史離線套件含第三方相依檔及其授權。 | 依原包保存，未重新發行套件。測試前檢查來源與環境。 |

新素材須記錄作者、原頁、取得版本與日期、修改內容、授權文本或存檔位置、署名方式、是否允許散布及來源指紋。未確認項目不進公開提交。

## 分開管理的項目

| 項目 | 來源及依據 | 發布界線 |
| --- | --- | --- |
| Q v49 更新與淚腺資料 | [v04 來源與改作](assets/q-dragon/v49/organs/v04/Sources.md)、[v05 分層](assets/q-dragon/v49/organs/v05/README.md)、[v06 內皮](assets/q-dragon/v49/organs/v06/README.md) | 沿用物件級條款。保留醫學教材引用與修改紀錄。 |
| M v13、v14、A04、骨架、材質、動作與衍生渲染 | [M v14 來源及變更](assets/m-dragon/v14/credits/ATTRIBUTION.md)、[A04](assets/m-dragon/v14/a04/README.md) | 混合來源。既有檔案及模型下載分支原樣保留。逐元件核准後才可另行打包。 |
| 角色姓名、形象、人格設定、記憶、日記和私人原始紀錄 | 由持有人各自管理。公開設計規格與實際私人狀態分離。 | 不納入程式授權。不得從公開研究推定身分、商標、肖像或私人資料使用權。 |
| 第三方研究、資料集、預訓練權重與展示 | 各自的來源、版本及條款。尚未取得再利用依據者為 LICENSE_PENDING。 | 引用或連結不代表可以重發內容、訓練資料或模型。禁止擅自變更第三方條款。 |
| 自行生成的基準與輸出 | 檢查輸入、生成器、依賴和個資後辨明可分離的原創部分。 | 由授權涵蓋作品衍生的基準、資料與權重須保留第 2 節的下游限制。 |

Retain upstream attribution, modification history and license links. The [scope](RIGHTS.md#english) excludes external components, private records and character rights. Preserve the [original Voogie attribution](assets/q-dragon/v48/ATTRIBUTION.md), [HRA credits](assets/q-dragon/v49/organs/v01/ATTRIBUTION.md) and BodyParts3D notices. The two recorded BodyParts3D terms require version-specific review before redistribution.

## 2026-12-21　外部技術評估

- [Humanoit](https://github.com/azakhary/humanoit/tree/b995bd48d308169952dcdb6736ffc3e80d6711f3) © 2026 Avetis Zakharyan and Humanoit contributors。原創程式與文件按 [MIT 條款](https://github.com/azakhary/humanoit/blob/b995bd48d308169952dcdb6736ffc3e80d6711f3/LICENSE)保留原署名。除上游明列三張圖外，模型、素材及資料另查 [LICENSES.md](https://github.com/azakhary/humanoit/blob/b995bd48d308169952dcdb6736ffc3e80d6711f3/LICENSES.md)。私有輸入、Epic 模型與外部套件均未隨附。
- Three.js 0.181.2、three-mesh-bvh 與 esbuild 由上游鎖檔在本機載入，保留各包的授權與署名。Blender 5.2.3 LTS、Playwright 與 Chromium 僅供本機驗證。未發布這些工具、第三方原始碼或組合包。公開的測試程式自行撰寫，試件為合成幾何。
- [Robotic](https://github.com/LEXUGE/robotic/tree/de5a80dbbee068fcfc524dd39e0ab44c615cfe44) 的程式與資料均未再發布。明示授權待查，LICENSE_PENDING，未列為部署依賴。各資料源保留原條件。
