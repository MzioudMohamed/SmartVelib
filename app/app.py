
import dash 
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output, State
import dash_bootstrap_components as dbc
import pandas as pd
from pymongo import MongoClient
import plotly.express as px
import plotly.graph_objects as go
import subprocess

# ───────── Connexion à MongoDB ─────────
client = MongoClient("mongodb://localhost:27017")
db = client["velib_DB"]

# ───────── Fonctions pour lire les données ─────────

def get_station_status():
    docs = list(db.station_status_collection.find())
    if not docs:
        return pd.DataFrame()
    df = pd.DataFrame(docs)
    if "lat" in df.columns and "lon" in df.columns:
        df = df.dropna(subset=["lat", "lon"])
    df["station_id"] = df["station_id"].astype(str)
    name_map = get_station_names()
    df["name"] = df["station_id"].map(name_map)
    return df


def get_time_series():
    docs = list(db.station_status_collection.find({}, {
        "Timestamp": 1,
        "num_bikes_available": 1,
        "station_id": 1
    }))
    if not docs:
        return pd.DataFrame()
    df = pd.DataFrame(docs)
    df["timestamp"] = pd.to_datetime(df["Timestamp"])
    df["station_id"] = df["station_id"].astype(str)
    return df

def get_future_predictions():
    docs = list(db.future_bike_predictions.find())
    df = pd.DataFrame(docs)
    df["station_id"] = df["station_id"].astype(str)
    return df

def get_station_names():
    docs = list(db.station_information_collection.find({}, {"station_id": 1, "name": 1}))
    return {str(d["station_id"]): d["name"] for d in docs if "station_id" in d and "name" in d}

# ───────── DASH SETUP ─────────
external_stylesheets = [dbc.themes.FLATLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets)
app.title = "Dashboard Vélib’"

# ───────── Layout ─────────

app.layout = dbc.Container(fluid=True, children=[
    html.H2("🚲 Tableau de bord Vélib’", className="my-4 text-center"),
    dbc.Row([
        dbc.Col(dbc.Button("🔄 Mettre à jour les données", id="refresh-btn", color="primary"), width="auto"),
        dbc.Col(html.Div(id="refresh-msg"))
    ], className="mb-3"),


    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([html.H6("Vélos disponibles"), html.H3(id="kpi-bikes")])), md=3),
        dbc.Col(dbc.Card(dbc.CardBody([html.H6("Places libres"), html.H3(id="kpi-docks")])), md=3),
        dbc.Col(dbc.Card(dbc.CardBody([html.H6("Taux d'occupation"), html.H3(id="kpi-occupancy")])), md=3),
        dbc.Col(dbc.Card(dbc.CardBody([html.H6("Prédits +1 heure"), html.H3(id="kpi-pred-1heure")])), md=3),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col([
            html.Label("🎯 Sélectionnez une station"),
            dcc.Dropdown(id="station-dropdown")
        ], md=6)
    ], className="mb-4"),

    dbc.Row([
        dbc.Col([
            html.H5("📉 Évolution des vélos disponibles"),
            dcc.Graph(id="line-graph")
        ], md=6),

        dbc.Col([
            html.H5("📍 Carte des stations"),
            dcc.Graph(id="map-graph")
        ], md=6),
    ]),

    dbc.Row([
        dbc.Col([
            html.H5("🏆 Top 10 stations par vélos dispo"),
            html.Div(id="top10-table")
        ], md=12),
    ]),


    dcc.Interval(id="interval", interval=10000, n_intervals=0)
], style={"padding": "30px"})

