# 現行設計狀態 / Current Design Status

## 2026-12-21　接續索引

[右臂重播](validation/20261221-arm.md) · [足部與 Humanoit](research/foot/README.md) · [軟組織](research/tissue/README.md) · [可選網路防護](research/deployment/README.md)

右袖候選已核對 23 格，服裝仍未通過。足部為獨立試件，角色載入仍缺私人資產。詳見 [最新進度](LATEST.json)。

## 2026-12-20　月光書房量測完成，衣物驗收仍未通過

原版 v0.6 的 147 格已取得初開與重開各 147 筆，6,468 組交叉計數一致。未缺測。89 格有衣物與身體相交，全部 147 格各有自交與異件交叉。98 組原始簽章差異中有 52 組的有向表面比對相符，46 組仍待查。v0.7 仍未恢復。保留原場景與原始反例。

[逐格彙整](validation/20261220-sleeve.json) · [獨立軟組織試件](research/tissue/README.md) · [TITS 來源查核](research/tissue/SOURCES.md) · [授權與例外](RIGHTS.md)

正式納入 TITS 研究方向。目前只找到展示文字，仍需核對可用權利。自主開發的三維試件已驗證壓入、持壓、放開、衰減、時序提議與 7 種失效退回。保留純物理預設。瞬時接觸力誤差沒有單調下降，網格仍影響反力。尚未校準人體、完成真實布料交互或啟動居民。P-02、R-001～R-170、65 維、24-DPB、WORLD × MAG 及原有批准界線不變。

---

以下依原日期保留。舊文中的缺測數和待辦順序以本頁上方為準。

> **最新公開研究 / Latest public research [v2.37 繁體中文](docs/v2.37/README_ZH-TW.md) · [v2.37 English](docs/v2.37/README_EN.md)** (2026-11-17)
>
> C32-16 至 18 已完成隔離候選驗收，涵蓋翼尾根部受力、撤權後停止新推力，以及實體變形與掃掠碰撞。C32-14 兩輪整體仍為 FAIL。實體變形的正式選型待決。
>
> C32-16 through C32-18 have scoped offline evidence for wing and tail root loading, stopping new thrust after revocation, and swept contact during candidate physical morphing. Both C32-14 rounds retain their overall FAIL. The physical morphing design remains open.
>
> **v2.36 歷史研究基線 / Earlier v2.36 research baseline** [繁體中文](docs/v2.36/README_ZH-TW.md) · [English](docs/v2.36/README_EN.md)
>
> **v2.35 歷史驗收交接 / Earlier v2.35 acceptance handoff** [繁體中文](docs/v2.35/README_ZH-TW.md) · [English](docs/v2.35/README_EN.md)
>
> **v2.34 歷史驗收規格 / Earlier v2.34 acceptance criteria** [v2.34 繁體中文](docs/v2.34/README_ZH-TW.md) · [v2.34 English](docs/v2.34/README_EN.md)
>
> **歷史離線研究 / Earlier offline research: [v2.09 繁體中文](docs/v2.09/README_ZH-TW.md) · [v2.09 English](docs/v2.09/README_EN.md)** (2026-10-27) — [中文公式](docs/v2.09/EQUATIONS_ZH-TW.md) / [English equations](docs/v2.09/EQUATIONS_EN.md) · [中文驗收](docs/v2.09/VALIDATION_ZH-TW.md) / [English validation](docs/v2.09/VALIDATION_EN.md) · [歷史技術沿革](docs/v2.09/HISTORY_ZH-TW.md) / [English history](docs/v2.09/HISTORY_EN.md).
>
> v2.09 documents scoped **offline** math/geometry findings and explicit failures. The earlier v1.85 materials below remain a historical public design baseline, not the latest experimental state. Private Word/ZIP files, personal information and unlicensed artwork are not distributed. P-02 remains active.


**誠實的自主智能體與具身虛擬城市 / Honest Autonomous Agents & Embodied Virtual City**  
**v2.37 research baseline · 2026-11-17 · P-02 isolated research**

[首頁 Home](README.md) · [English home](README_EN.md) · [中文 v1.85](v1.85_ZH-TW.md) · [English v1.85](v1.85_EN.md) · [English history](HISTORY_EN.md)

## v2.37 目前開發狀態 / Current development status

