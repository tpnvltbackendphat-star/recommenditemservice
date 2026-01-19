from app.config import Config
import pandas as pd
def load_movielens(min_rating=4.0):

    try:
        from lightfm.datasets import fetch_movielens
    except Exception:
        from lightfm.datasets import fetch_movielens

    data = fetch_movielens(min_rating=min_rating)
    train = data.get("train")
    test = data.get("test")
    item_features = data.get("item_features", None)
    item_labels = data.get("item_labels", None)
    return train, test, item_features, item_labels

class DataLoader:
    def __init__(self, mode=None):
        self.mode = mode or Config.DATA_MODE

    def load_initial(self):
        if self.mode == "movielens":
            train, test, item_features, item_labels = load_movielens()
            return {"train": train, "test": test, "item_features": item_features, "item_labels": item_labels}
        elif self.mode == "file":
            df = pd.read_csv(Config.RATING_CSV_PATH)
            return {"ratings_df": df}
        else:
            raise NotImplementedError("DATA_MODE not implemented: " + str(self.mode))
