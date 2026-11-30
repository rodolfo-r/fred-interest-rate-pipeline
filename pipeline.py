import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta
import sqlite3

BASE_URL = "https://api.stlouisfed.org/fred/series/observations"
series_id = "DGS10"
FILE_TYPE = "json"

api_key = os.environ.get("FRED_API_KEY")
if api_key is None:
    sys.exit("FRED_API_KEY is not set")
        
#extract function
def extract(series_id, api_key, start_date):
    
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": FILE_TYPE
    }
    if start_date is not None:
        params["observation_start"] = start_date

    query_string = urllib.parse.urlencode(params)
    url = BASE_URL + "?" + query_string
    response = urllib.request.urlopen(url)
    raw = response.read()
    data = json.loads(raw)
    
    return data["observations"]

#transform function
def transform(observations):
    skipped = 0
    cleaned = []
    for row in observations:
        if row["value"] == ".":
            skipped += 1
        else:
            obs_date = date.fromisoformat(row["date"])
            value = float(row["value"])
            cleaned.append((obs_date,value))
        
    print(len(observations), "rows in,", len(cleaned), "kept,", skipped, "skipped")
    return cleaned

#connect database
def connect_db():
        conn = sqlite3.connect("rates.db")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS observations (
            series_id TEXT,
            obs_date TEXT,
            value REAL,
            PRIMARY KEY (series_id, obs_date)
            )
                    
                """)
        return conn
    
#geting the recent 
def get_watermark(series_id):
    conn = connect_db()
    row = conn.execute(
        """
        SELECT MAX(obs_date) FROM observations WHERE series_id = ?
        """, (series_id,)
    ).fetchone()
    conn.close()
    return row[0]
    

#load function
def load(series_id, rows): 
    conn = connect_db()
    for obs_date, value in rows:
        conn.execute(
            """
            INSERT INTO observations (series_id, obs_date, value) VALUES (?, ?, ?)
            ON CONFLICT (series_id, obs_date) DO UPDATE SET value = excluded.value
            """,
            (series_id, obs_date.isoformat(), value)
        )
    conn.commit()
    print(conn.execute("SELECT COUNT(*) FROM observations").fetchone())
    conn.close()

watermark = get_watermark(series_id)

if watermark is None:
    start_date = None
else:
    last_date = date.fromisoformat(watermark)
    start_date = (last_date - timedelta(days=7)).isoformat()

print("Fetching", series_id, "starting", start_date)

observations = extract(series_id, api_key, start_date)
cleaned = transform(observations)
load(series_id, cleaned)
