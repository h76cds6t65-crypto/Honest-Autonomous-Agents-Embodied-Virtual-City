# 模組依賴與工程位置

這是設計、離線代理與現有檔案的對照。部分介面只在規格中，尚無常駐城市服務。驗收範圍以 [PROJECT_STATUS.md](PROJECT_STATUS.md) 為準。

| 層 | 接收與產生 | 需要核對 |
| --- | --- | --- |
| WORLD | 事件、身分、授權、物件與世界時鐘 → 同步點與權威狀態 | 重送不重複施力、提交與回執分開、跨程序及停機可追溯 |
| 角色與房間 | 體型、骨架、姿勢、道具、幾何與材質 → 碰撞代理和實際表面 | 座標、尺度、鞋底、翼尾、掃掠、桌面、相對檔案依賴 |
| 物理與觸覺 | 接近、接觸、牽引、壓縮及放開 → 外力、耗散與候選受器事件 | 外皮、衣料、內皮、器官界面及延遲分開。幾何不能代填未知力值 |
| 生理 | 碰撞帳與世界供源 → 原 65 維及延伸狀態、24-DPB 功能代理 | ATP 支付、氧與代謝、熱、供體下界、量綱、跨時步守恆 |
| MAG | 有限場、吸收、普通 mana、結構質能 → 形態與外力候選 | 質量、動量、能量及接觸連續，撤權時序可追查 |
| 感知與自主 | 身體與獲准的環境線索 → 觀察、預測、記憶與行動候選 | 按居民隔離身分與私域。可拒絕、放棄、重看。未建立正式居民 |
| 交接與驗收 | 上述各層的輸入、輸出、負對照及版本 → 可核對的證據 | 原始資料、摘要、可復現性與散布權分欄 |

## 現在的檔案

- 根目錄放接續、狀態與歷史翻譯。[docs](docs/) 保留 v2.09、v2.34 至 v2.37 的研究、方程、決議及驗收。沿用既有 [代號](GLOSSARY.md)，不重編原需求。
- [assets/q-dragon](assets/q-dragon/) 與 [assets/m-dragon](assets/m-dragon/) 依角色、型別及版本辨識。`organs/v01` 到 `v06` 有相對依賴。`v14/base/`、`a04/`、`tests/`、`source/`、`credits/` 與 `reviews/` 都有用途。不要抽走單個場景或為美觀搬移。
- [manifests](manifests/) 保留按日期固定的原分支、路徑、模式及內容雜湊。[tools](tools/) 是獨立核對程式，[validation](validation/) 放輸出紀錄。`archive/20261213-public` 是 Git 分支，並非另一份大檔目錄。
- 新的跨模組實作才建立 `systems/`、`src/`、`tests/` 或 `benchmarks/`。獨立研究可放 `research/`、`experiments/` 和 `specifications/`。每項先列輸入、驗收與相依版本。角色用 `角色／體型／版本／用途`，同版的參考、素體、外觀、碰撞面、實驗副本各自識別。私人全名對照留在授權目錄。

## 儲存策略

既有 Git 歷史維持原狀。大型工作檔先按 SHA-256 比對既有內容與容器內成員，保留能重建原始位元組的清單。私人封存中的獨立分卷有固定清單、位移、長度與校驗值，只用於這次保全。後續做增量，避免為同一包反覆重傳。兩個倉庫同屬一個服務，仍有共同的帳號與供應商風險。

| 方法 | 選用條件與驗收 |
| --- | --- |
| Git 原生 | 小型文字、索引、原始碼和測試證據優先。保留舊物件，不重新提交相同模型。[大型檔案說明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| [Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage) | 持續變更的大型模型可另評估額度及可取得性。復原須驗實體位元組，只拿到 pointer 不合格。本基線無 LFS 指標。 |
| [Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) | 權利清楚的穩定整包可依版本附檔、列 SHA-256 與下載路徑。這次沒有發布新 Release。 |
| 獨立私有儲存 | 第三方、原始對話與未授權內容僅能在有權限的私人環境處理。下一個獨立保護點宜用另一個由持有人管理的離線或異地備份，另做還原演練。 |