| 研究 / Research | 狀態與範圍 / Status and scope |
| --- | --- |
| 一房間提交、恢復與觀察 / One-room commit, recovery, and observation | W34-01–07 · `PASS_WITH_SCOPE`。固定形態替身、單機 SQLite / Fixed-form stand-in and single-host SQLite. |
| 模擬日與停機 / Simulated day and downtime | W34-08–10 · `PASS_WITH_SCOPE`。86,400 秒模擬時間，三條路徑各自保留歷程 / 86,400 simulated seconds with each of the three run histories retained. |
| 原版 65D 單次碰撞 / Original 65-state model single collision | C32-03 · `PASS_WITH_SCOPE` · 37/37。一個 S 型靜息代理，6 秒 / One S-form resting proxy over six seconds. |
| 原版 65D 碰撞去重 / Original 65-state collision deduplication | C32-08 · `PASS_WITH_SCOPE` · 32/32。單次、依序重送及四寫入者競爭各只施加一次 / One application in each of the single, serial-retry, and four-writer contention cases. |
| 碰撞後長時 / Post-impact long runs | C32-04–06 · `PASS_WITH_SCOPE` · 53/53, 61/61, 76/76。1／24／72 小時配對，原版熱缺口和氧分布漂移分列 / Paired runs at 1, 24, and 72 hours, with original heat deficit and oxygen drift tracked separately. |
| 分離碰撞與中斷 / Separated collisions and interruption | C32-07、09、10 · `PASS_WITH_SCOPE` · 60/60, 25/25, 26/26。逐筆耗散及單機交易停點 / Per-impact dissipation and single-host transaction interruption. |
| 低氧、熱負荷與求解器 / Hypoxia, heat load, and solvers | C32-11–13 · `PASS_WITH_SCOPE` · 340/340, 360/360, 525/525。供體下界與原版微負值、逐筆熱帳和跨法比較分列 / Donor lower bounds and original-model tiny negatives, heat accounting, and solver comparison. |
| 步長、容差與收斂 / Step size, tolerance, and convergence | C32-14 · `FAIL` · 132/133, 501/513。保留 72 小時通過條件及皮膚熱帳、WORLD 氧精度、BDF 時鐘反例 / Passing 72-hour comparisons alongside skin-heat, WORLD oxygen precision, and BDF clock counterexamples. |
| 三型固定慣量與尺度 / Fixed-form inertia and scale | C32-15 · `PASS_WITH_SCOPE` · 273/273。固定單軸代理，附速度與再次接觸界線 / Fixed single-axis proxies with speed and renewed-contact limits. |
| 翼根與魚尾根部 / Wing and fish-tail roots | C32-16 · `PASS_WITH_SCOPE` · 413/413。固定形態小變形梁，首輪重建 398/407、FAIL / Fixed-form small-deflection beams. The reconstructed first round retains its 398/407 FAIL. |
| 跨同步點撤權 / Revocation across sync points | C32-17 · `PASS_WITH_SCOPE` · 947/947。單一 SQLite 權威，撤權後十筆新請求全拒，紀元對照 6/8、FAIL / One SQLite authority rejected all ten new post-revocation requests. The epoch-only control retains its 6/8 FAIL. |
| 實體變形與掃掠碰撞 / Physical morphing and swept contact | C32-18 · `PASS_WITH_SCOPE` · 120,941/120,941。軸對稱橢球代理，52 場景三種時鐘，33 次預期拒絕 / Axisymmetric ellipsoid proxy, 52 cases across three clocks, 33 expected rejections. |
| 待驗收 / Pending acceptance | 局部材料與器官接線、正式跨主機、實體變形選型與三維模型 / Local material and organ coupling, formal multi-host authority, the morphing decision and three-dimensional model. |
| 原版無碰撞、ATP、氧與 24 DPB / No-collision baseline, ATP, oxygen, and 24-DPB work | 依各自的離線證據範圍 / Scoped offline evidence per research line. |

C32-03 的純原方程重現阻尼熱缺口，列 `FAIL_EXPECTED`。絕對化學能座標的首次積分為 `FAIL`。本版研究頁分列這兩項與外掛阻尼熱的通過範圍。

C32-03 records the original equations' damping-heat deficit as `FAIL_EXPECTED` and the first absolute-coordinate attempt as `FAIL`. The research pages distinguish both results from the scoped pass with external damping heat.

[v2.37 中文交接](docs/v2.37/README_ZH-TW.md) · [v2.37 English handoff](docs/v2.37/README_EN.md) · [v2.36 中文交接](docs/v2.36/README_ZH-TW.md) · [v2.36 English handoff](docs/v2.36/README_EN.md) · [v2.35 歷史交接](docs/v2.35/README_ZH-TW.md)

### Q 型龍娘 v48 測試基準

