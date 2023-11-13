
########## 全体のデータの処理に必要な関数をまとめています。

import re
import pandas as pd
import json
from urllib.request import Request, urlopen
import requests
from datetime import datetime
import yfinance as yf


# yfinanceに存在しない 2h~12hに対応したい！
def get_fxChart_df(fxPair:str, interval:str, period:str):

    tmp = re.search("([0-9]{1,2})([a-z]{1,2})", interval).groups()
    N:int = int(tmp[0])
    unit:str = tmp[1]

    if unit != "h":
        
        # yfからチャートデータを取得
        df:pd.DataFrame = yf.download(fxPair, interval=interval, period=period, progress=False)

        # 列名のスペースを削除
        df.columns = [re.sub(r"\s", "", si) for si in df.columns]
        # 日時を列によこす
        df["Datetime"] = df.index
        sr_temp = df.pop("Datetime")
        df.insert(0, "Datetime", sr_temp)
        df = df.reset_index(drop=True)

        df = df[["Datetime", "Open", "High", "Low", "Close"]]
    
    else: # 1時間足のチャートをたくさん取得し、それをもとにN時間足を作成する

        interval = "60m"
        df:pd.DataFrame = yf.download(fxPair, interval=interval, period=period, progress=False)
        # 列名のスペースを削除
        df.columns = [re.sub(r"\s", "", si) for si in df.columns]
        # df = df.reset_index(drop=True)

        # N時間ごとの時間軸
        rule = str(N) + unit.upper()
        sr_Open = df["Open"].resample(rule).first()
        sr_High = df["High"].resample(rule).max()
        sr_Low = df["Low"].resample(rule).min()
        sr_Close = df["Close"].resample(rule).last()

        df = pd.DataFrame({"Open" : sr_Open,
                           "High" : sr_High,
                           "Low" : sr_Low,
                           "Close" : sr_Close})
        # 日時を列によこす
        df["Datetime"] = df.index
        sr_temp = df.pop("Datetime")
        df.insert(0, "Datetime", sr_temp)
        df = df.reset_index(drop=True)

    return df


### 陽線？陰線？
def add_IsPositive(df:pd.DataFrame):

    df["IsPositive"] = df["Close"] > df["Open"]
    df["IsPositive"] = df["IsPositive"].astype("int")

    return df

### ボリバンを付加する
def add_Bollibands(df:pd.DataFrame, n:int):

    pooled = df["Close"].rolling(n)

    df["Upper3"] = pooled.mean() + 3*pooled.std()
    df["Upper2"] = pooled.mean() + 2*pooled.std()
    df["Upper1"] = pooled.mean() + 1*pooled.std()
    df["Mean"] = pooled.mean()
    df["Lower1"] = pooled.mean() - 1*pooled.std()
    df["Lower2"] = pooled.mean() - 2*pooled.std()
    df["Lower3"] = pooled.mean() - 3*pooled.std()

    return df


### 1σボリバンに触れているかどうか
def add_OffFromLower1(df:pd.DataFrame):

    sr_temp = df["Low"] > df["Lower1"]
    df["OffFromLower1"] = sr_temp.astype("int")

    return df

def add_OffFromUpper1(df:pd.DataFrame):

    sr_temp = df["High"] < df["Upper1"]
    df["OffFromUpper1"] = sr_temp.astype("int")

    return df

### 異常な上昇下降傾向？
def add_IsAnomalHigh(df:pd.DataFrame, n_Anorm=60):

    sr_temp = df["OffFromLower1"].astype("int").fillna(0)
    cumsum = sr_temp.rolling(n_Anorm).sum() >= n_Anorm
    df["IsAnormalUpper"] = cumsum.astype("int")

    return df

def add_IsAnomalLow(df:pd.DataFrame, n_Anorm=60):

    sr_temp = df["OffFromUpper1"].astype("int").fillna(0)
    cumsum = sr_temp.rolling(n_Anorm).sum() >= n_Anorm
    df["IsAnormalLower"] = cumsum.astype("int")

    return df

### yfinance上のinterval表記(15mとか)を、分の数字表記に変換
def strInterval_to_numMinute(interval:str):

    unit_to_minute = {"m":1, "h":60, "d":1440, "wk":10080, "mo":43200}

    tmp = re.search("([0-9]{1,2})([a-z]{1,2})", interval).groups()
    num = int(tmp[0])
    unit = tmp[1]
    numMinute = num * unit_to_minute[unit]
    
    return numMinute

