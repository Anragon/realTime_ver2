
########## 各通貨ペアごとに、チャートデータの保持や処理、シグナル通知を行うクラスを記述しています。

from module_global import *
# from apscheduler.schedulers.background import BackgroundScheduler
import schedule
import time


##### 各通貨ペアのデータを管理するクラス
class fxPair_Holder:

    ### もろもろの初期化
    def __init__(self, fxPair_name:str, intervals, ref_periods) -> None:

        ### 通貨ペア関連
        self.fxPair:str = fxPair_name # 通貨ペアの名称、USDJPYとか
        self.intervals:list[str] = intervals # 取り扱いたい足の種類
        self.ref_periods:list[str] = ref_periods # 取り扱いたい足の更新期間
        self.fxPair_dict:dict = {} # 各足チャートを保存するためのdict
        self.n_Bolli = 20 # ボリンジャーバンドの移動平均足数
        self.n_Anorm = 60 # 異常傾向と見なす足数

        ### 送信先関連
        # シグナルを通知するBOTのtoken
        self.token = "MTE2ODc4ODc0OTQ1NTQ2NjU2OA.GEADaS.WbHoWeb1Jy_WwtMUxQ8ePwQ-1gurRp-gW8dcyU"
        # シグナルを送り付けるDiscordのwebhook
        self.webhook = "https://discord.com/api/webhooks/1167577734051024946/rnX1yOh3hVctBLxw8JGDEpUNC0ZtEqEl1Ht7UBFzvHjigieSlTfxrnPZtO9v5koYQxv1"
        # シグナルを送り付けるDiscordのchannelのid
        self.channel_id = "1167874939412545699"
    
    # ボリンジャーバンドの移動平均足数に変更があるなら
    def set_n_Bolli(self, n_Bolli:int):
        self.n_Bolli = n_Bolli

    # 異常と見なす足数に変更があるなら
    def set_n_Anorm(self, n_Anorm:int):
        self.n_Anorm = n_Anorm
    
    # シグナルを通知するBOTに変更があるなら
    def set_token(self, token:str):
        self.token = token
    
    # シグナル送信先のchannel_idに変更があるなら
    def set_chanID(self, channel_id:str):
        self.channel_id = channel_id
    
    ### 各足のチャートデータの初期化。足ごとに行う
    # fxPair:通貨ペア, period:足の習得期間
    def init_fxChart_dfs(self, init_periods):

        fxPair = self.fxPair + "=X"
        df_list = []
        for i in range(len(self.intervals)):
            
            # yfからチャートデータを取得
            df:pd.DataFrame = get_fxChart_df(fxPair, interval=self.intervals[i], period=init_periods[i])

            # 各指標を追加
            df = add_IsPositive(df)
            df = add_Bollibands(df, self.n_Bolli)
            df = add_OffFromLower1(df)
            df = add_OffFromUpper1(df)
            df = add_IsAnomalHigh(df, self.n_Anorm)
            df = add_IsAnomalLow(df, self.n_Anorm)

            df_list.append(df)
        
        # 各足ごとのdfを、dictにまとめる
        self.fxPair_dict = dict(zip(self.intervals, df_list))
        del df_list

        print(self.fxPair + " Initialised")
    

    ### 各足のチャートデータの更新
    # fxPair:通貨ペア, period:足の習得期間, interval:足の長さ
    def refresh_fxChart_df(self, interval):

        fxPair = self.fxPair + "=X"
        # yfからチャートデータを、更新に必要な分だけ取得
        df_new:pd.DataFrame = get_fxChart_df(fxPair, interval=interval, period=self.ref_periods[self.intervals.index(interval)])

        # 保持していたdfと、最新のdfを統合する
        df:pd.DataFrame = self.fxPair_dict[interval]
        df = df[df_new.columns.to_list()]
        df = pd.concat([df, df_new], axis=0).drop_duplicates(subset="Datetime", keep="last").sort_values(by="Datetime")
        # 最新80足だけを残す
        df = df.tail(80)

        # 各指標を追加
        df = add_IsPositive(df)
        df = add_Bollibands(df, self.n_Bolli)
        df = add_OffFromLower1(df)
        df = add_OffFromUpper1(df)
        df = add_IsAnomalHigh(df, self.n_Anorm)
        df = add_IsAnomalLow(df, self.n_Anorm)

        self.fxPair_dict[interval] = df

    
    ### Discordにシグナルを送り付けるメソッド
    def send_signal(self, interval):

        df:pd.DataFrame = self.fxPair_dict[interval]
        # 一番新しいデータ
        sr_latest = df.tail(2)

        # # ツキアシニハ、サカラウナ
        # macroTrend = self.fxPair_dict["1mo"].tail(1)
        # MacroIsPositive = macroTrend["IsPositive"].iloc[0]

        # # 異常傾向がみられたら、シグナルをDiscordに送信
        # if (sr_latest["IsAnormalUpper"].iloc[0]):
        #     message = "Scope : " + interval + " " + "AnormHi SHORT"
        #     post_discord_ver1(self.webhook, self.fxPair, message)
        
        # if (sr_latest["IsAnormalLower"].iloc[0]):
        #     message = "Scope : " + interval + " " + "AnormLo LONG"
        #     post_discord_ver1(self.webhook, self.fxPair, message)

        # 異常上昇傾向がみられたら、シグナルをDiscordに送信
        if (sr_latest["IsAnormalUpper"].iloc[0] == 0)&(sr_latest["IsAnormalUpper"].iloc[1] == 1):

            payload = make_fxEnbeds_ver2(self.fxPair, interval, "Anorm. Hi Begin", "SHORT")
            post_discord_ver3(self.token, self.channel_id, payload)
        
        elif (sr_latest["IsAnormalUpper"].iloc[0] == 1)&(sr_latest["IsAnormalUpper"].iloc[1] == 0):

            payload = make_fxEnbeds_ver2(self.fxPair, interval, "Anorm. Hi End", "SHORT")
            post_discord_ver3(self.token, self.channel_id, payload)
        
        # 異常下降傾向がみられたら、シグナルをDiscordに送信
        if (sr_latest["IsAnormalLower"].iloc[0] == 0)&(sr_latest["IsAnormalLower"].iloc[1] == 1):

            payload = make_fxEnbeds_ver2(self.fxPair, interval, "Anorm. Lo Begin", "LONG")
            post_discord_ver3(self.token, self.channel_id, payload)
        
        elif (sr_latest["IsAnormalLower"].iloc[0] == 1)&(sr_latest["IsAnormalLower"].iloc[1] == 0):

            payload = make_fxEnbeds_ver2(self.fxPair, interval, "Anorm. Lo End", "LONG")
            post_discord_ver3(self.token, self.channel_id, payload)
        
    
    ### 各足の刻みごとに行うタスクをSchedulerに登録する
    def schedule_set(self, *methods):

        # 足ごとに動作周期が異なるので、足ごとに分類
        for interval in self.intervals:

            # yfの期間表記を、N分に変換
            interval_min = strInterval_to_numMinute(interval)
            for i in range(int(24*60/interval_min)):

                rep_time_min = interval_min*i
                h = int(rep_time_min / 60)
                m = rep_time_min - 60*h
                rep_time = f"{h:02}:{m:02}"

                # 定期動作をSchedulerに登録
                for method in methods:
                    schedule.every().day.at(rep_time).do(method, interval)
    
    
    ### Schedulerに登録したジョブを各々定期実行させる
    def schedule_start(self):

        while True:
            schedule.run_pending()
            time.sleep(1)

