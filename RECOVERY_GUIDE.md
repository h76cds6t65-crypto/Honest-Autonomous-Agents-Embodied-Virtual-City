# 在沒有前一段聊天的情況下恢復

## 2026-12-29　對照原始需求後的防停滯審查

[公開審查](docs/FRAMEWORK_REVIEW_07.md)

公開審查提交 4f8b262ef80ba4a749264b114a4a7514e167a3c3。舊實驗原收據及證據指標不變。

這是防停滯審查，沒有更換控制或模型。R-001～170 與 20 項待驗條件已回查，未做整體功能驗收。v2.22 合成示範舊測試通過 22 項，新增不可見對照仍觸發一次回想候選和一次意圖喚起，兩個事件均無動作。外部線索隔離 FAIL。五條 M 型時序的 4,320 步均未接兩個生理端口。

下一輪建議先驗證同一刺激對兩個合成觀察者的不同可見範圍。以 W34 無見證收據、感覺 01 及舊示範做正反對照。未取得外部線索時，由它造成的觀測寫入、回想候選、意圖喚起與命令都須為零。可見對照保留原候選。交換權限、全部不可見、重送及中斷重開後檢查個人紀錄不串接，世界提交仍只一次。只用離線試件。

觸覺 07 保持 FAIL，保留第 311、419 步。分開驗證共用標記時效與每指剪切回復，未過原判準不得進入新控制。其餘研究線、原驗收及 P-02 界線不變。

以下保留審查前交接。舊文的下一步以當時版本為準。

## 2026-12-29　共用感覺框架 01 與觸覺 07

[框架與同拉力對照](validation/20261229-senses/README.md) · [觸覺 07 與反例](validation/20261229-slip/README.md)

共用感覺框架 01 通過局部離線驗收。正拉第 264 步，正常組每指目標由 16 變 22 µN，位置矛盾組鎖定退讓，265 步實際反力分岔。34 條舊時序動作相符。五組重新求解與提交前後強制中斷測試通過。S 型 65 維與 24-DPB 僅唯讀重播，M 型生理端口未接。

觸覺 07 的 13 條新物理時序已評分。每個噪聲種子下，通常摩擦與靜止的明確滑動命中 63 → 66／66，但低滑移誤報 0 → 3／239。覆蓋 PASS_WITH_SCOPE，辨識 FAIL，未採用。沒有改變 06 基線、衣物與手部容納或 Selene 的失敗記錄。第一階段未通過，P-02 不變。

先區分共用物件運動和每指局部滑移。以晚起反向短拉 311 步食指及持拉 419 步雙指為回歸，核對標記年齡 7 步與局部剪切回復。分開測試新鮮度及分指判讀，另行固定未見運動與噪聲。這 13 組不再作盲測。禁止用事後真值下指令。命中提升且低滑移誤報不增加後，才進入原等成本控制對照。

先執行兩份驗收說明的 verify.py。兩者只核對介面或公開彙總。完整試件與受限資料另外保存。 同機恢復已核對，未執行跨主機或外部致動測試。

以下保留原始舊紀錄。最新交接以上段為準。

## 2026-12-29　防停滯審查 · 先搭共用感覺框架

[審查與研究規劃](docs/SENSORY_FRAMEWORK_REVIEW_06.md)

本輪只做離線審查與規劃。既有 34 組決策可重現。刻意改一筆來源時標時，未來位置或同一來源步的矛盾讀值仍能觸發加力。過期張力可改變內部歷史。這些是輸入反例，未在原始資料發現同樣的自然故障。觸覺 06 原判讀 FAIL、第一階段與 P-02 不變。框架尚未實作，這次審查不計作新增能力。

共用感覺框架 01 優先。先以同一介面接觸覺 06 正拉第 264 步及 03 中指短暫離開、240／960 Hz 食指舊件。區分採樣、到達、判斷與生效時間，先驗來源及有效性再更新狀態。對照正常加力、未來資料和同來源衝突遭拒、過期張力不污染歷史。再測加力中途斷訊與中斷重播。觸覺 07 盲測保留在框架驗收之後。

下方保留前批原始紀錄與當時的優先順序。

## 2026-12-29　第一階段 · 觸覺 06 與本體感覺

[驗收與圖表](validation/20261229-fusion/README.md) · [判準](validation/20261229-fusion/protocol.md) · [控制](research/touch/fusion.py) · [調度](docs/RESEARCH_GUIDE.md)

M14 觸覺 06 已在雙指試台接入皮膚與相對位置回饋。四組一般摩擦受拉，同成本下感測加力比定時加力的全程平均滑移少 19.07%（18.449 → 14.931 µm）。六種失效鎖定後反力均未反升，但物件位移更大，位置衝突經 135.42 ms 才鎖定。

