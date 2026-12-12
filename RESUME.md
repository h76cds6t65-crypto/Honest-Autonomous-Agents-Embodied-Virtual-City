# 自成之境｜M 型龍娘工作接續

**2026-12-12（臺灣）· v14 · 橫膈膜 A04 與左腎 C01**  
[模型與下載](assets/m-dragon/v14/README.md) · [已發布驗收](assets/m-dragon/v14/Review.md) · [版本歷程](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commits/main/RESUME.md)

## 中斷後先確認

1. 先看本頁及最新一筆修改本頁的提交，再核對 `main`、`downloads/m-dragon-v14` 和本次候選檔的實際版本。檢視較新提交及未完成紀錄，保留其他人的修改。只要知道是本專案的 M 型工作，就能從這裡繼續。
2. 對照檔名、SHA-256、模型相依檔、影格範圍與結果筆數。檔案在、能重開、實測通過、已發布並讀回分別記錄。若只有敘述或截圖，列為待複驗。缺檔時退回最後有實物的版本，另存候選與失敗對照。
3. 先更新進行中的工作與第一個未驗項。長測試分段保存原始數據，續跑前核對輸入與缺格。每個可重現階段連同程式、結果、限制及下一步提交，從遠端讀回核對。更新本頁時保留舊證據和更正緣由。不要用本頁自己尚未產生的提交號作為收據。
4. 新對話可直接從本頁的「下一步」開始。若只拿到一個連結，請用 [main 上的固定入口](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/main/RESUME.md)。本頁協助恢復，平台中斷或尚未寫出的工作仍可能遺失。

## 下一步

**進行中，尚未放行**。[可動候選](assets/m-dragon/v14/Dragon_M_v14_A04.blend) 已由 [建置程式](assets/m-dragon/v14/a04/build_live.py) 從下列主檔獨立重建，存檔後以 Blender 5.2.3 讀回取樣。SHA-256 為 `48d3ba4f00c88ceb07d17d5d61942f325cc4f4decd63cffadd990d4a27982ba3`。須保留同層 `base/`。只更動 A04 的接觸節點，先求原位移，再於 Weld 前分攤一次。原下載版保留。

已重新開啟 [9828af5 的可動候選](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/9828af5bc7fcb74458ae828e7df46ebcc1dc3b89)。A04 在 [1–97 格](assets/m-dragon/v14/a04/results/motion.json) 逐格檢查，穿越與外側連通塊為 0。[左腎壓放 97–147 格同步量測](assets/m-dragon/v14/a04/results/kidney.json) 顯示 A04 與 C01 均無內皮越界或互穿，C01 各格的位移和縮短量符合主檔舊表。A04 相對初始格的最大位移 0.32565 mm。[無負載對照](assets/m-dragon/v14/a04/results/neutral.json) 最大位移 0.000122 mm。共享內皮下的幾何變化無法證明器官間的傳力。

[第 44–49 格每四分之一格](assets/m-dragon/v14/a04/results/motion.json) 共 21 個時點（含 6 個重複整格），均無穿越或外側連通塊。[四姿勢比較](assets/m-dragon/v14/a04/results/poses.json) 的其餘 103 件 × 4 均逐項吻合，A04 配對交叉計數皆不變。前彎同塊自交由 29,179 降至 **21,936** 對。與舊摘要相差 2 對，採此次存檔複測值，差異成因未核定。[三視角對照](assets/m-dragon/v14/a04/views/A04_folds.png)

**恢復紀錄**。本輪環境重開後已從提交 [ccef1ab](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/ccef1aba77e3b12e34336fe81548d82b475a2911) 復原兩份模型及三組完整結果，原 v14 的 211 個檔案按舊清單核對相符。新增 [檢查程式](assets/m-dragon/v14/a04/checkpoint.py) 與 [分段重跑程式](assets/m-dragon/v14/a04/replay.py)。在 v14 根目錄執行 `python3 a04/checkpoint.py` 會列出缺項。尚未完成的整段模擬從起始格重播，不能從最後一張圖推算回彈。此次另存 [跳格實驗](assets/m-dragon/v14/a04/results/sparse.json)，第 108、114 格分別得到 485、496 對，順播相同兩格為 454、654 對。差值有正有負，跳格不併入正式驗收。

[獨立壓放場景](assets/m-dragon/v14/Pressure_A04.blend) 的壓頭位置由本輪另選，前次設定未取回。[第 97–147 格順播](assets/m-dragon/v14/a04/results/local.json) 由 15 格穿越降至 0 格，但第 147 格最大殘留由 0.0446 增到 0.8337 mm，[21 個頂點仍超過 0.1 mm](assets/m-dragon/v14/a04/results/residual.json)。[六格固定鄰件篩檢](assets/m-dragon/v14/a04/results/screen.json) 未出現新組合，原有九組相交仍在，H08 於第 114 格增 271 對。先確認延長至第 195 格的重播，前 51 格須與原檔一致，再同步更新下載版、校驗清單與圖表。

## 已確認的起點

- [主線 6c94379](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/6c943798dc09eab1332f42a4702bac77c88b019a) 與 [下載版 b55329c](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/b55329cac38b6aac513414c1d3c0315a2e696a67) 的 v14 已收窄 A04 寬、深各 5%，局部餘量 1.75 mm。下載版選取的 72 個檔案已按清單核對，含總裝、五個相依模型庫、程式與量測。總裝 SHA-256 為 `67340acfa45f3867dbf92ce2deb6d0fc47b844ceb29b0450cdd49901531d1c37`。
- 既有報告的 98 件 × 97 格共 9,506 筆，包含沿用及重測。六件眼部與表面層另按各自邊界核對。前彎 A04 仍有同塊自交 29,179 對。離線分攤一次的 21,937 對來自不同處理階段。[第 97–147 格的既有壓放](assets/m-dragon/v14/measurements/pressure.json)測的是左腎。
- **前次工作摘要，待取回或重測**。可動分攤曾記錄第 45、48 格無內皮穿越，前彎同塊自交 21,934 對。另一次 A04 局部壓放報告為 51 格中有 14 格穿越，持壓時長三角面中段穿出，第 114 格 308 對，擴大退讓區後報告為 0 對、51 格皆無穿越，最大位移 19.56 mm，第 147 格殘留 0.058 mm，切面圖已製作。以上未在這兩個公開版本找到對應成套證據。不可據此宣告已發布，也不可套用左腎的數據。

## 延續原意

保留 M 型 180 cm 的外觀和骨架，按 Q 型流程調整器官與隨骨架活動的內皮，分開驗收白模、衣物、內皮與 104 件部件。單看白模時脫離衣物，多鏡位檢查身體、內皮與器官，保留部件、10 組系統、原圖、修形前後和失敗案例。公開已具公開條件的檔案，保留來源署名與簡明入口，私人內容不放入公開庫。

分開記錄內皮穿越、整塊外移、同塊自交、部件間交叉、接口與回彈。零穿越無法證明全身無穿模、連續時間無碰撞或材料符合生理。白模摺面、內外包絡自交、胸廓定位樣板及未驗器官仍須追蹤。後續房間與全身觸覺的物理面和受器圖分開驗收，維持 P-02 研究邊界。
