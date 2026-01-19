class Config:
    # Data mode: 'movielens' (test), 'file' (CSV), 'db' (future)
    DATA_MODE = "movielens"

    # If DATA_MODE == 'file', set path to rating CSV (columns: user_id,item_id,rating)
    RATING_CSV_PATH = "./data/ratings.csv"

    # Kafka config (if you enable kafka consumer)
    KAFKA_BROKER = "localhost:9092"
    KAFKA_TOPIC = "click-events"
    KAFKA_MODE = "mock"

    # Model params
    MODEL_PARAMS = {
        "no_components": 32,
        "learning_rate": 0.05,
        "loss": "warp"
    }
    TRAIN_EPOCHS = 10
    INCREMENTAL_EPOCHS = 1
    NUM_THREADS = 4

    INCREMENTAL_BATCH_SIZE = 50
