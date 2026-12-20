# 工程狀態與驗收邊界

## 2026-12-21　接續索引

[右臂重播](validation/20261221-arm.md) · [足部與 Humanoit](research/foot/README.md) · [軟組織](research/tissue/README.md) · [可選網路防護](research/deployment/README.md)

右袖候選已核對 23 格，服裝仍未通過。足部為獨立試件，角色載入仍缺私人資產。詳見 [最新進度](LATEST.json)。

[本批保全](validation/20261213-recovery.json) 已由兩庫及測試用離線包分別恢復。已知缺件及未核授權不因還原而結案。工程測試沿用下表。

以下分級表示本輪持有的證據。`VERIFIED_OFFLINE` 只表示在指定條件實際執行，可包含觀察到的失敗。`REPORTED_UNVERIFIED` 表示有既往報告，本輪未獨立重做。`NOT_RUN` 只針對指定試驗。歷史的 PASS、FAIL、PASS_WITH_SCOPE 與原始報告照存。

| 工程 | 證據等級 | 已有依據與局限 |
| --- | --- | --- |
| 版本保存 | VERIFIED_OFFLINE | 七條分支、207 個原提交的物件圖、1,789 筆路徑與歷史 blob 已在新目錄核對。見[測試證據](VERIFICATION_INDEX.md)。 |
| WORLD 與多時間尺度 | VERIFIED_OFFLINE | 本輪由還原包重跑 W34-01～10，歷史與新跑對帳各 39/39。限單機一房間、交易重送、中斷、86,400 秒模擬與恢復對照。跨主機、長期漂移及實際城市尚待驗。 |
| 原版 65 維碰撞 | VERIFIED_OFFLINE | 由備份重建離線環境，重跑 C32-08 去重 32/32 和包內 C32-03 回歸 37/37。 |
| 其餘 65 維與延伸模型 | REPORTED_UNVERIFIED | 保留 30D、54D、65D 來源鏈與差異。C32-03～10 的有限碰撞、去重與長時配對不能推廣到任意形態與負荷。 |
| 24-DPB、ATP、氧循環與熱 | REPORTED_UNVERIFIED | C32-11～13 分列供體下界、原版微負值、耗散與熱帳。C32-14 兩輪整體 FAIL，氧分布與熱缺口待處理。 |
| WORLD × MAG | REPORTED_UNVERIFIED | C32-15～18 涵蓋單軸尺度、翼尾根、撤權、橢球掃掠。有限資源、結構質能轉換與真實網格變形仍有待驗。 |
| Q 型 | REPORTED_UNVERIFIED | [v48 原件](assets/q-dragon/v48/ATTRIBUTION.md) → [v49 內皮 v06](assets/q-dragon/v49/organs/v06/README.md)。104 件、16 個固定姿勢及 13 格動作共 3,016 組曾做範圍檢查。指端四點法線厚度仍未核定。 |
| M 型 v14 | VERIFIED_OFFLINE | 本輪核對下載版 250 筆雜湊、A04 證據與 12 項恢復測試。前彎仍有 21,936 對同塊自交。全身重算、鄰件動態及衣料未驗收。 |
| 月光書房與臥房 | VERIFIED_OFFLINE | 2026-12-20 月光書房 v0.6 初開和重開均已量測。89／147 格身體交叉，46 組網格簽章待查。衣物驗收 FAIL。[對照](validation/20261220-sleeve.json) |
| 軟組織與神經提議 | VERIFIED_OFFLINE | [合成材料試件](research/tissue/) PASS_WITH_SCOPE。瞬時力誤差、真實衣物、解剖校準與神經加速仍待解決。原版 TITS 未執行。 |
| v0.7 袖、掌、布、杯 | REPORTED_UNVERIFIED | 中途報告仍有袖件交叉，交付包缺失。接續用 v0.6。 |
| 歷史外觀 | VERIFIED_OFFLINE | 從 v2.02 包核對七張來源圖、三型九筆關聯和主文內九張圖片。只驗證檔案來源。 |
| 三角色各 Q／S／M 的全套可動模型 | REPORTED_UNVERIFIED | 歷史三視圖、素體、補繪、建模、測試是不同資產。已能檢查的資料見[索引](ASSET_MANIFEST.json)，九套完整可動模型尚無驗收依據。 |
| 自主居民、身分、感知、記憶、私域、星庭 | NOT_RUN | 保留需求、隔離算例與原決議。正式自主居民及整城聯合生活尚未開展，遵守 P-02。 |

詳見 [原始狀態頁](CURRENT_STATUS.md) 與 [歷史反例](KNOWN_ISSUES.md)。備份是否可還原見 [備份清單](BACKUP_MANIFEST.json)，不改變本頁任何工程驗收結論。

## 右袖更新

控制網格與候選對照為 VERIFIED_OFFLINE，未採用候選。[四組試算](validation/20261214-sleeve.json) 保留原有幾何差異。使用 Blender 5.2.3 LTS 開啟交付場景並重算的部分仍為 NOT_RUN。其餘子系統驗收不變。
