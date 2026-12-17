from __future__ import annotations

import json
from datetime import date, datetime
from http.client import HTTPException
from statistics import fmean, pstdev
from typing import Literal
from urllib.error import URLError
from urllib.request import urlopen

from .mock_engine import normalize_stock_code
from .schemas import MarketPoint, MarketResponse


class MarketSourceError(RuntimeError):
    pass


def _read_json(url: str):
    try:
        response = urlopen(url, timeout=3)
    except (TimeoutError, URLError) as exc:
        if isinstance(exc, URLError) and not isinstance(exc.reason, TimeoutError):
            raise
        response = urlopen(url, timeout=3)
    with response:
        return json.load(response)


def _daily(rows: list) -> list[MarketPoint]:
    points = []
    for row in rows:
        day, opening, close, high, low, volume = row[:6]
        point = MarketPoint(
            time=date.fromisoformat(day).isoformat(), open=opening, close=close,
            high=high, low=low, volume_hand=volume,
        )
        if not (0 < point.low <= min(point.open, point.close) <= max(point.open, point.close) <= point.high):
            raise ValueError("无效日线")
        if points and point.time <= points[-1].time:
            raise ValueError("日线日期无序")
        points.append(point)
    return points


def _minutes(rows: list[str]) -> list[MarketPoint]:
    points = []
    previous = 0
    for row in rows:
        clock, price, cumulative = row.split()[:3]
        if not ("0930" <= clock <= "1130" or "1300" <= clock <= "1500"):
            continue
        stamp = datetime.strptime(clock, "%H%M").strftime("%H:%M")
        if points and stamp <= points[-1].time:
            raise ValueError("分时数据无序")
        total = int(cumulative)
        points.append(MarketPoint(time=stamp, close=price, volume_hand=total - previous))
        previous = total
    return points


def _indicators(points: list[MarketPoint]) -> None:
    closes = []
    for i, point in enumerate(points):
        closes.append(point.close)
        if i >= 4:
            point.ma5 = round(fmean(closes[-5:]), 4)
        if i >= 9:
            point.ma10 = round(fmean(closes[-10:]), 4)
        if i >= 19:
            mid = fmean(closes[-20:])
            width = 2 * pstdev(closes[-20:])
            point.ma20 = round(mid, 4)
            point.boll_upper = round(mid + width, 4)
            point.boll_lower = round(mid - width, 4)
        if i >= 5 and point.open is not None:
            baseline = fmean(p.volume_hand for p in points[i - 5:i])
            point.volume_spike = baseline > 0 and point.volume_hand >= 2 * baseline


def fetch_market(raw_code: str, period: Literal["day", "minute"]) -> MarketResponse:
    code, exchange, symbol, board = normalize_stock_code(raw_code)
    ticker = exchange.lower() + code
    path = f"kline/kline?param={ticker},day,,,270," if period == "day" else f"minute/query?code={ticker}"
    try:
        payload = _read_json("https://web.ifzq.gtimg.cn/appstock/app/" + path)
        if payload["code"] != 0:
            raise MarketSourceError()
        data = payload["data"][ticker]
        quote = data["qt"][ticker]
        if not quote or (period == "day" and not data["day"]):
            raise LookupError()
        if quote[2] != code:
            raise ValueError("行情代码不匹配")

        source = "腾讯证券"
        if period == "day":
            rows = data["day"]
            # 腾讯北交所日线仅含当日快照，新浪的成交量以股为单位。
            if exchange == "BJ":
                source = "新浪财经（日线） · 腾讯证券（快照）"
                history = _read_json(
                    "https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData"
                    f"?symbol={ticker}&scale=240&ma=no&datalen=270"
                )
                latest = rows[-1]
                rows = [
                    [r["day"], r["open"], r["close"], r["high"], r["low"], int(r["volume"]) / 100]
                    for r in history if r["day"] < latest[0]
                ] + [latest]
            points = _daily(rows)
            trade_date = points[-1].time
            opening, high, low = points[-1].open, points[-1].high, points[-1].low
        else:
            if not data["data"]["date"]:
                raise LookupError()
            trade_date = datetime.strptime(data["data"]["date"], "%Y%m%d").date().isoformat()
            points = _minutes(data["data"]["data"])
            if not points:
                raise LookupError()
            opening, high, low = quote[5], quote[33], quote[34]

        # 腾讯科创板的日线量和分时累计量均以股计，其余板块以手计。
        if code.startswith(("688", "689")):
            for point in points:
                point.volume_hand /= 100
        _indicators(points)
        return MarketResponse(
            code=code, symbol=symbol, name=quote[1], board=board, period=period,
            source=source, trade_date=trade_date, prev_close=quote[4],
            open=opening, high=high, low=low, points=points[-250:],
        )
    except (OSError, HTTPException, ValueError, TypeError, KeyError, IndexError) as exc:
        raise MarketSourceError() from exc
