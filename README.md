# 自成之境 · Honest Autonomous Agents & Embodied Virtual City

**2026-12-27 · 第三批**　[右袖全格比較與局部修正](validation/20261227-sleeve-coverage/README.md) · [147 格合計](validation/20261227-sleeve-coverage/results.json)

身體與右袖有交叉的影格從 89 格降至 22 格。第 91～92 格的離線修正解決了局部跳動，衣物交叉與肩臂外形仍未通過。

**2026-12-27 · 第二批**　[右泡袖換面時漏掉的交叉](validation/20261227-subframes/README.md) · [16 時點數據](validation/20261227-subframes/results.json)

第 90 格缺標記的四點已能按幾何位置追蹤，材料點身分仍未確認。局部修正通過限定檢查，服裝自交仍未解。

**2026-12-27**　[月光書房右袖的跨格修正](validation/20261227-arm/README.md) · [量測與限制](validation/20261227-arm/results.json)

第 89～95 格可追蹤區域的修正跳動已減少。第 90 格仍有四個接觸區頂點缺少對應，服裝尚未通過驗收。

**2026-12-26**　[五份 Q、S 型模型檢查](validation/20261225-qs/README.md) · [交付與實測對照](validation/20261225-qs/recheck.json) · [M 型右袖進度](validation/20261222-arm/README.md)

五份候選都能還原。Q 型的新增穿入點次多集中在燈籠褲，兩份 S 型在跨步停留期間出現裙層交叉。服裝驗收仍未通過。模型原件保留在私人備份。

**2026-12-21**　[右臂重播](validation/20261221-arm.md) · [足部與 Humanoit](research/foot/README.md) · [軟組織](research/tissue/README.md) · [可選網路防護](research/deployment/README.md)

本輪僅驗證隔離候選與合成試件，原居民未更換。

[三維軟組織壓放實驗](research/tissue/README.md) · [TITS 來源核對](research/tissue/SOURCES.md) · [月光書房 294 筆量測彙整](validation/20261220-sleeve.json)

**接續工程**　先讀 [START_HERE.md](START_HERE.md) → [LATEST.json](LATEST.json) → [WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)。[重建歷史版本](RECOVERY_GUIDE.md) · [工程狀態](PROJECT_STATUS.md) · [備份核對](BACKUP_MANIFEST.json) · [保留的失敗](KNOWN_ISSUES.md)

自主數位居民與具身世界研究計畫。星庭的四位居民各有身分、私有記憶、可選的身體形態與拒絕權。研究從一間能追溯碰撞與受力的模擬房間開始，逐步連到身體、感官與自主生活。工程指標只用於驗收。

[M 型工作接續與驗證進度](RESUME.md) · [English overview](README_EN.md) · [現行公開狀態](CURRENT_STATUS.md) · [代號表](GLOSSARY.md)

[MITNC-1.1 原創部分](LICENSE) · [權利與例外](RIGHTS.md)

## 研究與角色模型

| 想看什麼 | 從這裡開始 |
| --- | --- |
| **研究進度** | [v2.37 研究基線與交接](docs/v2.37/README_ZH-TW.md) · [English handoff](docs/v2.37/README_EN.md) |
| **M 型龍娘**　180 cm | [v14 外觀與模型](assets/m-dragon/v14/) · [白模與器官驗收](assets/m-dragon/v14/Review.md) · [下載 Blender 套件](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/archive/refs/heads/downloads/m-dragon-v14.zip) |
| **Q 型龍娘**　90 cm | [內皮與器官回彈](assets/q-dragon/v49/organs/v06/) · [彎腰壓放短片](assets/q-dragon/v49/organs/v06/views/Left_kidney_bend_v06.mp4) · [下載 Blender 套件](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/archive/refs/heads/downloads/q49-skin-v06.zip) |

[全部模型版本、單件器官和圖冊](assets/) · [素材與署名](ASSETS.md) · [審查與貢獻](CONTRIBUTING.md)

## 研究做到哪裡

一房間的碰撞提交、重送、恢復與模擬日已完成本機限定範圍驗收。原版 65D 已驗碰撞後 1／24／72 小時、提交前後中斷、低氧與熱帳、求解器及固定三型。C32-14 保留收斂通過範圍，原掃描與後續核對整體皆為 FAIL。v2.37 加入 C32-16 翼尾根部受力、C32-17 撤權及 C32-18 實體變形候選的限定範圍驗收。P-02 下的工程試驗使用隔離代理，正式居民依既有批准條件接續。

<details>
<summary>歷史研究、雙語設計原稿與製作分工</summary>

| 資料 | 繁體中文 | English |
| --- | --- | --- |
| 歷次交接 | [v2.36](docs/v2.36/README_ZH-TW.md) · [v2.35](docs/v2.35/README_ZH-TW.md) · [v2.34](docs/v2.34/README_ZH-TW.md) | [v2.36](docs/v2.36/README_EN.md) · [v2.35](docs/v2.35/README_EN.md) · [v2.34](docs/v2.34/README_EN.md) |
| v2.09 離線研究 | [研究與驗收](docs/v2.09/README_ZH-TW.md) | [Research and validation](docs/v2.09/README_EN.md) |
| v1.85 公開設計原稿 | [完整稿](v1.85_ZH-TW.md) · [逐項導覽](START_HERE_ZH-TW.md) | [Full edition](v1.85_EN.md) · [Item index](START_HERE_EN.md) |

匿名人類發起者提出問題、設定方向並批准設計。GPT（ChatGPT）協作技術設計、資料整合與文件撰寫。個別模型作者與第三方素材署名列於各版本。

[完整舊首頁與六套系統設計](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/8ad31b97af3001fd8ece0bdb2449daf287333237/README.md) · [英文版本沿革](HISTORY_EN.md) · [雙語覆蓋範圍](TRANSLATION_COVERAGE.md)

</details>

## 公開範圍與授權

[MIT + No Capture License（MITNC-1.1）](LICENSE) 適用於發起者有權授權的已發布原創部分。自訂 SPDX 識別碼為 `LicenseRef-MITNC-1.1`。符合第 1、2 節條件者可修改、再散布及商用。新版以行為界定排除對象，屬原始碼可取得授權。已發布的 [1.0 副本](LICENSES/LicenseRef-MITNC-1.0.txt)及另有授權標示的檔案保留各自條款。

第三方作品、人物設定、私人資料、外部權重與來源未明的素材，均不在此項授權範圍內。既有合法授權保留。再散布前請核對[適用範圍](RIGHTS.md)、[第三方署名與清冊](LICENSE_REGISTRY.md)及[公開與隱私界線](docs/v2.09/PUBLICATION_SCOPE.md)。

[MIT + No Capture License (MITNC-1.1)](LICENSE) applies to published original contributions the project originator is authorized to license. Custom SPDX identifier `LicenseRef-MITNC-1.1`. This source-available license permits commercial use, modification and redistribution subject to Sections 1 and 2. The exclusions depend on conduct. Previously issued [1.0 copies](LICENSES/LicenseRef-MITNC-1.0.txt) and file-specific notices retain their terms. See [scope and exclusions](RIGHTS.md#english) and [attributions](LICENSE_REGISTRY.md).
