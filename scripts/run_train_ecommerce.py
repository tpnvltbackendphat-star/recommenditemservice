import sys
import os

# Ensure app is in path
sys.path.append(os.getcwd())

from app.data.loader import DataLoader
from app.data.preprocess import Preprocessor
from app.models.trainer import TrainerService
from app.consumers.rabbitmq_consumer import RabbitMQConsumer
import numpy as np


def run():
    print(">>> 1. LOADING DATA (Cart + Views)")
    dl = DataLoader()
    interactions_df, item_meta_df = dl.load_data()

    print(f"    Loaded {len(interactions_df)} interactions")
    print(f"    Loaded {len(item_meta_df)} item categories")

    print(">>> 2. PREPROCESSING")
    prep = Preprocessor()
    prep.fit_mappings(interactions_df)

    # Create Interaction Matrix (User x Item)
    interaction_matrix = prep.create_interaction_matrix(interactions_df)

    # Create Item Features Matrix (Item x Category)
    item_features = prep.build_item_features(item_meta_df)

    print(f"    Users: {interaction_matrix.shape[0]}, Items: {interaction_matrix.shape[1]}")

    print(">>> 3. TRAINING MODEL (Initial)")
    trainer = TrainerService()
    # Note: LightFM handles item_features automatically if passed
    trainer.initial_train(interaction_matrix, item_features=item_features, epochs=20)

    print(">>> 4. GENERATING RECOMMENDATIONS (For specific user)")
    # Let's recommend for the user in your sample data
    target_user_uuid = "69488e966d17999a693d422d"

    if target_user_uuid in prep.user_to_idx:
        user_internal_idx = prep.user_to_idx[target_user_uuid]

        # Get recommended item INDICES
        recommended_indices = trainer.recommend(
            user_id=user_internal_idx,
            top_n=5,
            item_features=item_features
        )

        print(f"\nRecommended Products for User {target_user_uuid}:")
        for idx in recommended_indices:
            product_uuid = prep.idx_to_item[idx]
            # Try to get category for display
            cat = item_meta_df[item_meta_df['item_id'] == product_uuid]['category'].values
            cat_str = cat[0] if len(cat) > 0 else "Unknown"
            print(f" - Product: {product_uuid} (Category: {cat_str})")

    else:
        print("User not found in training data.")

    # ---------------------------------------------------------
    # PART B: REAL-TIME UPDATE via RabbitMQ
    # ---------------------------------------------------------
    print("\n>>> 5. LISTENING TO RABBITMQ (Simulation)")
    # Note: To test this, you must have RabbitMQ running or mock the consumer.
    # Here is how the logic works:

    try:
        consumer = RabbitMQConsumer()
        # Mocking incoming data for demonstration if RabbitMQ isn't actually running
        # consumer.buffer = [{'user_id': target_user_uuid, 'product_id': 'NEW_ITEM_123', 'action_type': 'ADD_TO_CART'}]

        new_events = consumer.process_messages(limit=10)

        if new_events:
            print(f"    Received {len(new_events)} new events from Queue")

            # Transform to sparse matrix
            # Note: In a real app, you handle unknown users/items gracefully here
            # For this demo, we assume IDs exist or we skip them
            rows, cols, data = [], [], []
            for ev in new_events:
                u, i, r = ev['user_id'], ev['item_id'], ev['rating']
                if u in prep.user_to_idx and i in prep.item_to_idx:
                    rows.append(prep.user_to_idx[u])
                    cols.append(prep.item_to_idx[i])
                    data.append(r)

            if rows:
                new_interactions = sparse.coo_matrix(
                    (data, (rows, cols)),
                    shape=interaction_matrix.shape
                ).tocsr()

                trainer.incremental_train(new_interactions, item_features=item_features, epochs=1)
                print("    Model updated incrementally!")
    except Exception as e:
        print(f"    Skipping RabbitMQ step: {e}")


if __name__ == "__main__":
    run()