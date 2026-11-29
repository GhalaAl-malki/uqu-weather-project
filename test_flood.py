import pandas as pd
import requests

url = "https://flood-api.open-meteo.com/v1/flood"

params = {
    "latitude": 21.3316027,
    "longitude": 39.9502219,
    "daily": ["river_discharge"],
    "past_days": 3,
    "forecast_days": 3,
}

response = requests.get(url, params=params, timeout=30)
response.raise_for_status()
data = response.json()

df = pd.DataFrame(data["daily"])
df["time"] = pd.to_datetime(df["time"])

print("Units:", data.get("daily_units"))
print(df.head(10))
print("\nMissing values:\n", df.isna().sum())