VERIFIED_OFFLINE。局部控制 PASS_WITH_SCOPE，正式判讀 FAIL。一般摩擦和靜止的 200 個時窗只有一個明確滑動，舊、新方法都命中。低摩擦感測組略差，零摩擦無法制滑。追加強拉力由 65 提升至 69／69，獨立列示。保留 05 與所有反例。主袖自交減少但與上臂帶交叉增加，手部內皮容納失敗，Selene 有五格睫毛尖端退步。第一階段未通過。未測自由杯。P-02 不變，未啟動居民。

**下一步**　先凍結新的盲測工況，將短暫彈性位移後復位與持續滑動配對，納入未使用的正反向負荷、雜訊種子及低摩擦。沿原力學標準逐窗比較皮膚、位置、兩者合用和加上本體保護。分列不確定時窗，確認誤報與延遲後，才評估採用。另在脈衝中途注入斷訊。

公開驗收提交 `ffbf0179f43f3de90c347a2cd3ed6a80ed286926`。執行 `python3 -B research/touch/check_fusion.py` 和 `python3 -B validation/20261229-fusion/verify.py`。完整時序與模型另存。已回讀並同機重評 34 組主試驗及 4 組追加診斷，從頭重算其中 4 組主試驗。兩項 Blender 候選已還原。沒有跨主機重播。

以下保留前一批的狀態及待辦。

## 2026-12-29　第一階段 · 材料校準與雙指受力回饋

[驗收與圖表](validation/20261229-material/README.md) · [校準](research/touch/material.py) · [控制](research/touch/guided.py) · [研究調度](docs/RESEARCH_GUIDE.md)

觸覺 05 先凍結材料校準與留測判準。食指第 297～485 筆連續誤判全部修正。四種未擬合硬度的 72 條試驗，分級錯誤 1,474 → 28，接觸時法向力平均絕對誤差 2.75680 → 0.03320 µN。須先做獨立試壓。正向受拉時，雙指平均滑移由無回饋 0.06068 mm、只調力 0.01962 mm 降至再用滑動提示的 0.01119 mm。試台以兩個相向指腹夾持承重導軌上的滑塊。

局部離線 VERIFIED_OFFLINE，校準與指定試台 PASS_WITH_SCOPE。四種故障鎖定後改為退讓，兩指反力未超過鎖定當下數值，但位移增加。高噪聲下品質通道仍漏觸 594 筆。低摩擦受拉時滑動回饋未額外改善，零摩擦 FAIL。未測自由杯、整手關節控制、人體感覺或自主居民。服裝 FAIL，第一階段未完成。P-02、原驗收門檻及歷史反例不變。

**下一步**　先重現低摩擦與退讓後位移增加的兩組反例。沿用相同外力、試件與故障時序，另加獨立相對位移觀測，對照只有應變、加入第二訊號、第二訊號中斷或衝突。禁止把模擬器滑移真值直接交給控制器。一起判讀滑移、超壓和故障後受力。零摩擦保持未決。

公開驗收提交 `01d062d359b134ac554890af31aa1a934197fac9`。執行 `python3 -B research/touch/check_material.py` 和 `python3 -B validation/20261229-material/verify.py`。模型與時序另管，已同機還原，未跨主機驗證。

以下保留前一批的狀態及待辦。

## 2026-12-29　第一階段 · 指腹局部應變、接觸面積與短暫離開

[觸覺驗收](validation/20261229-field/README.md) · [程式](research/touch/field_watch.py) · [結果](validation/20261229-field/results.json) · [調度指引](docs/RESEARCH_GUIDE.md)

觸覺 04 將食指與中指各分成兩層 8 × 8 區域，從壓縮與剪切應變估算接觸面積。中指極輕壓時短暫離開 60.4 ms 後重新接觸，原先漏掉的 5 個滑動時窗均辨識。歷史追加組從 10 / 51 提高至 49 / 51。另測 30 條新條件，主判讀 112 / 175，加入品質提示 131 / 175。再留 12 條新條件，主判讀 12 / 48，加入提示 45 / 48。

局部離線試件 VERIFIED_OFFLINE，判讀 PASS_WITH_SCOPE。零摩擦 40 個滑動時窗全漏，兩指靜止與移動的無微動對照應變分別完全相同。強雜訊下減少懸空誤報會增加漏觸。新判讀未接管控制，原斷訊煞車保持。沒有驗證人體感覺或自主抓杯。衣物 FAIL，第一階段仍未完成，保留 P-02。

