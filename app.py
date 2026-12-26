
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from dataclasses import replace
from eps_model import MissionConfig, simulate_mission
from orbit_visualization import build_orbit_figure


st.set_page_config(
    page_title="ORBITAL | Spacecraft EPS",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
:root {
    --bg: #081522;
    --panel: #10243A;
    --panel2: #152D45;
    --border: #29435C;
    --text: #EDF5FF;
    --muted: #91A9C0;
    --cyan: #54C9F5;
    --orange: #FF963D;
    --green: #42D6A4;
    --red: #FF647C;
}

.stApp {
    background:
        radial-gradient(ellipse at 75% 0%, #153651 0%, transparent 38%),
        linear-gradient(135deg, #081522, #0B1928 65%, #101F30);
    color: var(--text);
}

.block-container {
    max-width: 1750px;
    padding: 1.4rem 2rem 3rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #10243A, #091827);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] * {
    color: var(--text);
}

[data-testid="stSidebar"] label {
    color: #B5C9DB !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] input {
    background: #172F47 !important;
    color: #FFFFFF !important;
    border-color: #35536D !important;
}

[data-testid="stSidebar"] [data-testid="stExpander"] {
    border: 1px solid #29435C;
    border-radius: 10px;
    background: rgba(15, 37, 57, 0.7);
}

h1, h2, h3, h4, p, label {
    color: var(--text);
}

[data-testid="stCaptionContainer"] {
    color: var(--muted);
}

.hero {
    background: linear-gradient(110deg, #102A43 0%, #174E83 65%, #126B8A 100%);
    border: 1px solid #315978;
    border-radius: 17px;
    padding: 25px 28px;
    margin-bottom: 22px;
    box-shadow: 0 10px 35px rgba(0,0,0,0.20);
}

.hero-title {
    color: #F4F9FF;
    font-size: 28px;
    font-weight: 800;
    letter-spacing: 1.2px;
}

.hero-subtitle {
    color: #B9D5EA;
    font-size: 12px;
    letter-spacing: 1.5px;
    margin-top: 5px;
}

.hero-status {
    display: inline-block;
    margin-top: 16px;
    background: rgba(66,214,164,0.15);
    color: #62E5B7;
    border: 1px solid rgba(66,214,164,0.35);
    border-radius: 20px;
    padding: 6px 13px;
    font-size: 11px;
    font-weight: 750;
}

.section-title {
    color: #EAF5FF;
    font-size: 18px;
    font-weight: 750;
    letter-spacing: 0.5px;
    margin: 12px 0;
}

.kpi {
    background: linear-gradient(145deg, #152F48, #10243A);
    border: 1px solid #29435C;
    border-radius: 13px;
    padding: 16px;
    min-height: 112px;
    box-shadow: 0 5px 18px rgba(0,0,0,0.12);
}

.kpi-label {
    color: #9BB5CC;
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 1.1px;
}

.kpi-value {
    color: #F4F9FF;
    font-size: 27px;
    font-weight: 800;
    margin-top: 8px;
}

.kpi-caption {
    color: #8CA6BE;
    font-size: 11px;
    margin-top: 3px;
}

.panel {
    background: linear-gradient(145deg, #11273C, #0D2033);
    border: 1px solid #29435C;
    border-radius: 14px;
    padding: 16px;
}

.panel-title {
    color: #DCEEFF;
    font-size: 13px;
    font-weight: 750;
    letter-spacing: 0.8px;
    margin-bottom: 10px;
}

.telemetry-label {
    color: #91AFC9;
    font-size: 11px;
}

.telemetry-value {
    color: #F4F9FF;
    font-size: 24px;
    font-weight: 750;
}

.telemetry-unit {
    color: #8BA7C0;
    font-size: 11px;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #152F48, #10243A);
    border: 1px solid #29435C;
    border-radius: 12px;
    padding: 13px;
}

[data-testid="stMetricLabel"] {
    color: #A8BED2 !important;
}

[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
}

[data-testid="stTabs"] button {
    color: #A8BED2;
    font-weight: 700;
    font-size: 12px;
}

[data-testid="stTabs"] button[aria-selected="true"] {
    color: #54C9F5 !important;
    border-bottom-color: #FF963D !important;
}

[data-testid="stPlotlyChart"] {
    background: #0B1B2C;
    border: 1px solid #263D53;
    border-radius: 13px;
    padding: 5px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #29435C;
    border-radius: 10px;
}

.stButton button, .stDownloadButton button {
    background: linear-gradient(100deg, #E87928, #FFA64C);
    color: #101B27;
    border: none;
    border-radius: 9px;
    font-weight: 750;
}

.stButton button:hover, .stDownloadButton button:hover {
    border: 1px solid #FFD09D;
    color: #081522;
}

hr {
    border-color: #29435C;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


def metric_card(label, value, caption="", accent="#54C9F5"):
    st.markdown(
        f"""
        <div class="kpi" style="border-top: 3px solid {accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def telemetry_card(label, value, unit=""):
    st.markdown(
        f"""
        <div class="panel" style="margin-bottom:10px;">
            <div class="telemetry-label">{label}</div>
            <div class="telemetry-value">{value}</div>
            <div class="telemetry-unit">{unit}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def dark_chart(fig, height=320):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="#0B1B2C",
        plot_bgcolor="#0B1B2C",
        font={"color": "#DCEEFF", "family": "Arial"},
        margin={"l": 35, "r": 20, "t": 35, "b": 35},
        legend={
            "orientation": "h",
            "y": 1.12,
            "bgcolor": "rgba(0,0,0,0)"
        },
        xaxis={
            "gridcolor": "#263D53",
            "zerolinecolor": "#263D53"
        },
        yaxis={
            "gridcolor": "#263D53",
            "zerolinecolor": "#263D53"
        }
    )
    return fig


def line_figure(data, columns, labels=None, height=320):
    fig = go.Figure()
    palette = ["#54C9F5", "#FF963D", "#42D6A4", "#B28AFF", "#FF647C"]

    for index, column in enumerate(columns):
        label = labels[index] if labels else column.replace("_", " ").title()

        fig.add_trace(go.Scatter(
            x=data["time_s"] / 60.0,
            y=data[column],
            mode="lines",
            name=label,
            line={
                "color": palette[index % len(palette)],
                "width": 2.3
            }
        ))

    fig.update_layout(
        xaxis_title="Mission elapsed time (minutes)",
        yaxis_title="",
        hovermode="x unified"
    )

    return dark_chart(fig, height)


def make_energy_figure(summary):
    categories = [
        "Solar generation",
        "Load consumption",
        "Curtailed energy",
        "Unserved energy"
    ]

    values = [
        summary["solar_generation_wh"],
        summary["load_energy_wh"],
        summary["curtailed_energy_wh"],
        summary["unserved_energy_wh"]
    ]

    fig = go.Figure(go.Bar(
        x=categories,
        y=values,
        marker_color=["#54C9F5", "#FF963D", "#B28AFF", "#FF647C"],
        text=[f"{value:.2f} Wh" for value in values],
        textposition="outside"
    ))

    fig.update_layout(yaxis_title="Energy (Wh)")
    return dark_chart(fig, 300)


base = MissionConfig()

st.sidebar.markdown("## 🛰️ ORBITAL")
st.sidebar.caption("SPACECRAFT EPS MISSION CONTROL")
st.sidebar.divider()

with st.sidebar.expander("01  ORBITAL ENVIRONMENT", expanded=True):
    altitude = st.number_input(
        "Orbit altitude (km)", 200.0, 2000.0,
        float(base.altitude_km), 10.0
    )
    beta = st.slider(
        "Beta angle (degrees)", -75.0, 75.0,
        float(base.beta_angle_deg), 0.5
    )
    orbits = st.slider(
        "Number of orbits", 1, 10,
        int(base.number_of_orbits)
    )
    timestep = st.select_slider(
        "Simulation time step",
        options=[1.0, 5.0, 10.0, 20.0, 30.0, 60.0],
        value=float(base.time_step_s),
        format_func=lambda value: f"{value:g} seconds"
    )

with st.sidebar.expander("02  SOLAR ARRAY", expanded=True):
    array_area = st.number_input(
        "Array area (m²)", 0.05, 2.0,
        float(base.solar_array_area_m2), 0.01
    )
    efficiency = st.slider(
        "Cell efficiency", 0.10, 0.40,
        float(base.solar_cell_efficiency), 0.01
    )
    degradation = st.slider(
        "Array remaining performance", 0.50, 1.00,
        float(base.solar_degradation), 0.01
    )

with st.sidebar.expander("03  BATTERY SYSTEM", expanded=True):
    capacity = st.number_input(
        "Battery capacity (Ah)", 1.0, 100.0,
        float(base.battery_capacity_ah), 1.0
    )
    initial_soc = st.slider(
        "Initial SOC (%)", 20.0, 95.0,
        float(base.initial_soc_percent), 1.0
    )
    min_soc = st.slider(
        "Minimum permitted SOC (%)", 5.0, 50.0,
        float(base.minimum_soc_percent), 1.0
    )
    max_soc = st.slider(
        "Maximum permitted SOC (%)", 60.0, 100.0,
        float(base.maximum_soc_percent), 1.0
    )

with st.sidebar.expander("04  FAULT INJECTION", expanded=True):
    fault_injection = st.selectbox(
        "Select fault scenario",
        [
            "NONE",
            "PAYLOAD_OVERCURRENT",
            "VOLTAGE_SENSOR_BIAS",
            "CURRENT_SENSOR_BIAS",
            "TEMPERATURE_SENSOR_BIAS",
            "SOC_SENSOR_BIAS"
        ],
        format_func=lambda value: {
            "NONE": "Nominal operation",
            "PAYLOAD_OVERCURRENT": "Payload overcurrent",
            "VOLTAGE_SENSOR_BIAS": "Voltage sensor bias",
            "CURRENT_SENSOR_BIAS": "Current sensor bias",
            "TEMPERATURE_SENSOR_BIAS": "Temperature sensor bias",
            "SOC_SENSOR_BIAS": "SOC sensor bias"
        }[value]
    )

st.sidebar.divider()
st.sidebar.markdown("**REFERENCE BUS**")
st.sidebar.markdown("28 V DC · System-level simulation")

if min_soc >= max_soc:
    st.error("Minimum permitted SOC must be lower than maximum SOC.")
    st.stop()

config = replace(
    base,
    altitude_km=altitude,
    beta_angle_deg=beta,
    number_of_orbits=orbits,
    time_step_s=timestep,
    solar_array_area_m2=array_area,
    solar_cell_efficiency=efficiency,
    solar_degradation=degradation,
    battery_capacity_ah=capacity,
    initial_soc_percent=initial_soc,
    minimum_soc_percent=min_soc,
    maximum_soc_percent=max_soc,
    fault_injection=fault_injection
)

try:
    results, summary = simulate_mission(config)
except Exception as error:
    st.error(f"Mission simulation failed: {error}")
    st.exception(error)
    st.stop()

required_columns = [
    "time_s",
    "orbit_phase_s",
    "eclipse",
    "solar_array_power_w",
    "total_load_power_w",
    "battery_soc_percent",
    "battery_current_a",
    "battery_voltage_v",
    "battery_temperature_c",
    "battery_voltage_measured_v",
    "battery_current_measured_a",
    "battery_temperature_measured_c",
    "battery_soc_measured_percent",
    "sensor_faults",
    "battery_charge_power_w",
    "battery_discharge_power_w",
    "bus_voltage_v",
    "power_balance_error_w"
]

missing_columns = [column for column in required_columns if column not in results.columns]

if missing_columns:
    st.error(f"Missing telemetry fields: {', '.join(missing_columns)}")
    st.stop()

final_soc = float(results["battery_soc_percent"].iloc[-1])
final_mode = (
    str(results["eps_mode"].iloc[-1])
    if "eps_mode" in results.columns
    else "UNAVAILABLE"
)

final_trips = (
    str(results["pcdu_tripped_channels"].iloc[-1])
    if "pcdu_tripped_channels" in results.columns
    else ""
)

if summary["unserved_energy_wh"] > 1e-6:
    system_status = "POWER DEFICIT"
    status_color = "#FF647C"
elif final_trips or int(summary.get("sensor_fault_count", 0)) > 0:
    system_status = "FAULT DETECTED"
    status_color = "#FF963D"
else:
    system_status = "SIMULATION COMPLETE"
    status_color = "#42D6A4"

st.markdown(
    f"""
    <div class="hero">
        <div class="hero-title">SPACECRAFT ELECTRICAL POWER SYSTEM</div>
        <div class="hero-subtitle">
            SUN-SYNCHRONOUS EARTH OBSERVATION MISSION
            &nbsp; | &nbsp; 550 KM REFERENCE ORBIT
        </div>
        <div class="hero-status" style="color:{status_color};">
            ● {system_status}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown('<div class="section-title">MISSION PERFORMANCE</div>', unsafe_allow_html=True)

columns = st.columns(4)

with columns[0]:
    metric_card(
        "ORBITAL PERIOD",
        f"{summary['orbit_period_min']:.2f} min",
        "Calculated orbital period"
    )

with columns[1]:
    metric_card(
        "ECLIPSE DURATION",
        f"{summary['eclipse_duration_min']:.2f} min",
        "Per orbit",
        "#FF963D"
    )

with columns[2]:
    metric_card(
        "BATTERY SOC",
        f"{final_soc:.1f}%",
        "End of simulated mission",
        "#42D6A4"
    )

with columns[3]:
    metric_card(
        "EPS OPERATING MODE",
        final_mode.replace("_", " "),
        "Final controller state",
        "#B28AFF"
    )

columns = st.columns(4)

with columns[0]:
    metric_card(
        "SOLAR GENERATION",
        f"{summary['solar_generation_wh']:.2f} Wh",
        "Mission generation"
    )

with columns[1]:
    metric_card(
        "LOAD ENERGY",
        f"{summary['load_energy_wh']:.2f} Wh",
        "Mission consumption",
        "#FF963D"
    )

with columns[2]:
    metric_card(
        "UNSERVED ENERGY",
        f"{summary['unserved_energy_wh']:.3f} Wh",
        "Unmet load demand",
        "#FF647C"
    )

with columns[3]:
    metric_card(
        "CURTAILED ENERGY",
        f"{summary['curtailed_energy_wh']:.2f} Wh",
        "Unused solar surplus",
        "#B28AFF"
    )

st.markdown("")
overview_tab, solar_tab, battery_tab, distribution_tab, fdir_tab, telemetry_tab = st.tabs([
    "MISSION OVERVIEW",
    "SOLAR ARRAY",
    "BATTERY SYSTEM",
    "POWER DISTRIBUTION",
    "EPS / FDIR",
    "TELEMETRY"
])


with overview_tab:
    st.markdown('<div class="section-title">3D ORBITAL ENVIRONMENT</div>', unsafe_allow_html=True)

    maximum_time = float(results["time_s"].iloc[-1])

    selected_time = st.slider(
        "MISSION ELAPSED TIME",
        min_value=0.0,
        max_value=maximum_time,
        value=0.0,
        step=float(config.time_step_s),
        format="%.0f s"
    )

    selected_index = (
        results["time_s"] - selected_time
    ).abs().idxmin()

    selected_row = results.loc[selected_index]

    orbital_figure = build_orbit_figure(
        config,
        float(selected_row["orbit_phase_s"])
    )

    left, right = st.columns([2.1, 1])

    with left:
        st.plotly_chart(
            orbital_figure,
            use_container_width=True,
            config={
                "displayModeBar": True,
                "scrollZoom": True,
                "responsive": True
            }
        )

    with right:
        st.markdown('<div class="section-title">SPACECRAFT TELEMETRY</div>', unsafe_allow_html=True)

        telemetry_card(
            "BATTERY STATE OF CHARGE",
            f"{selected_row['battery_soc_percent']:.2f}%",
            "Battery energy state"
        )

        telemetry_card(
            "SOLAR ARRAY POWER",
            f"{selected_row['solar_array_power_w']:.2f} W",
            "Generated electrical power"
        )

        telemetry_card(
            "SPACECRAFT LOAD",
            f"{selected_row['total_load_power_w']:.2f} W",
            "Connected load demand"
        )

        telemetry_card(
            "BATTERY CURRENT",
            f"{selected_row['battery_current_a']:.3f} A",
            "Positive indicates discharge"
        )

        if bool(selected_row["eclipse"]):
            st.warning("SPACECRAFT IN ECLIPSE")
        else:
            st.success("SPACECRAFT IN SUNLIGHT")

        st.info(f"EPS MODE: {selected_row['eps_mode']}" if "eps_mode" in results.columns else "EPS MODE UNAVAILABLE")

    st.markdown('<div class="section-title">ORBITAL POWER PROFILE</div>', unsafe_allow_html=True)

    st.plotly_chart(
        line_figure(
            results,
            [
                "solar_array_power_w",
                "total_load_power_w",
                "battery_charge_power_w",
                "battery_discharge_power_w"
            ],
            [
                "Solar generation",
                "Load demand",
                "Battery charging",
                "Battery discharge"
            ],
            350
        ),
        use_container_width=True
    )

    st.markdown('<div class="section-title">MISSION ENERGY ACCOUNTING</div>', unsafe_allow_html=True)

    st.plotly_chart(
        make_energy_figure(summary),
        use_container_width=True
    )


with solar_tab:
    st.markdown('<div class="section-title">SOLAR ARRAY PERFORMANCE</div>', unsafe_allow_html=True)

    solar_peak = float(results["solar_array_power_w"].max())
    solar_average = float(results["solar_array_power_w"].mean())

    a, b, c = st.columns(3)

    with a:
        metric_card("PEAK ARRAY POWER", f"{solar_peak:.2f} W", "Maximum simulated output")

    with b:
        metric_card("TIME-AVERAGE POWER", f"{solar_average:.2f} W", "Across the mission")

    with c:
        metric_card("ARRAY DEGRADATION", f"{(1-config.solar_degradation)*100:.1f}%", "Configured performance loss", "#FF963D")

    st.plotly_chart(
        line_figure(
            results,
            ["solar_array_power_w"],
            ["Solar array output"],
            350
        ),
        use_container_width=True
    )

    st.markdown("#### SOLAR ARRAY DESIGN PARAMETERS")

    solar_parameters = pd.DataFrame({
        "Parameter": [
            "Array area",
            "Cell efficiency",
            "System derating",
            "Remaining array performance",
            "Solar irradiance reference",
            "Cell temperature"
        ],
        "Value": [
            f"{config.solar_array_area_m2:.3f} m²",
            f"{config.solar_cell_efficiency*100:.1f}%",
            f"{config.solar_system_derating*100:.1f}%",
            f"{config.solar_degradation*100:.1f}%",
            f"{config.solar_irradiance_w_m2:.1f} W/m²",
            f"{config.cell_temperature_c:.1f} °C"
        ]
    })

    st.dataframe(solar_parameters, use_container_width=True, hide_index=True)


with battery_tab:
    st.markdown('<div class="section-title">BATTERY MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)

    left, right = st.columns(2)

    with left:
        st.markdown("#### BATTERY SOC")
        st.plotly_chart(
            line_figure(
                results,
                ["battery_soc_percent"],
                ["State of charge"],
                320
            ),
            use_container_width=True
        )

    with right:
        st.markdown("#### BATTERY CURRENT")
        st.plotly_chart(
            line_figure(
                results,
                ["battery_current_a"],
                ["Battery current"],
                320
            ),
            use_container_width=True
        )

    left, right = st.columns(2)

    with left:
        st.markdown("#### CHARGE / DISCHARGE POWER")
        st.plotly_chart(
            line_figure(
                results,
                ["battery_charge_power_w", "battery_discharge_power_w"],
                ["Charging power", "Discharge power"],
                320
            ),
            use_container_width=True
        )

    with right:
        st.markdown("#### STORED BATTERY ENERGY")
        st.plotly_chart(
            line_figure(
                results,
                ["battery_energy_wh"],
                ["Stored energy"],
                320
            ),
            use_container_width=True
        )

    st.markdown("#### BATTERY SENSOR TELEMETRY")
    sensor_columns = [
        "battery_voltage_measured_v",
        "battery_current_measured_a",
        "battery_temperature_measured_c",
        "battery_soc_measured_percent"
    ]
    sensor_labels = ["Measured voltage", "Measured current", "Measured temperature", "Measured SOC"]
    st.plotly_chart(
        line_figure(results, sensor_columns, sensor_labels, 330),
        use_container_width=True
    )

    battery_parameters = pd.DataFrame({
        "Parameter": [
            "Nominal capacity",
            "Nominal voltage",
            "Initial stored energy",
            "Final stored energy",
            "Minimum SOC",
            "Maximum SOC",
            "Charge efficiency",
            "Discharge efficiency"
        ],
        "Value": [
            f"{config.battery_capacity_ah:.2f} Ah",
            f"{config.battery_nominal_voltage_v:.2f} V",
            f"{summary['battery_initial_energy_wh']:.2f} Wh",
            f"{summary['battery_final_energy_wh']:.2f} Wh",
            f"{summary['minimum_soc_percent']:.2f}%",
            f"{summary['maximum_soc_percent']:.2f}%",
            f"{config.charge_efficiency*100:.1f}%",
            f"{config.discharge_efficiency*100:.1f}%"
        ]
    })

    st.dataframe(battery_parameters, use_container_width=True, hide_index=True)


with distribution_tab:
    st.markdown('<div class="section-title">POWER DISTRIBUTION AND LOADS</div>', unsafe_allow_html=True)

    st.markdown("#### SUBSYSTEM LOAD PROFILES")

    load_columns = [
        "obc_w",
        "adcs_w",
        "communications_w",
        "payload_w",
        "thermal_w"
    ]

    load_labels = [
        "OBC",
        "ADCS",
        "Communications",
        "Payload",
        "Thermal"
    ]

    st.plotly_chart(
        line_figure(results, load_columns, load_labels, 350),
        use_container_width=True
    )

    load_energy = (
        results[load_columns].sum()
        * config.time_step_s / 3600.0
    )

    load_table = pd.DataFrame({
        "Subsystem": load_labels,
        "Energy consumed (Wh)": load_energy.values
    })

    st.markdown("#### SUBSYSTEM ENERGY BUDGET")
    st.dataframe(load_table, use_container_width=True, hide_index=True)

    st.markdown("#### MAIN DC BUS")

    st.plotly_chart(
        line_figure(
            results,
            ["bus_voltage_v"],
            ["Bus voltage"],
            260
        ),
        use_container_width=True
    )

    st.caption("The current model uses an ideal fixed 28 V reference bus. Dynamic bus regulation remains to be implemented.")


with fdir_tab:
    st.markdown('<div class="section-title">EPS CONTROLLER AND FAULT MANAGEMENT</div>', unsafe_allow_html=True)

    mode_counts = (
        results["eps_mode"].value_counts()
        if "eps_mode" in results.columns
        else pd.Series(dtype=int)
    )

    left, right = st.columns(2)

    with left:
        st.markdown("#### OPERATIONAL MODE DISTRIBUTION")

        if not mode_counts.empty:
            mode_figure = go.Figure(go.Pie(
                labels=mode_counts.index,
                values=mode_counts.values,
                hole=0.65,
                marker={
                    "colors": ["#54C9F5", "#FF963D", "#42D6A4", "#B28AFF", "#FF647C"]
                },
                textfont={"color": "#FFFFFF"}
            ))

            mode_figure.update_layout(
                annotations=[{
                    "text": "EPS<br>MODES",
                    "x": 0.5,
                    "y": 0.5,
                    "font": {"size": 16, "color": "#FFFFFF"},
                    "showarrow": False
                }]
            )

            st.plotly_chart(
                dark_chart(mode_figure, 300),
                use_container_width=True
            )

    with right:
        st.markdown("#### PCDU CHANNEL STATUS")

        channel_names = [
            "OBC",
            "ADCS",
            "Communications",
            "Payload",
            "Thermal"
        ]

        tripped_set = set(
            final_trips.split(",") if final_trips else []
        )

        channel_table = pd.DataFrame({
            "Channel": channel_names,
            "Status": [
                "TRIPPED" if name.lower() in tripped_set else "NOT TRIPPED"
                for name in channel_names
            ]
        })

        st.dataframe(
            channel_table,
            use_container_width=True,
            hide_index=True
        )

        if final_trips:
            st.error(f"Tripped channels: {final_trips}")
        else:
            st.success("No PCDU channel trip recorded.")

    st.markdown("#### SELECTED FAULT INJECTION")
    st.info(f"Fault scenario: {fault_injection}")

    if fault_injection == "PAYLOAD_OVERCURRENT":
        st.warning(
            "Payload overcurrent injection selected. "
            "Inspect the PCDU channel status and mission telemetry."
        )

    sensor_fault_count = int(summary.get("sensor_fault_count", 0))
    sensor_fault_channels = summary.get("sensor_fault_channels", "")

    st.markdown("#### SENSOR FDIR STATUS")
    left, right = st.columns(2)
    with left:
        st.metric("Detected sensor fault events", sensor_fault_count)
    with right:
        st.metric(
            "Isolated sensor channels",
            sensor_fault_channels.upper().replace(",", ", ") if sensor_fault_channels else "NONE"
        )

    if sensor_fault_count:
        st.error("Sensor fault detected — EPS controller entered SAFE MODE.")
        fault_rows = results[results["sensor_faults"].astype(str).str.len() > 0]
        st.dataframe(
            fault_rows[[
                "time_s", "sensor_faults", "eps_mode",
                "battery_soc_measured_percent",
                "battery_temperature_measured_c"
            ]].head(100),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.success("No sensor faults detected during this mission.")

    st.markdown("#### POWER BALANCE VALIDATION")

    st.metric(
        "Maximum power balance residual",
        f"{summary['maximum_power_balance_error_w']:.8f} W"
    )

    if summary["maximum_power_balance_error_w"] < 1e-6:
        st.success("Power accounting residual is within the numerical check threshold.")
    else:
        st.error("Power accounting residual exceeds the numerical check threshold.")


with telemetry_tab:
    st.markdown('<div class="section-title">SPACECRAFT TELEMETRY ARCHIVE</div>', unsafe_allow_html=True)

    st.caption("Time-series telemetry generated by the current mission simulation.")

    search_term = st.text_input(
        "Filter telemetry columns",
        placeholder="Search column names..."
    )

    displayed_results = results.copy()

    if search_term:
        matching_columns = [
            column for column in displayed_results.columns
            if search_term.lower() in column.lower()
        ]

        if matching_columns:
            displayed_results = displayed_results[matching_columns]
        else:
            st.warning("No matching telemetry columns.")
            displayed_results = displayed_results.iloc[:, 0:0]

    st.dataframe(
        displayed_results,
        use_container_width=True,
        height=450
    )

    csv_data = results.to_csv(index=False).encode("utf-8")

    st.download_button(
        "DOWNLOAD MISSION TELEMETRY CSV",
        data=csv_data,
        file_name="sso_satellite_eps_telemetry.csv",
        mime="text/csv"
    )

    summary_csv = pd.DataFrame(
        list(summary.items()),
        columns=["Parameter", "Value"]
    ).to_csv(index=False).encode("utf-8")

    st.download_button(
        "DOWNLOAD MISSION SUMMARY CSV",
        data=summary_csv,
        file_name="sso_satellite_eps_summary.csv",
        mime="text/csv"
    )


st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#7894AD;font-size:11px;">
        ORBITAL · SPACECRAFT ELECTRICAL POWER SYSTEM ENGINEERING SIMULATOR
        <br>
        SYSTEM-LEVEL SIMULATION · NOT FLIGHT-QUALIFIED SOFTWARE
    </div>
    """,
    unsafe_allow_html=True
)
