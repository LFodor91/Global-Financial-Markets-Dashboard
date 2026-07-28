from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sys
import time
from typing import Any

import pandas as pd
import yfinance as yf


# ============================================================
# Projektbeállítások
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

HISTORY_FILE = DATA_DIR / "market_history.csv"
SNAPSHOT_FILE = DATA_DIR / "market_snapshot.csv"
COMPANIES_FILE = DATA_DIR / "companies.csv"
PORTFOLIO_FILE = DATA_DIR / "portfolio.csv"

HISTORY_PERIOD = "1y"
HISTORY_INTERVAL = "1d"
REQUEST_DELAY_SECONDS = 0.25


@dataclass(frozen=True)
class Asset:
    ticker: str
    name: str
    asset_type: str
    sector: str = ""
    industry: str = ""
    country: str = ""
    currency: str = ""


ASSETS: tuple[Asset, ...] = (
    # Indexek
    Asset("^GSPC", "S&P 500", "Index", country="United States", currency="USD"),
    Asset("^IXIC", "Nasdaq Composite", "Index", country="United States", currency="USD"),
    Asset("^DJI", "Dow Jones Industrial Average", "Index", country="United States", currency="USD"),
    Asset("^GDAXI", "DAX", "Index", country="Germany", currency="EUR"),
    Asset("^N225", "Nikkei 225", "Index", country="Japan", currency="JPY"),
    Asset("^VIX", "CBOE Volatility Index", "Index", country="United States", currency="USD"),

    # Árupiaci termékek
    Asset("GC=F", "Gold Futures", "Commodity", sector="Metals", currency="USD"),
    Asset("SI=F", "Silver Futures", "Commodity", sector="Metals", currency="USD"),
    Asset("CL=F", "Crude Oil Futures", "Commodity", sector="Energy", currency="USD"),
    Asset("NG=F", "Natural Gas Futures", "Commodity", sector="Energy", currency="USD"),

    # Devizák
    Asset("EURUSD=X", "EUR/USD", "Forex", currency="USD"),
    Asset("EURHUF=X", "EUR/HUF", "Forex", currency="HUF"),
    Asset("USDHUF=X", "USD/HUF", "Forex", currency="HUF"),
    Asset("GBPUSD=X", "GBP/USD", "Forex", currency="USD"),
    Asset("USDJPY=X", "USD/JPY", "Forex", currency="JPY"),

    # Részvények
    Asset("AAPL", "Apple", "Stock", "Technology", "Consumer Electronics", "United States", "USD"),
    Asset("MSFT", "Microsoft", "Stock", "Technology", "Software - Infrastructure", "United States", "USD"),
    Asset("NVDA", "NVIDIA", "Stock", "Technology", "Semiconductors", "United States", "USD"),
    Asset("AMD", "AMD", "Stock", "Technology", "Semiconductors", "United States", "USD"),
    Asset("GOOGL", "Alphabet", "Stock", "Communication Services", "Internet Content & Information", "United States", "USD"),
    Asset("META", "Meta Platforms", "Stock", "Communication Services", "Internet Content & Information", "United States", "USD"),
    Asset("AMZN", "Amazon", "Stock", "Consumer Cyclical", "Internet Retail", "United States", "USD"),
    Asset("TSLA", "Tesla", "Stock", "Consumer Cyclical", "Auto Manufacturers", "United States", "USD"),
    Asset("NFLX", "Netflix", "Stock", "Communication Services", "Entertainment", "United States", "USD"),
    Asset("JPM", "JPMorgan Chase", "Stock", "Financial Services", "Banks - Diversified", "United States", "USD"),
    Asset("V", "Visa", "Stock", "Financial Services", "Credit Services", "United States", "USD"),
    Asset("JNJ", "Johnson & Johnson", "Stock", "Healthcare", "Drug Manufacturers", "United States", "USD"),
    Asset("LLY", "Eli Lilly", "Stock", "Healthcare", "Drug Manufacturers", "United States", "USD"),
    Asset("XOM", "Exxon Mobil", "Stock", "Energy", "Oil & Gas Integrated", "United States", "USD"),
    Asset("CVX", "Chevron", "Stock", "Energy", "Oil & Gas Integrated", "United States", "USD"),
    Asset("KO", "Coca-Cola", "Stock", "Consumer Defensive", "Beverages - Non-Alcoholic", "United States", "USD"),
    Asset("WMT", "Walmart", "Stock", "Consumer Defensive", "Discount Stores", "United States", "USD"),
    Asset("CAT", "Caterpillar", "Stock", "Industrials", "Farm & Heavy Construction Machinery", "United States", "USD"),
    Asset("BA", "Boeing", "Stock", "Industrials", "Aerospace & Defense", "United States", "USD"),
    Asset("NEE", "NextEra Energy", "Stock", "Utilities", "Utilities - Regulated Electric", "United States", "USD"),

    # Kriptók
    Asset("BTC-USD", "Bitcoin", "Crypto", sector="Cryptocurrency", currency="USD"),
    Asset("ETH-USD", "Ethereum", "Crypto", sector="Cryptocurrency", currency="USD"),
)


