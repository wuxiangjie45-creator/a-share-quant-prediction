from __future__ import annotations

import datetime as dt
import hashlib
import math
import random
import re
from typing import Dict, List, Optional, Tuple

from .schemas import (
    FactorScore,
    ForecastPoint,
    HistoryPoint,
    PredictionMeta,
    QuantSignalSummary,
    StockPredictResponse,
    StockQuote,
)


class StockCodeValidationError(ValueError):
    """Raised when user input cannot be normalized to a valid A-share 6-digit stock code."""

    def __init__(self, message: str, raw_input: str) -> None:
        super().__init__(message)
        self.message = message
        self.raw_input = raw_input


# 精选热门 A 股预设画像（保证常用演示代码贴近真实股价量级与行业特征）
PRESET_STOCKS: Dict[str, Dict[str, object]] = {
    "600519": {"name": "贵州茅台", "sector": "食品饮料 · 高端白酒", "base_price": 1536.00, "pe": 21.8, "vol_base": 28500},
    "300750": {"name": "宁德时代", "sector": "电力设备 · 动力电池", "base_price": 258.60, "pe": 22.4, "vol_base": 246000},
    "000001": {"name": "平安银行", "sector": "银行 · 股份制银行", "base_price": 11.72, "pe": 5.2, "vol_base": 980000},
    "601318": {"name": "中国平安", "sector": "非银金融 · 综合保险", "base_price": 54.80, "pe": 8.9, "vol_base": 415000},
    "002594": {"name": "比亚迪", "sector": "汽车 · 新能源整车", "base_price": 294.50, "pe": 24.1, "vol_base": 168000},
    "688981": {"name": "中芯国际", "sector": "电子 · 半导体晶圆代工", "base_price": 91.20, "pe": 86.5, "vol_base": 530000},
    "600036": {"name": "招商银行", "sector": "银行 · 零售银行龙头", "base_price": 38.95, "pe": 6.6, "vol_base": 520000},
    "000858": {"name": "五粮液", "sector": "食品饮料 · 浓香白酒", "base_price": 141.30, "pe": 16.9, "vol_base": 175000},
    "300059": {"name": "东方财富", "sector": "非银金融 · 互联网券商", "base_price": 23.45, "pe": 34.2, "vol_base": 3100000},
    "600900": {"name": "长江电力", "sector": "公用事业 · 水电龙头", "base_price": 28.60, "pe": 20.5, "vol_base": 640000},
    "000333": {"name": "美的集团", "sector": "家用电器 · 智能制造", "base_price": 72.15, "pe": 13.8, "vol_base": 290000},
    "601899": {"name": "紫金矿业", "sector": "有色金属 · 铜金矿业", "base_price": 17.85, "pe": 15.6, "vol_base": 1450000},
    "688111": {"name": "金山办公", "sector": "计算机 · AI 办公软件", "base_price": 312.40, "pe": 78.3, "vol_base": 68000},
    "601012": {"name": "隆基绿能", "sector": "电力设备 · 光伏组件", "base_price": 18.40, "pe": 29.0, "vol_base": 1120000},
}

FALLBACK_SECTORS: List[str] = [
    "计算机 · AI 与大数据",
    "电子 · 消费电子与芯片",
    "医药生物 · 创新药械",
    "机械设备 · 高端装备",
    "通信 · 算力光模块",
    "电力设备 · 新能源储电",
    "汽车 · 智能驾驶产业链",
    "基础化工 · 新材料",
]

_CODE_PATTERN = re.compile(
    r"^(?:(?P<prefix>sh|sz|bj)[\s._-]*)?(?P<code>\d{6})(?:[\s._-]*(?P<suffix>sh|sz|bj))?$",
    re.IGNORECASE,
)


def infer_exchange_and_board(code: str) -> Optional[Tuple[str, str]]:
    """Infer (exchange, board_name) from a 6-digit A-share code, or None if not in valid A-share segments."""
    if code.startswith(("600", "601", "603", "605")):
        return ("SH", "上交所主板")
    if code.startswith(("688", "689")):
        return ("SH", "上交所科创板")
    if code.startswith(("000", "001", "002", "003")):
        return ("SZ", "深交所主板")
    if code.startswith(("300", "301")):
        return ("SZ", "深交所创业板")
    if code.startswith(("43", "83", "87", "92")):
        return ("BJ", "北交所")
    return None


