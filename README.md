# AO 幻境奇緣 — NeolithSharp + LPC 重寫骨架

用 NeolithSharp driver（通用協定引擎）+ LPC 重寫 AO server，
取代原版四 exe（Auth/Login/Game/Patch）與 MSSQL。
協定依據 `../封包表.md`（反組譯還原，未抓包）。

## 現況（2026-12-26 內容深化批）

- www client（`www/index.html` 單檔繁中）：瀏覽器登入→
  伺服器列表→角色列表/創角（職業七職+出生城、性別下拉）→
  canvas 地圖（視野跟隨、點格/方向鍵/WASD 移動、點怪攻擊、
  點 NPC 對話、聊天、背包/裝備/技能面板含數量統計、HP/MP
  條、角色 meta 顯示職業名），JS 實作 AO 框架加密，經
  wsproxy 兩段（Login→Game）binary frame 承載協定串流。
  對話選項通用（op105，SELECT 與 BANK waiting 共用；
  銀行情境標籤存錢/領錢/存物品/領物品/離開），sys_msg
  （220 頻道5）提示輸入公會名稱時聊天框 placeholder 同步提示。
  資產在 `www/assets/`（loginbg/七城地圖 map4/10/13/17/19/
  21/23 + map0/body_female1 等），地圖依 op224 map id 切換，
  缺失時顯示色塊不中斷。真幀 sprite（2026-12-26）：接
  `sprite_manifest.json`（51 sprite/48 def_id 對映，lazy 只載
  用到的圖），怪物依 def_id 站立/走路播幀、玩家/NPC body+head
  8 向播幀（方向順序與 head 錨點 -38px 為【推斷】，見
  index.html 註解），查無/未載完 fallback 色點。Mel ground：
  map10/13 以 `map<id>_ground.json` tile 三角形 affine 貼圖
  （貼圖 `assets/ground/` 149 張/2.69MB，lazy 載入、16 格
  離屏塊快取、整圖墊底），無 ground 的圖維持整圖 PNG。
  瀏覽器實測未做（見驗證節 WS e2e）。

- Login `:11031`：HELLO 版本檢查（≥2.2.3）、帳密驗證、
  伺服器列表 cmd16、密碼錯 cmd15、封號 cmd17/18、舊版 cmd23。
- Game `:2000`：主動 hello、握手、再驗帳密、角色列表
  cmd30（3×92B）、選角 cmd31→21、創角 cmd32（name20 +
  rest 首三 byte = job/race/sex，race 預設 0）、刪角 cmd34→38。
- 進圖（內層 opcode 已還原，封包表第 9 節）：選角後狀態 20
  送 cmd51 [210 addmain]，cmd43→211、cmd42 分頁→246/265/266，
  cmd44 LOADCOMPLETE 進世界送 AOI（依地圖：213 NPC 真座標
  enabled 304 筆 + 214 MonsterDistribute 真分佈 2074 隻 +
  212 同圖玩家，`data/world.json` 由
  `../tools/make_world_json.py` 產生）；cmd50 解析聊天 100/移動
  101/攻擊 102/NPC 點擊 104/技能 112，廣播依地圖，離開 215。
  出生依職業分七城（`data/world.json` `spawns`：1戰士
  map4庫姆 (244,249)/2獵人 map10亞明 (285,377)/3神官
  map13風之聖地 (253,272)/4魔法師 map17艾米達 (350,346)/
  5煉金 map19伊卡多 (217,242)/6工匠 map21加利瓦 (297,342)/
  7傳教士 map23法卡 (359,366)；座標取該圖 NPC 座標中位數
  附近可行走格【推斷】，七城依職業出生證據強、精確座標
  未知；舊 `spawn` map13 (121,180) 保留為預設落點）；
  換圖 op224（參數=新 map id
  【推斷 www 形狀】）回狀態 20 重走 cmd43/42/44，TELEPORT
  事件接換圖、同圖瞬移 223。真 client 未實測。