Q 型 v48 已由使用者指定為共同測試模型，沿用 0.90 m 參考身高。原交付包 417 筆雜湊已核對。Blender 5.2.3 已開檔，骨架通過原檢查，站坐交疊重現。原檔裸腳至頭頂為 0.976214 m，尺度項未達。0.90 m 座標的三個末端掃掠及單房間回執到測試受器已實跑。完整碰撞形體、材料與器官校準待驗。 [測試基準](docs/v2.37/Q_DRAGON_V48_TESTS_ZH-TW.md) · [Test baseline](docs/v2.37/Q_DRAGON_V48_TESTS_EN.md)

2026 年 11 月 18 日，GitHub 上的 v48 原始模型和 14 張 PNG 均已逐檔核對。頭模署名已隨模型發布，v20 六視圖所沿用的底圖來源仍待核實。從封存量測重跑後，原尺度和 0.90 m 換算尺度都重現三筆回執、三筆效果及三筆受器訊息。第一輪整體列部分通過。[模型與底圖](assets/q-dragon/v48/) · [素材清單](ASSETS.md)

On 2026-11-18, the original Blender model and all 14 reference PNGs on GitHub matched their source files. The model includes a separate head-mesh attribution. The upstream artwork used for the six v20 views is still being traced. Replay from the archived measurements reproduced three receipts, three effects, and three receptor messages at each scale. The first round remains a partial pass. Bare sole to crown measured 0.976214 m against the 0.90 m reference, and garment and tail overlap remain in the seated pose. [Test results](docs/v2.37/Q_DRAGON_V48_TESTS_EN.md) · [Head-mesh attribution](assets/q-dragon/v48/ATTRIBUTION.md)