**下一步**　保留 index_new_firm_pad 的 189 個持壓判輕觸取樣。優先用獨立按壓校準材料響應，先固定判法再測未見硬度。維持 10 µN 分級及原滑動判分標準，回歸中指暫離、低摩擦、空載與雜訊。對訊號不可區分的零摩擦情況保留未知，另評估相對運動線索，禁止直接輸入力學答案。

公開驗收提交 `1c75c35ab7a89603487ac20883478fae66ee8e4b`。從倉庫根目錄執行 `python3 -B research/touch/check_field.py`、`python3 -B research/touch/check_quality.py` 和 `python3 -B validation/20261229-field/verify.py`。模型與時序保持私人，已同機還原，未跨主機驗證。

以下保留前一批的狀態及待辦。

## 2026-12-28　第一階段 · 內外皮接合、斷訊與變壓辨識

[觸覺試驗](validation/20261228-inner/README.md) · [程式](research/touch/drive.py) · [結果](validation/20261228-inner/results.json) · [調度指引](docs/RESEARCH_GUIDE.md)

觸覺 03 把封存 M 型的內皮生成節點接到三指 B 的 44 骨候選副本。五個姿勢的 35 組原物件幾何對照吻合。第 51 格兩個指腹的近杯把區域共 434 點取得內外表面，只有兩塊局部試件接進力學。8 組故障保護實際縮短離線滑帶行程，12 組刻意撤離均判出鬆手。兩組先導時序中的 4 次錯誤鬆手，在同訊號重播中消失。

VERIFIED_OFFLINE，局部接合與故障煞停 PASS_WITH_SCOPE。完整指腹覆蓋、跨壓力滑動辨識及衣物 FAIL。追加試驗有 51 個明確滑動時窗，主判讀命中 10 個，事後輔助提示 29 個。內界來自模型距離場，材料和區域分層仍為假設。未驗證人體感覺，沒有啟動居民或控制自由杯體。第一階段尚未完成，保留 P-02。

**下一步**　先接續中指極輕壓滑動 middle_drag_trace。保留 5 個明確滑動時窗全漏判的原始結果。從局部應變分布建立接觸斑觀察，將短暫離開後再碰上與持續鬆手分開評分。以力學輸出獨立判分，禁止直接提供接觸旗標給判讀器。保留斷訊煞車與變壓對照。

公開提交 `2d74d6be2f7705c53fe855642413575cae4923fc`。用 `python3 -B research/touch/check_inner.py` 重跑合成試件，另以 `python3 -B validation/20261228-inner/verify.py` 核對摘要。原始曲面與時序保持私有。同機重算通過，未做跨主機驗證。

以下保留前一批的狀態與待辦。

## 2026-12-28　第一階段 · 右手指腹滑移與觸覺回饋

[觸覺試驗](validation/20261228-shear/README.md) · [程式](research/touch/probe.py) · [結果](validation/20261228-shear/results.json) · [調度指引](docs/RESEARCH_GUIDE.md)

觸覺 02 在同一食指試件上加入橫向摩擦與 40 Hz 微動。正反方向均在 0.600 秒識別滑動，行程於 0.750 秒結束，0.775 秒判回黏著。接通回饋讓外部滑帶提早減速，0.45 至 0.95 秒的力加權滑移從 0.12270 mm 降至 0.04226 mm。中途切斷外層時，6 段中有 5 段額外誤報。資料檢查在固定時序重播中攔下 5 段，尚未接回控制。

VERIFIED_OFFLINE，局部試件 PASS_WITH_SCOPE。高雜訊仍有漏判。雙指各 4,225 條射線都對上外表面。食指未找到第二表面，中指 29 條射線的最近內部交點是指甲。原始內皮對應 BLOCKED，兩層各 1 mm 仍為假設。沒有校準人體感覺、控制角色或驗收自由杯體。衣物 FAIL，第一階段未完成。保留 P-02。

**下一步**　把資料品質檢查接進滑帶控制，在尚未觸發減速時切斷訊號，驗證失效、重新取得持壓基準及恢復。接著改變法向行程，測試接觸減弱會不會被誤認為滑動。先沿用同一塊食指，暫不加杯重。另查獨立 M 型內皮封存對右手的實際覆蓋與座標。

公開提交 `007e92bb191f1b05b834a2b669c0a87ee232c2fa`。用 `python3 -B research/touch/check_shear.py` 重跑合成試件，另以 `python3 -B validation/20261228-shear/verify.py` 核對摘要。原始曲面與時序保持私有。同機重算通過，未做跨主機驗證。

以下保留前一批的狀態與待辦。

## 2026-12-28　第一階段 · 右手局部觸覺與防停滯審查