def normalize_stock_code(raw_code: str) -> Tuple[str, str, str, str]:
    """
    Normalize raw user input into (code_6digit, exchange, symbol_with_suffix, board_name).
    Raises StockCodeValidationError on invalid syntax or market mismatch.
    """
    cleaned = (raw_code or "").strip()
    if not cleaned:
        raise StockCodeValidationError("股票代码不能为空，请输入 6 位沪深北 A 股代码（如 600519）。", raw_code)

    match = _CODE_PATTERN.match(cleaned)
    if not match:
        raise StockCodeValidationError(
            f"无法识别股票代码 '{cleaned}'。仅支持沪深北 A 股 6 位数字代码（兼容 sh/sz/bj 前后缀，如 600519、sz300750、600519.SH）。",
            raw_code,
        )

    code = match.group("code")
    prefix = match.group("prefix")
    suffix = match.group("suffix")

    if prefix and suffix and prefix.upper() != suffix.upper():
        raise StockCodeValidationError(
            f"输入代码 '{cleaned}' 的市场前缀（{prefix}）与后缀（{suffix}）冲突。",
            raw_code,
        )

    inferred = infer_exchange_and_board(code)
    if inferred is None:
        raise StockCodeValidationError(
            f"代码 '{code}' 不属于有效的沪深北 A 股股票号段（支持 60/68/00/30/43/83/87/92 开头）。",
            raw_code,
        )

    expected_exchange, board = inferred
    explicit_market = (prefix or suffix or "").upper()
    if explicit_market and explicit_market != expected_exchange:
        raise StockCodeValidationError(
            f"市场标识 '{explicit_market}' 与代码 '{code}' 所属的 {board}（{expected_exchange}）不匹配，请直接输入 {code} 或 {code}.{expected_exchange}。",
            raw_code,
        )

    symbol = f"{code}.{expected_exchange}"
    return code, expected_exchange, symbol, board


def _recent_trading_days(anchor: dt.date, count: int) -> List[dt.date]:
    """Return `count` weekday trading dates ending on or before `anchor` in chronological order."""
    days: List[dt.date] = []
    cursor = anchor
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor -= dt.timedelta(days=1)
    days.reverse()
    return days


def _future_trading_days(after_date: dt.date, count: int) -> List[dt.date]:
    """Return `count` future weekday trading dates strictly after `after_date`."""
    days: List[dt.date] = []
    cursor = after_date + dt.timedelta(days=1)
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor += dt.timedelta(days=1)
    return days


