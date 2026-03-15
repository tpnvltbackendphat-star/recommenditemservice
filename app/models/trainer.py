import pickle
from app.config import Config
from app.models.lightfm_model import LightFMNextWrapper
from lightfm.evaluation import precision_at_k, recall_at_k
import numpy as np

class TrainerService:
    def __init__(self, model_params=None):
        params = model_params or Config.MODEL_PARAMS
        self.wrapper = LightFMNextWrapper(
            no_components=params.get("no_components", 32),
            learning_rate=params.get("learning_rate", 0.05),
            loss=params.get("loss", "warp")
        )

    def initial_train(self, interactions, item_features=None, epochs=None, num_threads=None):
        epochs = epochs or Config.TRAIN_EPOCHS
        num_threads = num_threads or Config.NUM_THREADS
        self.wrapper.fit(interactions, epochs=epochs, num_threads=num_threads, item_features=item_features)
        return self.wrapper

    def incremental_train(self, interactions, item_features=None, epochs=None, num_threads=None):
        epochs = epochs or Config.INCREMENTAL_EPOCHS
        num_threads = num_threads or Config.NUM_THREADS
        self.wrapper.incremental_fit(interactions, epochs=epochs, num_threads=num_threads, item_features=item_features)
        return self.wrapper

    def evaluate(self, interactions_train, interactions_test, item_features=None, k=5):
        model = self.wrapper.get_internal_model()
        prec = precision_at_k(model, interactions_test, train_interactions=interactions_train, k=k, item_features=item_features).mean()
        rec = recall_at_k(model, interactions_test, train_interactions=interactions_train, k=k, item_features=item_features).mean()
        return float(prec), float(rec)

    def save(self, path="model/lightfm_model.pkl"):
        with open(path, "wb") as f:
            pickle.dump(self.wrapper.get_internal_model(), f)

    def load(self, path="model/lightfm_model.pkl"):
        with open(path, "rb") as f:
            model = pickle.load(f)
        self.wrapper.model = model
        return self.wrapper

    def recommend(self, user_id: int, top_n: int = 10, item_features=None):
        model = self.wrapper.get_internal_model()
        if item_features is not None:
            num_items = item_features.shape[0]
        else:
            num_items = model.item_embeddings.shape[0]

        items = np.arange(num_items)

        scores = model.predict(
            user_ids=user_id,
            item_ids=items,
            item_features=item_features,
            num_threads=1 # Safer for Windows
        )
        top_items = np.argsort(-scores)[:top_n]
        return top_items.tolist()