# 自成之境｜Q 型龍娘 v49 器官模型 v02

2026-11-23。這一版更新 23 件器官與管路，將左右胸膜、泌尿道、胃腸、肝膽胰及肝門靜脈裝回 96 件整合場景。升、橫、降、乙狀結腸另各有獨立 Blender 檔，對應原登記的同一件 E06。右肺採用上一輪已複驗的 v02-c01。

| 想看什麼 | 開啟位置 |
| --- | --- |
| 看穿衣角色與體內掛載 | [GPT_Dragon_Q_v49_With_Organs_v02.blend](systems/GPT_Dragon_Q_v49_With_Organs_v02.blend) |
| 直接檢視體內 96 件與 62 條可編修的實體路徑中心線 | [Q_Organ_Systems_v02.blend](systems/Q_Organ_Systems_v02.blend) |
| 看站姿的正面、背面、左右側面及四個斜角 | [104 頁八視角圖錄](Q_Dragon_v49_Organ_Multiview.pdf) · [四組裝配的多角度預覽](Organ_Multiview_Overview.png) |
| 查每件建模內容、原始功能目標與檔案 | [23 件修訂與 4 個結腸分件](Components.md) · [原始 96 件清單](../v01/Original_Organ_Register.md) |
| 查測試條件、適用範圍與後續工作 | [驗收及複查紀錄](Validation.md) · [逐件數據](qa/) · [上一輪模型複驗](../audits/v01-mesh/) |

請用 Blender 5.2.3 LTS 開啟。下載後保留 `v01/`、`v02/`、`candidates/v02-c01/` 的相對位置。若只要編修一件，表中的單件及四份結腸分件都可單獨開啟。器官總圖預設收起外皮與胸膜，可在 Outliner 的 **Coverings** 打開。角色本體保有可操作的本地骨架，部分角色網格和貼圖由原 v01 穿衣場景載入。

![從真正裝配網格投影的多角度圖](Organ_Multiview_Overview.png)

## 各系統入口

- [A　心臟、肺與呼吸運動](systems/Q_System_A_v02.blend)
- [B　循環管路與微循環](systems/Q_System_B_v02.blend)
- [C　腎臟與尿路](systems/Q_System_C_v02.blend)
- [D　口咽、唾液腺與胃](systems/Q_System_D_v02.blend)
- [E　腸道、肝膽與胰](systems/Q_System_E_v02.blend)
- [F　神經、自主調節與內分泌](systems/Q_System_F_v02.blend)
- [G　感官、發聲與皮膚](systems/Q_System_G_v02.blend)
- [H　淋巴、支撐與組織樣板](systems/Q_System_H_v02.blend)
- [J　龍翼、龍尾與雙角](systems/Q_System_J_v02.blend)
- [R　骨盆解剖預留](systems/Q_System_R_v02.blend)

## 來源與功能

人體表面採用 HuBMAP Human Reference Atlas 女性參考模型，以及 BodyParts3D 4.0 的具名器官與管路。原作者、版本、資料庫指定署名和授權連結收錄在原署名檔。本版另建的胸膜、腎盂、消化道銜接短管、管腔及黏膜範例均有物件層級標記。顏色、管徑、間距和形變幅度依 Q 型體形與工程測試設定。[人體模型來源與授權](../v01/ATTRIBUTION.md) · [右肺修訂及來源](../candidates/v02-c01/) · [OpenStax 解剖生理教材](https://openstax.org/details/books/anatomy-and-physiology-2e)

逐格形變可在 Blender 播放。過濾、吸收、分泌與物質收支另外用數值區室執行。測試檔保留輸入、輸出和守恆殘差，供後續生理參數校準。[實際幾何量測](qa/measured_function.json) · [系統測試](qa/integrated_fixtures.json)
