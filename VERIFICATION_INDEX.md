# 驗證索引

2026-12-13。輸入及可重跑指令見 [恢復流程](RECOVERY_GUIDE.md) 和 [備份清單](BACKUP_MANIFEST.json)。每格只涵蓋列出的試驗。

| 試驗 | 本輪結果 | 證據 |
| --- | --- | --- |
| 原始公開 Git → 新下載的封存分支 | VERIFIED_OFFLINE。`git fsck --full` 通過。用全部七個父提交核對物件類型、長度、Git SHA-1、內容 SHA-256 及路徑。逐分支重建全部檔案並讀回。 | [實測輸出](validation/20261213-restore.json) · [固定索引](manifests/20261213-public.json) · [驗證程式](tools/restore_snapshot.py) |
| 既存 SHA256SUMS | M v13 主線與下載版各 155/155，M v14 各 250/250，Q 器官 v01 為 131/131。v02 在原提交是 162/162，封存日主線 160/162。 | [本輪六處校驗輸出](validation/20261213-checksums.txt) · [v02 變動](validation/20261213-v02.json) |
| M v14 A04 | VERIFIED_OFFLINE。檢查已存場景、時序、對照與結果，12 項中斷和錯誤輸入測試通過。沒有執行新的網格求解。 | [完整輸出](validation/20261213-a04.txt) · [原始試驗](assets/m-dragon/v14/a04/README.md) |
| 公開 Blender 結構 | VERIFIED_OFFLINE。依內容辨識 392 個不同模型檔，讀取壓縮資料、區塊邊界、SDNA 與 ENDB。 | [按 SHA-256 記錄](validation/20261213-blend-frames.json) · [程式](tools/blend_structure.py) |
| 房間與右臂 | VERIFIED_OFFLINE。私人遠端取回 10 卷及影片，獨立還原兩包與影片共 56,295,733 bytes。v0.5 核對 65 筆及探針恢復。v0.6 核對 45 筆，三段事件和保存值相同，9/15 交叉照實重現。 | [既有範圍](RESUME.md)，完整回讀記錄只存於私人封存。 |
| 角色圖包 | VERIFIED_OFFLINE。七包既有內部校驗共 46/46。只證明本次包內的內容。 | 原圖與補繪的差異見 [缺件](MISSING_ASSETS.md)。 |
| WORLD 重播 | VERIFIED_OFFLINE。從私有還原包執行 W34-01～09，W34-10 另用原有與新跑資料各得 39/39。 | [離線驗收](validation/20261213-offline.json) |
| 原始 65D 碰撞 | VERIFIED_OFFLINE。另建 CPython 3.12 虛擬環境，15 個 wheel 的 SHA-256 與鎖定清單相同。離線安裝後相依性檢查通過，C32-08 為 32/32，包內 C32-03 回歸 37/37。 | [離線驗收](validation/20261213-offline.json) |
| 右袖覆蓋率 | VERIFIED_OFFLINE。合併既有兩組報告，75 個重疊值一致，1,176 個格與部件組合有 780 個已記錄、396 個缺測。另做 6 項小型測試。 | [程式](tools/sleeve_evidence.py) · [統計](validation/20261213-sleeve.json) · [測試](validation/20261213-sleeve-tests.txt) |
| 其他既往測試 | REPORTED_UNVERIFIED。已保存的程式和測試結果與重新完整執行分開記錄。 | [歷史驗收頁](CURRENT_STATUS.md) · [問題清單](KNOWN_ISSUES.md) |
| 重新開啟及完整求解 | v0.6 在此環境的舊 Blender 開檔失敗。對應版本的全身動作、力學與完整居民聯測為 NOT_RUN。 | [環境限制](KNOWN_ISSUES.md) |

驗收狀態與備份狀態各自追蹤。上傳回應只可登記為 `UPLOADED_UNVERIFIED`。必須取得指定遠端提交並逐一核對內容才是 `REMOTE_VERIFIED`。由備份獨立還原並驗證相應範圍後才是 `RESTORE_VERIFIED`。`LOCAL_ONLY`、`MISSING` 與 `LICENSE_PENDING` 另列，權利待確認可以與成功的私人還原並存。

