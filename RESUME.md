# 自成之境｜M 型龍娘工作接續

**2026-12-12（臺灣）· v14 · 橫膈膜 A04 與左腎 C01**  
[模型與下載](assets/m-dragon/v14/README.md) · [已發布驗收](assets/m-dragon/v14/Review.md) · [版本歷程](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commits/main/RESUME.md)

## 中斷後先確認

1. 先看本頁及最新一筆修改本頁的提交，再核對 `main`、`downloads/m-dragon-v14` 和本次候選檔的實際版本。檢視較新提交及未完成紀錄，保留其他人的修改。只要知道是本專案的 M 型工作，就能從這裡繼續。
2. 對照檔名、SHA-256、模型相依檔、影格範圍與結果筆數。檔案在、能重開、實測通過、已發布並讀回分別記錄。若只有敘述或截圖，列為待複驗。缺檔時退回最後有實物的版本，另存候選與失敗對照。
3. 先更新進行中的工作與第一個未驗項。長測試分段保存原始數據，續跑前核對輸入與缺格。每個可重現階段連同程式、結果、限制及下一步提交，從遠端讀回核對。更新本頁時保留舊證據和更正緣由。不要用本頁自己尚未產生的提交號作為收據。
4. 新對話可直接從本頁的「下一步」開始。若只拿到一個連結，請用 [main 上的固定入口](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/main/RESUME.md)。本頁協助恢復，平台中斷或尚未寫出的工作仍可能遺失。

## 下一步

**本輪進行中 · 第 162–169 格回升定位**。已核對主線 aec8d95 與下載版，v14 目錄一致，上一輪的 249 項校驗與 13 組證據檢查通過。[量測程式與中斷後的執行方法](assets/m-dragon/reviews/v14-a04-rebound/README.md)已保存。先用已發布的獨立場景從 97 格順播，逐格比對 99 格舊紀錄。另查接觸前後位置、原有 21 點、峰值換點與收回壓頭的對照。新診斷程式首次重播在第 108 格被比對攔下，原因及原始數據見上述量測記錄。已改回第 97 格基準重新執行。第 162→163 格峰值同在 4758，修正前位置移動約 0.000015 mm，內皮最近點卻移動約 1.364 mm。第 159–177 格峰值都在 4758。[同倍率內皮切面與回升分解](assets/m-dragon/reviews/v14-a04-rebound/README.md)已保存。原場景 99 格已逐欄相符。第 195 格比接觸對照多 2 對同塊、少 3 對跨塊交叉，已離線查到只交換三個頂點的三個座標末位即可重現。方向候選第 147 格最大殘留為 0.06411 mm，但同塊自交增加 27 對。固定壓頭 99 格完成，最大位移 0.000122 mm。方向候選第 162–169 格降至 0.05731–0.05728 mm。逐點記錄與重算結果已保存。方向候選首輪順播至 195 格結束，最大殘留 0.04393 mm，同塊自交 17,027 對。因工作環境中斷，候選完整表與鄰件核查需從第 97 格再行複驗。原三份模型不覆蓋。[獨立方向試驗檔](assets/m-dragon/v14/Pressure_A04_direction.blend)已保留。第一個方向候選第 97 格未通過，第二個已通過起始檢查。若中斷，先查看主線 `assets/m-dragon/reviews/` 下的回彈診斷記錄及最新提交，缺失的時序從頭重跑。

**上一輪已完成，保留候選與失敗對照。** [模型選擇、數據、四張圖與重播步驟](assets/m-dragon/v14/a04/README.md) · [校驗清單](assets/m-dragon/v14/SHA256SUMS.txt)。[主線套件 420b764](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/420b764aa3d4add5178ef9c422db7d9edc7a041c) 與 [下載分支 4d7227b](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/4d7227ba2089795d81e7d3b6b7ca8a5fb71f122d) 已同步，含 249 個清單項目及清單本身。兩邊的 v14 Git 目錄雜湊均為 `7688e0b01ed531550e98b4418aa2658056fb7501`。

