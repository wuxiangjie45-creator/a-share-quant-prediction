from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .disclosures import DisclosureSourceError, search_disclosures
from .market import MarketSourceError, fetch_market
from .mock_engine import PRESET_STOCKS, StockCodeValidationError, generate_mock_prediction, infer_exchange_and_board
from .schemas import DisclosureResponse, ErrorDetail, ErrorResponse, HealthResponse, MarketResponse, StockPredictResponse

app = FastAPI(
    title="A 股量化预测系统 API",
    description="提供 A 股行情、技术指标、上市公司公告查询与模拟预测。",
    version="0.3.0",
)

# 放行本机开发端口及任意内网/本地调试源，配合前端 Vite Proxy 实现跨域双保险零报错
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(StockCodeValidationError)
async def handle_stock_validation_error(_, exc: StockCodeValidationError) -> JSONResponse:
    payload = ErrorResponse(
        ok=False,
        error=ErrorDetail(
            code="INVALID_STOCK_CODE",
            message=exc.message,
            input=exc.raw_input,
        ),
    )
    return JSONResponse(status_code=400, content=payload.model_dump())


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        timestamp=dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
    )


@app.get("/api/stocks/presets", tags=["stocks"])
async def list_presets() -> dict:
    items = []
    for code in ("600519", "300750", "000001", "601318", "002594", "688981"):
        info = PRESET_STOCKS[code]
        inferred = infer_exchange_and_board(code)
        exchange = inferred[0] if inferred else "SH"
        items.append(
            {
                "code": code,
                "symbol": f"{code}.{exchange}",
                "name": info["name"],
                "sector": info["sector"],
            }
        )
    return {"ok": True, "is_mock": True, "items": items}


@app.get("/api/stocks/{code}/market", response_model=MarketResponse, tags=["stocks"])
def get_market(code: str, period: Literal["day", "minute"] = "day") -> MarketResponse:
    try:
        return fetch_market(code, period)
    except MarketSourceError as exc:
        raise HTTPException(status_code=502, detail="行情源暂时不可用，请稍后重试。") from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="该代码暂无所选周期的行情，请核对股票代码或切换周期。") from exc


@app.get(
    "/api/stocks/{code}/predict",
    response_model=StockPredictResponse,
    responses={400: {"model": ErrorResponse}},
    tags=["stocks"],
)
async def predict_stock(code: str) -> StockPredictResponse:
    return generate_mock_prediction(code)


@app.get(
    "/api/predict",
    response_model=StockPredictResponse,
    responses={400: {"model": ErrorResponse}},
    tags=["stocks"],
)
async def predict_stock_by_query(
    code: str = Query("", description="6位沪深北 A 股代码，支持 sh/sz/bj 前后缀"),
) -> StockPredictResponse:
    return generate_mock_prediction(code)


@app.get("/api/disclosures", response_model=DisclosureResponse, tags=["disclosures"])
def get_disclosures(q: str = Query("", description="A 股代码或公告关键词")) -> DisclosureResponse:
    query = q.strip()
    if not 1 <= len(query) <= 80:
        raise HTTPException(status_code=400, detail="请输入 1 至 80 字的股票代码或公告关键词。")
    try:
        return search_disclosures(query)
    except DisclosureSourceError as exc:
        raise HTTPException(status_code=502, detail="暂时无法获取巨潮资讯公告，请稍后重试。") from exc


def _resolve_frontend_dist() -> Path | None:
    candidates = []
    env_dir = os.environ.get("FRONTEND_DIST_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    project_root = Path(__file__).resolve().parents[2]
    candidates.append(project_root / "frontend_dist")
    candidates.append(project_root / "frontend" / "dist")
    for path in candidates:
        if (path / "index.html").is_file():
            return path
    return None


_FRONTEND_DIST = _resolve_frontend_dist()
if _FRONTEND_DIST is not None:
    _assets_dir = _FRONTEND_DIST / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="frontend-assets")

    @app.get("/", include_in_schema=False)
    async def serve_spa_index() -> FileResponse:
        return FileResponse(str(_FRONTEND_DIST / "index.html"))

