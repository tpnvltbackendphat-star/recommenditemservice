import numpy as np
from scipy import sparse

class Preprocessor:
    def __init__(self):
        self.user_to_idx = {}
        self.idx_to_user = {}
        self.item_to_idx = {}
        self.idx_to_item = {}
        self.feature_to_idx = {}

    def fit_mappings(self, interactions_df, product_meta_df):
        users = interactions_df['user_id'].unique()
        self.user_to_idx = {u: i for i, u in enumerate(users)}
        self.idx_to_user = {i: u for u, i in self.user_to_idx.items()}

        items_inter = interactions_df['item_id'].unique()
        items_mongo = product_meta_df['item_id'].unique()
        all_items = np.unique(np.concatenate([items_inter, items_mongo]))

        self.item_to_idx = {it: i for i, it in enumerate(all_items)}
        self.idx_to_item = {i: it for it, i in self.item_to_idx.items()}

        feature_set = set()
        for _, row in product_meta_df.iterrows():
            if row.get('catName'): feature_set.add(f"cat:{row['catName']}")
            if row.get('subCat'): feature_set.add(f"sub:{row['subCat']}")
            if row.get('brand'): feature_set.add(f"brand:{row['brand']}")

        self.feature_to_idx = {f: i for i, f in enumerate(feature_set)}

    def create_interaction_matrix(self, df):
        rows = df['user_id'].map(self.user_to_idx).fillna(-1).astype(np.int32)
        cols = df['item_id'].map(self.item_to_idx).fillna(-1).astype(np.int32)
        data = df['rating'].values.astype(np.float32)

        mask = (rows >= 0) & (cols >= 0)
        rows, cols, data = rows[mask], cols[mask], data[mask]

        shape = (len(self.user_to_idx), len(self.item_to_idx))

        return sparse.coo_matrix((data, (rows, cols)), shape=shape).tocsr()

    def build_item_features(self, product_meta_df):
        n_items = len(self.item_to_idx)
        n_features = len(self.feature_to_idx)

        identity_mat = sparse.identity(n_items, dtype=np.float32, format="coo")

        rows = []
        cols = []
        data = []

        for _, row in product_meta_df.iterrows():
            item_id = str(row['item_id'])
            if item_id not in self.item_to_idx:
                continue

            idx_item = self.item_to_idx[item_id]

            feats = []
            if row.get('catName'): feats.append(f"cat:{row['catName']}")
            if row.get('subCat'): feats.append(f"sub:{row['subCat']}")
            if row.get('brand'): feats.append(f"brand:{row['brand']}")

            for f in feats:
                if f in self.feature_to_idx:
                    rows.append(idx_item)
                    cols.append(self.feature_to_idx[f])
                    data.append(1.0)

        meta_mat = sparse.coo_matrix(
            (np.array(data, dtype=np.float32),
             (np.array(rows, dtype=np.int32), np.array(cols, dtype=np.int32))),
            shape=(n_items, n_features)
        )

        return sparse.hstack([identity_mat, meta_mat], format="csr")