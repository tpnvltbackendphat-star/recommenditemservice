# app/data/preprocess.py
import numpy as np
from scipy import sparse

class Preprocessor:
    """
    Convert DataFrame-style interactions to sparse interaction matrix with consistent mappings.
    Also supports building mappings when using external data.
    """

    def __init__(self):
        # maps: original id -> internal index
        self.user_to_idx = {}
        self.idx_to_user = {}
        self.item_to_idx = {}
        self.idx_to_item = {}

    def fit_from_dataframe(self, df, user_col="user_id", item_col="item_id", rating_col="rating"):
        """
        df: pandas dataframe with columns user_id,item_id,rating
        Builds mappings and returns csr_matrix
        """
        users = df[user_col].astype("category")
        items = df[item_col].astype("category")

        user_codes = users.cat.codes.values
        item_codes = items.cat.codes.values
        ratings = df[rating_col].astype(float).values

        # build index maps
        categories_user = list(users.cat.categories)
        categories_item = list(items.cat.categories)
        self.user_to_idx = {u: i for i, u in enumerate(categories_user)}
        self.idx_to_user = {i: u for u, i in self.user_to_idx.items()}
        self.item_to_idx = {it: i for i, it in enumerate(categories_item)}
        self.idx_to_item = {i: it for it, i in self.item_to_idx.items()}

        num_users = len(categories_user)
        num_items = len(categories_item)

        mat = sparse.coo_matrix((ratings, (user_codes, item_codes)), shape=(num_users, num_items)).tocsr()
        return mat

    def transform_from_pairs(self, pairs):
        """
        pairs: list of dicts with keys user_id,item_id,rating (rating optional)
        Use existing mappings (must be fitted) to create a sparse matrix for new interactions.
        Unknown users/items are ignored (you may extend to add new mapping handling).
        """
        rows = []
        cols = []
        vals = []
        for p in pairs:
            u = p.get("user_id")
            it = p.get("item_id")
            r = p.get("rating", 1.0)
            if u in self.user_to_idx and it in self.item_to_idx:
                rows.append(self.user_to_idx[u])
                cols.append(self.item_to_idx[it])
                vals.append(r)
        if len(rows) == 0:
            # empty sparse
            return sparse.csr_matrix((len(self.user_to_idx), len(self.item_to_idx)))
        mat = sparse.coo_matrix((vals, (rows, cols)), shape=(len(self.user_to_idx), len(self.item_to_idx))).tocsr()
        return mat