# ============================================================
# Segédfüggvények
# ============================================================

def log(message: str, level: str = "INFO") -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}", flush=True)


def flatten_columns(data: pd.DataFrame) -> pd.DataFrame:
    result = data.copy()

    if isinstance(result.columns, pd.MultiIndex):
        result.columns = [
            "_".join(str(part) for part in column if str(part) not in {"", "None"})
            for column in result.columns
        ]

    return result


def normalize_history_columns(data: pd.DataFrame, ticker: str) -> pd.DataFrame:
    result = flatten_columns(data)

    rename_map: dict[str, str] = {}

    for column in result.columns:
        base_name = str(column).split("_")[0]

        if base_name in {"Date", "Datetime", "Open", "High", "Low", "Close", "Adj Close", "Volume"}:
            rename_map[column] = base_name

    result = result.rename(columns=rename_map)

    if "Datetime" in result.columns and "Date" not in result.columns:
        result = result.rename(columns={"Datetime": "Date"})

    required = ["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"]

    for column in required:
        if column not in result.columns:
            result[column] = pd.NA

    result = result[required].copy()
    result["Ticker"] = ticker

    result["Date"] = pd.to_datetime(result["Date"], errors="coerce", utc=True).dt.tz_localize(None)
    result = result.dropna(subset=["Date", "Close"])

    numeric_columns = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]

    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")

    return result


def safe_float(value: Any) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def calculate_return(series: pd.Series, periods: int) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").dropna()

    if len(clean) <= periods:
        return None

    current = clean.iloc[-1]
    previous = clean.iloc[-1 - periods]

    if previous == 0:
        return None

    return float((current / previous - 1) * 100)


def calculate_volatility(series: pd.Series, window: int = 30) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").dropna()

    if len(clean) < 3:
        return None

    returns = clean.pct_change().dropna().tail(window)

    if returns.empty:
        return None

    return float(returns.std() * (252 ** 0.5) * 100)


def calculate_rsi(series: pd.Series, period: int = 14) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").dropna()

    if len(clean) <= period:
        return None

    delta = clean.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    average_gain = gains.rolling(period).mean().iloc[-1]
    average_loss = losses.rolling(period).mean().iloc[-1]

    if pd.isna(average_gain) or pd.isna(average_loss):
        return None

    if average_loss == 0:
        return 100.0

    rs = average_gain / average_loss
    return float(100 - (100 / (1 + rs)))


def get_fast_info(ticker: yf.Ticker) -> dict[str, Any]:
    try:
        fast_info = ticker.fast_info
        return dict(fast_info) if fast_info is not None else {}
    except Exception:
        return {}


def get_company_info(ticker: yf.Ticker) -> dict[str, Any]:
    try:
        info = ticker.info
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}


def get_market_cap(
    ticker: yf.Ticker,
    asset: Asset,
    price: float | None,
) -> tuple[float | None, str]:
    """
    Piaci kapitalizáció lekérése több, egymástól független módszerrel.

    Visszatérés:
        (market_cap, forrás)
    """
    # 1) fast_info – a kulcs yfinance-verziótól függően eltérhet.
    try:
        fast_info_object = ticker.fast_info

        for key in ("market_cap", "marketCap"):
            try:
                value = safe_float(fast_info_object[key])
            except Exception:
                value = safe_float(getattr(fast_info_object, key, None))

            if value is not None and value > 0:
                return value, f"fast_info.{key}"
    except Exception:
        pass

    # 2) quote/info – részvényeknél és kriptóknál gyakran innen érkezik.
    if asset.asset_type in {"Stock", "Crypto"}:
        info = get_company_info(ticker)

        for key in ("marketCap", "market_cap"):
            value = safe_float(info.get(key))
            if value is not None and value > 0:
                return value, f"info.{key}"

        # 3) Részvényeknél: aktuális ár × legfrissebb részvényszám.
        if asset.asset_type == "Stock" and price is not None and price > 0:
            shares_from_info = safe_float(info.get("sharesOutstanding"))
            if shares_from_info is not None and shares_from_info > 0:
                return price * shares_from_info, "price × info.sharesOutstanding"

            try:
                shares = ticker.get_shares_full(
                    start=(pd.Timestamp.utcnow() - pd.Timedelta(days=180)).date().isoformat()
                )

                if shares is not None:
                    shares_numeric = pd.to_numeric(shares, errors="coerce").dropna()
                    if not shares_numeric.empty:
                        latest_shares = safe_float(shares_numeric.iloc[-1])
                        if latest_shares is not None and latest_shares > 0:
                            return price * latest_shares, "price × get_shares_full"
            except Exception:
                pass

    # Indexeknek, forexnek és futures termékeknek általában nincs Market Cap.
    return None, "not available"


