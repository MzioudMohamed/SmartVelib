# 🚴‍♂️ Vélib' System – For Real-Time Bike Availability Prediction  

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)   [![Docker](https://img.shields.io/badge/docker-enabled-blue.svg)](https://www.docker.com/)  [![Apache Kafka](https://img.shields.io/badge/kafka-2.13%2F3.0-black.svg)](https://kafka.apache.org/)  [![Apache Spark](https://img.shields.io/badge/spark-3.5.0-orange.svg)](https://spark.apache.org/)  [![MongoDB](https://img.shields.io/badge/mongodb-6.0-green.svg)](https://www.mongodb.com/)  [![Airflow](https://img.shields.io/badge/airflow-2.9.0-lightblue.svg)](https://airflow.apache.org/)  [![jenkins](https://img.shields.io/badge/jenkins-latest-red.svg)](https://www.jenkins.io/)  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)  

 
![velib](images/velib2.jpg)


## 📌 Project Overview
This project implements a **real-time Data Engineering Pipeline** for predicting bike availability in a shared bicycle system **Vélib'**.  

The pipeline ingests live station data via **Kafka producers**, processes and transforms it with **Apache Spark**, stores raw & transformed data in **MongoDB**, and trains a **Machine Learning model** (Random Forest) for availability prediction.  

The workflow is orchestrated with **Apache Airflow**, deployed in **Docker**, and monitored with **Prometheus & Grafana**.  


## 🏗️ Architecture

![velib_architecture](images/velib_archi.PNG)

## ✨ Features
- 📡 **Real-time ingestion** of bike station data (status & information)  
- 🔄 **Data transformation** with Apache Spark  
- 🗄️ **Storage** in MongoDB (raw + cleaned datasets)  
- 🤖 **Machine Learning** (Random Forest) for hourly predictions  
- 📅 **Scheduled training & predictions** with Airflow DAGs  
- 📊 **Monitoring & alerting** with Prometheus & Grafana  
- 🐳 **Fully containerized** with Docker & docker-compose  
- ⚙️ **CI/CD support** with Jenkins  


## ⚙️ Technologies Used
- **Apache Kafka** – Real-time ingestion  
- **Apache Spark** – Data processing & MLlib  
- **MongoDB** – Raw & transformed storage  
- **Apache Airflow** – Workflow orchestration  
- **Prometheus + Grafana** – Monitoring  
- **Docker + docker-compose** – Containerization  
- **Python** – Producers, ML, and utility scripts  
- **Jenkins** – CI/CD pipeline  



## 🚀 Setup Instructions

### 1️⃣ Clone the repository
```bash
git clone https://github.com/MzioudMohamed/SmartVelib.git
cd SmartVelib
```

### 2️⃣ Build and start the services
```bash
docker-compose up --build
```

### 3️⃣ Install Python dependencies (for local testing)
```bash
pip install -r requirements.txt
```



## ▶️ How to Run

### Start Kafka Producers
```bash
cd Scripts/data-ingestion
python Station_information_producer.py
python Station_status_producer.py
```

### Run Spark Transformation
```bash
spark-submit Scripts/data-transformation/main_transformation.py
```

### Train the ML Model
```bash
python Scripts/ML-model/train_model.py
```

### Run Predictions
```bash
python Scripts/ML-model/predict_bikes.py
```

### Airflow DAGs
Airflow orchestrates:
- **Daily training at 3 AM**  
- **Hourly predictions**  

You can access the Airflow UI at: [http://localhost:8080](http://localhost:8080)  



## 📂 Folder Structure
```
PFA_Project/
│── docker-compose.yml
│── Dockerfile / Dockerfile.airflow
│── requirements.txt
│── Jenkinsfile
│── prometheus.yml
│
├── Scripts/
│   ├── data-ingestion/       # Kafka producers
│   ├── data-transformation/  # Spark jobs
│   └── ML_model/             # Training & prediction scripts
│
├── app/
│   ├── app.py                # Main app
│   └── run_all.py            # Utility runner
│
├── dags/                     # Airflow DAGs & configs
├── spark-conf/               # Spark configurations
├── tests/                    # Unit tests (ML model)
└── jmx/                   
```



## 📸 Example Usage

- **Random Forest Regressor performance**  

![modelperf](images/image.png)

- **Sample predictions**  

![predictions](images/image1.png)




## 📜 License
This project is licensed under the [MIT License](LICENSE).  
