
import sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.db import get_engine

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="UQU Environmental Dashboard",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

GREEN = "#174C3C"
GOLD = "#D6BD83"
BLUE = "#518FB5"
ORANGE = "#C79545"
TEAL = "#398B7B"

# ==========================================
# CUSTOM UNIVERSITY DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #F5F6F2;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

/* Sidebar */
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.5rem;
}

[data-testid="stSidebar"] hr {
    margin: 8px 0;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 2px;
}
[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #174C3C, #10392D
    );
    border-right: 3px solid #D6BD83;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] button {
    background-color: #D6BD83;
    border: none;
    border-radius: 10px;
}

[data-testid="stSidebar"] button p {
    color: #174C3C !important;
    font-weight: 600;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 10px;
    border-radius: 8px;
    margin-bottom: 5px;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background-color: #34775C;
}

/* University header */

.uqu-header {
    background: linear-gradient(
        110deg, #174C3C, #286B52
    );
    padding: 22px 28px;
    border-radius: 16px;
    border-bottom: 4px solid #D6BD83;
    margin-bottom: 15px;
}

.uqu-name {
    color: #D6BD83;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
}

.uqu-title {
    color: #FFFFFF;
    font-size: 29px;
    font-weight: 700;
    margin-top: 8px;
}

.uqu-subtitle {
    color: #DCE9E0;
    font-size: 13px;
    margin-top: 8px;
}

/* KPI cards */

.kpi-card {
    background-color: #FFFFFF;
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #E3E9E3;
    border-bottom: 4px solid #D6BD83;
    box-shadow: 0 3px 10px #174C3C0A;
    min-height: 130px;
    margin-bottom: 10px;
}

.kpi-icon {
    font-size: 24px;
    margin-bottom: 6px;
}

.kpi-label {
    color: #71877A;
    font-size: 13px;
    font-weight: 500;
}

.kpi-value {
    color: #174C3C;
    font-size: 26px;
    font-weight: 700;
    margin-top: 6px;
}

.kpi-time {
    color: #71877A;
    font-size: 10px;
    margin-top: 5px;
}

/* Chart containers */

[data-testid="stPlotlyChart"] {
    background-color: #FFFFFF;
    padding: 10px;
    border-radius: 14px;
    border: 1px solid #E3E9E3;
}

/* Status */

.status-box {
    background-color: #E6EFE8;
    border-left: 4px solid #34775C;
    border-radius: 8px;
    padding: 12px 16px;
    font-size: 13px;
    color: #174C3C;
    margin-bottom: 12px;
}

/* Footer */