# ============================================================
# Adatletöltés
# ============================================================

def download_asset_history(asset: Asset) -> pd.DataFrame:
    data = yf.download(
        tickers=asset.ticker,
        period=HISTORY_PERIOD,
        interval=HISTORY_INTERVAL,
        auto_adjust=False,
        progress=False,
        threads=False,
        timeout=30,
    )

    if data.empty:
        raise ValueError("A Yahoo Finance nem adott vissza historikus adatot.")

    data = data.reset_index()
    history = normalize_history_columns(data, asset.ticker)

    if history.empty:
        raise ValueError("A letöltött historikus adatok feldolgozás után üresek.")

    history["AssetName"] = asset.name
    history["AssetType"] = asset.asset_type

    history = history.sort_values("Date").reset_index(drop=True)

    history["DailyReturnPct"] = history["Close"].pct_change() * 100
    history["MA20"] = history["Close"].rolling(20).mean()
    history["MA50"] = history["Close"].rolling(50).mean()
    history["MA200"] = history["Close"].rolling(200).mean()

    return history


def build_snapshot(asset: Asset, history: pd.DataFrame) -> dict[str, Any]:
    close = history["Close"].dropna()
    latest = history.iloc[-1]
    previous_close = close.iloc[-2] if len(close) >= 2 else None

    price = safe_float(latest["Close"])
    previous_close_value = safe_float(previous_close)

    daily_change = None
    daily_change_pct = None

    if price is not None and previous_close_value not in {None, 0}:
        daily_change = price - previous_close_value
        daily_change_pct = (price / previous_close_value - 1) * 100

    ticker_object = yf.Ticker(asset.ticker)
    fast_info = get_fast_info(ticker_object)

    market_cap, market_cap_source = get_market_cap(ticker_object, asset, price)
    currency = fast_info.get("currency") or asset.currency

    all_time_high = safe_float(close.max())
    distance_from_high = None

    if price is not None and all_time_high not in {None, 0}:
        distance_from_high = (price / all_time_high - 1) * 100

    return {
        "SnapshotTimeUTC": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "Ticker": asset.ticker,
        "AssetName": asset.name,
        "AssetType": asset.asset_type,
        "Sector": asset.sector,
        "Industry": asset.industry,
        "Country": asset.country,
        "Currency": currency,
        "Price": price,
        "PreviousClose": previous_close_value,
        "DailyChange": daily_change,
        "DailyChangePct": daily_change_pct,
        "WeeklyReturnPct": calculate_return(close, 5),
        "MonthlyReturnPct": calculate_return(close, 21),
        "ThreeMonthReturnPct": calculate_return(close, 63),
        "YearlyReturnPct": calculate_return(close, 252),
        "Volume": safe_float(latest["Volume"]),
        "MarketCap": market_cap,
        "MarketCapSource": market_cap_source,
        "DayHigh": safe_float(latest["High"]),
        "DayLow": safe_float(latest["Low"]),
        "Open": safe_float(latest["Open"]),
        "RSI14": calculate_rsi(close, 14),
        "MA20": safe_float(close.rolling(20).mean().iloc[-1]),
        "MA50": safe_float(close.rolling(50).mean().iloc[-1]),
        "MA200": safe_float(close.rolling(200).mean().iloc[-1]),
        "Volatility30DAnnualizedPct": calculate_volatility(close, 30),
        "PeriodHigh": all_time_high,
        "DistanceFromPeriodHighPct": distance_from_high,
        "LastTradingDate": pd.to_datetime(latest["Date"]).date().isoformat(),
    }


