from __future__ import annotations

from typing import Any, List, Literal, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    ok: bool = True
    service: str = "a-share-quant-backend"
    status: Literal["online"] = "online"
    is_mock_mode: bool = True
    timestamp: str
    version: str = "0.1.0"


class StockQuote(BaseModel):
    code: str = Field(..., description="6位纯数字股票代码，如 600519")
    symbol: str = Field(..., description="标准化带市场后缀代码，如 600519.SH")
    exchange: Literal["SH", "SZ", "BJ"] = Field(..., description="交易所代码")
    board: str = Field(..., description="所属板块名称，如 上交所主板 / 深交所创业板")
    name: str = Field(..., description="股票简称")
    sector: str = Field(..., description="行业与概念标签")
    price: float = Field(..., description="最新价（元）")
    prev_close: float = Field(..., description="昨收价（元）")
    change: float = Field(..., description="涨跌额（元）")
    change_pct: float = Field(..., description="涨跌幅（%）")
    open_price: float = Field(..., description="今开价（元）")
    high: float = Field(..., description="最高价（元）")
    low: float = Field(..., description="最低价（元）")
    volume_hand: int = Field(..., description="成交量（手）")
    turnover_yi: float = Field(..., description="成交额（亿元）")
    pe_ttm: float = Field(..., description="市盈率 PE(TTM)")


class HistoryPoint(BaseModel):
    date: str = Field(..., description="交易日期 YYYY-MM-DD")
    close: float = Field(..., description="收盘价（元）")
    volume_hand: int = Field(..., description="成交量（手）")


class ForecastPoint(BaseModel):
    date: str = Field(..., description="预测目标交易日 YYYY-MM-DD")
    predicted_close: float = Field(..., description="预测中枢收盘价（元）")
    lower_bound: float = Field(..., description="预测置信区间下沿（元）")
    upper_bound: float = Field(..., description="预测置信区间上沿（元）")


class FactorScore(BaseModel):
    name: str = Field(..., description="量化因子维度名称")
    score: int = Field(..., ge=0, le=100, description="0-100 因子得分")
    tag: str = Field(..., description="因子状态短评")


class QuantSignalSummary(BaseModel):
    direction: Literal["bullish", "neutral", "bearish"] = Field(..., description="多空方向枚举")
    direction_label: str = Field(..., description="中文信号标签，如 看多 · 趋势偏强")
    confidence: int = Field(..., ge=0, le=100, description="模型综合置信度百分比")
    expected_return_5d_pct: float = Field(..., description="未来 5 个交易日预期涨跌幅（%）")
    target_range_5d: List[float] = Field(..., description="未来 5 日预测目标价格区间 [下沿, 上沿]")
    risk_level: str = Field(..., description="波动风险等级")
    factors: List[FactorScore] = Field(..., description="多因子评分拆解")
    rationale: str = Field(..., description="量化信号自然语言摘要")


class PredictionMeta(BaseModel):
    is_mock: bool = True
    is_preset_stock: bool = Field(..., description="是否命中精选预设标的库")
    normalized_from: str = Field(..., description="用户原始输入字符串")
    data_source: str = "Deterministic Mock Engine v0.1 (链路占位数据)"
    as_of_date: str = Field(..., description="基准截止交易日")
    history_window_days: int = 20
    forecast_horizon_days: int = 5
    disclaimer: str = "当前返回为前后端联调 Mock 假数据占位，尚未接入真实历史行情与训练模型，不构成任何投资建议。"


class StockPredictResponse(BaseModel):
    ok: bool = True
    is_mock: bool = True
    quote: StockQuote
    signal: QuantSignalSummary
    history: List[HistoryPoint]
    forecast: List[ForecastPoint]
    meta: PredictionMeta


class ErrorDetail(BaseModel):
    code: str
    message: str
    input: Optional[str] = None
    examples: List[str] = Field(default_factory=lambda: ["600519", "300750", "000001", "sh600519", "002594.SZ"])


class ErrorResponse(BaseModel):
    ok: bool = False
    error: ErrorDetail


class Disclosure(BaseModel):
    id: str
    stock_code: str
    stock_name: str
    title: str
    published_date: str
    url: str
    text: str | None = None
    raw: dict[str, Any]
    raw_text: str | None = None


class DisclosureResponse(BaseModel):
    query: str
    source: str = "巨潮资讯网"
    fetched_count: int
    saved_count: int
    items: list[Disclosure]
