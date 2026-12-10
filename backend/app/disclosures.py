from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .mock_engine import StockCodeValidationError, infer_exchange_and_board, normalize_stock_code
from .schemas import Disclosure, DisclosureResponse

CNINFO_ORIGIN = "https://www.cninfo.com.cn"
CNINFO_FILES = "https://static.cninfo.com.cn/"
CHINA_TIME = dt.timezone(dt.timedelta(hours=8))
DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "disclosures.sqlite3"


class DisclosureSourceError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _stock_organizations() -> dict[str, str]:
    with urlopen(f"{CNINFO_ORIGIN}/new/data/szse_stock.json", timeout=3) as response:
        payload = json.loads(response.read(2_000_000))
    return {row["code"]: row["orgId"] for row in payload["stockList"] if row.get("category") == "A股"}


def _fetch_announcements(query: str, stock_code: str | None) -> list[dict]:
    today = dt.datetime.now(CHINA_TIME).date()
    org_id = None
    if stock_code:
        try:
            org_id = _stock_organizations().get(stock_code)
        except (KeyError, OSError, TypeError, ValueError):
            pass  # 证券名录不可用时，用代码检索并在本地精确过滤。

    form = {
        "pageNum": "1",
        "pageSize": "12",
        "column": "szse",
        "tabName": "fulltext",
        "searchkey": "" if org_id else stock_code or query,
        "stock": f"{stock_code},{org_id}" if org_id else "",
        "seDate": f"{today - dt.timedelta(days=180)}~{today}",
        "isHLtitle": "true",
        "sortName": "time",
        "sortType": "desc",
    }
    request = Request(
        f"{CNINFO_ORIGIN}/new/hisAnnouncement/query",
        data=urlencode(form).encode("ascii"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": CNINFO_ORIGIN,
            "Referer": f"{CNINFO_ORIGIN}/new/commonUrl/pageOfSearch?url=disclosure/list/search",
            "User-Agent": "Mozilla/5.0",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    try:
        with urlopen(request, timeout=6) as response:
            payload = json.loads(response.read(2_000_000))
    except (OSError, ValueError) as exc:
        raise DisclosureSourceError("CNINFO announcement search failed") from exc

    if isinstance(payload, dict) and isinstance(payload.get("announcements"), list):
        return payload["announcements"]
    if isinstance(payload, dict) and payload.get("totalAnnouncement") == 0:
        return []
    raise DisclosureSourceError("Unexpected CNINFO announcement response")


def _clean_text(value: str) -> str:
    text = re.sub(r"</?[A-Za-z][^<>]*>", "", html.unescape(value))
    text = re.sub(r"(?<=[\u3400-\u9fff])[ \t]*\r?\n[ \t]*(?=[\u3400-\u9fff])", "", text)
    text = "".join(character for character in text if character.isprintable() or character.isspace())
    return " ".join(text.split())


def _normalize_announcement(raw: dict, stock_code: str | None) -> Disclosure | None:
    code = str(raw.get("secCode") or "")
    if not (re.fullmatch(r"[0-9]{6}", code) and infer_exchange_and_board(code)):
        return None
    if stock_code is not None and code != stock_code:
        return None

    identifier = str(raw.get("announcementId") or "")
    title = _clean_text(str(raw.get("announcementTitle") or ""))
    file_path = str(raw.get("adjunctUrl") or "")
    if not identifier or not title or not re.fullmatch(r"finalpage/[\d-]+/[\w.-]+\.pdf", file_path, re.I):
        return None
    try:
        day = dt.datetime.fromtimestamp(int(raw["announcementTime"]) / 1000, CHINA_TIME).date()
    except (KeyError, OSError, OverflowError, TypeError, ValueError):
        return None

    return Disclosure(
        id=identifier,
        stock_code=code,
        stock_name=_clean_text(str(raw.get("secName") or "")),
        title=title,
        published_date=day.isoformat(),
        url=CNINFO_FILES + file_path,
        raw=raw,
    )


def _first_page_text(item: Disclosure) -> str | None:
    max_bytes = 512 * 1024
    size_kb = item.raw.get("adjunctSize")
    if isinstance(size_kb, int) and size_kb * 1024 > max_bytes:
        return None
    try:
        with urlopen(item.url, timeout=2.5) as response:
            document = response.read(max_bytes + 1)
        if len(document) > max_bytes or not document.startswith(b"%PDF-"):
            return None
        with PdfReader(BytesIO(document)) as pdf:
            text = pdf.pages[0].extract_text()[:1600]
        if text and sum(c.isprintable() or c.isspace() for c in text) / len(text) > 0.9:
            return text
        return None
    except (IndexError, NotImplementedError, OSError, PyPdfError, ValueError):
        return None  # 扫描件、加密件或临时下载失败时仍展示公告标题和原文链接。


def _save_announcements(items: list[Disclosure]) -> int:
    if not items:
        return 0

    db_path = Path(os.environ.get("DISCLOSURE_DB_PATH") or DEFAULT_DB)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS disclosures (
                id TEXT PRIMARY KEY,
                stock_code TEXT NOT NULL,
                stock_name TEXT NOT NULL,
                title TEXT NOT NULL,
                published_date TEXT NOT NULL,
                url TEXT NOT NULL,
                text TEXT,
                raw_json TEXT NOT NULL,
                raw_text TEXT,
                fetched_at TEXT NOT NULL
            )
            """
        )
        placeholders = ",".join("?" for _ in items)
        stored = {
            identifier: (text, raw_text)
            for identifier, text, raw_text in connection.execute(
                f"SELECT id, text, raw_text FROM disclosures WHERE id IN ({placeholders}) AND text IS NOT NULL",
                [item.id for item in items],
            )
        }
        for item in items:
            if item.id in stored:
                item.text, item.raw_text = stored[item.id]

        preview_items = [item for item in items[:2] if not item.text]
        if preview_items:
            with ThreadPoolExecutor(max_workers=2) as executor:
                for item, raw_text in zip(preview_items, executor.map(_first_page_text, preview_items)):
                    if raw_text and (text := _clean_text(raw_text)):
                        item.raw_text, item.text = raw_text, text

        fetched_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        cursor = connection.executemany(
            """
            INSERT INTO disclosures
                (id, stock_code, stock_name, title, published_date, url, text, raw_json, raw_text, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO NOTHING
            """,
            [
                (item.id, item.stock_code, item.stock_name, item.title, item.published_date, item.url,
                 item.text, json.dumps(item.raw, ensure_ascii=False), item.raw_text, fetched_at)
                for item in items
            ],
        )
        connection.executemany(
            "UPDATE disclosures SET text = ?, raw_text = ? WHERE id = ? AND text IS NULL",
            [(item.text, item.raw_text, item.id) for item in preview_items if item.text],
        )
        return cursor.rowcount


def search_disclosures(query: str) -> DisclosureResponse:
    try:
        stock_code, _, _, _ = normalize_stock_code(query)
    except StockCodeValidationError:
        stock_code = None

    upstream = _fetch_announcements(query, stock_code)
    unique: dict[str, Disclosure] = {}
    for raw in upstream:
        if isinstance(raw, dict) and (item := _normalize_announcement(raw, stock_code)):
            unique.setdefault(item.id, item)

    items = sorted(unique.values(), key=lambda item: item.published_date, reverse=True)
    return DisclosureResponse(query=query, fetched_count=len(upstream), saved_count=_save_announcements(items), items=items)