def build_company_row(asset: Asset) -> dict[str, Any]:
    row = {
        "Ticker": asset.ticker,
        "AssetName": asset.name,
        "AssetType": asset.asset_type,
        "Sector": asset.sector,
        "Industry": asset.industry,
        "Country": asset.country,
        "Currency": asset.currency,
        "Exchange": "",
        "Website": "",
        "LongName": asset.name,
    }

    if asset.asset_type != "Stock":
        return row

    ticker_object = yf.Ticker(asset.ticker)
    info = get_company_info(ticker_object)

    row.update({
        "Sector": info.get("sector") or asset.sector,
        "Industry": info.get("industry") or asset.industry,
        "Country": info.get("country") or asset.country,
        "Currency": info.get("currency") or asset.currency,
        "Exchange": info.get("exchange") or "",
        "Website": info.get("website") or "",
        "LongName": info.get("longName") or asset.name,
    })

    return row


# ============================================================
# Fájlkezelés
# ============================================================

def ensure_portfolio_file() -> None:
    if PORTFOLIO_FILE.exists():
        return

    portfolio = pd.DataFrame(
        columns=[
            "Ticker",
            "Shares",
            "BuyPrice",
            "BuyDate",
            "Broker",
            "Notes",
        ]
    )

    portfolio.to_csv(PORTFOLIO_FILE, index=False, encoding="utf-8-sig")
    log(f"Létrehozva az üres portfóliófájl: {PORTFOLIO_FILE.name}")


def save_csv(data: pd.DataFrame, path: Path) -> None:
    data.to_csv(
        path,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d",
    )

    log(f"Elmentve: {path.name} | {len(data):,} sor")


# ============================================================
# Főfolyamat
# ============================================================

def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    log("Global Financial Markets adatletöltő indul.")
    log(f"Projektmappa: {PROJECT_ROOT}")
    log(f"Eszközök száma: {len(ASSETS)}")

    all_history: list[pd.DataFrame] = []
    snapshots: list[dict[str, Any]] = []
    companies: list[dict[str, Any]] = []
    failed_assets: list[tuple[str, str]] = []

    for position, asset in enumerate(ASSETS, start=1):
        log(f"[{position}/{len(ASSETS)}] Letöltés: {asset.ticker} - {asset.name}")

        try:
            history = download_asset_history(asset)
            snapshot = build_snapshot(asset, history)
            company = build_company_row(asset)

            all_history.append(history)
            snapshots.append(snapshot)
            companies.append(company)

            log(
                f"Sikeres: {asset.ticker} | "
                f"{len(history):,} nap | "
                f"utolsó ár: {snapshot['Price']} | "
                f"MarketCap: {snapshot.get('MarketCap')} "
                f"({snapshot.get('MarketCapSource')})",
                "OK",
            )

        except Exception as error:
            failed_assets.append((asset.ticker, str(error)))
            log(f"Hiba: {asset.ticker} | {error}", "ERROR")

        time.sleep(REQUEST_DELAY_SECONDS)

    if not all_history:
        log("Egyetlen eszközt sem sikerült letölteni.", "FATAL")
        return 1

    history_df = pd.concat(all_history, ignore_index=True)
    history_df = history_df[
        [
            "Date",
            "Ticker",
            "AssetName",
            "AssetType",
            "Open",
            "High",
            "Low",
            "Close",
            "Adj Close",
            "Volume",
            "DailyReturnPct",
            "MA20",
            "MA50",
            "MA200",
        ]
    ].sort_values(["Ticker", "Date"])

    snapshot_df = pd.DataFrame(snapshots)

    if "MarketCap" in snapshot_df.columns:
        snapshot_df["MarketCap"] = pd.to_numeric(
            snapshot_df["MarketCap"],
            errors="coerce",
        )

    snapshot_df = snapshot_df.sort_values(
        ["AssetType", "DailyChangePct"],
        ascending=[True, False],
        na_position="last",
    )

    companies_df = pd.DataFrame(companies)
    companies_df = companies_df.drop_duplicates(subset=["Ticker"]).sort_values(
        ["AssetType", "AssetName"]
    )

    save_csv(history_df, HISTORY_FILE)
    save_csv(snapshot_df, SNAPSHOT_FILE)
    save_csv(companies_df, COMPANIES_FILE)
    ensure_portfolio_file()

    log("")
    log("========== ÖSSZESÍTÉS ==========")
    log(f"Sikeres eszközök: {snapshot_df['Ticker'].nunique()}")
    log(f"Historikus sorok: {len(history_df):,}")
    log(f"Sikertelen eszközök: {len(failed_assets)}")

    if failed_assets:
        log("Sikertelen letöltések:", "WARNING")
        for ticker, error in failed_assets:
            log(f"  - {ticker}: {error}", "WARNING")

    log("A feldolgozás befejeződött.", "OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