[觸覺試驗](validation/20261228-touch/README.md) · [程式](research/touch/README.md) · [結果](validation/20261228-touch/results.json) · [調度指引](docs/RESEARCH_GUIDE.md)

觸覺 01 由三指 B 第 51 格的食指和中指外表面取樣。兩塊 4 × 4 mm 區域各配兩層力學試件，內外各 1 mm 為假設。無推進時沒有訊號，按壓與撤回產生方向相反的變化訊號。以內層應變的持續訊號控制外部壓頭，食指在 0.267 秒、中指在 0.223 秒觸發退回。切斷控制器輸入後兩者均按原指令推進。觸發時刻從試驗起點計算。

VERIFIED_OFFLINE，局部傳力、感測分流與壓頭回饋 PASS_WITH_SCOPE。兩指原感測編號同為 1008，另用局部位址分流。未接回原始內皮，無人體標定、主觀感覺、居民控制或實際抓杯。網格敏感度降低，未證明收斂。衣物 FAIL，第一階段仍未完成。保持 P-02 及全部原驗收。

**下一步**　固定同一塊食指外表面，加入可控的切向位移與摩擦。以相同法向刺激比較靜壓、開始滑動及停止，檢查未受刺激的指位，切斷感測回饋做對照。先核實內皮在右手的覆蓋、方向與對應，不將假設內層寫回母模。

公開提交 `3669ff6040ca5082e24f218e2f8087ec0ec6e015`。用 `python3 -B research/touch/check.py` 重跑合成試件，另以 `python3 -B validation/20261228-touch/verify.py` 核對摘要。原始曲面與時序保持私有。同機重算通過，未做跨主機驗證。

以下保留前一批的狀態與待辦。

## 2026-12-28　第一階段 · 空杯三指支撐與垂直升降

[試驗說明](validation/20261228-tripod/README.md) · [量測摘要](validation/20261228-tripod/results.json) · [垂直力重播](validation/20261228-tripod/vertical.py) · [研究總指引](docs/RESEARCH_GUIDE.md)

右手在雙指夾持後加入中指支撐。獨立垂直試算採 180 g 空杯，升高 12 mm、短暫停留、放回後鬆手。B 的 139 個三指取樣符合 0.01 mm 間隙條件，48 個運動半格的最大杯高偏差由 0.014930 降至 0.000106 mm。A、B 各 261 個時點，倒序各 1,827 組網格一致。

幾何與垂直試算 PASS_WITH_SCOPE。離線計算杯高再寫入動畫。理想高度與速度回饋能補償多 1 g，增加 2 g 即超差，摩擦係數 0.30 無平衡解。指腹只有局部接近，尚未驗證接觸壓力、自由轉動、滑脫或全時域連續碰撞。指甲交叉仍在。衣物 FAIL，分層約束與拆邊候選均未採用。第一階段未完成。原驗收、研究分配、P-02 及歷史證據照舊。

**下一步**　先在同一杯把與三指姿勢上加入可形變的指腹接觸面，讓杯子能自由偏轉和滑落，重跑 180、181、182 克及低摩擦對照。衣物線保留固定縫口，先建立兩層裁片的對應與靜止邊長，再測層間碰撞。

公開證據提交 `9035491e00b21604898f965913bcc7735fcad316`。執行 `python3 -B validation/20261228-tripod/verify.py` 可重算 18 組垂直對照並檢查 13 項反例。場景、影片及完整量測維持私人保存。同機還原已核對，未做跨主機驗證。

下方為歷史定位資料，保留當時的狀態與待辦。

## 2026-12-28　第一階段 · 空杯雙指夾持與滑動

[試驗與限制](validation/20261228-pinch/README.md) · [量測摘要](validation/20261228-pinch/results.json) · [核對程式](validation/20261228-pinch/verify.py) · [研究總指引](docs/RESEARCH_GUIDE.md)

B 接續拇指單側試驗末姿。第 30～46 格食指和拇指從兩側接觸杯把，含第 36～42 格滑動。77 整格與 126 個格間時點共 137 個雙側接觸樣本，末格退回起點。滑動段同樣的 18 個四分格樣本，A 到 B 的穿杯面對累計由 118 降至 0。保留兩版。

**驗收限制**　幾何 PASS_WITH_SCOPE。杯子固定。若杯身中軸承受重力，兩個理想點力無法平衡繞接觸連線的力矩。尚未抬杯。A 第 33 格局部手部 1,768 對相交全屬指甲與皮膚，衣物仍 FAIL。未證明全時域連續無穿透。P-02、驗收標準及已批准的研究分配不變。