**第一個未完成項**是第 162–169 格最大位移回升的定位。從第 97 格順播，在第 159–177 格逐格另存最大位移頂點、對應同一批 21 點的位移與接觸修正前後位置。確認峰值是否換點，再與固定壓頭對照、局部切面及第 195 格自交差異一起看。沿用同一試驗，另存診斷輸出，不改動既有三份模型。

後續再看 H06 胸廓定位樣板、其他鄰件和多處壓頭行程。四姿勢的同塊自交、不同塊交叉、其他器官受壓、整體穿模及反作用力仍各自待解。共同退讓只用於獨立試驗，在內皮、相鄰結構和回彈一起查清前，不直接套用到 104 件部件。

[新增的逐對追蹤](assets/m-dragon/reviews/v14-a04-recovery/README.md)已核對第 147 格兩組狀態不同的 20 對面。第 171 與 195 格固定 H08、F03 重測時，11 對在兩組都不相交、9 對在兩組都相交，未出現新的差異。當時兩組均仍有 H08 12,151 對、F03 8,376 對交叉。第 195 格 A04 同塊自交對照 17,023 對、共同退讓 17,025 對。這項補充追蹤在主線的 reviews 目錄，下載包的原始試驗資料維持不變。

### 恢復與驗證

2026-12-12 從 GitHub 全新取回下載分支。249 項 SHA-256 全數吻合，清單本身的 SHA-256 為 `ee3d42e9a1c4afee073992f968adec76f8e59cf98b8eab0c2c30117bfdf31718`。13 組結果檢查與 12 項接續測試通過。Blender 5.2.3 重開下載候選，輸出的場景清冊與發布檔逐位元組一致。

在專案根目錄核對兩個遠端版本。下載分支的根目錄應和主線 v14 子目錄一致。若進度又前移，先看新提交與下方歷史基準的差異。

```sh
git fetch origin refs/heads/main:refs/remotes/origin/main refs/heads/downloads/m-dragon-v14:refs/remotes/origin/downloads/m-dragon-v14
git rev-parse origin/main:assets/m-dragon/v14 'origin/downloads/m-dragon-v14^{tree}'
python3 assets/m-dragon/v14/a04/checkpoint.py
python3 assets/m-dragon/v14/a04/test_checkpoint.py
```

只拿到整包時，解壓後在含 `base/` 的目錄執行 `python3 a04/checkpoint.py`。需要重新求值時，按[重播說明](assets/m-dragon/v14/a04/README.md)使用獨立輸出目錄。重用完成且校驗相符的階段。缺格或上游資料變動時，重跑受影響的完整時序。壓放從第 97 格開始，直接跳到第 108、114 格所得 485、496 對，與順播 454、654 對不同。

這次實際在環境重開後，從 [ccef1ab](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/ccef1aba77e3b12e34336fe81548d82b475a2911) 讀回兩份模型及三組結果，舊清單 211 項相符。左腎同步試驗重跑的 JSON 完全一致。另測試完整階段重用、刪除跳格診斷副本第 114 格再執行，復原檔與原檔逐位元組相同。12 項接續測試通過。這些步驟可協助找回已保存進度，未送出的內容仍有遺失風險。

### 本輪已核對的範圍

