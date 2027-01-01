# 《自成之境》發布與權利範圍

自 2027-01-01 起，匿名人類發起者就本專案現行公開版本中持有著作權或取得所有相關貢獻者書面同意的原創部分採用 [MIT + No Capture License（MITNC-1.1）](LICENSE)。識別碼為 `LicenseRef-MITNC-1.1`。由於第 2 節的對象限制，發布分類為原始碼可取得（source-available）。既有貢獻角色說明保留，不以 AI 協作、檔案所在位置或 Git 提交人判定權利歸屬。

### 本次更新的範圍

- **前版**　2026-12-20 起按 [MITNC-1.0](LICENSES/LicenseRef-MITNC-1.0.txt) 發布的副本保留原條款。檔案另有標示時，先核對該標示。舊試件有些把原始碼本身納入感測簽章，故保留[原檔與雜湊](rights/legacy-1.0.json)。分發這些副本時須附上相應的舊版全文。混合發行請分列兩版適用的內容。
- **變更**　新版第 2(a) 節依條件判斷不對稱的研究限制或差別存取，第 2(b) 節列出例外。第 2(d) 節處理獨立使用者及公開託管，第 2(e) 節處理身分變動、終止及恢復。不在此推定特定機構是否屬於排除對象。
- **涵蓋範圍**　發起者有權授權的公開原創程式、技術文字、規格、測試、設定、研究、基準和適用的原創資料，包含混合檔案中可分離且符合條件的原創部分。獨立權利人另行授權的內容按其明示範圍辦理。
- **原有權利**　舊版本已合法取得的授權仍保留。第三方原件、上游程式、素材、教材引用、外部研究、資料及模型權重各依原條款。不得以根目錄條款對第三方部分新增限制。混合檔案須逐元件核對，無法兼容時分開交付或暫緩發布。
- **另管範圍**　居民姓名、形象、角色設定、人格、日記、記憶、個資、密鑰和未公開原件不在本項授權內。公開的感測或記憶架構不包含居民實際紀錄。未釐清權利的項目標為 `LICENSE_PENDING`。
- **發布檢查**　附上完整 LICENSE 並保留第 1 節要求的著作權聲明、識別碼、署名與權利管理資訊、第 2 節排除與下游義務。核對[素材清冊](LICENSE_REGISTRY.md)的各別作者、條款、出處及修改說明。涉及衍生資料、基準、權重或再授權時，按原文第 1、2 節再查。需要 SPDX 表達式時使用自訂識別碼。公開前檢查內容、相依與隱私，執行 `python3 -B tools/check_license.py`，保存版本、校驗與回讀結果。

[官方授權原文](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/LICENSE)與[使用說明](https://github.com/the-shop/mitnc/tree/8dea197056e82416279401cd7223d6ff8ad0f198)固定在同一提交。按上游指示只替換著作權行。完整條款以英文 LICENSE 為準。[遷移清冊](rights/inventory.json)中的檔案數量保留 2026-12-20 初次盤點的基線，未重新認定素材權屬。原始下載分支、歷史封存與第三方署名原樣保留。

## English

Effective 2027-01-01, the anonymous human originator applies [MITNC-1.1](LICENSE) to current public original portions for which they hold copyright or have written consent from all contributors, including separable original code, specifications, research writing, tests, configuration, benchmarks and eligible original data. Use `LicenseRef-MITNC-1.1` for SPDX expressions. Treat this as source-available due to the party exclusions in Section 2. Authorship credits do not establish chain of title.

Earlier [MITNC-1.0](LICENSES/LicenseRef-MITNC-1.0.txt) copies keep their terms. See the [source hashes](rights/legacy-1.0.json) for archived experiments. Follow individual file notices. Include the applicable complete text for each version in mixed distributions. Section 2(a) now uses conduct-based criteria, subject to 2(b). See 2(e) for changes in status, termination and reinstatement.

Prior lawful grants survive. Third-party models, rigs, motion, textures, software, source material, research, datasets and external weights retain their applicable terms and notices. Check mixed works component by component against the [registry](LICENSE_REGISTRY.md). Separate incompatible components or defer distribution. Unresolved material stays under review. No character, name, likeness, personality, memory, confidential record or personal-data rights are granted here.

Distribute the complete license for covered content and preserve the Section 1 notices and Section 2 limitations downstream, including for covered derivatives, benchmarks, data and weights. Verify upstream credits and modifications, dependencies, privacy and release contents. Run `python3 -B tools/check_license.py` from the repository root and record the verified release. Consult the full English text for the operative terms, including Section 2(d) on independent users and public hosting.
