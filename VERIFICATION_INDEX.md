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
| W34、C32 等既往測試 | REPORTED_UNVERIFIED。已保存的程式和測試結果與重新完整執行分開記錄。 | [歷史驗收頁](CURRENT_STATUS.md) · [問題清單](KNOWN_ISSUES.md) |
| 重新開啟及完整求解 | v0.6 在此環境的舊 Blender 開檔失敗。對應版本的全身動作、力學與完整居民聯測為 NOT_RUN。 | [環境限制](KNOWN_ISSUES.md) |

驗收狀態與備份狀態各自追蹤。上傳回應只可登記為 `UPLOADED_UNVERIFIED`。必須取得指定遠端提交並逐一核對內容才是 `REMOTE_VERIFIED`。由備份獨立還原並驗證相應範圍後才是 `RESTORE_VERIFIED`。`LOCAL_ONLY`、`MISSING` 與 `LICENSE_PENDING` 另列，權利待確認可以與成功的私人還原並存。
