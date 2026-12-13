# 在沒有前一段聊天的情況下恢復

先閱讀 [START_HERE.md](START_HERE.md)、[LATEST.json](LATEST.json)、[WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)。從乾淨目錄開始，保留現有工作樹。命令示範使用 POSIX shell、Git、Python 3.11 以上。打開外部原始碼、手稿、模型前先檢查來源，勿執行不明嵌入腳本。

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
