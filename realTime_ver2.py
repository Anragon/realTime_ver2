
# https://www.oracle.com/jp/virtualization/technologies/vm/downloads/virtualbox-downloads.html

from class_fxPairHolder import fxPair_Holder


########## リアルタイムシグナル通知プログラムのmain文です。

##### パラメーター群

# ボリバンの平均足の本数
n_Bolli = 20
# 異常傾向と見なす足の数
n_Anorm = 50

# どの通貨が欲しい？
# fxPair_names = ["USDJPY", "EURJPY", "GBPJPY", "AUDJPY",
#                 "CADJPY", "CHFJPY", "NZDJPY", "EURUSD",
#                 "GBPUSD", "EURGBP", "AUDUSD", "EURCHF",
#                 "AUDNZD", "EURCAD", "AUDCHF", "CADCHF",
#                 "USDCHF", "GBPCHF", "NZDCHF",
#                 "MXNJPY", "HKDJPY", "ZARJPY"] # サーチ対象の通貨ペア
fxPair_names = ["USDJPY", "EURJPY"]

# どの足が欲しい？
def_intervals = ["5m", "15m", "30m", "60m", "90m", "1d"] # サーチ対象の足
def_init_periods = ["35h", "70h", "60h", "120h", "180h", "4mo"] # 各足の取得期間
def_ref_periods = ["1d", "1d", "1d", "1d", "1d", "1d", "3d"] # 各足の取得期間

# yfinanceがサポートしていない足をフォローする
add_intervals = ["2h", "4h", "6h", "8h", "12h"]
add_init_periods = ["240h", "480h", "960h", "1920h", "4840h"]
add_ref_periods = ["1d", "1d", "1d", "1d", "1d"]

intervals = def_intervals + add_intervals
init_periods = def_init_periods + add_init_periods
ref_periods = def_ref_periods + add_ref_periods

# シグナルを通知するBOTのtoken
token = "MTE2ODc4ODc0OTQ1NTQ2NjU2OA.GEADaS.WbHoWeb1Jy_WwtMUxQ8ePwQ-1gurRp-gW8dcyU"

# 通貨ごとのDiscordのchannel_id
fxPair_chanID_dict = {
    "AUDCHF" : "1167875532852043796",
    "AUDJPY" : "1167875238869086238",
    "AUDNZD" : "1167875485448011796",
    "AUDUSD" : "1167875441684647997",
    "CADCHF" : "1167875566662328430", 
    "CADJPY" : "1167875268891901972", 
    "CHFJPY" : "1167875301024477185", 
    "EURCAD" : "1167875511192657990", 
    "EURCHF" : "1167875460856807475", 
    "EURGBP" : "1167875421828825220", 
    "EURJPY" : "1167875173706387496", 
    "EURUSD" : "1167875364161335399", 
    "GBPJPY" : "1167875207617331280", 
    "GBPUSD" : "1167875394771361813", 
    "NZDJPY" : "1167875331819065484", 
    "USDJPY" : "1167875147454230608",
    "MXNJPY" : "1169687353481236683",
    "HKDJPY" : "1169687675037569064",
    "ZARJPY" : "1169689690157363312",
    "USDCHF" : "1169888353802526780",
    "GBPCHF" : "1169888588993925160",
    "NZDCHF" : "1169887819192348704",
}



##### Phase.1 : 各足の過去データの取得

### 各通貨ペアを管理するインスタンスを作成
fxPairHolder_list = []
for fxPair_name in fxPair_names:

    # 各通貨ペアをデータを扱うインスタンスをつくる
    fxPairHolder_i = fxPair_Holder(fxPair_name, intervals, ref_periods)

    # 異常検知パラメーターの設定
    fxPairHolder_i.set_n_Bolli(n_Bolli)
    fxPairHolder_i.set_n_Anorm(n_Anorm)

    # Discordへの送信関連の設定
    fxPairHolder_i.set_token(token) # チャンネルごとにBOTを分けるなら、ここで操作する
    fxPairHolder_i.set_chanID(fxPair_chanID_dict[fxPair_name])

    # 各足のデータの履歴を取得
    fxPairHolder_i.init_fxChart_dfs(init_periods)

    # 定期実行したい機能をスケジューラーに登録（各足チャートの更新とシグナル通知、今の時点では）
    fxPairHolder_i.schedule_set(fxPairHolder_i.refresh_fxChart_df,
                                fxPairHolder_i.send_signal)
    
    # 各通貨ペアインスタンスをリストにまとめる
    fxPairHolder_list.append(fxPairHolder_i)

# 全通貨ペアのインスタンスを1つのdictにまとめる
fxPairHolder_dict = dict(zip(fxPair_names, fxPairHolder_list))



##### Phase.2 各足データのリアルタイム更新

### schedulerに登録したイベントを定期実行
for fxPair_name in fxPair_names:

    fxPairHolder_dict[fxPair_name].schedule_start()


### 自由帳
# intervals = ["1m", "2m", "5m", "15m", "30m", "60m", "90m", "1d", "1wk", "1mo"] # サーチ対象の足（yfinanceではこれだけ...）