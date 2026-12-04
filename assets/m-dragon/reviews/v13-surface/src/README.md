# 重跑 M 型 v13 的白模與器官檢查

從[原版角色頁](../../../v13/)下載完整 ZIP，解壓到含有 `Dragon_M_v13.blend` 和原版 `tests` 目錄的資料夾。在 Linux 安裝 Blender 5.2.3、C 與 C++17 編譯器、Python 3、NumPy、SciPy、Pillow、ReportLab 與 Noto CJK 字型，再從此目錄執行下列命令。

```bash
BLENDER_BIN=/path/to/blender bash run.sh /path/to/extracted/v13 /path/to/output
```

`geo` 是可重算的評估後網格，位於角色共同世界座標。`qa` 收錄影格、部件配對、局部交點與配色以外的幾何試驗。`views` 存放六面圖、同鏡位疊圖、局部剖面及圖冊。輸入的總裝僅供讀取。公開 ZIP 內的 Blender 檔 SHA-256 為 `ec5179906ab61ec678072f2546f98dfade2aba756a96fa17dc324cbabf27f879`。

## 如何讀數字

- `intersect.cpp` 用包圍盒分樹找候選三角面，保留邊穿越另一個三角面內部的嚴格交叉，平面距離容差為 0.00000001 公尺，重心座標邊界留量為 0.0000001。Body 自身測試排除有共同頂點座標的面對，共邊、單點接觸與共平面重疊不計入。
- `meshcheck.py` 在四種姿勢按編號檢查全部器官配對，同時比較原生外皮、角色附肢及碰撞包絡。G08 與 Body 的對應先經頂點與三角面逐項比對，再從重複的 Body 對 G08 配對中排除。
- `motion.py` 直接重算第 1 至 97 格的骨架和幾何節點。`verify.py` 用 Blender BVH 與 v13 的原判定式獨立複核指定交點。`skin_topology.py` 按完全相同座標焊接後統計拓撲，並分開主皮膚與二十個手足甲網格塊。
- `wing_surface.py` 量翼膜三角面中心到最近內皮的距離，以面積加權。4 mm 用來顯示超過名義 2 mm 厚度兩倍的區域。`wing_study.py` 在第 73 格測試 27 組收翼幅度與方向，每組保留同一對照姿勢的 Body、後髮、裙身、腰身與蓬袖。
- 圖片使用 Blender 評估後的三角面、正交相機及深度緩衝。衣物採原版漫射顏色，器官採診斷用色。剖線由三角面切實際平面得到。疊圖的三層共用相機與世界座標，皮膚描邊寬度只用來辨識輪廓。