- [可動候選](assets/m-dragon/v14/Dragon_M_v14_A04.blend) SHA-256 為 `48d3ba4f00c88ceb07d17d5d61942f325cc4f4decd63cffadd990d4a27982ba3`。保留同層 `base/`。Blender 5.2.3 開檔可讀取 104 件、30 根骨、五個相依模型庫與兩張封裝貼圖。只更動 A04 的接觸節點，在 Weld 前分攤一次位移。原總裝、單件及系統檔均保留。
- [動作](assets/m-dragon/v14/a04/results/motion.json)共 112 個不同時點，含 1–97 整格與第 44–49 格間的 15 個額外時點，A04 對內皮無穿越或整塊外移。第 45、48 格已包含。[四姿勢](assets/m-dragon/v14/a04/results/poses.json)其餘 103 件共 412 次比對相符。A04 配對交叉數維持原值。前彎同塊自交由 29,179 降至 21,936 對，和前次摘要相差 2 對，差異成因未核定。未宣稱重跑原版 9,506 筆。
- [左腎 C01 壓放](assets/m-dragon/v14/a04/results/kidney.json)第 97–147 格與 A04 同步測，兩者都無內皮穿越、外側連通塊或彼此穿越。左腎峰值縮短 15.728 mm。A04 最大位移為 0.32565 mm，[壓頭收回的對照](assets/m-dragon/v14/a04/results/neutral.json)為 0.000122 mm。只能確認幾何反應。
- [單獨壓 A04](assets/m-dragon/v14/Pressure_A04.blend) SHA-256 為 `f2ae9e35a5d8a1d75cad96aa784edb2fbde613f35f66139941caeb40bf77ab2c`。前次完整場景未取回，本輪另選位置。[51 格](assets/m-dragon/v14/a04/results/local.json)中穿越內皮由 15 格降至 0 格，最大位移由 20.52 增至 26.55 mm。第 147 格最大殘留由 0.04458 增至 0.83366 mm。[99 格順播](assets/m-dragon/v14/a04/results/extended.json)前 51 格一致，第 195 格兩組全體最大殘留均為 0.04393 mm。第 147 格超過 0.1 mm 的 [21 點](assets/m-dragon/v14/a04/results/recovery.json)，到第 195 格最大殘留 0.000740 mm。
- [固定鄰件篩檢](assets/m-dragon/v14/a04/results/screen.json)六格對 103 件，原九組相交仍在，無新增組合。[H08、F03 按原設定逐格重算](assets/m-dragon/v14/a04/results/moving.json)各 51 格位移均為 0，六格交叉和固定時相同。第 114 格 H08 淨增 271 對，其實有 5,126 對新增、4,855 對消失。F03 淨增 51 對。[相交面差異](assets/m-dragon/v14/a04/results/pairs.json)供定位。尚未雙向求解器官間受力。

## 已確認的起點

- [主線 6c94379](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/6c943798dc09eab1332f42a4702bac77c88b019a) 與 [下載版 b55329c](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/commit/b55329cac38b6aac513414c1d3c0315a2e696a67) 的 v14 已收窄 A04 寬、深各 5%，局部餘量 1.75 mm。下載版選取的 72 個檔案已按清單核對，含總裝、五個相依模型庫、程式與量測。總裝 SHA-256 為 `67340acfa45f3867dbf92ce2deb6d0fc47b844ceb29b0450cdd49901531d1c37`。
- 既有報告的 98 件 × 97 格共 9,506 筆，包含沿用及重測。六件眼部與表面層另按各自邊界核對。前彎 A04 仍有同塊自交 29,179 對。離線分攤一次的 21,937 對來自不同處理階段。[第 97–147 格的既有壓放](assets/m-dragon/v14/measurements/pressure.json)測的是左腎。
- **前次工作摘要，原場景尚未取回**。可動分攤曾記錄第 45、48 格無內皮穿越，前彎同塊自交 21,934 對。另一次 A04 局部壓放報告為 51 格中有 14 格穿越，持壓時長三角面中段穿出，第 114 格 308 對，擴大退讓區後報告為 0 對、51 格皆無穿越，最大位移 19.56 mm，第 147 格殘留 0.058 mm，切面圖已製作。以上未在這兩個公開版本找到對應成套證據。不可據此宣告已發布，也不可套用左腎的數據。

## 延續原意

保留 M 型 180 cm 的外觀和骨架，按 Q 型流程調整器官與隨骨架活動的內皮，分開驗收白模、衣物、內皮與 104 件部件。單看白模時脫離衣物，多鏡位檢查身體、內皮與器官，保留部件、10 組系統、原圖、修形前後和失敗案例。公開已具公開條件的檔案，保留來源署名與簡明入口，私人內容不放入公開庫。

分開記錄內皮穿越、整塊外移、同塊自交、部件間交叉、接口與回彈。零穿越無法證明全身無穿模、連續時間無碰撞或材料符合生理。白模摺面、內外包絡自交、胸廓定位樣板及未驗器官仍須追蹤。後續房間與全身觸覺的物理面和受器圖分開驗收，維持 P-02 研究邊界。
