import pandas as pd
import requests

url = "https://power.larc.nasa.gov/api/temporal/hourly/point"

params = {
    "parameters": "ALLSKY_SFC_SW_DWN",
    "community": "re",
    "longitude": 39.9502219,
    "latitude": 21.3316027,
    "start": "20250701",
    "end": "20250705",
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

df["solar_clean"] = df["solar_radiation"].mask(df["solar_radiation"] == -999.0)

total_hours = len(df)
valid_rows = df["solar_clean"].notna().sum()
missing_999_rows = (df["solar_radiation"] == -999.0).sum()

print(f"Period (UTC): 2025-07-01 to 2025-07-05 | Unit: {units}")
print(f"Total hours: {total_hours} | Valid readings: {valid_rows} | Missing (-999.0): {missing_999_rows}")
print(df[["timestamp_riyadh", "solar_radiation", "solar_clean"]].iloc[10:22])