**下一步**　在獨立副本讓中指托住杯把下緣，檢查三點接觸是否能提供反向力矩，再測力與滑移。保留原雙指路徑、格間穿入、過度和不足閉合對照。衣物線先檢查主袖多面共邊及荷葉邊分層約束。

公開提交 `3eeab71e112741e2059729ddf8a9aa7c17b9d86e`。執行 `python3 -B validation/20261228-pinch/verify.py` 檢查摘要及十項反例。場景、影片與原始量測留在私人庫。

以下保留歷史交接。先前的杯把單側接觸與空杯待辦，以本節的實測進度接續。

## 2026-12-28　第一階段 · 食指滑桌、五指點桌與拇指探杯

[試驗與限制](validation/20261228-index/README.md) · [量測摘要](validation/20261228-index/results.json) · [摘要檢查](validation/20261228-index/verify.py) · [研究總指引](docs/RESEARCH_GUIDE.md)

原 v0.6 和掌面候選仍保留。新候選有 14 根可編輯指骨。第 18～32 格食指在容差內滑動 40 mm，接著伸直。其餘四指在首 49 格相對原軌跡最多偏移 0.00105 mm。五指能輪流點桌，第 124～127 格能同時點桌。141 格皮膚正逆序相符。拇指另有 29 格固定杯把試驗，只有拇指進入容差，食指仍距杯把 49.38 mm，尚未握住。

**驗收限制**　局部幾何 PASS_WITH_SCOPE。拇指與舊掌區標記重疊處最大移動 2.66 mm，手部自交仍在。第 25 格檢查 82 件角色網格與桌板，右袖 44 項交叉與收袖對照相同，服裝 FAIL。未驗證連續碰撞、受力、抓取或完整階段，P-02 不變。

**下一步**　先核對杯把兩端 20 條開放邊與杯身的連接，再在獨立副本旋腕並調整拇指對掌、食指屈曲，測試相對兩側同時接觸、維持和退回。保留 15 mm 過衝反例，檢查拇指根部標記與手自交。服裝沿用第 25 格三組對照，評估局部拓撲和接縫約束。

公開摘要提交 `71797b87043066822d5a1ce13448e20a72ef1dbb`。復核用 `python3 -B validation/20261228-index/verify.py`，涵蓋摘要與八項反例。實物按原分域另存，公開目錄不含場景或原始網格。

以下保留歷史交接，先前提及的食指待辦已由本次試驗接續。

## 2026-12-28　第一階段 · 右掌碰桌與收袖對照

[總指引第三、四、七章](docs/RESEARCH_GUIDE.md) · [掌面試驗](validation/20261228-palm/README.md) · [逐格數字](validation/20261228-palm/results.json) · [核對程式](validation/20261228-palm/verify.py)

以新增能力和原條件回歸衡量進度。跨輪目標為手部 40%、衣物 25%、器官 15%、藝術 15%、驗收與保存 5%。本輪實作手部和衣物，未新增器官與藝術成果。不得將目標比例當作工時或免驗理由。

原 v0.6 不變。獨立桌前候選的掌側局部幾何接觸為 PASS_WITH_SCOPE。第 11～39 格符合 0.01 mm 容差，整個三角形投影約 2.51 mm²，沿面滑動約 40 mm。四件網格正序與恢復後反序各 49 格一致。第 25 格另查完整場景，收袖後入桌三角形 1,229 → 0，但自交增加 482 對、衣物間增加 26 對。服裝 FAIL，未採用。未證明整掌貼合、承重、五指獨立、行走、握杯或連續不穿透。P-02 維持。

**接續點**　先在獨立副本做右手食指屈伸、接觸與復位。以已存的 49 格為對照，量其餘四指、掌面位置及手指關節範圍。衣物線保留第 25 格失敗對照，釐清主袖自交增加 927 對的成因，評估局部拓撲或接縫約束。不要以相同方法微調泡袖。

公開驗證提交 `62b7cd307b87b829cb7788718f5f08505d5d3e18`。公開程式僅檢查摘要，完整模型及還原依賴按原規則另行保存。

以下為歷史交接，先前的「下一步」依本節調整。原 294 筆已齊全，R05 及原始失敗案例繼續保留。

## 2026-12-27　第一期 · 右袖全格驗證 · 第三批

[方法與限制](validation/20261227-sleeve-coverage/README.md) · [逐格合計](validation/20261227-sleeve-coverage/results.json) · [公開驗證](validation/20261227-sleeve-coverage/verify.py)

公開證據 `17c29b8fd7be381ab808f1aa262a60f652284f8d`。

從倉庫根目錄重算彙總。完整網格另經私人增量還原。公開命令不需要私人資料。