- NPC 商店對話：NPCServerData 事件鏈 100% 切分
  （`data/npc_data.json`，313 NPC/34 商店清單，來源
  `../data/npc_events.json` + `../tools/make_npc_data.py`），
  op104 點擊跑事件鏈，事件全類型建模（MESSAGE 304/STORE
  290/SELECT 303/CHECK/GET/WANT/HEAL/TELEPORT，及內容
  深化批補齊的銀行 BANK/公會/修理/存檔點/稱號），op105
  選項（商店 1買/2賣/5離開；BANK waiting 1存錢/2領錢/
  3存物品/4領物品/5離開），ASK_GUILDNAME 後下一個聊天
  訊息為公會名，op106 買（清單位置序、全有全無）、
  op107 賣（背包格），291/292 清單 20B 筆，稱號/公會/
  銀行等結果走 sys_msg（220 頻道5）+251+266。www 有
  對話/商店 UI（買/賣按鈕、物品名
  `www/assets/shop_items.json`）。新手金錢 1000
  【推斷種子】。事件旗標持久化存檔，任務鏈即旗標事件鏈
  （CHECK/GET/WANT 串接，無獨立任務系統）。誠實保留：
  銀行/公會/修理/存檔點/稱號的數值與流程細節多為
  【推斷】、真 client 未實測，www 本批亦未瀏覽器實測。
- 帳號/角色存 SQLite `data/ao.db`（首次開機種示範帳號
  `hero` / `secret`，含角色 Hero）。
- 框架混淆（反轉長度 + header seed + addkey 金鑰 LOGIN/AGLAIA）
  全在 `adm/protocols.lpc` 設定，driver 只加通用機制
  （`len_invert`/`seed_offset`/`cmd_in_payload`/`addkey`）。

## 啟動

```sh
cd ao-lib
dotnet <NeolithSharp>/neolith-sharp.dll -f config.ao
# [ao] login :11031 game :2000 (SQLite /data/ao.db)
# [ao] www http://127.0.0.1:18081/ (wsproxy :5998)
```

瀏覽器開 **http://127.0.0.1:18081/** 即可玩 www client
（預填 `hero` / `secret`）。www 靜態服務預設 `:18081`、
wsproxy 預設 `:5998`（client 連
`ws://<host>:5998/<目標host:port>`，白名單
127.0.0.1/localhost/`AO_PUBLIC_IP` × login/game 實際 port）。
區網開啟時設 `AO_PUBLIC_IP=<區網IP>` 並以該 IP 開頁，
否則 wsproxy 白名單不放行。改 www/ws port 時頁面可用
URL 參數對齊：`?ws=<ws port>&loginPort=<login port>`。

環境變數：`AO_LOGIN_PORT`/`AO_GAME_PORT` 改 port、
`AO_WWW_PORT` www port（預設 18081，`0` 停用）、
`AO_WS_PORT` wsproxy port（預設 5998，`0` 停用）、
`AO_PUBLIC_IP` 伺服器列表對外 IP（預設 127.0.0.1）、
`AO_AUTOREGISTER=1` 未知帳號自動註冊（測試便利，預設關）、
`AO_DROP_MULT` 掉落機率倍率（測試便利，預設 1）。

## 真 client 實測（未驗證）

1. client `IPData.ini`：LoginServer 的 `ServerPort` 改 **11031**
   （完整包原值 11030 是 Patch port，錯值）、`ServerIP` 改
   server 所在 IP；Patch 段可忽略（本骨架無 Patch server，
   client 若先連 Patch 更新需另行處理）。
2. 用 `hero` / `secret` 登入 → 選伺服器 → 角色列表 → 選角進圖。
3. 卡住時回報 client 畫面 + server log（`[ao-login]`/`[ao-game]`），
   伺服器列表 72B 與角色 92B 欄位佈局為推斷，實測後校準。

## 驗證

```sh
# 伺服器需 AO_AUTOREGISTER=1 AO_DROP_MULT=100 啟動（e2e 用新帳號）
python3 tools/ao_client_e2e.py   # 登入->map13真座標AOI->NPC/商店->
                                 # 诗人傳送換圖map10->打真分佈怪->背包/技能
python3 tools/ao_ws_e2e.py       # HTTP index/資產 + 經 wsproxy
                                 # 登入->選角->進圖->移動->聊天
                                 # [www][ws][login][game] port 可傳參
```

目錄：`adm/`（master/boot/protocols/daemons）、`cmds/`（預留）、
`data/`（SQLite）、`include/`、`clone/`、`tools/`（e2e）、
`www/`（www client + assets）。