def generate_mock_prediction(raw_code: str, reference_date: Optional[dt.date] = None) -> StockPredictResponse:
    """Generate deterministic, realistic Mock quote + 20d history + 5d forecast + quant signal."""
    code, exchange, symbol, board = normalize_stock_code(raw_code)
    today = reference_date or dt.date.today()

    # Deterministic seed from normalized 6-digit code so repeated queries are consistent
    seed_bytes = hashlib.sha256(f"a-share-quant-mvp:{code}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(seed_bytes[:8], "big"))

    preset = PRESET_STOCKS.get(code)
    is_preset = preset is not None

    if preset is not None:
        name = str(preset["name"])
        sector = str(preset["sector"])
        base_price = float(preset["base_price"])
        pe_ttm = float(preset["pe"])
        vol_base = int(preset["vol_base"])
    else:
        name = f"模拟标的·{code}"
        sector = rng.choice(FALLBACK_SECTORS)
        base_price = round(rng.uniform(9.5, 135.0), 2)
        pe_ttm = round(rng.uniform(11.0, 58.0), 1)
        vol_base = rng.randint(85000, 920000)

    # Generate 20 historical trading days ending on latest weekday
    hist_dates = _recent_trading_days(today, 20)
    as_of_date = hist_dates[-1]
    fut_dates = _future_trading_days(as_of_date, 5)

    daily_vol = rng.uniform(0.014, 0.029) if exchange != "BJ" else rng.uniform(0.022, 0.042)
    drift = rng.uniform(-0.0035, 0.0055)

    # Walk forward from T-19 around base_price so series is smooth and causal up to T
    closes: List[float] = [round(base_price * rng.uniform(0.93, 1.06), 2)]
    for _ in range(19):
        step_ret = drift + rng.gauss(0.0, daily_vol)
        step_ret = max(-0.095, min(0.095, step_ret))
        next_p = max(1.5, round(closes[-1] * (1.0 + step_ret), 2))
        closes.append(next_p)

    history: List[HistoryPoint] = []
    for idx, d in enumerate(hist_dates):
        vol_jitter = rng.uniform(0.72, 1.38)
        history.append(
            HistoryPoint(
                date=d.isoformat(),
                close=closes[idx],
                volume_hand=int(vol_base * vol_jitter),
            )
        )

    latest_close = closes[-1]
    prev_close = closes[-2]
    change = round(latest_close - prev_close, 2)
    change_pct = round((change / prev_close) * 100.0, 2)

    open_price = round(prev_close * (1.0 + rng.uniform(-0.012, 0.012)), 2)
    intraday_high = round(max(latest_close, open_price) * (1.0 + rng.uniform(0.003, 0.018)), 2)
    intraday_low = round(min(latest_close, open_price) * (1.0 - rng.uniform(0.003, 0.018)), 2)
    latest_vol_hand = history[-1].volume_hand
    # 1 手 = 100 股，成交额（亿元）= 股数 * 均价 / 1e8
    turnover_yi = round((latest_vol_hand * 100 * ((latest_close + open_price) / 2.0)) / 1e8, 2)

    # Compute mock quantitative factor scores purely from historical window [T-19..T]
    ret_5d_hist = (closes[-1] - closes[-6]) / closes[-6]
    ret_20d_hist = (closes[-1] - closes[0]) / closes[0]
    vol_ratio = history[-1].volume_hand / (sum(h.volume_hand for h in history[-6:-1]) / 5.0)

    momentum_score = int(max(22, min(92, round(55 + ret_5d_hist * 260 + ret_20d_hist * 120))))
    volume_score = int(max(25, min(94, round(50 + (vol_ratio - 1.0) * 45 + rng.uniform(-6, 8)))))
    volatility_score = int(max(30, min(90, round(82 - daily_vol * 1100 + rng.uniform(-5, 5)))))
    sentiment_score = int(max(28, min(93, round((momentum_score * 0.55 + volume_score * 0.45) + rng.uniform(-7, 7)))))

    composite_score = (
        momentum_score * 0.35
        + volume_score * 0.25
        + volatility_score * 0.15
        + sentiment_score * 0.25
    )

    if composite_score >= 60:
        direction = "bullish"
        direction_label = "看多 · 趋势偏强"
        pred_daily_drift = rng.uniform(0.004, 0.013)
    elif composite_score <= 46:
        direction = "bearish"
        direction_label = "看空 · 短期承压"
        pred_daily_drift = rng.uniform(-0.012, -0.003)
    else:
        direction = "neutral"
        direction_label = "中性 · 区间震荡"
        pred_daily_drift = rng.uniform(-0.0025, 0.0035)

    confidence = int(max(54, min(89, round(52 + abs(composite_score - 52) * 1.15))))

    forecast: List[ForecastPoint] = []
    running_pred = latest_close
    for step_idx, fd in enumerate(fut_dates, start=1):
        step_wave = math.sin(step_idx * 0.9 + rng.uniform(-0.2, 0.2)) * (daily_vol * 0.28)
        running_pred = round(running_pred * (1.0 + pred_daily_drift + step_wave), 2)
        band_half_pct = daily_vol * 1.28 * math.sqrt(step_idx)
        lower = round(running_pred * (1.0 - band_half_pct), 2)
        upper = round(running_pred * (1.0 + band_half_pct), 2)
        forecast.append(
            ForecastPoint(
                date=fd.isoformat(),
                predicted_close=running_pred,
                lower_bound=lower,
                upper_bound=upper,
            )
        )

    expected_return_5d_pct = round(((forecast[-1].predicted_close - latest_close) / latest_close) * 100.0, 2)
    target_range_5d = [forecast[-1].lower_bound, forecast[-1].upper_bound]
    risk_level = "中等偏低" if daily_vol < 0.02 else ("中等" if daily_vol < 0.03 else "偏高")

    factors = [
        FactorScore(
            name="动量趋势因子",
            score=momentum_score,
            tag="多头排列延续" if momentum_score >= 62 else ("横盘蓄势整理" if momentum_score >= 46 else "短线均线压制"),
        ),
        FactorScore(
            name="量价共振因子",
            score=volume_score,
            tag="量能温和放大" if volume_score >= 60 else ("交投趋于均衡" if volume_score >= 45 else "缩量观望为主"),
        ),
        FactorScore(
            name="波动率稳健度",
            score=volatility_score,
            tag="波动收敛可控" if volatility_score >= 62 else "日内振幅活跃",
        ),
        FactorScore(
            name="NLP 舆情热度",
            score=sentiment_score,
            tag="市场关注度升温" if sentiment_score >= 60 else ("情绪中性平稳" if sentiment_score >= 45 else "市场情绪偏谨慎"),
        ),
    ]

    rationale = (
        f"基于截至 {as_of_date.isoformat()} 的近 20 个交易日模拟序列测算，{name}（{symbol}）综合量化评分为 "
        f"{round(composite_score, 1)} 分，信号判定为「{direction_label}」。"
        f"未来 5 个交易日预测中枢指向 {forecast[-1].predicted_close:.2f} 元（预期变动 {expected_return_5d_pct:+.2f}%），"
        f"波动参考区间为 [{target_range_5d[0]:.2f}, {target_range_5d[1]:.2f}] 元。"
    )

    quote = StockQuote(
        code=code,
        symbol=symbol,
        exchange=exchange,  # type: ignore[arg-type]
        board=board,
        name=name,
        sector=sector,
        price=latest_close,
        prev_close=prev_close,
        change=change,
        change_pct=change_pct,
        open_price=open_price,
        high=intraday_high,
        low=intraday_low,
        volume_hand=latest_vol_hand,
        turnover_yi=turnover_yi,
        pe_ttm=pe_ttm,
    )

    signal = QuantSignalSummary(
        direction=direction,  # type: ignore[arg-type]
        direction_label=direction_label,
        confidence=confidence,
        expected_return_5d_pct=expected_return_5d_pct,
        target_range_5d=target_range_5d,
        risk_level=risk_level,
        factors=factors,
        rationale=rationale,
    )

    meta = PredictionMeta(
        is_mock=True,
        is_preset_stock=is_preset,
        normalized_from=raw_code.strip(),
        as_of_date=as_of_date.isoformat(),
    )

    return StockPredictResponse(
        ok=True,
        is_mock=True,
        quote=quote,
        signal=signal,
        history=history,
        forecast=forecast,
        meta=meta,
    )