# ───────── CALLBACK PRINCIPAL ─────────
@app.callback(
    Output("station-dropdown", "options"),
    Output("station-dropdown", "value"),
    Output("kpi-bikes", "children"),
    Output("kpi-docks", "children"),
    Output("kpi-occupancy", "children"),
    Output("kpi-pred-1heure", "children"),
    Output("map-graph", "figure"),
    Output("top10-table", "children"),
    Input("interval", "n_intervals"),
    Input("station-dropdown", "value")
)
def update_dashboard(n, selected):
    status_df = get_station_status()
    ts_df = get_time_series()
    pred_df = get_future_predictions()
    name_map = get_station_names()

    if status_df.empty:
        empty_fig = px.line(title="Aucune donnée disponible")
        return [], None, "N/A", "N/A", "N/A", "N/A", empty_fig, ""

    status_df["station_id"] = status_df["station_id"].astype(str)
    status_df["name"] = status_df["station_id"].map(name_map)
    latest_df = status_df.sort_values("Timestamp").groupby("station_id", as_index=False).last()
    latest_df["name"] = latest_df["station_id"].map(name_map)

    total_bikes = int(latest_df["num_bikes_available"].sum())
    total_docks = int(latest_df["num_docks_available"].sum())
    occ = f"{round(total_bikes / (total_bikes + total_docks) * 100, 1)}%" if (total_bikes + total_docks) > 0 else "N/A"

    options = [{"label": n, "value": n} for n in sorted(latest_df["name"].dropna().unique())]
    default = selected or (options[0]["value"] if options else None)

    pred_15 = "N/A"
    if not pred_df.empty and default:
        sids = latest_df[latest_df["name"] == default]["station_id"].unique()
        row = pred_df[(pred_df["station_id"].isin(sids)) & (pred_df["minutes_ahead"] == 60)]
        if not row.empty:
            pred_15 = int(round(row.iloc[0]["predicted_bikes"]))

    map_fig = px.scatter_mapbox(latest_df.dropna(subset=["lat", "lon"]),
        lat="lat", lon="lon", size="num_bikes_available", color="num_bikes_available",
        zoom=12, hover_name="name", mapbox_style="open-street-map")

    top10 = latest_df.sort_values("num_bikes_available", ascending=False).head(10)
    table = dbc.Table.from_dataframe(top10[["name","num_bikes_available"]].rename(columns={"name":"Station","num_bikes_available":"Vélos"}),
                                     striped=True, bordered=True, hover=True)

    return options, default, total_bikes, total_docks, occ, pred_15, map_fig, table

# ───────── CALLBACK LINE CHART OU GAUGE SELON LES DONNÉES ─────────
@app.callback(
    Output("line-graph", "figure"),
    Input("station-dropdown", "value"),
    Input("interval", "n_intervals")
)
def update_line_graph(station_name, n):
    df = get_station_status()
    ts = get_time_series()

    if df.empty or ts.empty or not station_name:
        return px.line(title="Aucune donnée")

    station_ids = df[df["name"] == station_name]["station_id"].astype(str).unique()

    if len(station_ids) == 0:
        return px.line(title="Station inconnue")

    ts_filtered = df[df["station_id"].isin(station_ids)][["Timestamp", "num_bikes_available"]]
    ts_filtered["timestamp"] = pd.to_datetime(ts_filtered["Timestamp"])

    if ts_filtered.empty:
        return px.line(title="Aucune donnée pour cette station")

    if len(ts_filtered["timestamp"].unique()) > 1:
        ts_ready = ts_filtered.set_index("timestamp").resample("5min").mean(numeric_only=True).reset_index()
        fig = px.line(ts_ready, x="timestamp", y="num_bikes_available",
                      title=f"Évolution des vélos - {station_name}")
        fig.update_layout(xaxis_title="Temps", yaxis_title="Vélos",
                          xaxis=dict(tickformat="%H:%M", tickangle=-45))
        return fig
    else:
        latest_value = int(ts_filtered["num_bikes_available"].iloc[-1])
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=latest_value,
            title={"text": f"Disponibilité actuelle - {station_name}"},
            gauge={"axis": {"range": [0, 40]}}
        ))
        fig.update_layout(height=400)
        return fig
@app.callback(
    Output("refresh-msg", "children"),
    Input("refresh-btn", "n_clicks"),
    prevent_initial_call=True
)
def refresh_data(n):
    try:
        subprocess.run(["python", "run_all.py"], check=True)
        return dbc.Alert("✅ Données mises à jour avec succès", color="success")
    except Exception as e:
        return dbc.Alert(f"❌ Échec de mise à jour : {e}", color="danger")

# ───────── Lancement ─────────
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True)
