# Robotic 選配評估 · 2026-12-21

評估 [LEXUGE/robotic 固定版](https://github.com/LEXUGE/robotic/tree/de5a80dbbee068fcfc524dd39e0ab44c615cfe44)。9 份檔案核對 Git blob。未找到明示再授權條款，LICENSE_PENDING。此處僅提供自行撰寫的離線檢查及彙總。站台、API、下載服務與一鍵部署均預設停用，人體模擬不匯入此工具。未變更正式網站、主機防火牆、Cloudflare 或使用者電腦。

上游用途是按來源網段篩選特定組織流量。ARIN RDAP 提供組織與 ASN 關係，RIPEstat 提供公告前綴，另取 Claude 公布的爬蟲及服務地址。GitHub Actions 排程為每週一 03:17 UTC，另可手動執行。核對資料內時間、來源、網段與筆數差異後另行審核部署。自動更新倉庫與現場套用規則是兩個步驟。

本次資料快照含 5 個 ASN，整併後 17 條 IPv4、2 條 IPv6。以本機副本執行 python3 -B robotic_review.py /path/to/robotic，核對 [offline.json](offline.json)。已重跑上游 --check，暫存 CSV 破壞測試確實失敗，還原後再通過。未抓取即時路由、未重放流量，實際誤擋率未知。快照一致性不能證明地址仍完整或正確。

nftables 範本涵蓋主機入站流量，反向代理後可能只見代理地址。Cloudflare 清單及 ASN 條件與主機所見來源不一定相同。共享出口、網段重新分配及正常 API 整合可能被波及。若日後權利及部署均獲准，先保存舊版設定與清單、驗證管理旁路，在測試站僅記錄命中，核對登入、下載、回呼及健康檢查。測量漏擋與誤擋後才考慮限定主機名和路由。異常時停用該條規則、恢復版本化清單與原規則，核對正常請求及管理路徑。正式回滾演練 NOT_RUN。存取授權、頻率限制和資料保護仍需獨立處理。
