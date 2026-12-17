import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.main import get_market
from app.market import _daily, _indicators, _minutes
from app.mock_engine import StockCodeValidationError
from app.schemas import MarketPoint


class MarketTests(unittest.TestCase):
    def test_windows_and_spike_use_only_available_data(self):
        points = [MarketPoint(time=str(i), open=i, close=i, volume_hand=10) for i in range(1, 22)]
        points[19].volume_hand = 20
        points[20].close = 1000
        _indicators(points)
        self.assertIsNone(points[3].ma5)
        self.assertIsNone(points[8].ma10)
        self.assertIsNone(points[18].boll_upper)
        last = points[19]
        self.assertEqual((last.ma5, last.ma10, last.ma20), (18, 15.5, 10.5))
        self.assertAlmostEqual(last.boll_upper, 22.0326, places=4)
        self.assertAlmostEqual(last.boll_lower, -1.0326, places=4)
        self.assertTrue(last.volume_spike)
        self.assertFalse(points[20].volume_spike)

    def test_minutes_exclude_after_hours_and_difference_volume(self):
        points = _minutes(["0930 11 10", "1130 12 50", "1300 12 50", "1500 14 88", "1506 14 89"])
        self.assertEqual([p.volume_hand for p in points], [10, 40, 0, 38])
        self.assertEqual(points[-1].time, "15:00")
        with self.assertRaises(ValueError):
            _minutes(["0930 11 10", "0931 11 9"])

    def test_daily_mapping_and_invalid_candle(self):
        bar, = _daily([["2026-12-17", "11", "12", "13", "10", "87.000"]])
        self.assertEqual((bar.open, bar.close, bar.high, bar.low, bar.volume_hand), (11, 12, 13, 10, 87))
        with self.assertRaises(ValueError):
            _daily([["2026-12-17", 11, 12, 10, 9, 87]])

    @patch("app.market._read_json")
    def test_star_market_volume_in_shares(self, read):
        quote = ["1", "中芯国际", "688981", "119.25", "119.72", "120"] + [""] * 27 + ["120.5", "117.15"]
        read.return_value = {"code": 0, "data": {"sh688981": {
            "qt": {"sh688981": quote},
            "day": [["2026-12-17", 120, 119.25, 120.5, 117.15, "34113986.000"]],
            "data": {"date": "20261217", "data": ["0930 120 1155724", "1500 119.25 34113986"]},
        }}}
        day = get_market("688981")
        minute = get_market("688981", "minute")
        self.assertEqual(day.points[-1].volume_hand, 341139.86)
        self.assertAlmostEqual(sum(p.volume_hand for p in minute.points), 341139.86)

    @patch("app.market._read_json")
    def test_error_paths_never_return_mock(self, read):
        with self.assertRaises(StockCodeValidationError):
            get_market("sz600519")
        read.assert_not_called()
        read.return_value = {"code": 0, "data": {"sh605999": {"qt": {"sh605999": []}, "day": []}}}
        with self.assertRaises(HTTPException) as error:
            get_market("605999")
        self.assertEqual(error.exception.status_code, 404)
        read.side_effect = TimeoutError()
        with self.assertRaises(HTTPException) as error:
            get_market("600519.SH")
        self.assertEqual(error.exception.status_code, 502)
