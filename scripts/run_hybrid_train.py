import sys
import os
import json
import redis  # pip install redis
import pandas as pd
from pymongo import MongoClient

sys.path.append(os.getcwd())

from app.data.loader import DataLoader
from app.data.preprocess import Preprocessor
from app.models.trainer import TrainerService
from app.config import Config


def run():
    # ... (Step 1-4: Load Data & Train Model as before) ...
    print("\n>>> 1. CONNECTING TO DATABASES...")
    dl = DataLoader()
    interactions_df, product_meta_df = dl.load_data()

    print("\n>>> 2. BUILDING FEATURE MAPS...")
    prep = Preprocessor()
    prep.fit_mappings(interactions_df, product_meta_df)

    interactions_matrix = prep.create_interaction_matrix(interactions_df)
    item_features_matrix = prep.build_item_features(product_meta_df)

    print("\n>>> 3. TRAINING HYBRID MODEL...")
    trainer = TrainerService()
    trainer.initial_train(interactions_matrix, item_features=item_features_matrix, epochs=20)

    # ======================================================
    # NEW STEP: EXPORT RECOMMENDATIONS TO REDIS
    # ======================================================
    print("\n>>> 5. EXPORTING RECOMMENDATIONS TO REDIS...")

    # Connect to Redis
    r_client = redis.Redis(
        host=Config.REDIS_HOST,
        port=Config.REDIS_PORT,
        password=Config.REDIS_PASS,
        decode_responses=True  # Important: Store as Strings
    )

    unique_users = interactions_df['user_id'].unique()
    print(f"    Generating for {len(unique_users)} users...")

    pipe = r_client.pipeline()

    for user_uuid in unique_users:
        if user_uuid not in prep.user_to_idx:
            continue

        u_idx = prep.user_to_idx[user_uuid]

        # Get Top 10 Product Indices
        top_indices = trainer.recommend(u_idx, top_n=12, item_features=item_features_matrix)

        product_uuids = [str(prep.idx_to_item[i]) for i in top_indices]

        key = f"{Config.REDIS_KEY_PREFIX}{user_uuid}"
        json_val = json.dumps(product_uuids)
        pipe.set(key, json_val)

        if len(pipe) >= 1000:
            pipe.execute()
            pipe = r_client.pipeline()

    pipe.execute()
    print(">>> Export Complete. Data is now in Redis.")


if __name__ == "__main__":
    run()