.footer {
    text-align: center;
    color: #71877A;
    font-size: 12px;
    padding: 20px;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# DATABASE CONNECTION
# ==========================================

@st.cache_resource
def database_connection():
    return get_engine()


@st.cache_data(ttl=120)
def load_data(view):

    allowed_views = {
        "v_hourly_environment",
        "v_daily_summary",
        "v_air_quality_rolling",
        "v_pipeline_status"
    }

    if view not in allowed_views:
        raise ValueError("Invalid database view")

    engine = database_connection()

    with engine.connect() as conn:
        return pd.read_sql(
            text(f"SELECT * FROM public.{view}"),
            conn
        )


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def metric_value(data, column, unit, divisor=1):

    values = pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return "N/A"

    value = values.iloc[-1] / divisor

    return f"{value:,.2f} {unit}"


def metric_card(icon, label, value, timestamp=""):

    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-time">{timestamp}</div>
    </div>
    """, unsafe_allow_html=True)


def observation_time(data, column, date_column):

    valid = data[
        pd.to_numeric(
            data[column],
            errors="coerce"
        ).notna()
    ]

    if valid.empty:
        return "No available observation"

    timestamp = valid[date_column].iloc[-1]

    if date_column == "day":
        return timestamp.strftime("%d %b %Y")

    return timestamp.strftime("%d %b %Y | %H:%M")


def show_chart(
    data,
    x,
    y,
    title,
    unit,
    color=GREEN,
    chart_type="line",
    divisor=1
):

    chart_data = data[[x, y]].copy()

    chart_data[y] = pd.to_numeric(
        chart_data[y],
        errors="coerce"
    ) / divisor

    chart_data = chart_data.sort_values(x)

    if chart_data[y].dropna().empty:
        st.info(f"No available data for {title}.")
        return

    chart_functions = {
        "line": px.line,
        "area": px.area,
        "bar": px.bar
    }

    fig = chart_functions[chart_type](
        chart_data,
        x=x,
        y=y,
        title=title,
        labels={
            x: "Date / Time",
            y: unit
        },
        color_discrete_sequence=[color]
    )

    if chart_type == "area":
        fig.update_traces(
            fillcolor="rgba(52,119,92,0.12)",
            line=dict(width=2.5),
            connectgaps=False
        )

    elif chart_type == "line":
        fig.update_traces(
            line=dict(width=2.5),
            connectgaps=False,
            mode="lines+markers",
            marker=dict(size=3)
        )

    else:
        fig.update_traces(
            marker_line_width=0
        )

    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(
            color=GREEN,
            size=12
        ),
        title=dict(
            font=dict(size=16, color=GREEN)
        ),
        height=320,
        margin=dict(
            l=20,
            r=20,
            t=55,
            b=20
        ),
        hovermode="x unified",
        showlegend=False
    )

    fig.update_xaxes(
        showgrid=False,
        title=None
    )

    fig.update_yaxes(
        gridcolor="#E8EEE8",
        zeroline=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displaylogo": False}
    )


def show_table(data, columns, filename):

    available = [
        column for column in columns
        if column in data.columns
    ]

    table = data[available].copy()

    table = table.rename(columns=columns)

    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="⬇ Download CSV",
        data=table.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv"
    )


# ==========================================
# SIDEBAR
# ==========================================

import base64

logo_path = Path(__file__).parent / "9cd1ed6c-de33-4171-91ea-42553b6694ff.png"

if logo_path.exists():
    logo_base64 = base64.b64encode(
        logo_path.read_bytes()
    ).decode("utf-8")

    st.sidebar.markdown(f"""
    <div style="
        background-color: white;
        border-radius: 14px;
        padding: 10px;
        text-align: center;
        border-bottom: 4px solid #D6BD83;
        margin-bottom: 5px;
    ">
        <img src="data:image/png;base64,{logo_base64}"
             style="width:  140px; max-width: 100%;">
    </div>
    """, unsafe_allow_html=True)
else:
    st.sidebar.markdown("# 🎓 UQU")

st.sidebar.markdown("### Environmental System")

st.sidebar.caption(
    "Umm Al-Qura University"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "📊 Overview",
        "🌤️ Weather",
        "🌿 Air Quality",
        "🌊 Flood",
        "☀️ Solar Radiation"
    ]
)

st.sidebar.divider()

if st.sidebar.button(
    "🔄 Refresh Data",
    use_container_width=True
):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption(
    "Automatic dashboard refresh: 2 minutes"
)

st.sidebar.divider()

st.sidebar.markdown(
    "**Data Engineering Project**"
)

st.sidebar.caption(
    "Al-Abdiyah Campus | 2026"
)

# ==========================================
# HEADER
# ==========================================

st.markdown("""
<div class="uqu-header">
    <div class="uqu-name">
        UMM AL-QURA UNIVERSITY
    </div>
    <div class="uqu-title">
        Weather & Air Quality Dashboard
    </div>
    <div class="uqu-subtitle">
        📍 Al-Abdiyah Campus, Makkah, Saudi Arabia
        &nbsp; | &nbsp;
        Environmental Monitoring System
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MAIN DASHBOARD
# ==========================================

@st.fragment(run_every="2m")
def dashboard():

    try:
        hourly = load_data("v_hourly_environment")
        daily = load_data("v_daily_summary")
        air = load_data("v_air_quality_rolling")
        status = load_data("v_pipeline_status")

    except Exception:
        st.error(
            "Unable to load data from PostgreSQL. "
            "Please check the database connection."
        )
        return

    hourly["observed_at_local"] = pd.to_datetime(
        hourly["observed_at_local"]
    )

    air["observed_at_local"] = pd.to_datetime(
        air["observed_at_local"]
    )

    daily["day"] = pd.to_datetime(daily["day"])

    hourly = hourly.sort_values("observed_at_local")
    air = air.sort_values("observed_at_local")
    daily = daily.sort_values("day")

    # ======================================
    # DATA UPDATE STATUS
    # ======================================

    latest_observation = hourly[
        "observed_at_local"
    ].max()

    if pd.notna(latest_observation):
        latest_text = latest_observation.strftime(
            "%d %B %Y | %H:%M"
        )
    else:
        latest_text = "Not available"

    st.markdown(f"""
    <div class="status-box">
        ● Database Connected
        &nbsp; | &nbsp;
        Latest weather observation: {latest_text}
        &nbsp; | &nbsp; Makkah Time
    </div>
    """, unsafe_allow_html=True)

    if not status.empty:

        finished = pd.to_datetime(
            status["last_run_finished_at"],
            utc=True,
            errors="coerce"
        ).max()

        if pd.notna(finished):
            finished = finished.tz_convert(
                "Asia/Riyadh"
            )

            st.caption(
                "Last recorded pipeline completion: "
                + finished.strftime(
                    "%d %B %Y | %H:%M"
                )
            )

    else:
        st.caption(
            "Pipeline update history is not available yet."
        )

    # ======================================
    # DATE FILTER
    # ======================================

    dates = pd.concat([
        hourly["observed_at_local"],
        air["observed_at_local"],
        daily["day"]
    ]).dropna()

    if dates.empty:
        st.warning("No observations available.")
        return

    min_date = dates.min().date()
    max_date = dates.max().date()

    filter_col, info_col = st.columns([2, 1])

    with filter_col:

        selected_dates = st.date_input(
            "📅 Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    with info_col:
        st.caption("Available data period")
        st.write(
            f"{min_date} — {max_date}"
        )

    if len(selected_dates) != 2:
        st.info(
            "Please select a start and end date."
        )
        return

    start, end = selected_dates

    def filter_dates(data, column):

        return data[
            (data[column].dt.date >= start) &
            (data[column].dt.date <= end)
        ]

    weather = filter_dates(
        hourly, "observed_at_local"
    )

    air_data = filter_dates(
        air, "observed_at_local"
    )

    daily_data = filter_dates(
        daily, "day"
    )

    # ======================================
    # KPI CARD HELPER
    # ======================================

    def display_metric(
        data,
        column,
        date_column,
        icon,
        label,
        unit,
        divisor=1
    ):

        metric_card(
            icon,
            label,
            metric_value(
                data,
                column,
                unit,
                divisor
            ),
            observation_time(
                data,
                column,
                date_column
            )
        )

    # ======================================
    # OVERVIEW PAGE
    # ======================================

    if page == "📊 Overview":

        st.subheader("Environmental Overview")

        st.caption(
            "Latest available values within "
            "the selected date range."
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            display_metric(
                weather, "temperature_2m",
                "observed_at_local",
                "🌡️", "Temperature", "°C"
            )

        with c2:
            display_metric(
                weather, "rain",
                "observed_at_local",
                "🌧️", "Rainfall", "mm"
            )

        with c3:
            display_metric(
                weather, "wind_speed_10m",
                "observed_at_local",
                "💨", "Wind Speed", "km/h"
            )

        with c4:
            display_metric(
                weather, "visibility",
                "observed_at_local",
                "👁️", "Visibility", "km",
                divisor=1000
            )

        c5, c6, c7, c8 = st.columns(4)

        with c5:
            display_metric(
                air_data, "pm10",
                "observed_at_local",
                "🌫️", "PM10", "µg/m³"
            )

        with c6:
            display_metric(
                air_data, "pm2_5",
                "observed_at_local",
                "🍃", "PM2.5", "µg/m³"
            )

        with c7:
            display_metric(
                daily_data, "river_discharge",
                "day",
                "🌊", "River Discharge", "m³/s"
            )

        with c8:
            display_metric(
                daily_data, "solar_kwh_per_m2",
                "day",
                "☀️", "Solar Energy", "kWh/m²"
            )

        st.subheader("Environmental Trends")

        left, right = st.columns(2)

        with left:
            show_chart(
                weather,
                "observed_at_local",
                "temperature_2m",
                "Temperature Trends",
                "°C",
                GREEN,
                "area"
            )

        with right:
            show_chart(
                air_data,
                "observed_at_local",
                "pm10",
                "PM10 Concentration",
                "µg/m³",
                ORANGE
            )

        left, right = st.columns(2)

        with left:
            show_chart(
                weather,
                "observed_at_local",
                "rain",
                "Rainfall Trends",
                "mm",
                BLUE,
                "bar"
            )

        with right:
            show_chart(
                air_data,
                "observed_at_local",
                "pm2_5",
                "PM2.5 Concentration",
                "µg/m³",
                TEAL
            )

    # ======================================
    # WEATHER PAGE
    # ======================================

    elif page == "🌤️ Weather":

        st.subheader("Weather Monitoring")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            display_metric(
                weather, "temperature_2m",
                "observed_at_local",
                "🌡️", "Temperature", "°C"
            )

        with c2:
            display_metric(
                weather, "rain",
                "observed_at_local",
                "🌧️", "Rainfall", "mm"
            )

        with c3:
            display_metric(
                weather, "wind_speed_10m",
                "observed_at_local",
                "💨", "Wind Speed", "km/h"
            )

        with c4:
            display_metric(
                weather, "visibility",
                "observed_at_local",
                "👁️", "Visibility", "km",
                divisor=1000
            )

        left, right = st.columns(2)

        with left:
            show_chart(
                weather,
                "observed_at_local",
                "temperature_2m",
                "Temperature",
                "°C",
                GREEN,
                "area"
            )

            show_chart(
                weather,
                "observed_at_local",
                "wind_speed_10m",
                "Wind Speed",
                "km/h",
                TEAL
            )

        with right:
            show_chart(
                weather,
                "observed_at_local",
                "rain",
                "Rainfall",
                "mm",
                BLUE,
                "bar"
            )

            show_chart(
                weather,
                "observed_at_local",
                "visibility",
                "Visibility",
                "km",
                ORANGE,
                divisor=1000
            )

        st.subheader("Weather Records")

        show_table(
            weather,
            {
                "observed_at_local": "Date & Time",
                "temperature_2m": "Temperature (°C)",
                "rain": "Rainfall (mm)",
                "precipitation": "Precipitation (mm)",
                "wind_speed_10m": "Wind Speed (km/h)",
                "visibility": "Visibility (m)"
            },
            "uqu_weather.csv"
        )

    # ======================================
    # AIR QUALITY PAGE
    # ======================================

    elif page == "🌿 Air Quality":

        st.subheader("Air Quality Monitoring")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            display_metric(
                air_data, "pm10",
                "observed_at_local",
                "🌫️", "PM10", "µg/m³"
            )

        with c2:
            display_metric(
                air_data, "pm2_5",
                "observed_at_local",
                "🍃", "PM2.5", "µg/m³"
            )

        with c3:
            display_metric(
                air_data, "pm10_rolling_24h",
                "observed_at_local",
                "📊", "PM10 (24h)", "µg/m³"
            )

        with c4:
            display_metric(
                air_data, "pm2_5_rolling_24h",
                "observed_at_local",
                "📈", "PM2.5 (24h)", "µg/m³"
            )

        left, right = st.columns(2)

        with left:
            show_chart(
                air_data,
                "observed_at_local",
                "pm10",
                "PM10 Concentration",
                "µg/m³",
                ORANGE
            )

        with right:
            show_chart(
                air_data,
                "observed_at_local",
                "pm2_5",
                "PM2.5 Concentration",
                "µg/m³",
                TEAL
            )

        st.subheader("24-Hour Rolling Averages")

        left, right = st.columns(2)

        with left:
            show_chart(
                air_data,
                "observed_at_local",
                "pm10_rolling_24h",
                "PM10 Rolling Average",
                "µg/m³",
                ORANGE
            )

        with right:
            show_chart(
                air_data,
                "observed_at_local",
                "pm2_5_rolling_24h",
                "PM2.5 Rolling Average",
                "µg/m³",
                GREEN
            )

        st.info(
            "WHO 24-hour guideline values: "
            "PM10 = 45 µg/m³ and PM2.5 = 15 µg/m³. "
            "These guidelines apply to 24-hour "
            "averages, not individual hourly readings."
        )

        st.subheader("Air Quality Records")

        show_table(
            air_data,
            {
                "observed_at_local": "Date & Time",
                "pm10": "PM10 (µg/m³)",
                "pm2_5": "PM2.5 (µg/m³)",
                "pm10_rolling_24h": "PM10 24h Average",
                "pm2_5_rolling_24h": "PM2.5 24h Average",
                "pm10_above_who_24h": "PM10 Above WHO",
                "pm2_5_above_who_24h": "PM2.5 Above WHO"
            },
            "uqu_air_quality.csv"
        )

    # ======================================
    # FLOOD PAGE
    # ======================================

    elif page == "🌊 Flood":

        st.subheader("Flood Monitoring")

        c1, c2, c3 = st.columns(3)

        discharge = pd.to_numeric(
            daily_data["river_discharge"],
            errors="coerce"
        ).dropna()

        with c1:
            display_metric(
                daily_data, "river_discharge",
                "day",
                "🌊", "Latest River Discharge",
                "m³/s"
            )

        with c2:
            metric_card(
                "📈",
                "Maximum River Discharge",
                f"{discharge.max():.2f} m³/s"
                if not discharge.empty else "N/A"
            )

        with c3:
            metric_card(
                "📅",
                "Available Daily Records",
                str(len(discharge))
            )

        show_chart(
            daily_data,
            "day",
            "river_discharge",
            "Daily River Discharge",
            "m³/s",
            BLUE
        )

        st.info(
            "River discharge is modeled data "
            "from Open-Meteo. It is not a live "
            "campus flood warning system."
        )

        st.subheader("Flood Records")

        show_table(
            daily_data[
                daily_data["river_discharge"].notna()
            ],
            {
                "day": "Date",
                "river_discharge": "River Discharge (m³/s)"
            },
            "uqu_flood.csv"
        )

    # ======================================
    # SOLAR PAGE
    # ======================================

    elif page == "☀️ Solar Radiation":

        st.subheader("Solar Radiation Monitoring")

        c1, c2, c3 = st.columns(3)

        solar = pd.to_numeric(
            daily_data["solar_kwh_per_m2"],
            errors="coerce"
        ).dropna()

        with c1:
            display_metric(
                daily_data, "solar_kwh_per_m2",
                "day",
                "☀️", "Latest Daily Solar Energy",
                "kWh/m²"
            )

        with c2:
            metric_card(
                "⚡",
                "Average Daily Solar Energy",
                f"{solar.mean():.2f} kWh/m²"
                if not solar.empty else "N/A"
            )

        with c3:
            metric_card(
                "📅",
                "Complete Daily Records",
                str(len(solar))
            )

        show_chart(
            daily_data,
            "day",
            "solar_kwh_per_m2",
            "Daily Solar Energy",
            "kWh/m²",
            ORANGE,
            "bar"
        )

        st.info(
            "NASA POWER solar data may have "
            "a publication delay. Daily energy "
            "requires complete hourly coverage. "
            "Missing values are not replaced with zero."
        )

        st.subheader("Solar Records")

        show_table(
            daily_data[
                pd.to_numeric(
                    daily_data["solar_hours"],
                    errors="coerce"
                ).fillna(0) > 0
            ],
            {
                "day": "Date",
                "solar_hours": "Available Solar Hours",
                "solar_kwh_per_m2": "Solar Energy (kWh/m²)"
            },
            "uqu_solar.csv"
        )

    # ======================================
    # PIPELINE STATUS
    # ======================================

    st.divider()

    with st.expander(
        "🗄️ Data Pipeline & Update Status"
    ):

        if status.empty:

            st.info(
                "No pipeline runs have been "
                "recorded yet."
            )

        else:

            status_display = status.copy()

            status_display[
                "last_run_finished_at"
            ] = pd.to_datetime(
                status_display["last_run_finished_at"],
                utc=True,
                errors="coerce"
            ).dt.tz_convert("Asia/Riyadh")

            show_table(
                status_display,
                {
                    "dataset": "Dataset",
                    "last_run_status": "Run Status",
                    "last_run_finished_at": "Last Run (Riyadh)",
                    "last_run_rows_inserted": "Inserted Rows",
                    "last_run_rows_updated": "Updated Rows",
                    "last_run_rows_rejected": "Rejected Rows",
                    "newest_observation_local": "Latest Observation"
                },
                "uqu_pipeline_status.csv"
            )

        st.caption(
            "Weather and air quality: hourly schedule."
        )

        st.caption(
            "Flood and solar: daily schedule."
        )

        st.caption(
            "These schedules require the pipeline "
            "scheduler to be running."
        )

    checked_at = datetime.now(
        ZoneInfo("Asia/Riyadh")
    )

    st.caption(
        "Dashboard checked at: "
        + checked_at.strftime("%d %B %Y | %H:%M:%S")
        + " — Makkah Time"
    )


dashboard()

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown("""
<div class="footer">
    <b>UMM AL-QURA UNIVERSITY</b>
    <br>
    Weather & Air Quality Monitoring System
    <br>
    Data Engineering Course Project | 2026
    <br><br>
    Data Sources:
    <a href="https://open-meteo.com/">
        Open-Meteo (CC BY 4.0)
    </a>
    &nbsp; | &nbsp;
    <a href="https://power.larc.nasa.gov/">
        NASA POWER
    </a>
</div>
""", unsafe_allow_html=True)
