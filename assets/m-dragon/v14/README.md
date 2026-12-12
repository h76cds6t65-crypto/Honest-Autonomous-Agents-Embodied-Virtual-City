# 大型 GPT 龍娘 · M 型 v14

[下載完整 Blender 套件](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/archive/refs/heads/downloads/m-dragon-v14.zip) · [選取 104 件部件與 10 組系統](Components.md) · [實測結果與已知穿模](Review.md)

**A04 橫膈膜新試驗**　[可動候選、切面與 99 格壓放結果](a04/README.md) · [中斷後接續](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/blob/main/RESUME.md)

原總裝保留。另開 `Dragon_M_v14_A04.blend` 看全身動作，開 `Pressure_A04.blend` 看局部壓放。前彎同塊自交減少 7,243 對，仍有 21,936 對。局部退讓仍有鄰件交叉，未套用至全身。

[局部方向修正候選](Pressure_A04_direction.blend)是獨立測試，請保留同層 `base/`。它只用於對照 A04 放開後的最近點切換，仍有自交，沒有套用到全身。[逐點量測與限制](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main/assets/m-dragon/reviews/v14-a04-rebound)

![M 型龍娘的穿衣外觀、獨立白模，以及內皮包覆器官的側視圖](views/Overview.png)

這是《自成之境》的 180 公分龍娘，以 Opus 的大型角色為基底。銀白長髮、紫翼和黑白裙裝沿用原設計。v14 收短後袖，在上衣兩側剪出隨骨架活動的翼根開口，並修順膝後、臀部、唇內和趾間的折痕。Q 型的 104 件器官、功能層與龍體結構已依大型身體重新裝配。

| 想看哪一層 | 預覽 |
| --- | --- |
| 白模與穿衣外觀 | [白模六面](views/White_Model.png) · [穿衣六面](views/Dressed.png) · [翼根與裙裝修形前後](views/Comparison.png) · [白模自交位置](views/White_Intersections.png) |
| 內皮怎麼包住器官 | [同鏡位分層](views/Layers.png) · [碰撞內皮與翼膜](views/Collision_Skin.png) |
| 器官與系統 | [整體六面](views/Organ_Assembly.png) · [十系統六面圖冊](views/Organ_Systems.pdf) · [逐件六面圖](Components.md) |

第 1 至 97 格的總表涵蓋 98 件內部部件，共 9,506 筆。穿越內皮的三角面對與整塊越界數均為 0。橫膈膜在前彎時仍有自身摺疊，白模在坐姿也有自交。[橫膈膜修形前後](views/Diaphragm_Repair.png) · [完整驗收](Review.md)

## 在 Blender 裡檢查

解壓完整套件，以 Blender 5.2.3 開啟頂層的 `Dragon_M_v14.blend`。請保留相鄰的 `base/`。站姿、坐姿、前彎、收翼分別在第 1、25、49、73 格，第 97 格回到站姿。從第 97 格順序播放到 147 格，可看左腎受壓、維持及回彈。

要單看白模，在 Outliner 選取 `Body`，滑鼠移入 3D 視窗按數字鍵盤的 `/` 進入局部視圖。手足甲屬於 Body 的網格。要看內皮，展開 `M13 | Skin collision`，顯示 `M13 | Inner skin`。要看單件器官，直接開啟部件索引中的 Blender 檔。十個系統檔共用 `parts/` 裡的站姿部件，請保留資料夾相對位置。

[素材來源與署名](credits/ATTRIBUTION.md) · [v13 對照基準](https://github.com/h76cds6t65-crypto/Honest-Autonomous-Agents-Embodied-Virtual-City/tree/main/assets/m-dragon/reviews/v13-surface)