### discordのwebhookにメッセージを送り付ける関数
def post_discord_ver1(webhook_url:str, subject:str, message:str):

    headers = {
        "Content-Type" : "application/json",
        "User-Agent" : "DiscordBot (private use) Python-urllib/3.10",
    }

    data = {
        "username" : subject,
        #"avatar_url" : "http://drive.google.com/uc?export=view&id=1ErEorwKlemBNOlNiXWYM26mwVImmCXXg",
        "content" : message,
        }
    
    request = Request(
        webhook_url,
        data = json.dumps(data).encode(),
        headers = headers,
    )

    with urlopen(request) as res:
        assert res.getcode() == 204

# Enbedsバージョン
def post_discord_ver2(webhook_url:str, subject:str, embeds):

    headers = {
        "Content-Type" : "application/json",
        "User-Agent" : "DiscordBot (private use) Python-urllib/3.10",
    }

    data = {
        "username" : subject,
        "embeds" : embeds
        }
    
    request = Request(
        webhook_url,
        data = json.dumps(data).encode(),
        headers = headers,
    )

    with urlopen(request) as res:
        assert res.getcode() == 204

# Discordに送り付けるシグナルのEnbedsを作る
def make_fxEnbeds_ver1(fxPair:str, interval:str, state:str, position:str):

    fxPair_name_lower = fxPair.lower()
    interval_min = strInterval_to_numMinute(interval)

    embeds = [
        {
            "title" : "The chart is here",
            "color" : 5620992,
            "timestamp":str(datetime.utcnow()),
            "url": "https://www.gaitame.com/markets/chart/{0}.html?interval={1}".format(fxPair_name_lower, interval_min),
            "fields": [
                {
                    "name": ":mag: Scope",
                    "value": str(interval) + " int.",
                    "inline":True
                },
                {
                    "name": ":dizzy: State",
                    "value": state,
                    "inline":True
                },
                {
                    "name": ":point_right: Position",
                    "value": position,
                    "inline":True
                }
            ]
        }
    ]

    return embeds



# Enbeds+ channel_id バージョン
def post_discord_ver3(token:str, channel_id:str, payload, *files):

    url = "https://discordapp.com/api/channels/{0}/messages".format(channel_id)
    headers = {
        "Authorization": "Bot {0}".format(token)
    }

    res = requests.post(url, headers=headers, files=files, data=payload)


# Discordに送り付けるシグナルのEnbedsのpayload(とimage)を準備する
def make_fxEnbeds_ver2(fxPair:str, interval:str, state:str, position:str):

    fxPair_name_lower = fxPair.lower()
    interval_min = strInterval_to_numMinute(interval)

    # 良くわからないけど、dict形式にする必要がある
    payload = {

        "payload_json" : {
            "username"      : "Username",
            #"avatar_url"    : "https://github.com/qiita.png",
            "embeds": [
                {
                    "title"         : "The chart is here",
                    #"description"   : "description",
                    "url": "https://www.gaitame.com/markets/chart/{0}.html?interval={1}".format(fxPair_name_lower, interval_min),
                    "timestamp":str(datetime.utcnow()),
                    "color"         : 5620992,
                    "image": {
                        "url"       : "attachment://sample.jpg"
                    },
                    "footer": {
                        "text": "From Render"
                    },
                    "fields": [
                        {
                            "name": ":mag: Scope",
                            "value": str(interval) + " int.",
                            "inline":True
                        },
                        {
                            "name": ":dizzy: State",
                            "value": state,
                            "inline":True
                        },
                        {
                            "name": ":point_right: Position",
                            "value": position,
                            "inline":True
                        }
                    ]
                }
            ]
        }
    }

    # 良くわからないけど、dict形式にする必要がある
    payload['payload_json'] = json.dumps(payload['payload_json'], ensure_ascii=False)

    # ### 添付する画像の取り込み
    # with open("sample.jpg", 'rb') as f:
    #     file_image = f.read()
    # files  = {
    #     "logo_effect" : ("sample.jpg", file_image),
    # }

    return payload
