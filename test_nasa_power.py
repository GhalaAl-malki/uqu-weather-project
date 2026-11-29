from datetime import datetime, timedelta, timezone
import pandas as pd
import requests

end_dt = datetime.now(timezone.utc).date()
start_dt = end_dt - timedelta(days=2)

url = "https://power.larc.nasa.gov/api/temporal/hourly/point"

params = {
    "parameters": "ALLSKY_SFC_SW_DWN",
    "community": "re",
    "longitude": 39.9502219,
    "latitude": 21.3316027,
    "start": start_dt.strftime("%Y%m%d"),
    "end": end_dt.strftime("%Y%m%d"),
    "format": "JSON",
}

response = requests.get(url, params=params, timeout=30)
response.raise_for_status()
data = response.json()

solar_dict = data["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]
units = data["parameters"]["ALLSKY_SFC_SW_DWN"].get("units")

df = pd.DataFrame(list(solar_dict.items()), columns=["timestamp_utc", "solar_radiation"])
df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], format="%Y%m%d%H", utc=True)
df["timestamp_riyadh"] = df["timestamp_utc"].dt.tz_convert("Asia/Riyadh")

print("Unit:", units)
print(df.head(10))
print("\nMissing values:\n", df.isna().sum())