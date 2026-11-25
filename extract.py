import json
import os
import sys
import urllib.parse
import urllib.request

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

for row in data["observations"][:5]:
    print(row["date"], row["value"])