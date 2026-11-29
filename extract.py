import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date 
import sqlite3

BASE_URL = "https://api.stlouisfed.org/fred/series/observations"
series_id = "DGS10"
file_type = "json"

api_key = os.environ.get("FRED_API_KEY")
if api_key is None:
    sys.exit("FRED_API_KEY is not set")

params = {
    "series_id": series_id,
    "api_key": api_key,
    "file_type": file_type
}

query_string = urllib.parse.urlencode(params)
url = BASE_URL + "?" + query_string

response = urllib.request.urlopen(url)
raw = response.read()
data = json.loads(raw)

# for row in data["observations"][:5]:
#     print(row["date"], row["value"])

# 1. Make an empty list for clean rows, and a skipped counter that starts at 0
# 2. Loop over ALL the observations (no [:5])
# 3.   If the value is ".", add 1 to the counter and skip to the next row
# 4.   Convert the date and the value
# 5.   Add them to your list as a pair: (date, value)
# 6. After the loop, print how many rows you kept and skipped, and the first 3 clean rows
skipped = 0
cleaned = []
for row in data["observations"]:
    if row["value"] == ".":
        skipped += 1
    else:
        obs_date = date.fromisoformat(row["date"])
        value = float(row["value"])
        cleaned.append((obs_date,value))
    
print(skipped)
print(len(cleaned))
print(data["count"])

# 1. Connect to a database file named rates.db
# 2. Create a table named observations, if it doesn't exist yet
# 3. Close the connection

conn = sqlite3.connect("rates.db")
conn.execute("""
    CREATE TABLE IF NOT EXISTS observations (
        series_id TEXT,
        obs_date TEXT,
        value REAL,
        PRIMARY KEY (series_id, obs_date)
    )
                
        """)

# 1. Loop over your cleaned rows
# 2.   Insert each one: the series, the date as text, the value
# 3. After the loop, commit so the inserts are saved
# 4. Count the rows in the table and print the count

for obs_date, value in cleaned:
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
#terminal command - sqlite3 rates.db "SELECT obs_date, value FROM observations ORDER BY value DESC LIMIT 1;"