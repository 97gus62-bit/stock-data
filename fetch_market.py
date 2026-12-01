# 국장·미장 지수와 LG전자 시세를 받아 data 폴더에 저장하는 스크립트
# GitHub Actions가 아침(미장 마감 후)과 오후(국장 마감 후)에 자동으로 실행합니다.
import json
import os
from datetime import datetime, timezone, timedelta

import yfinance as yf

KST = timezone(timedelta(hours=9))

TICKERS = {
    "066570.KS": "LG전자",
    "^KS11": "코스피",
    "^KQ11": "코스닥",
    "^GSPC": "S&P500",
    "^IXIC": "나스닥",
    "^DJI": "다우",
    "^SOX": "필라델피아 반도체",
    "ES=F": "S&P500 선물",
    "NQ=F": "나스닥 선물",
    "KRW=X": "원/달러 환율",
    "^TNX": "미국 10년물 금리(%)",
}

os.makedirs("data", exist_ok=True)
result = {"updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
          "source": "Yahoo Finance (yfinance)", "items": {}}
errors = []

for symbol, name in TICKERS.items():
    try:
        df = yf.Ticker(symbol).history(period="3mo", interval="1d", auto_adjust=False)
        df = df.dropna(subset=["Close"])
        if len(df) < 2:
            raise ValueError("데이터 부족")
        last, prev = df.iloc[-1], df.iloc[-2]
        result["items"][symbol] = {
            "name": name,
            "date": df.index[-1].strftime("%Y-%m-%d"),
            "open": round(float(last["Open"]), 2),
            "high": round(float(last["High"]), 2),
            "low": round(float(last["Low"]), 2),
            "close": round(float(last["Close"]), 2),
            "prev_close": round(float(prev["Close"]), 2),
            "change_pct": round(float((last["Close"] - prev["Close"]) / prev["Close"] * 100), 2),
            "volume": int(last["Volume"]),
            "avg_volume_20d": int(df["Volume"].tail(20).mean()),
            "close_5d": [round(float(x), 2) for x in df["Close"].tail(5)],
        }
        # LG전자는 일별 기록도 CSV로 저장
        if symbol == "066570.KS":
            out = df[["Open", "High", "Low", "Close", "Volume"]].round(0).astype("int64")
            out.index = out.index.strftime("%Y-%m-%d")
            out.index.name = "date"
            out.to_csv("data/066570.csv")
    except Exception as e:
        errors.append(f"{symbol}: {e}")

result["errors"] = errors
with open("data/market.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(json.dumps(result, ensure_ascii=False, indent=2))
if not result["items"]:
    raise SystemExit("가격 데이터를 하나도 받지 못했습니다.")