```bash
python3 -B validation/20261227-sleeve-coverage/verify.py
python3 -B validation/20261227-subframes/verify.py
python3 -B validation/20261227-arm/verify.py
python3 -B tools/check_license.py
```

隔離 R05 已有 147／147 整格的 44 項量測。延用 36 格，另補 111 格各兩遍。七次分段開啟，反序第 41 格為中斷後另開補齊。4,884 項計數及 888 項間距結果相符。新增 999 對網格有 965 對簽章相同，34 對通過座標與有向面雙射。未驗證整段不間斷播放。

原版 v0.6 初開、重開各 147 筆，6,468 項計數一致。43 格的 46 對原版網格仍未解。v0.7 未恢復。Q、S 型五份候選、M 型藝術分支、原始場景與授權不變。P-02 維持。

第一期先查第 90、125 格上臂權重造成的輪廓與有向體積差。以原版及未套補丁的 R05 作對照，先做小範圍權重候選。回歸 107～109 格皮膚自交、22 格身體交叉、27 與 46 格間距，以及蝴蝶結、袖層與自交退步。核對全格、擴大鄰域的連續碰撞與手指桌牆接觸。

以下保留歷史記錄。請以上方第三批為接續位置。

## 2026-12-27　第一期 · 右袖換面驗證 · 第二批

[試驗與限制](validation/20261227-subframes/README.md) · [彙總](validation/20261227-subframes/results.json) · [驗證](validation/20261227-subframes/verify.py)

公開證據 `818f9bd22170eaf413f43e2dcd088b746abf22cd`。

使用本段的公開提交。從倉庫根目錄執行下列命令。第一條檢查彙總及反例，第二條保留前一批回歸，第三條檢查授權與連結。完整網格重播與公開摘要分別驗證。

```sh
python3 -B validation/20261227-subframes/verify.py
python3 -B validation/20261227-arm/verify.py
python3 -B tools/check_license.py
```

v0.6 初開 147 筆、重開 147 筆，6,468 項計數一致。歷史網格簽章 98 對中，43 格的 46 對仍未解。v0.7 未恢復。R05 全項仍是 36／147 整格，新增 10 個小數時點另計。Q、S 型五份候選、外觀分支及原始模型保留原狀。P-02 維持。

先從 89.25→89.28125 格找出未配對袖面中仍可能接近身體的部分，沿 15 段檢查。保留兩端凸包漏點反例。再分辨 91～92 格的 73 組最近點超限及 107～109 格肩部體積變化，接續 111 個整格。保留 85～95、107～109、125、131、132、160 格對照。

以下各節按原日期保存。接續位置以上方第二批為準。

## 2026-12-27　月光書房右袖 · 第一期

[右袖時序試驗](validation/20261227-arm/README.md) · [量測摘要](validation/20261227-arm/results.json) · [驗證](validation/20261227-arm/verify.py)

證據提交 `e3bce035b038d3b1a94f1e5025579c2521fe7bfe`。

公開主線的驗證程式檢查彙總資料、17 個負對照和 12 個合成案例。從專案根目錄執行下列命令。

```sh
python3 -B validation/20261227-arm/verify.py
python3 -B tools/check_license.py
```

完整補丁、快照和逐格測試限私人還原。相同主機的新目錄已從增量重算，未經獨立主機測試。

數值還原及局部幾何重算已通過，服裝驗收仍失敗。保留所有原始封存、舊場景和差異紀錄。

## 2026-12-26　[五份 Q、S 型模型檢查](validation/20261225-qs/README.md)

從提交 `78817c5d6371ddad950574d5169c746a92de3bb7` 或含有該提交的主分支取回檢查目錄。在專案根目錄執行下列指令。

```sh
python3 -B validation/20261225-qs/verify.py
python3 -B validation/20261225-qs/recheck.py
python3 -B tools/check_license.py
```

前兩項核對彙總資料與 11 項負對照，第三項檢查專案授權。完整還原與動態重播須另有權限使用私人檔案。前次開檔使用 Blender 5.2.3 LTS 和 5.3.1。散布權為 LICENSE_PENDING。

## 2026-12-24　月光書房一期接續

[12 月 22 日右袖證據](validation/20261222-arm/README.md) · 提交 `29239eda365dee2fc4ec693a2e09632683c4e4b7`。v0.6 初開及重開各 147 筆已齊，舊版 43 格的 46 組網格差異未解。v0.7 未恢復。R05 隔離候選的 44 項全量覆蓋由 23 格增至 36 格，新增 13 格各為兩次重開。第 85～95 格離線修正後，身體 × 泡袖交叉由 224 降至 0，蝴蝶結 × 泡袖由 932 降至 713，泡袖自交仍有 137,751 對。尚未套回動態場景，服裝驗收 FAIL。

