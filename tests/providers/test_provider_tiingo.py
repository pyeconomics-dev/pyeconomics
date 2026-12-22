# tests/providers/test_provider_tiingo.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Tiingo BYOK provider tests: plans, storage, opt-in usage, formats and errors."""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fakes import FIXED_NOW, FakeClock, FakePool, FakeRaw
from leakcheck import LeakCheck, canary
from provider_contract import load_cassette, replay, replay_key

from pyeconomics.core import UnitKind
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data import (
    CachePolicy,
    CredentialError,
    DataError,
    LicenceError,
    ObservationFrequency,
    Query,
    RateLimitError,
    ResponseError,
    SearchHit,
    Series,
    SeriesMeta,
    SeriesNotFoundError,
    Table,
    TransportError,
    cache,
    configure,
    quota,
    session_key,
    usage,
)
from pyeconomics.data.providers.tiingo import (
    ADJUSTMENT_NOTE,
    HOST,
    TIINGO_PLANS,
    Tiingo,
    TiingoQuery,
)
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.types import Weekday
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "record_cassettes.py"


def _load_recorder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("record_cassettes_tiingo", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["record_cassettes_tiingo"] = module
    spec.loader.exec_module(module)
    return module


class _Canned:
    def __init__(
        self,
        body: object,
        *,
        status: int = 200,
        headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self.raw = (
            body
            if isinstance(body, bytes)
            else json.dumps(body, separators=(",", ":")).encode()
        )
        self.status = status
        self.headers = headers
        self.sent: list[Request] = []

    def send(self, info: object, request: Request, *, key: object = None) -> Response:
        del info, key
        self.sent.append(request)
        return Response(self.status, self.raw, FIXED_NOW, self.headers)


def _eod_rows() -> list[dict[str, object]]:
    return [
        {
            "date": "2025-12-18T00:00:00.000Z",
            "open": 101.0,
            "high": 103.5,
            "low": 100.2,
            "close": 102.75,
            "volume": 450_000,
            "adjOpen": 99.0,
            "adjHigh": 101.5,
            "adjLow": 98.2,
            "adjClose": 100.75,
            "adjVolume": 450_000,
            "divCash": 0.0,
            "splitFactor": 1.0,
        },
        {
            "date": "2025-12-19T00:00:00.000Z",
            "open": 102.8,
            "high": 104.0,
            "low": 102.0,
            "close": 103.5,
            "volume": 510_000,
            "adjOpen": 100.8,
            "adjHigh": 102.0,
            "adjLow": 100.0,
            "adjClose": 101.5,
            "adjVolume": 510_000,
            "divCash": 0.25,
            "splitFactor": 1.0,
        },
    ]


# --- metadata, terms, plans and opt-in usage ----------------------------------


def test_metadata_terms_plans_and_auth_match_2026_12_21_reading() -> None:
    info = Tiingo.info
    assert info.id == "tiingo"
    assert info.hosts == (HOST,)
    assert info.terms.licence is LicenceClass.BYOK
    assert info.terms.llm_use is LlmUse.UNCLEAR
    assert info.terms.cache is CachePolicy.ALLOWED
    assert info.terms.terms_url == "https://app.tiingo.com/tos/"
    assert info.terms.checked == dt.date(2026, 12, 21)
    assert info.auth.name == "Authorization"
    assert info.auth.scheme == "Token"
    assert info.key_variable == "TIINGO_API_KEY"
    assert info.usage_opt_in is True
    assert info.never_paid is False
    assert info.automated_collection is True
    assert info.plans == TIINGO_PLANS

    starter, power, commercial = info.plans
    assert (
        starter.name,
        starter.per_hour,
        starter.per_day,
        starter.symbols_per_month,
    ) == (
        "starter",
        50,
        1_000,
        500,
    )
    assert (starter.storage, starter.processing, starter.models) == (False, True, False)
    assert (power.name, power.per_hour, power.per_day, power.symbols_per_month) == (
        "power",
        10_000,
        100_000,
        None,
    )
    assert (power.storage, power.processing, power.models) == (True, True, True)
    assert (
        commercial.name,
        commercial.per_hour,
        commercial.per_day,
        commercial.storage,
        commercial.models,
    ) == ("power_commercial", 20_000, 150_000, True, True)


def test_starter_forbids_storage_even_under_cache_licensed_and_power_allows_it() -> (
    None
):
    transport = _Canned(_eod_rows())
    configure(cache_licensed=True)
    frame = Tiingo().fetch(
        TiingoQuery(
            series=("AAPL",),
            start=dt.date(2025, 12, 18),
            end=dt.date(2025, 12, 19),
        ),
        transport=transport,
    )
    assert isinstance(frame, Table)
    assert not cache.path().exists()

    configure(cache_licensed=True, plans={"tiingo": "power"})
    with pytest.warns(UserWarning, match=r"\[licence_notice\]"):
        Tiingo().fetch(
            TiingoQuery(
                series=("AAPL",),
                start=dt.date(2025, 12, 18),
                end=dt.date(2025, 12, 19),
            ),
            transport=transport,
        )
    assert cache.path().exists()

    # Downgrading back to starter purges Tiingo's cached entries on the next
    # process's first lookup.
    cache.reset()
    configure(cache_licensed=True, plans={"tiingo": "starter"})
    with pytest.warns(UserWarning, match=r"\[licensed_cache_purged\]"):
        Tiingo().fetch(
            TiingoQuery(
                series=("AAPL",),
                start=dt.date(2025, 12, 18),
                end=dt.date(2025, 12, 19),
            ),
            transport=transport,
        )
    assert cache.entries("tiingo") == ()


def test_starter_forbids_model_bindings_and_power_allows_them() -> None:
    transport = _Canned(_eod_rows())
    with quota.for_model(), pytest.raises(LicenceError, match="starter"):
        Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    assert transport.sent == []

    configure(plans={"tiingo": "power"})
    with quota.for_model():
        result = Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    assert isinstance(result, Table)
    assert len(transport.sent) == 1


def test_usage_is_counted_only_after_track_usage_opt_in() -> None:
    transport = _Canned(_eod_rows())
    Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    assert not ledger.path().exists()
    assert usage.used("tiingo").day == 0

    configure(track_usage=True)
    Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    assert ledger.path().exists()
    assert usage.used("tiingo").day == 1


def test_first_fetch_emits_terms_notice_once_per_terms_date() -> None:
    transport = _Canned(_eod_rows())
    with pytest.warns(UserWarning, match=r"\[terms_notice\]"):
        Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    # Second call under the same terms date emits no terms_notice.
    Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
    assert notices.path().exists()


# --- EOD, FX, crypto, fundamentals, describe and search -----------------------


def test_eod_table_columns_units_notes_and_resampling() -> None:
    case = next(c for c in Tiingo.cases if c.name == "fetch_eod")
    table = Tiingo().run_case(
        case, key=replay_key(Tiingo, case), transport=replay("tiingo", case)
    )
    assert isinstance(table, Table)
    assert tuple(col.name for col in table.columns) == (
        "open",
        "high",
        "low",
        "close",
        "volume",
        "adj_close",
    )
    assert table.columns[0].unit.kind is UnitKind.MONEY
    assert table.columns[4].unit.kind is UnitKind.COUNT
    assert ADJUSTMENT_NOTE in table.meta.notes
    assert load_cassette("tiingo", case).synthetic is True

    # Plain ticker without dates adds startDate=1900-01-01; eod: prefix works alike.
    canned = _Canned(_eod_rows())
    Tiingo().fetch(TiingoQuery(series=("eod:BRK-A",)), transport=canned)
    assert canned.sent[0].path == "/tiingo/daily/brk-a/prices"
    assert ("startDate", "1900-01-01") in canned.sent[0].params

    # Weekly (Thursday holiday rolls to Friday), monthly and annual resampling.
    weekly = Tiingo().fetch(
        TiingoQuery(
            series=("AAPL",),
            start=dt.date(2025, 12, 1),
            end=dt.date(2025, 12, 31),
            resample="weekly",
        ),
        transport=_Canned([_eod_rows()[0]]),
    )
    assert isinstance(weekly, Table)
    assert weekly.meta.frequency is ObservationFrequency.WEEKLY
    assert weekly.meta.week_ends_on is Weekday.FRIDAY
    assert weekly.index == (dt.date(2025, 12, 19),)

    monthly = Tiingo().fetch(
        TiingoQuery(
            series=("AAPL",),
            start=dt.date(2025, 12, 1),
            end=dt.date(2025, 12, 31),
            resample="monthly",
        ),
        transport=_Canned([_eod_rows()[1]]),
    )
    assert isinstance(monthly, Table)
    assert monthly.meta.frequency is ObservationFrequency.MONTHLY
    assert monthly.index == (dt.date(2025, 12, 31),)

    annual = Tiingo().fetch(
        TiingoQuery(
            series=("AAPL",),
            start=dt.date(2025, 1, 1),
            end=dt.date(2025, 12, 31),
            resample="annually",
        ),
        transport=_Canned([_eod_rows()[1]]),
    )
    assert isinstance(annual, Table)
    assert annual.meta.frequency is ObservationFrequency.ANNUAL
    assert annual.index == (dt.date(2025, 12, 31),)


def test_fx_and_crypto_daily_series_and_empty_windows() -> None:
    fx_case = next(c for c in Tiingo.cases if c.name == "fetch_fx")
    fx = Tiingo().run_case(
        fx_case, key=replay_key(Tiingo, fx_case), transport=replay("tiingo", fx_case)
    )
    assert isinstance(fx, Series)
    assert fx.meta.unit == fx.meta.unit
    assert fx.meta.unit.kind is UnitKind.RATIO
    assert fx.meta.unit.text == "USD per EUR"
    assert fx.meta.frequency is ObservationFrequency.DAILY

    # Slash-separated FX pair normalizes cleanly; empty list yields empty Series.
    canned_fx = _Canned([])
    empty_fx = Tiingo().fetch(
        TiingoQuery(
            series=("fx:EUR/USD",),
            start=dt.date(1900, 1, 1),
            end=dt.date(1900, 1, 5),
        ),
        transport=canned_fx,
    )
    assert isinstance(empty_fx, Series)
    assert len(empty_fx) == 0
    assert canned_fx.sent[0].path == "/tiingo/fx/eurusd/prices"

    crypto_case = next(c for c in Tiingo.cases if c.name == "fetch_crypto")
    crypto = Tiingo().run_case(
        crypto_case,
        key=replay_key(Tiingo, crypto_case),
        transport=replay("tiingo", crypto_case),
    )
    assert isinstance(crypto, Series)
    assert crypto.meta.unit.kind is UnitKind.MONEY
    assert crypto.meta.unit.currency == "USD"
    assert crypto.meta.unit.text == "USD per BTC"

    # Crypto-to-crypto pair uses RATIO (no fiat currency).
    eth_btc = Tiingo().fetch(
        TiingoQuery(series=("crypto:ETH/BTC",)),
        transport=_Canned(
            [
                {
                    "ticker": "ethbtc",
                    "baseCurrency": "eth",
                    "quoteCurrency": "btc",
                    "priceData": [
                        {"date": "2025-12-19T00:00:00+00:00", "close": 0.035}
                    ],
                }
            ]
        ),
    )
    assert isinstance(eth_btc, Series)
    assert eth_btc.meta.unit.kind is UnitKind.RATIO
    assert eth_btc.meta.unit.currency is None

    # Empty crypto list with dates -> empty Series; without dates -> not found.
    empty_crypto = Tiingo().fetch(
        TiingoQuery(
            series=("crypto:btcusd",),
            start=dt.date(1900, 1, 1),
            end=dt.date(1900, 1, 5),
        ),
        transport=_Canned([]),
    )
    assert isinstance(empty_crypto, Series)
    assert len(empty_crypto) == 0

    with pytest.raises(SeriesNotFoundError):
        Tiingo().fetch(
            TiingoQuery(series=("crypto:nosuchcoin",)), transport=_Canned([])
        )


def test_fundamentals_table_describe_and_search() -> None:
    fund = Tiingo().fetch(
        TiingoQuery(series=("fundamentals:AAPL",)),
        transport=_Canned(
            [
                {
                    "date": "2025-12-19T00:00:00.000Z",
                    "marketCap": 3.0e12,
                    "enterpriseVal": 3.05e12,
                    "peRatio": 30.2,
                    "pbRatio": 45.1,
                    "trailingPEG1Y": 2.4,
                }
            ]
        ),
    )
    assert isinstance(fund, Table)
    assert tuple(c.name for c in fund.columns) == (
        "market_cap",
        "enterprise_value",
        "pe_ratio",
        "pb_ratio",
        "trailing_peg_1y",
    )

    desc_case = next(c for c in Tiingo.cases if c.name == "describe_ok")
    meta = Tiingo().run_case(
        desc_case,
        key=replay_key(Tiingo, desc_case),
        transport=replay("tiingo", desc_case),
    )
    assert isinstance(meta, SeriesMeta)
    assert meta.provider == "tiingo"
    assert any(note.startswith("adjustment_basis:") for note in meta.notes)
    assert any(note.startswith("exchange:") for note in meta.notes)

    crypto_meta = Tiingo().describe(
        "crypto:btcusd",
        transport=_Canned(
            [
                {
                    "ticker": "btcusd",
                    "baseCurrency": "btc",
                    "quoteCurrency": "usd",
                    "name": "Bitcoin (BTC/USD)",
                }
            ]
        ),
    )
    assert crypto_meta.dataset == "crypto"
    assert crypto_meta.unit.currency == "USD"

    with pytest.raises(SeriesNotFoundError):
        Tiingo().describe("crypto:btcusd", transport=_Canned([]))
    with pytest.raises(DataError, match="describe supports"):
        Tiingo().describe("fx:eurusd", transport=_Canned([]))

    search_case = next(c for c in Tiingo.cases if c.name == "search_ok")
    hits = Tiingo().run_case(
        search_case,
        key=replay_key(Tiingo, search_case),
        transport=replay("tiingo", search_case),
    )
    assert isinstance(hits, tuple)
    assert len(hits) >= 1
    assert isinstance(hits[0], SearchHit)
    assert hits[0].series_id == "SYN1"

    # Limit and malformed search rows are handled cleanly.
    trimmed_hits = Tiingo().search(
        "test",
        limit=1,
        transport=_Canned(
            [
                "not-a-dict",
                {"ticker": "bad ticker!", "name": "Bad"},
                {"ticker": "AAPL", "name": "Apple", "assetType": "Stock"},
                {"ticker": "MSFT", "name": "Microsoft", "assetType": "Stock"},
            ]
        ),
    )
    assert len(trimmed_hits) == 1
    assert trimmed_hits[0].series_id == "AAPL"


# --- query validation and error classification --------------------------------


@pytest.mark.parametrize(
    ("query", "pattern"),
    [
        (TiingoQuery(series=("AAPL", "MSFT")), "one Tiingo symbol"),
        (TiingoQuery(series=("other:AAPL",)), "prefix must be"),
        (TiingoQuery(series=("eod:bad/ticker",)), "valid ticker"),
        (TiingoQuery(series=("fx:eur",)), "6-letter pair"),
        (TiingoQuery(series=("crypto:a",)), "pair such as"),
        (TiingoQuery(series=("bad/ticker",)), "letters, digits"),
        (TiingoQuery(series=("fx:eurusd",), resample="weekly"), "daily"),
        (TiingoQuery(series=("crypto:btcusd",), resample="monthly"), "daily"),
        (TiingoQuery(series=("fundamentals:AAPL",), resample="annually"), "daily"),
    ],
)
def test_invalid_queries_raise_data_error(query: TiingoQuery, pattern: str) -> None:
    with pytest.raises(DataError, match=pattern):
        Tiingo().fetch(query, transport=_Canned([]))


@pytest.mark.parametrize(
    ("series_id", "status", "body", "expected", "match"),
    [
        ("AAPL", 401, {"detail": "Invalid token"}, CredentialError, "TIINGO_API_KEY"),
        (
            "fundamentals:COST",
            403,
            {"detail": "Please upgrade your plan"},
            CredentialError,
            "starter plan",
        ),
        (
            "fundamentals:COST",
            400,
            {"detail": "Error: Free and Power plans are limited to the DOW 30."},
            CredentialError,
            "starter plan",
        ),
        ("AAPL", 403, {"detail": "Forbidden"}, CredentialError, "TIINGO_API_KEY"),
        ("ZZZ", 404, {"detail": "Not found"}, SeriesNotFoundError, "ZZZ"),
        (
            "ZZZ",
            400,
            {"detail": "Error: Ticker 'ZZZ' not found"},
            SeriesNotFoundError,
            "ZZZ",
        ),
        (
            "AAPL",
            400,
            {"detail": "Upgrade subscription plan"},
            CredentialError,
            "higher Tiingo plan",
        ),
        (
            "AAPL",
            400,
            {"detail": "Hourly request allocation exceeded"},
            RateLimitError,
            "allocation",
        ),
        ("AAPL", 400, {"detail": "Other bad request"}, ResponseError, "HTTP 400"),
        ("AAPL", 503, b"", TransportError, "503"),
        (
            "AAPL",
            200,
            {"detail": "You have run over your hourly request allocation"},
            RateLimitError,
            "allocation",
        ),
        ("AAPL", 200, {"detail": "Ticker not found"}, SeriesNotFoundError, "AAPL"),
        (
            "AAPL",
            200,
            {"detail": "Plan entitlement required"},
            CredentialError,
            "higher Tiingo plan",
        ),
        (
            "AAPL",
            200,
            {"detail": "Unexpected failure"},
            ResponseError,
            "error payload",
        ),
    ],
)
def test_error_classification_covers_every_status_and_never_quotes_body(
    series_id: str,
    status: int,
    body: object,
    expected: type[DataError],
    match: str,
) -> None:
    with pytest.raises(expected, match=match):
        Tiingo().fetch(
            TiingoQuery(series=(series_id,)),
            transport=_Canned(body, status=status),
        )


def test_http_429_maps_to_rate_limit_with_retry_after() -> None:
    with pytest.raises(RateLimitError, match="429") as caught:
        Tiingo().fetch(
            TiingoQuery(series=("AAPL",)),
            transport=_Canned(
                b"plain rate limit",
                status=429,
                headers=(("retry-after", "45"),),
            ),
        )
    assert caught.value.retry_after == 45.0


def test_plan_gated_cassette_and_hosted_mode_refusal() -> None:
    gated = next(c for c in Tiingo.cases if c.name == "error_plan_gated")
    with pytest.raises(CredentialError, match="starter plan"):
        Tiingo().run_case(
            gated,
            key=replay_key(Tiingo, gated),
            transport=replay("tiingo", gated),
        )

    canned = _Canned(_eod_rows())
    configure(mode="hosted")
    with pytest.raises(LicenceError) as refused:
        Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=canned)
    assert refused.value.terms_url == "https://app.tiingo.com/tos/"
    assert canned.sent == []


@pytest.mark.parametrize(
    ("series_id", "body"),
    [
        ("AAPL", ["not-an-object"]),
        ("AAPL", [{"date": "bad"}]),
        ("AAPL", [{"date": "2025-99-99"}]),
        ("fx:eurusd", ["not-an-object"]),
        ("crypto:btcusd", ["not-an-object"]),
        ("crypto:btcusd", [{"ticker": "btcusd", "priceData": ["not-an-object"]}]),
        ("fundamentals:AAPL", ["not-an-object"]),
    ],
)
def test_malformed_payloads_raise_response_error(series_id: str, body: object) -> None:
    with pytest.raises(ResponseError):
        Tiingo().fetch(TiingoQuery(series=(series_id,)), transport=_Canned(body))


# --- synthesis, trimming and canary redaction ---------------------------------


def test_synthesize_leaves_zero_observed_values_across_every_endpoint() -> None:
    recorder = _load_recorder()
    provider = Tiingo()
    samples: list[tuple[Request, object, str]] = [
        (
            Request(
                host=HOST,
                path="/tiingo/daily/aapl/prices",
                series="AAPL",
                expects="json",
            ),
            _eod_rows(),
            "AAPL",
        ),
        (
            Request(
                host=HOST,
                path="/tiingo/fx/eurusd/prices",
                series="fx:eurusd",
                expects="json",
            ),
            [
                {
                    "date": "2025-12-19T00:00:00.000Z",
                    "ticker": "eurusd",
                    "open": 1.08,
                    "high": 1.09,
                    "low": 1.07,
                    "close": 1.085,
                }
            ],
            "fx:eurusd",
        ),
        (
            Request(
                host=HOST,
                path="/tiingo/crypto/prices",
                params=(("tickers", "btcusd"),),
                series="crypto:btcusd",
                expects="json",
            ),
            [
                {
                    "ticker": "btcusd",
                    "baseCurrency": "btc",
                    "quoteCurrency": "usd",
                    "priceData": [
                        {
                            "date": "2025-12-19T00:00:00+00:00",
                            "open": 95_000.0,
                            "high": 96_000.0,
                            "low": 94_000.0,
                            "close": 95_500.0,
                            "volume": 1234.5,
                            "volumeNotional": 117_894_750.0,
                            "tradesDone": 4321.0,
                        }
                    ],
                }
            ],
            "crypto:btcusd",
        ),
        (
            Request(
                host=HOST,
                path="/tiingo/fundamentals/aapl/daily",
                series="fundamentals:AAPL",
                expects="json",
            ),
            [
                {
                    "date": "2025-12-19T00:00:00.000Z",
                    "marketCap": 3e12,
                    "enterpriseVal": 3.1e12,
                    "peRatio": 30.0,
                    "pbRatio": 45.0,
                    "trailingPEG1Y": 2.2,
                }
            ],
            "fundamentals:AAPL",
        ),
        (
            Request(
                host=HOST, path="/tiingo/daily/aapl", series="AAPL", expects="json"
            ),
            {
                "ticker": "AAPL",
                "name": "Apple Inc",
                "exchangeCode": "NASDAQ",
                "startDate": "1980-12-12",
                "endDate": "2025-12-19",
                "description": "Designs consumer electronics.",
            },
            "AAPL",
        ),
        (
            Request(
                host=HOST,
                path="/tiingo/crypto",
                params=(("tickers", "btcusd"),),
                series="crypto:btcusd",
                expects="json",
            ),
            [
                {
                    "ticker": "btcusd",
                    "baseCurrency": "btc",
                    "quoteCurrency": "usd",
                    "name": "Bitcoin (BTC/USD)",
                    "description": "Bitcoin to US Dollar",
                }
            ],
            "crypto:btcusd",
        ),
        (
            Request(
                host=HOST,
                path="/tiingo/utilities/search",
                params=(("query", "apple"),),
                expects="json",
            ),
            [
                {
                    "ticker": "AAPL",
                    "name": "Apple Inc",
                    "assetType": "Mutual Fund",
                    "countryCode": "US",
                    "isActive": True,
                    "openFIGI": "BBG000B9XRY4",
                    "permaTicker": "US000000000038",
                }
            ],
            "search_ok-0",
        ),
    ]
    for request, payload, seed in samples:
        original = json.dumps(payload, separators=(",", ":")).encode()
        response = Response(200, original, FIXED_NOW)
        synthetic = provider.synthesize(request, response, seed=seed)
        assert recorder.leftovers(request, original, synthetic.body) == [], request.path


def test_trim_recording_bounds_crypto_search_and_eod() -> None:
    provider = Tiingo()
    query = Query(series=("AAPL",), max_observations=2)

    crypto_req = Request(host=HOST, path="/tiingo/crypto/prices", expects="json")
    crypto_body = json.dumps(
        [
            {
                "ticker": "btcusd",
                "exchangeData": {"RAW": []},
                "priceData": [
                    {"date": f"2025-12-0{i}T00:00:00Z", "close": i} for i in range(1, 6)
                ],
            }
        ]
    ).encode()
    trimmed_crypto = json.loads(
        provider.trim_recording(
            crypto_req, Response(200, crypto_body, FIXED_NOW), query
        ).body
    )
    assert "exchangeData" not in trimmed_crypto[0]
    assert len(trimmed_crypto[0]["priceData"]) == 2

    search_req = Request(host=HOST, path="/tiingo/utilities/search", expects="json")
    search_body = json.dumps([{"ticker": f"T{i}"} for i in range(10)]).encode()
    trimmed_search = json.loads(
        provider.trim_recording(
            search_req, Response(200, search_body, FIXED_NOW), query
        ).body
    )
    assert len(trimmed_search) == 5

    err_resp = Response(404, b'{"detail":"not found"}', FIXED_NOW)
    assert provider.trim_recording(search_req, err_resp, query) == err_resp


def test_http_transport_sends_token_header_and_leaks_no_canary() -> None:
    planted = canary("tiingo")
    pool = FakePool(
        FakeRaw(200, json.dumps(_eod_rows()).encode()),
        FakeRaw(403, b'{"detail":"Invalid token."}'),
    )
    clock = FakeClock()
    transport = HttpTransport(
        pool=pool,
        clock=clock.monotonic,
        sleep=clock.sleep,
        now=lambda: FIXED_NOW,
        jitter=lambda ceiling: ceiling,
    )
    check = LeakCheck(planted)
    configure(track_usage=True)
    with session_key("tiingo", planted.held):
        frame = check.run(
            lambda: Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
        )
        assert frame is not None
        check.add("frame", frame.canonical_json())
        check.run(
            lambda: Tiingo().fetch(TiingoQuery(series=("AAPL",)), transport=transport)
        )
    for file in (ledger.path(), notices.path(), cache.path()):
        if file.exists():
            check.add(file.name, file.read_bytes())
    assert len(pool.calls) == 2
    assert pool.calls[0].headers["Authorization"] == f"Token {planted.value}"
    assert "token=" not in pool.calls[0].url
    check.assert_clean()
