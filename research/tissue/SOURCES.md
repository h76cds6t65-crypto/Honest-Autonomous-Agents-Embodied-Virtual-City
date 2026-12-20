# TITS 與相關技術核對

2026-12-20。按來源分層，未複製任何外部模型、權重、程式或展示素材。下列第三方連結不納入本庫的 [MITNC 授權](../../RIGHTS.md)。

## A　可以追溯的展示

RESB／@Ubaste_the_cat 的 [原貼文識別碼 2133129936957481287](https://x.com/Ubaste_the_cat/status/2133129936957481287) 與[公開文字鏡像](https://teapaw.org/i/status/2133129936957481287)對應 2026-12-16 的 Temporally Informed Tissue Simulation 展示，描述即時神經模型的變形、回彈及趨穩，12 月 17 日又提到抓取、壓縮和放開。原站本輪無法直接讀取，依鏡像確認文字。可追溯[同帳號其他貼文](https://xitter.cf/Ubaste_the_cat)討論 UE5、神經代理、稀疏 GPU 變形與 NeDO 布料交互。沒有充分依據把所有貼文當成同一版本的架構規格，亦未複驗作者效能。

查過完整英文名稱、TITS 搭配作者帳號及 tissue simulation、GitHub 儲存庫名稱及 README、Hugging Face、arXiv、OpenReview 和 ACM 相關索引。本輪未找到能歸屬該作者且可核實的正式技術論文、版本庫、可執行示範、權重、訓練配方、資料授權或再散布條款。檢索無結果只界定本輪可用證據。原版執行 NOT_RUN，權利 LICENSE_PENDING。若出現新資料，先核作者交叉連結、版本、雜湊、依賴及各項條款再重評。

## B　可查證的相關工作

- [NeDO 專案及論文](https://ankachan.github.io/Projects/NeDO/)與[程式庫固定提交](https://github.com/zhojyu/nedo/tree/7fdfb8c074c44d8257089f992e37cb431ed58933)。以增量勢能為自監督目標，提供訓練、推論程式、範例說明與 checkpoints 目錄。程式庫有 [Apache-2.0 文本](https://github.com/zhojyu/nedo/blob/7fdfb8c074c44d8257089f992e37cb431ed58933/LICENSE)。樹中有 2026-12-05 與 2026-12-08 兩項 .pt，僅核對路徑、大小和來源。範例資產、人體參數模型、HOOD、ContourCraft、VTO-Dataset 和權重衍生權利各自審查。未下載權重。上游以 Linux 與 NVIDIA CUDA 12 測試，本輪無對應 GPU，未執行。其訓練規格不可推給 TITS。
- [分層人體軟組織動畫研究](https://lava.kaist.ac.kr/?page_id=2189)可參照骨架核心與外層網格的分離。[SoftSMPL](https://arxiv.org/abs/2004.00326)提供資料驅動的人體動態形變方向。只採研究參考，沒有取得人體訓練資產的授權結論。
- [quantum2code 的獨立實作](https://github.com/quantum2code/soft-tissue-nedo/tree/44670da929a03078bd4a54ca3b16082f5f82f762)的版本樹未見明確 LICENSE。未匯入其原始碼、模型或動作。
- 計算方法參考 [XPBD](https://mmacklin.com/xpbd.pdf)、[隱式步進](https://phys-sim-book.github.io/simulation-with-optimization/optimization-framework/opt_time_integration.html)、[黏彈性](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/sme_ug_theory.06.029.html)、[有限變形彈性](https://web.mit.edu/abeyaratne/Volumes/RCA_Vol_II.pdf)與[庫侖接觸](https://docs.software.vt.edu/abaqusv2026/English/SIMACAETHERefMap/simathe-c-coulombfric.htm)。程式使用 NumPy、SciPy、Matplotlib 已安裝套件。套件保留上游條款，未隨研究包重發。

## C　專案獨立實作

| 方法 | 目前採用與取捨 |
| --- | --- |
| 三維線性四面體 FEM | 可追蹤質量、反力和應變。在細網格跑比較，保留接觸尖峰、近不可壓縮時的鎖定風險與網格依賴。 |
| 預分解隱式物理 | 小型求解器沿用相同方程，預先計算接觸面順應矩陣，最多快取 32 組活動集合的 Cholesky 分解。變更步長、邊界、網格或材料都要新建。 |
| 時序神經網路 | 自行生成訓練資料，固定遞迴隱層、擬合輸出層，只提議接觸節點。保留物理約束與退回機制。未採用外部權重。 |

## D　後續比較與限制

| 方法 | 適合測試的問題 | 需要的驗證 |
| --- | --- | --- |
| 質量彈簧、PBD | 低成本姿態或布片試算 | 方向偏差、時間步依賴、材料標定與體積誤差 |
| XPBD | 具順應性的衣物、附著和碰撞 | 與 FEM 相同載荷的位移、接觸衝量與能量 |
| 降階模型 | 同一部位反覆變形 | 變更接觸區和局部摺疊時的基底誤差 |
| 神經代理、Neural Dynamics、物理資訊機器學習 | 學習殘差、初值或校準材料 | 獨立動作和材料留出測試、功率限制、分布外拒絕及總耗時 |
| 有限變形混合 FEM | 大角度與近不可壓縮組織 | 跨網格收斂、摩擦、自接觸與附著完整性 |

後續部位各自建立密度、材料、方向、附著及校準記錄。胸部軟組織及支撐、皮膚與皮下脂肪、腹壁、臀腿、上臂和小腿、臉頰、肌肉與筋膜、被動器官位移分開處理。先驗證成年尺度幾何與非人物試件，保留 Q、S、M 的比例和歷史。不得直接複製本試件數值。
