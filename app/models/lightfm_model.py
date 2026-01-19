from lightfm import LightFM
import numpy as np

class LightFMNextWrapper:
    """
    Simple wrapper for lightfm-next model to centralize API
    """
    def __init__(self, no_components=32, learning_rate=0.05, loss="warp"):
        self.model = LightFM(no_components=no_components, learning_rate=learning_rate, loss=loss)

    def fit(self, interactions, epochs=10, num_threads=4, item_features=None):
        self.model.fit(interactions, epochs=epochs, num_threads=num_threads, item_features=item_features)

    def incremental_fit(self, interactions, epochs=1, num_threads=4, item_features=None):
        # repeated fit is acceptable for incremental updates
        self.model.fit(interactions, epochs=epochs, num_threads=num_threads, item_features=item_features)

    def predict_scores(self, user_idx, item_indices=None, item_features=None):
        if item_indices is None:
            item_indices = np.arange(self.model.item_embeddings.shape[0])
        return self.model.predict(user_idx, item_indices, item_features=item_features)

    def get_internal_model(self):
        return self.model