## 如何複查右袖資料

持有 v0.6 原包時，從公開工程根目錄執行下列指令，`ROOM_V06_ZIP` 為該包路徑。`--out` 須是新資料夾。沒有原包仍可執行第二行的合成資料測試。

```sh
python3 -B tools/sleeve_evidence.py "$ROOM_V06_ZIP" --out sleeve-audit
python3 -B -m unittest discover -s tools -p 'test_sleeve_evidence.py' -v
```

輸出的 CSV 每列保留影格及八件袖子計數，未量測欄位留空。`CROSSING` 至少一件有交叉。`CLEAR_AT_SAMPLE` 只代表該格八件對身體均為零。`UNRESOLVED` 表示量到的五件均無交叉，另外三件未量。袖件之間、自交及連續掃掠未由這份資料判定。

## 2026-12-13 原件還原複驗

從兩庫的固定提交重新取回。私人目錄的 388 卷、獨立物件及公開庫歷史提供的 289 個不同 blob，重建了 1,191 筆路徑、962 種內容、6,245,583,902 bytes。先逐件寫入和讀回，再於同一空目錄重建，另行遍歷核對路徑、位元組、SHA-256 與 Git blob ID。最後重新匯入兩份 Git bundle，完整性檢查及離線還原均成功。已核對私人收據並按來源重產清理表，逐位元組相符。

[公開摘要](validation/20261213-recovery.json) 只表示列明範圍。逐卷和逐檔證據由有權限者在私人封存核對。尚無持有人在其他地點長期保管副本的證據。

## 2026-12-14 右袖對照

[彙整結果](validation/20261214-sleeve.json) 將線性及雙四元數變形各配兩種三角扇起點。以歸檔的手肘與手腕位置驅動模型控制點。2026-12-13 從固定提交取回並重跑四組，逐格及彙整結果逐位元組相同。10 項測試通過。2026-12-14 再讀四組原始資料，解壓後核對摘要。以影格號配對，12 種改壞資料均遭拒絕，反轉列序不影響結果。

- 對 780 個既有身體對袖件紀錄，四組均檢出原有的 56 個陽性，亦額外檢出 229 或 254 個陽性。原始缺測 396 個位置仍空缺。
- 候選在第 84、88、125、168、169 格都增加身體交叉，另有 16 格在四組皆增加自交。僅 36 格符合四組都無增加且至少一項減少的篩選條件。這些格仍可能有交叉。
- VERIFIED_OFFLINE 僅涵蓋簡化幾何、歷史紀錄和比較。Blender 5.2.3 LTS 的場景重開、動作與修改器、全身穿衣、連續掃掠和力學均為 NOT_RUN。

## 外部訊號與內部幾何分開驗收

[2026-12-14 量測對照與工具測試](validation/20261214-phase.json)。在中斷後的獨立執行環境重新取回原版 v0.6，重組 ZIP，核對整包與 45 個成員的 SHA-256。三段的訊號、測量目標、間隙、最接近層和受器欄位一致。15 份錯誤測試資料均被拒絕。跨四組試算逐一核對 3,120 個來源值。

| 對牆或桌的事件 | 已見身體與衣袖交叉 | 當格八件均未見交叉 | 有缺測且未判定 |
| --- | ---: | ---: | ---: |
| CLEAR | 22 | 2 | 33 |
| BEGIN | 2 | 1 | 0 |
| HOLD | 16 | 1 | 25 |
| SLIDE | 11 | 2 | 29 |
| END | 0 | 0 | 3 |
| 合計 | 51 | 6 | 90 |

逐格接續核心使用合成資料，初開與重開各 147 筆，每筆 44 個計數。第 139 筆後重送，索引與不中斷時相同。拒絕 18 次測試錯誤。另在模擬檔案介面驗證重送和衝突。Node 原生檔案操作、Blender 修改器、真實重開、受力與布料傳力皆未在該輪驗收。
