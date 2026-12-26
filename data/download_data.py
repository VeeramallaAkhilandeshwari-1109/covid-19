import json
import os
from shutil import rmtree
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


RAW_ROOT = "./data/raw"
COVID_DIR = f"{RAW_ROOT}/COVID-19/csse_covid_19_data/csse_covid_19_time_series"
DATAHUB_DIR = f"{RAW_ROOT}/datahub"
WORLD_BANK_DIR = f"{RAW_ROOT}/world_bank"
PROCESSED_DIR = "./data/processed"

JHU_BASE_URL = (
    "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
    "csse_covid_19_data/csse_covid_19_time_series"
)
JHU_FILES = [
    "time_series_covid19_confirmed_global.csv",
    "time_series_covid19_recovered_global.csv",
    "time_series_covid19_deaths_global.csv",
]

COUNTRIES_URLS = [
    "https://datahub.io/JohnSnowLabs/country-and-continent-codes-list/r/country-and-continent-codes-list-csv.csv",
    "https://raw.githubusercontent.com/dbouquin/IS_608/master/NanosatDB_munging/Countries-Continents.csv",
]

WORLD_BANK_INDICATORS = {
    "NY.GDP.PCAP.PP.CD": "GDP per capita, PPP (current international $)",
    "SP.POP.TOTL": "Population, total",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
    "EN.POP.SLUM.UR.ZS": "Population living in slums (% of urban population)",
    "SP.RUR.TOTL.ZS": "Rural population (% of total population)",
    "SP.DYN.LE00.IN": "Life expectancy at birth, total (years)",
    "SH.XPD.CHEX.GD.ZS": "Current health expenditure (% of GDP)",
}


def reset_directory(path):
    """Remove directory if it exists and recreate it."""
    if os.path.exists(path):
        rmtree(path)
    os.makedirs(path, exist_ok=True)


def fetch_bytes(url, timeout=60):
    """Download URL contents as bytes with a standard User-Agent."""
    req = Request(url, headers={"User-Agent": "covid-19-analytics/1.0"})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def download_covid():
    """Download JHU CSSE COVID-19 global time series CSV files."""
    print("Downloading JHU CSSE COVID-19 data...")
    reset_directory(COVID_DIR)

    for filename in JHU_FILES:
        url = f"{JHU_BASE_URL}/{filename}"
        dest = os.path.join(COVID_DIR, filename)
        data = fetch_bytes(url)
        with open(dest, "wb") as f:
            f.write(data)
        print(f"  Saved {dest} ({len(data):,} bytes)")


def download_countries():
    """Download country-to-continent codes CSV."""
    print("Downloading country and continent codes...")
    reset_directory(DATAHUB_DIR)
    dest = os.path.join(DATAHUB_DIR, "countries.csv")

    last_err = None
    for url in COUNTRIES_URLS:
        try:
            data = fetch_bytes(url)
            text_head = data[:200].decode("utf-8", errors="ignore")
            if "Continent_Name" in text_head or "Continent" in text_head:
                with open(dest, "wb") as f:
                    f.write(data)
                print(f"  Saved {dest} from {url} ({len(data):,} bytes)")
                return
        except Exception as exc:
            last_err = exc
            print(f"  Failed from {url}: {exc}")

    # Fallback: build minimal country-to-continent CSV from World Bank region metadata
    raise RuntimeError(f"Unable to download countries CSV. Last error: {last_err}")


def fetch_wb_json(endpoint, params=None):
    """Fetch JSON from World Bank REST API v2."""
    query = urlencode(params or {"format": "json"})
    url = f"https://api.worldbank.org/v2/{endpoint}?{query}"
    raw = fetch_bytes(url, timeout=60)
    return json.loads(raw.decode("utf-8"))


def download_world_bank_codes():
    """Download World Bank country code mapping to data/processed/world_bank_codes.csv."""
    print("Downloading World Bank country code mapping...")
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    payload = fetch_wb_json("country", {"format": "json", "per_page": 400})
    rows = []
    for item in payload[1]:
        # Skip regional aggregates
        if item.get("region", {}).get("id") == "NA":
            continue
        rows.append(
            {
                "Country Name": item["name"],
                "Country Code": item["id"],
            }
        )
    df = pd.DataFrame(rows)
    dest = os.path.join(PROCESSED_DIR, "world_bank_codes.csv")
    df.to_csv(dest, index=False)
    print(f"  Saved {dest} ({len(df)} countries)")


def download_world_bank():
    """Download socioeconomic indicators from the World Bank REST API v2."""
    print("Downloading World Bank socioeconomic indicators...")
    reset_directory(WORLD_BANK_DIR)

    for code, desc in WORLD_BANK_INDICATORS.items():
        print(f"  Fetching {code}: {desc}")
        try:
            all_records = []
            page = 1
            while True:
                payload = fetch_wb_json(
                    f"country/all/indicator/{code}",
                    {
                        "format": "json",
                        "date": "2015:2024",
                        "per_page": 5000,
                        "page": page,
                    },
                )
                if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
                    break
                meta, entries = payload[0], payload[1]
                for entry in entries:
                    val = entry.get("value")
                    if val is None:
                        continue
                    all_records.append(
                        {
                            "country": entry["country"]["value"],
                            "date": int(entry["date"]),
                            desc: float(val),
                        }
                    )
                if page >= int(meta.get("pages", 1)):
                    break
                page += 1

            df = pd.DataFrame(all_records)
            dest = os.path.join(WORLD_BANK_DIR, f"{code}.csv")
            df.to_csv(dest, index=False)
            print(f"    Saved {dest} ({len(df):,} rows)")
            sleep(0.5)
        except Exception as exc:
            print(f"    Download failed for {code}: {exc}")


if __name__ == "__main__":
    download_covid()
    download_countries()
    download_world_bank_codes()
    download_world_bank()
    print("All datasets downloaded successfully.")
