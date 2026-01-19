# scripts/run_recommend.py
import os
from app.utils.helpers import pretty
from app.data.loader import DataLoader
from app.data.preprocess import Preprocessor
from app.models.trainer import TrainerService
from app.consumers.click_consumer import ClickConsumer
from app.config import Config
from scipy import sparse
import numpy as np

# Example: map of item_id -> title (replace with your DB or CSV mapping)
def load_item_titles(data):
    """
    data: list of dicts [{"item_id": 0, "title": "Movie 1", "genre": "Action,Comedy"}, ...]
    Returns two dicts:
      - item_id -> title
      - item_id -> genre list
    """
    id2title = {}
    id2genre = {}
    for d in data:
        id2title[d["item_id"]] = d["title"]
        id2genre[d["item_id"]] = d["genre"].split(",") if "genre" in d else []
    return id2title, id2genre

# Build item_features matrix for genres
def build_item_features_matrix(item_genres, all_genres):
    """
    item_genres: dict item_id -> list of genres
    all_genres: list of all possible genres
    """
    genre_map = {g: i for i, g in enumerate(all_genres)}
    rows, cols, data = [], [], []
    for item_id, genres in item_genres.items():
        for g in genres:
            if g in genre_map:
                rows.append(item_id)
                cols.append(genre_map[g])
                data.append(1)
    item_features = sparse.csr_matrix((data, (rows, cols)), shape=(len(item_genres), len(all_genres)))
    return item_features

def run():
    pretty("LOAD INITIAL DATA")
    # Load Movielens test data
    dl = DataLoader(mode="movielens")
    data = dl.load_initial()
    train = data.get("train")
    test = data.get("test")
    item_features_ml = data.get("item_features")  # Movielens features if any
    item_labels_ml = data.get("item_labels")      # titles

    # Trainer setup
    trainer = TrainerService()
    pretty("INITIAL TRAIN")
    trainer.initial_train(train, item_features=item_features_ml, epochs=Config.TRAIN_EPOCHS, num_threads=Config.NUM_THREADS)

    # Save model
    model_path = "./model/lightfm_model.pkl"
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    trainer.save(model_path)

    # Simulate Kafka or real-time clicks
    pretty("INCREMENTAL TRAIN FROM CLICKS (mock)")
    coo = train.tocoo()
    pairs = []
    for i in range(min(200, coo.nnz)):
        pairs.append({"user_id": int(coo.row[i]), "item_id": int(coo.col[i]), "rating": float(coo.data[i])})

    consumer = ClickConsumer(mode="mock", batch_size=Config.INCREMENTAL_BATCH_SIZE, test_pairs=pairs)

    for _ in range(3):
        events = consumer.poll()
        if not events:
            break
        rows = [e["user_id"] for e in events]
        cols = [e["item_id"] for e in events]
        vals = [e.get("rating", 1.0) for e in events]
        inc_mat = sparse.coo_matrix((vals, (rows, cols)), shape=train.shape).tocsr()
        trainer.incremental_train(inc_mat, item_features=item_features_ml, epochs=Config.INCREMENTAL_EPOCHS)
        print(f"Incremental trained on batch size {len(events)}")

    # Example: load your item info for recommendation titles
    # Replace this with DB query or CSV read
    custom_items = [{"item_id": i, "title": title, "genre": "Action,Comedy"} for i, title in enumerate(item_labels_ml)]
    id2title, id2genre = load_item_titles(custom_items)

    # Build item_features for genres
    all_genres = ["Action", "Comedy", "Drama", "Romance"]
    item_features_genre = build_item_features_matrix(id2genre, all_genres)

    # EXAMPLE: Recommend for user
    user_id = 0  # example user
    selected_genre = "Action"  # example user choice, None for normal recommendation

    if selected_genre:
        # Filter item features for selected genre
        genre_index = all_genres.index(selected_genre)
        items_in_genre = np.where(item_features_genre[:, genre_index].toarray().ravel() > 0)[0]
        # Predict scores only for items in genre
        scores = trainer.wrapper.predict_scores(user_id, items_in_genre, item_features=item_features_genre)
        top_indices = items_in_genre[np.argsort(-scores)[:5]]
    else:
        top_indices = trainer.recommend(user_id, top_n=5, item_features=item_features_genre)

    print("Top recommendations:")
    for idx in top_indices:
        print(f"- {id2title.get(idx, f'Item {idx}')}")

if __name__ == "__main__":
    run()
