import pandas as pd
import requests

url = "https://air-quality-api.open-meteo.com/v1/air-quality"

params = {
    "latitude": 21.3316027,
    "longitude": 39.9502219,
    "hourly": ["pm10", "pm2_5"],
    "timezone": "Asia/Riyadh",
    "past_days": 2,
    "forecast_days": 2,
}

response = requests.get(url, params=params, timeout=30)
response.raise_for_status()
data = response.json()

df = pd.DataFrame(data["hourly"])
df["time"] = pd.to_datetime(df["time"])

print("Units:", data.get("hourly_units"))
print(df.head(10))
print("\nMissing values:\n", df.isna().sum())