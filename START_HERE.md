# 自成之境｜從這裡接續

## 2026-12-21　M14 右臂重播與獨立足部試件

月光書房 v0.6 仍為正式基線。初開、重開各 147 筆，6,468 組計數相符，沒有缺測。舊版 46 組簽章仍待解，v0.7 未恢復。本輪未更換居民身體、器官、原場景或授權，P-02 維持。下方較早日期為歷史紀錄。

隔離候選在 147 格只測兩件衣物的五項指標。八件右袖已重播 23 格，1,012 項交叉計數命中。另以單執行緒重播其中 9 格，396 項吻合。81 組網格中 76 組原始資料相同、5 組經重排可逐點逐面對應。這批結果只限候選。服裝正式驗收 FAIL。

Humanoit 靜態頁及選定公開模組可用。合成試件 GLB 保留 7 骨與五趾蒙皮，OBJ 僅幾何。布片支撐測試為 61 個時刻，未驗連續碰撞。320 N 試載屬獨立準靜態模型。完整人物啟動缺私人資產。獨立 FEM 局部細分降低 20 組累積衝量誤差，硬壓板瞬時反力收斂仍 FAIL。Robotic 僅離線檢查，未部署。

[右臂重播](validation/20261221-arm.md) · [足部與 Humanoit](research/foot/README.md) · [軟組織](research/tissue/README.md) · [可選網路防護](research/deployment/README.md)

**接續位置**　先在隔離副本排查第 90 格蝴蝶結對泡袖、131 和 160 格泡袖自交，對照 107～109 格荷葉邊形變與肩部體積。控制退步後補足其餘 124 格八件全項與重開。足部接著測後足、前足鉸接和足趾對足弓的影響，軟組織續查初觸反力。

## 2026-12-20　月光書房量測完成，衣物驗收仍未通過

原版 v0.6 的 147 格已取得初開與重開各 147 筆，6,468 組交叉計數一致。未缺測。89 格有衣物與身體相交，全部 147 格各有自交與異件交叉。98 組原始簽章差異中有 52 組的有向表面比對相符，46 組仍待查。v0.7 仍未恢復。保留原場景與原始反例。

[逐格彙整](validation/20261220-sleeve.json) · [獨立軟組織試件](research/tissue/README.md) · [TITS 來源查核](research/tissue/SOURCES.md) · [授權與例外](RIGHTS.md)

先在 125 格袖帶與荷葉邊定位摺線和間距，對照 109 格肘部。並以軟組織試件定位首次接觸時刻，檢查瞬時力與衝量，通過後再接衣物傳力。

---

以下依原日期保留。舊文中的缺測數和待辦順序以本頁上方為準。

**2026-12-20　授權入口**　[MITNC-1.0](LICENSE) 僅適用於發起者可以授權的公開原創部分。查看[適用範圍](RIGHTS.md)、[第三方清冊](LICENSE_REGISTRY.md)及[貢獻流程](CONTRIBUTING.md)。

## 2026-12-14　換機或中斷後先核對版本

先讀本頁、[LATEST.json](LATEST.json) 和 [WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)。核對遠端 `main` 與 [固定還原點](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/864138c0fbae2b6d5f9e98eb4290db66e4bb8a03)。依 [恢復流程](RECOVERY_GUIDE.md) 取得 1,158 個公開檔案與七分支歷史。授權持有人再讀私人同名入口取得配對檔案。新的 [SHA-256 清單](validation/20261214-public.sha256) 核對的是固定提交，後續的驗證收據與說明在主線。

[本次核對](validation/20261214-restore.json) 已檢查完整檔案樹並讀回增量。上次完整還原的範圍為 1,191 個已盤點來源。這次重新下載時工作區中斷，沒有再次完整匯出。保留全部原件，[清理判定](STORAGE_CLEANUP.md) 不變。研究從月光書房 v0.6 接續，首個缺測為 `initial-109`。

### 2026-12-14　保留 v0.6 原權重

