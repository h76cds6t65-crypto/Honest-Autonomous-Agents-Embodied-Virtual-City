# 自成之境｜Q 型龍娘 v49 器官模型 v01

> 2026-11-22 逐件複驗已更正原裝配取樣。心臟與右肺、肺與胸膜等有可重現的交叉；20 件靜止網格另有具體缺陷，左右輸尿管的動畫也有自交。[完整複驗與 96 件圖錄](../audits/v01-mesh/) · [第一個右肺修正候選](../candidates/v02-c01/)

96 個可獨立開啟、編修的部件已依 A01 至 R06 的原順序完成。可以單獨拆看心臟、開啟某一組系統，或在原有服裝、骨架和身體上查看裝配。完整版以 Blender 5.2.3 LTS 驗證。

![v49 角色、胸腹器官與心腔對照](Organ_Assembly_Preview.png)

## 開啟模型

解壓後讓 `models/` 和 `systems/` 保持相鄰。兩個主要場景透過相對路徑讀取單件。若從 GitHub 下載，專案首頁的 **Code → Download ZIP** 會保留目錄結構。

| 想看什麼 | 開哪個檔案 |
| --- | --- |
| 角色全身、衣裝與 96 件器官隨骨架定位 | [GPT_Dragon_Q_v49_With_Organs_v01.blend](systems/GPT_Dragon_Q_v49_With_Organs_v01.blend) |
| 直接看體內器官與功能連接線 | [Q_Organ_Systems_v01.blend](systems/Q_Organ_Systems_v01.blend) |
| 單獨觀看心搏 | [Q_Heart_v01.blend](models/Q_Heart_v01.blend)。播放第 1–25 格。隱藏 `01 Anatomy` 集合可看四個心腔與瓣膜。 |
| 找某個部件、左右側、原定用途與檔名 | [96 件可點選索引](Components.md) |
| 檢查姿勢、穿模取樣、器官測試數值與重跑方式 | [驗收紀錄](Validation.md) |

完整角色場景沿用 v49 的蒙皮、髮型、翼膜、尾巴、荷葉裙與展示姿勢。為方便觀察內部，器官總裝場景預設關閉 `Coverings` 集合。原角色已有的眼球、皮膚與翼膜在角色整合檔由原有網格顯示，可單獨啟用相應的功能層。

## 10 個分組

| 組別 | 內容 | 件數 | 分組場景 |
| --- | --- | ---: | --- |
| A | 心臟、肺與呼吸運動 | 10 | [開啟 A 組](systems/Q_System_A_v01.blend) |
| B | 循環管路與微循環 | 11 | [開啟 B 組](systems/Q_System_B_v01.blend) |
| C | 腎臟與尿路 | 6 | [開啟 C 組](systems/Q_System_C_v01.blend) |
| D | 口咽、唾液腺與胃 | 10 | [開啟 D 組](systems/Q_System_D_v01.blend) |
| E | 腸道、肝膽與胰 | 13 | [開啟 E 組](systems/Q_System_E_v01.blend) |
| F | 神經、自主調節與內分泌 | 12 | [開啟 F 組](systems/Q_System_F_v01.blend) |
| G | 感官、發聲與皮膚 | 11 | [開啟 G 組](systems/Q_System_G_v01.blend) |
| H | 淋巴、支撐與組織樣板 | 9 | [開啟 H 組](systems/Q_System_H_v01.blend) |
| J | 龍翼、龍尾與雙角 | 8 | [開啟 J 組](systems/Q_System_J_v01.blend) |
| R | 骨盆解剖預留 | 6 | [開啟 R 組](systems/Q_System_R_v01.blend) |

`src/specification.json` 保留 96 筆最初的功能、介面、測試設計與 24-DPB 對照，也分別標記規劃當時與此次狀態。82 件一般解剖與組織樣板、8 件龍族構造及 6 件骨盆解剖都保有獨立編號。J06 的魔力庫存屬於角色世界設定。R 組在本版涵蓋解剖與鄰接定位。[原始器官清單](Original_Organ_Register.md) · [人體參考資料與素材署名](ATTRIBUTION.md)

心肺、消化與腎臟等迴路已有可重跑的簡化數值測試。工程參數採用測試條件。器官的絕對容量、真實灌流、組織力學與正式 65D 全身模型的長期聯立仍待校準。既有氧分布反例與角色外觀基準繼續保留。