一期先解第 90→91 格的跨格材料點對應與連續碰撞。保留 85～95 格退步、107～109 格荷葉邊、131、132、160 格自交，檢查肩部體積後再補 111 格全項。足部與軟組織維持既有檢驗。 藝術分支 `art/m14-moonlight-r01` 已測 R01c，尚未採用。P-02 維持。下方較早資料保留原始時點。

## 2026-12-21　增量還原

從 main 取得提交 `e9b637a436651f46467b42c339a96f27a87e47e7`，依 [BACKUP_MANIFEST.json](BACKUP_MANIFEST.json) 核對 21 個變動檔案，再執行 python3 -B tools/check_license.py。保留既有依賴和上游版本，選新目錄按各試驗說明重跑。逐位元比對不含耗時和 RSS。接觸測試使用下載分支原有檢查器。原場景及完整實驗封存另受原權利限制。

[右臂重播](validation/20261221-arm.md) · [足部與 Humanoit](research/foot/README.md) · [軟組織](research/tissue/README.md) · [可選網路防護](research/deployment/README.md)

## 2026-12-20　恢復主線新增研究

舊封存只含各自日期的內容。主線核對 [BACKUP_MANIFEST.json](BACKUP_MANIFEST.json) 的 incremental 與版本號。以空目錄取公開提交 `e3ce5c1e02c71ea24f35f728439a9635cbdfd872`，執行 `python3 -B tools/check_license.py`。依[壓放研究](research/tissue/README.md)重算並執行 verify.py。比對 5 份報告及逐步紀錄、參數雜湊，執行時間獨立記錄。原場景和授權限制另查持有人保全紀錄。

---

以下依原日期保留。舊文中的缺測數和待辦順序以本頁上方為準。

先閱讀 [START_HERE.md](START_HERE.md)、[LATEST.json](LATEST.json)、[WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)。從乾淨目錄開始，保留現有工作樹。命令示範使用 POSIX shell、Git、Python 3.11 以上。打開外部原始碼、手稿、模型前先檢查來源，勿執行不明嵌入腳本。

## 2026-12-14　從固定提交恢復

兩庫均保留 `archive/20261214-recovery`。分支可能移動，核對完整提交號後才能採信。下列清單列出當時的工作樹。清單本身、補測程式和接續說明另存於後續 `main` 提交。請在空目錄使用 Git、GNU coreutils 和 Python 3.11 以上版本，保留歷史，不用淺層複製。命令出錯即停止，保留現場。

以此段取得公開工作樹與舊七分支歷史。需要原始七樹輸出時再用下方歷史流程。

```sh
set -eu
git clone -c core.autocrlf=false --no-checkout --branch main https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City.git public-1214
test "$(git -C public-1214 rev-parse refs/remotes/origin/archive/20261214-recovery)" = 864138c0fbae2b6d5f9e98eb4290db66e4bb8a03
git -C public-1214 fsck --full --strict --no-dangling
git -C public-1214 merge-base --is-ancestor 902165e564ac7169ca5531a10c6637b09c2b9771 864138c0fbae2b6d5f9e98eb4290db66e4bb8a03
git -C public-1214 show 7ad85abbdaa42d5a9657fafab312342e9448c9e9:validation/20261214-public.sha256 > public-1214.sha256
printf '%s  %s\n' 22deba8fc3fe50e6192e7f41bd1ece2dd10deb7b1a6a25d46f307a500d5a1fc4 public-1214.sha256 | sha256sum --strict -c -
git -C public-1214 checkout --detach 864138c0fbae2b6d5f9e98eb4290db66e4bb8a03
test "$(git -C public-1214 rev-parse HEAD^{tree})" = a87fcd0cf8700665d7c988ac383d561c21660c5c
test "$(git -C public-1214 ls-files -z | tr -cd '\000' | wc -c)" -eq 1158
(cd public-1214 && sha256sum --strict --quiet -c ../public-1214.sha256)
python3 -B public-1214/tools/restore_snapshot.py --git public-1214
```

預期 1,158 個公開檔案。原七個分支的 1,789 筆目錄項可能有共同內容，不能和工作樹筆數相加。只有公開權限時，可依下方第 2、3 節取得歷史副本並核對 A04。具備私人權限的持有人請保留 `public-1214`，在同層依私人恢復指南取得配對資料。單取 ZIP 會漏掉歷史物件。

[逐檔清單](validation/20261214-public.sha256) · [新核對紀錄](validation/20261214-restore.json) · [上次完整還原](validation/20261213-recovery.json)

## 1　取得說明和公開歷史