[右袖對照](validation/20261214-sleeve.json) 已完成四組控制網格試算與重跑。右肩泡袖有左上臂權重，候選試著把該部分轉到右上臂。147 格中有 111 格至少一種設定的身體交叉或泡袖自交增加。候選未寫回，下一輪先核對 Blender 5.2.3 LTS 的 109、125、90 格。原 v0.7 仍是中途報告。

自主數位居民與具身世界研究計畫，以星庭的一間房間起步。希望居民能依自身記憶、身體狀況與觀察做決定，也能拒絕。工程測試分數不作為居民的人生目標。P-02 沿用，現階段只做經允許的隔離研究。

## 換對話、換模型或接手程式

1. 先讀本頁，再讀 [LATEST.json](LATEST.json) 和 [WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)。核對遠端 `main` 的完整提交號、工作樹與該版標明的證據提交。交接文件的提交可以比證據新。
2. 先確定要接的工作。有 M 型、房間、觸覺或器官時，接讀 [RESUME.md](RESUME.md) 與其中的失敗對照。研究規格從 [CURRENT_STATUS.md](CURRENT_STATUS.md)、[v2.37](docs/v2.37/README_ZH-TW.md) 及其歷史引用往回找。舊版的 [雙語入口](START_HERE_ZH-TW.md) 和原文保留。
3. 從 [工程狀態](PROJECT_STATUS.md) 找到測試範圍，從 [證據](VERIFICATION_INDEX.md) 找到能重跑的版本。材料不全就按 [恢復流程](RECOVERY_GUIDE.md) 檢查。把「可取得」「實際跑過」「通過哪一項」分開。
4. 每輪動工前寫下目標、輸入提交與校驗值、首個缺測案例。長跑按格、事件或時間段保存中間結果，記下最後一筆成功回讀的位置。只在新候選副本動手。依序實作、測試、驗收、優化、上傳、從固定提交讀回、更新交接。有失敗就保留輸入及結果。若進行中斷，先查遠端是否已提交過該批。

## 現在能從哪裡重啟

先分清外部接觸事件與內部穿模。原紀錄的 57 個 CLEAR 格中有 22 格仍有身體和袖件交叉。先看 [對照與限制](VERIFICATION_INDEX.md) 再開啟 v0.6。持有人從私人接續頁查逐格還原工具，實際 Blender 測量尚未開始。

2026-12-13 已在獨立空目錄還原 [本批已盤點的 1,191 筆來源](validation/20261213-recovery.json)，再以離線包復驗。持有人請從私人封存的三份同名接續文件找到 `RESTORE_RECEIPT.json` 的固定資料提交。原始對話、v0.7 與部分權利證據仍有缺口，[不可自動清理](STORAGE_CLEANUP.md)。

- 公開歷史的獨立還原點為 [2026-12-13 封存提交](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/902165e564ac7169ca5531a10c6637b09c2b9771)。包括原有七條分支。若只取 `main` 的 ZIP，會漏掉其他分支及歷史物件。
- 研究文件到 v2.37，Q 型到 v49 內皮 v06，M 型到 v14 與 A04 分支試驗。月光書房能重播到 v0.6。v0.7 留有過程紀錄，沒有可驗收的完整成果包。
- 公開資料不足以還原所有私人原件。持有人可在授權的私人封存內查 `catalog.json` 與 `restore.py`，對照公開封存 SHA。公開文件不放私人位置、憑證、對話原文與未獲散布許可的素材。缺權限時仍能先做公開還原與 A04 複驗。

## 導覽

[研究順序](ROADMAP.md) · [模組與路徑](ARCHITECTURE.md) · [決議及理由](DECISION_LOG.md) · [已知缺陷](KNOWN_ISSUES.md) · [缺件](MISSING_ASSETS.md) · [變更](CHANGELOG.md)

[資產索引](ASSET_MANIFEST.json) · [原素材表](ASSETS.md) · [署名與權利](LICENSE_REGISTRY.md) · [備份索引](BACKUP_MANIFEST.json) · [清理限制](STORAGE_CLEANUP.md)
