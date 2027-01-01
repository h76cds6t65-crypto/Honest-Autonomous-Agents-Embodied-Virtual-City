# 研究審查與貢獻 / Research Review & Contributions

**誠實的自主智能體與具身虛擬城市 / Honest Autonomous Agents & Embodied Virtual City**  
**現行公開研究 / Current public research** [v2.37 繁體中文](docs/v2.37/README_ZH-TW.md) · [v2.37 English](docs/v2.37/README_EN.md) · [公開現況 / Public status](CURRENT_STATUS.md)

**v2.34 歷史驗收規格 / Earlier v2.34 acceptance criteria** [繁體中文](docs/v2.34/README_ZH-TW.md) · [English](docs/v2.34/README_EN.md)

[中文詳細索引](START_HERE_ZH-TW.md) · [English detailed guide](START_HERE_EN.md) · [English history](HISTORY_EN.md) · [GitHub Issues](../../issues)

## 中文｜歡迎提供可以核對的研究意見

我們歡迎物理、機器人、AI 架構、模擬系統、隱私治理、資料工程、語言翻譯及人文研究方面的具體意見。**不必先同意所有設計主張，反例尤其有價值。**

**特殊注意：** `S01–S06` 在 v1.84 與 v1.85 被用於**不同的紙面情境**。討論驗收時請標記版本，例如 `v1.84/S03`，以免誤指。

提交 GitHub Issue 時，請盡可能提供：

1. **對應位置：** 文件路徑、版本、編號（例如 `DPB-19`、`R-153`、`Q07`、`#28`、`NEW-08`、`D14`、`G77`）及實際行號／段落。
2. **問題分類：** 技術錯誤、缺少來源、歷史效力衝突、中英文語義不一致、驗收設計漏洞、合法資料與隱私問題，或新的工程候選。
3. **可檢查的理由：** 明確敘述錯誤、反例、數學推導、適用域、參考文獻、預期行為；無證據處標示 `UNKNOWN`。
4. **候選修正：** 建議的新表述、假設、受影響的相鄰系統以及可能造成的副作用。允許只報問題而未提出解法。
5. **狀態不要誤寫：** `APPROVED` 是人類已批准的設計，`PROPOSED` 是候選，`NOT_RUN` 代表測試尚未實際執行，`PAPER_CLOSED` 不是軟體驗證通過。

**貢獻不等於自動批准。** 公開 Issues、翻譯、意見或 PR 不會自動成為新的 R 條文或推翻原已批准規則；專案發起者保留現行設計的審核與決議權。P-02 保持有效：不因此授權建立或部署居民程式。

**隱私與權利：** 請勿貼上個人姓名、私人對話、角色日記、登入憑證、API 密鑰、私有檔案、未獲授權的圖片或其他人的機密資料。安全問題請先避免公開具有可利用細節的敏感資料；不要猜測存在未公開的私人資料。第三方素材需核實使用權；可授權的原創部分依 [MITNC-1.1](LICENSE) 與[適用範圍](RIGHTS.md)辦理。

## English｜How to submit a verifiable review

We welcome grounded criticism from robotics, physics, AI, scientific modeling, virtual environments, privacy engineering, data governance, translation and humanities. **Counterexamples and disagreements are welcome**; contributors need not agree with the project's worldview.

**Version-qualified test IDs:** `S01–S06` appear in both v1.84 and v1.85 with different meanings. Cite `v1.84/S03` or `v1.85/S03`, not bare `S03`.

For a helpful issue or document review:

1. **Cite the exact source:** filename, historical version, item identifier (`DPB-19`, `R-153`, `Q07`, `#28`, `NEW-08`, `D14`, `G77`) and source line/heading.
2. **Classify the concern:** technical contradiction, missing evidence, outdated historical authority, Chinese–English translation drift, weak acceptance criteria, privacy/legal concern or a new engineering candidate.
3. **Explain what is falsifiable:** scenario, counterexample, equations and units, evidence source, expected versus actual results, and uncertainty where data are absent.
4. **Propose a narrow revision if possible:** what changes, what remains approved, adjacent requirements affected, and unwanted downstream effects. A well-grounded problem report **does not** require a complete solution.
5. **Keep status claims factual:** `APPROVED` does not mean implemented; `PAPER_CLOSED` is not a software pass; `NOT_RUN` means there is no executed result.

Public discussion, translations and proposed pull requests **do not automatically supersede owner-approved design decisions** or grant development authorization. P-02 is active: agent coding and deployment require separate explicit approval after planning.

**Protect people and rights:** Do not post private chats, identifiers, resident diaries, credentials, API keys, unpublished original source or unauthorized third-party media in public issues. Avoid publishing exploitable private security details. Public read access does not itself supply a commercial or redistribution license.

## Credit, publication, and science / 貢獻與科學界線

**GPT（ChatGPT）** 是主要 AI 輔助技術設計整理、文件製作與翻譯協作者；**匿名人類發起者**提出核心問題與研究方向、審查並批准決議。這是透明的貢獻角色描述，不表示 AI 已獲法定作者地位，亦不表示 OpenAI、Anthropic 或 DeepSeek 官方支持。

The v1.85 paper matrix has 48 DPB and 20 cross-system cases marked **NOT_RUN**. The [current status](CURRENT_STATUS.md) lists newer candidate tests separately from scoped offline evidence. Fictional magic effects, body simulation proxies and AI dialogue are not empirical proof of real magic, human-equivalent neurophysiology or subjective consciousness. Independent verification is needed.

## 2026-12-20　貢獻與發布 / Contributions and releases

請標明自行創作的範圍、是否有權按 [MITNC-1.1](LICENSE) 提供，以及任何上游版本、授權、修改與署名。新原創程式可標示 `SPDX-License-Identifier: LicenseRef-MITNC-1.1`。改用新版前須確認著作權歸屬或取得所有相關貢獻者的書面同意。保留第三方檔頭。維護者在合入前核對可分離部分與權利，打包時按 [RIGHTS.md](RIGHTS.md) 複查。提交議題或歷史貢獻不構成轉讓。

Identify original portions you may offer under MITNC-1.1. Supply upstream notices, versions, changes and permissions separately. For upgrades, verify copyright ownership or obtain written consent from all contributors. Keep third-party headers intact. Follow the [release checklist](RIGHTS.md#english) for distributions, including derived datasets and weights. An issue or earlier contribution does not assign copyright.