```sh
repo=https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City.git
git clone --single-branch --branch main "$repo" handoff
git -C handoff rev-parse HEAD
git clone --bare --single-branch --branch archive/20261213-public "$repo" public.git
git -C public.git fsck --full
git -C public.git rev-parse HEAD
```

`public.git` 的 HEAD 必須等於 `902165e564ac7169ca5531a10c6637b09c2b9771`。若不同請停下核對歷史，不要將新內容硬套舊清單。原七分支都是該提交的父提交。封存樹與原 `main` 一致，未把其他分支合併回開發主線。請勿加 `--depth 1`。取普通 ZIP 也不含這些歷史。

## 2　重新算雜湊及建立工作副本

```sh
python3 -B handoff/tools/restore_snapshot.py --git public.git
python3 -B handoff/tools/restore_snapshot.py --git public.git --branch all --out restored
```

完整覆核涵蓋 207 個原提交、2,341 個 Git 物件、1,315 個不同 blob。`all` 將七棵樹輸出到新目錄，逐檔讀回 1,789 筆路徑，約 2.36 GB，另需 Git 物件空間。只取 M 型時可用 `--branch downloads/m-dragon-v14 --out M14`。校驗錯誤、舊目的地、非法路徑、LFS 指標或缺物件都不能視為完成。失敗產物留作排查，下次使用新目的地。要保留 Git 歷史的開發副本，可另從完整 clone 分支或使用 `git worktree add --detach` 指向清單中的原提交。

## 3　最小工程重播

```sh
cd restored/downloads/m-dragon-v14
sha256sum -c SHA256SUMS.txt
python3 -B a04/checkpoint.py
python3 -B -m unittest discover -s a04 -p 'test_checkpoint.py' -v
cd ../../..
```

預期 250 筆校驗，證據檢查無缺項，12 項恢復測試成功。測試只讀既存量測並在暫存副本製造錯誤。模型依 [原版說明](assets/m-dragon/v14/README.md) 用 Blender 5.2.3，保留整個 `base/` 與相對路徑。可先用 `python3 -B handoff/tools/blend_structure.py FILE.blend` 查檔頭和資料區塊。Zstandard 壓縮檔需要 Python 的 `zstandard` 套件。本輪使用 0.25.0。結構可讀不能保證相依材質、骨架和模擬正常。

## 4　有私人授權時

從持有人授權的私有封存取得 `main`、`catalog.json`、`restore.py`、`objects/`、`packs/` 與驗收收據。確認其公開基線與上列提交一致。不要把私人倉庫位置、原檔、金鑰或目錄貼到公開 issue。以私人工作副本 `protected/` 為例，先核對該版登記的目錄 SHA-256，再執行以下指令。

```sh
python3 -B protected/restore.py --public-git public.git --trial
python3 -B protected/restore.py --public-git public.git --out private-recovered
```

`--trial` 逐檔重建、寫入獨立暫存目錄及讀回，`--out` 需要新的目錄和至少約 6.25 GB 的原件空間。單檔或單包可加 `--select` 和完整相對路徑。遵守私人索引的檔名與雜湊。原始別名保留在各自路徑。任何一卷不符時，停在該卷，查其原提交或其他副本，不能跳過。若只有公開權限，到第 3 步為止，私人部分標記不可得。

取得房間 v0.6 包後，比對 [RESUME](RESUME.md) 的 SHA-256，解壓到新資料夾，在 `MoonStudy_M14_v06` 執行 `python3 -B code/verify.py`。v0.5 用獨立資料夾及 `python3 -B code/replay_check.py`，需要 NumPy。先核對事件結果，再用合適版本的 Blender 重做場景級試驗。不得補造 v0.7 原始結果。

## 5　下一個還原點

一輪結束後先封存資料與測試，記錄各提交、版本、來源及狀態。取回固定提交並算大小及 SHA-256，再從新目錄重播。把證據提交寫入下一個交接提交。先前的分支、原件、決議及失敗均保留。若現有主線向前移動，重新比對後再提交，不強制更新。建議由持有人另存兩庫完整 Git 歷史的獨立離線副本，測試無網路恢復。

## 6　離線復原與持有人接續

本批已驗收兩個固定提交組成的復原點。持有人在私人接續入口讀取 `RESTORE_RECEIPT.json`、`BACKUP_MANIFEST.json` 和 `RECOVERY_GUIDE.md`。該庫的 `tools/offline.py` 可將兩庫匯出為一般 Git bundle，另存索引並在空庫驗收。保護兩包和收據，使用持有人控制的私有位置。核對來源版號後，若要包含後續的交接提交，選用私人說明中的最新 main 選項。這些封裝未加密，勿傳到公開位置。實際異地保管須另驗。
