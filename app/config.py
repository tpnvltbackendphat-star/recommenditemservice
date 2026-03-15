import os
import urllib.parse


class Config:

    REDIS_HOST = "redis-12921.c334.asia-southeast2-1.gce.cloud.redislabs.com"
    REDIS_PORT = 12921
    REDIS_PASS = "XZyKPivhLufii7YJBxrj7gUKccMoPGiI"

    REDIS_KEY_RECOMMEND = "user:recommend:"
    REDIS_KEY_PRODUCT = "product:info:"
    REDIS_CACHE_DF = "cache:dataframes"

    RABBITMQ_HOST = "armadillo.rmq.cloudamqp.com"
    RABBITMQ_PORT = 5671
    RABBITMQ_USER = "oqobpzda"
    RABBITMQ_PASS = "P0JKtHg7c8e5T_BdBHLtJsIk0q0dFk8B"
    RABBITMQ_VHOST = "oqobpzda"
    RABBITMQ_QUEUE = "interaction_events"

    DB_HOST = "103.15.50.132"
    DB_PORT = "5432"
    DB_NAME = "analyticsdata"
    DB_USER = "NTP55"
    DB_PASS = "Ntphat2003"
    _encoded_pg_pass = urllib.parse.quote_plus(DB_PASS)
    SQLALCHEMY_DATABASE_URI = f"postgresql+psycopg2://{DB_USER}:{_encoded_pg_pass}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

    MONGO_USER = "nghia_hotsting_web"
    MONGO_PASS = "ecommerce2562025"
    MONGO_CLUSTER = "ecommerceapp.mnm6z0o.mongodb.net"
    MONGO_DB_NAME = "ecommerceApp"

    _encoded_mongo_pass = urllib.parse.quote_plus(MONGO_PASS)
    MONGO_URI = f"mongodb+srv://{MONGO_USER}:{_encoded_mongo_pass}@{MONGO_CLUSTER}/{MONGO_DB_NAME}?retryWrites=true&w=majority&appName=ecommerceApp"

    WEIGHT_VIEW = 1.0
    WEIGHT_CART = 5.0

    MODEL_PARAMS = {
        "no_components": 64,
        "learning_rate": 0.05,
        "loss": "bpr"
    }

    TRAIN_EPOCHS = 20
    NUM_THREADS = 4
    INCREMENTAL_EPOCHS = 1