2026 年 11 月 19 日，Q 型 v48 左翼尖在單房間完成一次撤權後的被動碰牆。三處程序中斷後重送，最後各有一筆碰撞、接觸效果與左翼根受器訊息。先撤權及側移牆兩組對照都未產生碰撞。此回合列受限範圍通過，第一輪的尺度與穿模結果繼續保留。[左翼尖驗收](docs/v2.37/Q_DRAGON_V48_TESTS_ZH-TW.md#左翼尖單房間碰牆)

On 2026-11-19 one guided left-wingtip contact after revocation passed the single-room acceptance. Three process interruptions and retries converged on one collision, one contact effect and one left-root receptor message. Both no-contact controls stayed clear. The original scale and overlap findings remain on record. [Left-wingtip acceptance](docs/v2.37/Q_DRAGON_V48_TESTS_EN.md#single-room-left-wingtip-wall-contact)

2026 年 11 月 21 日，重查 v48 原始模型、14 張底圖及署名，16 個檔案的 SHA-256 皆吻合。原尺度的封存右翼 −25° 在左翼試牆的鏡射位置全程未碰，最小間隙 19.00 mm。另設側牆後，三處中斷恢復都只送出一筆右翼根訊息，左翼根零筆。右翼 +25° 的同牆接觸仍是推算，待原網格取樣。[右翼鏡射與側牆](docs/v2.37/Q_DRAGON_V48_TESTS_ZH-TW.md#右翼鏡射與側牆)

On 2026-11-21 the original model, 14 reference PNGs and attribution matched all 16 source hashes. The recorded −25° right wing missed the mirrored wall by at least 19.00 mm. In a separate sidewall test, each of three interrupted runs recovered with one right-root message and zero left-root messages. Direct native sampling of the +25° same-wall prediction remains open. [Right wing mirror and sidewall](docs/v2.37/Q_DRAGON_V48_TESTS_EN.md#right-wing-mirror-and-sidewall)

## 1. v1.85 歷史設計範圍 / Historical v1.85 design scope

| 項目 / Area | 文件涵蓋 / Documented | 執行狀態 / Status |
|---|---|---|
| 正式需求 / Formal requirements | **R-01–R-170 = 170** | Approval is not implementation |
| R-01～149 | Referenced via history and issues; original private master **not public** | `SOURCE_COVERAGE_PARTIAL` |
| 核心問題 / Core problems | **60** entries (#01–#60) | Paper review, not new R |
| NEW 決議 / NEW decisions | **27** entries (NEW-01–27) | Some parameters pending |
| 候選盲點 / Candidate gaps | **36** (G61–G96) | `CANDIDATE`, not formal R |
| 歷史偏差 / Drift reconciliation | **20** (D01–D20) | Paper resolution, not tested code |
| 身體代理 / 24-DPB | 24 semantic/causal cards, recovered historical names | Some aliases ambiguous; no empirical calibration |
| v1.85 逐模組驗收 / Module checks | **48** proposed tests | **ALL NOT_RUN** |
| v1.85 跨系統驗收 / System checks | **20** proposed tests | **ALL NOT_RUN** |
| 較早測試 / Older historical checks | v1.84: 36; v1.83: 15; v1.82: 32; 144 previously located paper cases | **NOT_RUN**; do not sum as passes |
| 虛擬居民程式 / Working agents | No completed operational agent, WORLD/DPB simulator or scientific validation | `NOT_IMPLEMENTED` |

**重要 / Important:** Chinese v1.85 retains public cumulative chapters. English v1.85 and [six English historical translations](HISTORY_EN.md) provide substantial detail, **not an externally certified word-for-word equivalent**. The original hundreds-page private mother document and the full R-01–149 original clauses are not publicly reproduced.

## 2. 標籤定義 / Status glossary

| 標籤 | 中文 | English |
|---|---|---|
| `OWNER_APPROVED` / `APPROVED` | 人類已批准設計；**不等於已實作** | Design adopted, not implemented |
| `SPEC_READY` / `PAPER_CLOSED` | 紙面條文或歷史問題結案；**不是測試通過** | Paper/specification disposition, not a passed test |
| `ENGINEERING_CANDIDATE` / `PROPOSED` | 可再審查的算法、參數、方案 | Candidate, not a committed implementation |
| `NOT_RUN` | 測試未執行 | Acceptance test has not run |
| `NOT_IMPLEMENTED` | 功能尚未建成 | Function not implemented |
| `UNKNOWN` / `NOT_CALIBRATED` | 無充分數據或校準 | Evidence or calibration unavailable |
| `SUPERSEDED` | 後來批准的新決議取代舊說法，歷史仍保留 | Superseded, retained as historical evidence |

**測試編號注意 / Test ID namespace:** v1.85 的跨模組測試使用 `S01–S20`；但歷史 v1.84 的三層學習測試也使用 `S01–S06`。引用時必須寫 **`v1.85/S01`** 或 **`v1.84/S01`** 並附來源版本，**不能把同名編號當同一測試，也不能多算通過數**。 / Historical versions reuse some S-numbers; always qualify test IDs by version.

**歷史差異 / Historical example:** v1.82 still debated subjective death meaning, but v1.83 lets residents define it themselves. v1.84 lacked the complete 24-module name map, while v1.85 recovered candidate names; neither development means a physiological simulation has been tested.

## 3. 不可破壞的既有原則 / Existing boundaries

- **P-02:** 完整規劃後，**另行取得人類發起者明確批准**才可開發／部署自主智能體。文件整理不是批准開發。 / Separate final human authorization is necessary before agent coding/deployment.
- **自主生活 / No global life reward:** 禁止幸福、服從、主人滿意或局部 KPI 的隱性總分控制人格、意願、L-I 或人生史。局部技能測量不等於居民必須練習。
- **因果與真值 / Causality:** 幻想元素場 → WORLD 受力／光聲 → 24-DPB 感官 → 私人認知與記憶；不能用動畫指定成功或直接改寫思想。
- **隱私與法律 / Privacy and law:** 真實工具權限和居民私域獨立，合法刪除不得從備份回灌；這是**待實作架構**，不宣稱已能保證絕對技術隱私。
- **科學證據 / Evidence:** 24-DPB 代理與虛構魔法不構成人類生理、主觀意識或新現實物理定律的實證。

## 4. 原 v1.86 候選審查事項 / Historical v1.86 review candidates

**以下不是新 R，也不是授權實作 / These are proposed review priorities, not requirements or coding approval.**

1. **24-DPB semantic closure:** input/output, units, delays, validity domains, and two mixed historical aliases.
2. **MAG→WORLD→DPB→cognition:** single-accounted force, reachable senses, clock ordering, private experience provenance and negative controls.
3. **Q07 autonomous learning:** freely chosen goals, local motor updates, autobiography, and a firewall against QA scores modifying life choices.
4. **Q05 mana parameters:** define quantities/units/supply/absorption/storage/output from mechanics, without inventing pre-approved constants.
5. **Long-term history and resilience:** legitimate main writer, checkpoint recovery, lawful erasure non-resurrection, and model-upgrade attribution.
6. **Honest verification:** preserve distinct `NOT_RUN`, `UNKNOWN`, `FAILED` until real tests are authorized and performed.

## 5. 貢獻與署名 / Review and attribution

[中文導覽](START_HERE_ZH-TW.md) · [English guide](START_HERE_EN.md) · [Contribution guidance](CONTRIBUTING.md) · [GitHub Issues](../../issues)

**Credits:** GPT（ChatGPT）是主要技術設計整合、文件與譯寫協助者；匿名人類發起者提出問題、確立方向及批准決議。這不是 AI 法定著作權的認定，也不代表 OpenAI、DeepSeek 或 Anthropic 官方參與。

**License / 授權：** 現階段未制定全面重製與商業使用許可，公開閱讀不代表取得未聲明的許可。
