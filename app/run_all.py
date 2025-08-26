import requests 
import pandas as pd
import numpy as np
from datetime import datetime
from pymongo import MongoClient
from sklearn.linear_model import LinearRegression

client = MongoClient("mongodb://localhost:27017")
db = client["velib_DB"]

# ───── 1. Télécharger les données depuis l’API ─────
def fetch_station_info():
    url = "https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole/station_information.json"
    try:
        stations = requests.get(url).json()["data"]["stations"]
        for s in stations:
            s["Timestamp"] = datetime.now()
        return stations
    except Exception as e:
        print("Erreur station_information:", e)
        return []

def fetch_station_status():
    url = "https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole/station_status.json"
    try:
        stations = requests.get(url).json()["data"]["stations"]
        for s in stations:
            s["Timestamp"] = datetime.now()
        return stations
    except Exception as e:
        print("Erreur station_status:", e)
        return []

# ───── 2. Insérer les données dans MongoDB ─────
def insert_data(collection, data):
    if data:
        db[collection].delete_many({})
        db[collection].insert_many(data)
        print(f"✅ Données insérées dans {collection} ({len(data)} documents)")

# ───── 3. Agrégation horaire (station_status_df_aggregated) ─────
def create_aggregated_collection():
    df = pd.DataFrame(db.station_status_collection.find())
    if df.empty: 
        return

    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    df["hour"] = df["Timestamp"].dt.floor("H")

    agg = df.groupby(["station_id", "hour"]).agg(
        avg_bikes_available=("num_bikes_available", "mean"),
        stddev_bikes=("num_bikes_available", "std"),
        avg_docks_available=("num_docks_available", "mean")
    ).reset_index()

    db.station_status_df_aggregated.delete_many({})
    db.station_status_df_aggregated.insert_many(agg.to_dict("records"))
    print("✅ station_status_df_aggregated insérée.")

# ───── 4. Prédictions simples et futures (bike_predictions, future_bike_predictions) ─────
def create_predictions():
    df = pd.DataFrame(db.station_status_collection.find())
    if df.empty: 
        return

    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    df = df.dropna(subset=["num_bikes_available", "num_docks_available"])

    model = LinearRegression()
    X = df[["num_docks_available"]]
    y = df["num_bikes_available"]
    model.fit(X, y)

    df["prediction"] = model.predict(X)
    df["hour_of_day"] = df["Timestamp"].dt.hour
    df["day_of_week"] = df["Timestamp"].dt.dayofweek

    # Prédictions immédiates
    predictions = df[["station_id", "Timestamp", "num_bikes_available", "prediction", "hour_of_day", "day_of_week"]]
    db.bike_predictions.delete_many({})
    db.bike_predictions.insert_many(predictions.to_dict("records"))

    # Prédictions futures (1 heure)
    future_predictions = []
    for _, row in df.iterrows():
        features = np.array([[row["num_docks_available"]]])
        pred_bikes = model.predict(features)[0]
        future_predictions.append({
            "station_id": row["station_id"],
            "Timestamp": row["Timestamp"],
            "minutes_ahead": 60,
            "predicted_bikes": float(pred_bikes)
        })

    db.future_bike_predictions.delete_many({})
    if future_predictions:
        db.future_bike_predictions.insert_many(future_predictions)

    print("✅ bike_predictions et future_bike_predictions insérées.")

# ───── 5. Fusion des coordonnées lat/lon ─────
def merge_coordinates():
    status = list(db.station_status_collection.find())
    info_map = {doc["station_id"]: doc for doc in db.station_information_collection.find()}

    updated = []
    for doc in status:
        sid = doc.get("station_id")
        info = info_map.get(sid)
        if info:
            doc["lat"] = info.get("lat")
            doc["lon"] = info.get("lon")
            updated.append(doc)

    db.station_status_collection.delete_many({})
    if updated:
        db.station_status_collection.insert_many(updated)
        print("✅ station_status_collection mise à jour avec lat/lon.")
    else:
        print("⚠️ Aucune mise à jour effectuée.")

# ───── Main Execution ─────
if __name__ == "__main__":
    print("📡 Téléchargement et insertion en cours...")

    station_info = fetch_station_info()
    station_status = fetch_station_status()

    insert_data("station_information_collection", station_info)
    insert_data("station_status_collection", station_status)

    create_aggregated_collection()
    create_predictions()
    merge_coordinates()

    print("✅ Pipeline terminé. Lancement du dashboard prêt.")
