import sys
import os
import json
import redis
import random
import numpy as np
import pandas as pd
from scipy import sparse

sys.path.append(os.getcwd())

from app.data.loader import DataLoader
from app.data.preprocess import Preprocessor
from app.models.trainer import TrainerService
from app.config import Config
from sklearn.metrics.pairwise import cosine_similarity


def make_coo_safe(mat):
    mat = mat.tocoo()
    return sparse.coo_matrix(
        (mat.data.astype(np.float32), (mat.row.astype(np.int32), mat.col.astype(np.int32))),
        shape=mat.shape
    )


def make_csr_safe(mat):
    mat = mat.tocsr()
    return sparse.csr_matrix(
        (mat.data.astype(np.float32), mat.indices.astype(np.int32), mat.indptr.astype(np.int32)),
        shape=mat.shape
    )

# def inject_negative_samples(coo_mat, num_items, num_negatives=3):
#     coo_mat = coo_mat.tocoo()
#
#     rows = list(coo_mat.row)
#     cols = list(coo_mat.col)
#     data = list(coo_mat.data)
#
#     user_interacted = {}
#     for u, i in zip(rows, cols):
#         if u not in user_interacted:
#             user_interacted[u] = set()
#         user_interacted[u].add(i)
#
#     for u, items in user_interacted.items():
#         for _ in range(num_negatives * len(items)):
#             neg_item = random.randint(0, num_items - 1)
#             if neg_item not in items:
#                 rows.append(u)
#                 cols.append(neg_item)
#                 data.append(-1.0) #
#
#     new_coo = sparse.coo_matrix((data, (rows, cols)), shape=coo_mat.shape)
#     return make_coo_safe(new_coo)

def run():
    print("\n" + "=" * 60)
    print(" BẮT ĐẦU PIPELINE CÁ NHÂN HÓA (NEGATIVE SAMPLING TỐI THƯỢNG) ")
    print("=" * 60)

    r_client = redis.Redis(host=Config.REDIS_HOST, port=Config.REDIS_PORT, password=Config.REDIS_PASS,
                           decode_responses=True)

    dl = DataLoader()
    interactions_df, product_meta_df = dl.load_data(use_cache=False)

    prep = Preprocessor()
    prep.fit_mappings(interactions_df, product_meta_df)

    raw_interactions = prep.create_interaction_matrix(interactions_df)
    raw_features = prep.build_item_features(product_meta_df)

    # Ép kiểu an toàn (Luôn luôn cần thiết để dữ liệu chuẩn)
    safe_interactions = make_coo_safe(raw_interactions)
    safe_features = make_csr_safe(raw_features)

    # 3. HUẤN LUYỆN MODEL VỚI BPR TỐC ĐỘ CAO (4 LUỒNG)
    print(f"\n>>> Đang huấn luyện LightFM Model ({Config.MODEL_PARAMS['loss']}) với {Config.NUM_THREADS} luồng...")

    trainer = TrainerService(model_params=Config.MODEL_PARAMS)

    # Đưa thẳng safe_interactions vào, KHÔNG CẦN BƠM ĐIỂM ÂM NỮA!
    trainer.initial_train(
        safe_interactions,
        item_features=safe_features,
        epochs=Config.TRAIN_EPOCHS,
        num_threads=Config.NUM_THREADS
    )

    print("\n>>> Đang đẩy Thông tin Sản phẩm vào Redis...")
    pipe = r_client.pipeline()
    product_meta_df = product_meta_df.fillna("")

    for _, row in product_meta_df.iterrows():
        item_id = str(row['item_id'])
        product_info = {
            "name": row.get('name', 'Unknown'),
            "category": row.get('catName', ''),
            "brand": row.get('brand', '')
        }
        pipe.set(f"{Config.REDIS_KEY_PRODUCT}{item_id}", json.dumps(product_info))
    pipe.execute()

    print("\n>>> Đang tạo và lưu Gợi ý cho Users vào Redis...")
    unique_users = interactions_df['user_id'].unique()
    pipe = r_client.pipeline()
    count = 0

    for user_uuid in unique_users:
        if user_uuid not in prep.user_to_idx:
            continue

        u_idx = prep.user_to_idx[user_uuid]
        top_indices = trainer.recommend(u_idx, top_n=12, item_features=safe_features)
        product_uuids = [str(prep.idx_to_item[i]) for i in top_indices]

        pipe.set(f"{Config.REDIS_KEY_RECOMMEND}{user_uuid}", json.dumps(product_uuids))

        count += 1
        if count % 1000 == 0:
            pipe.execute()
            pipe = r_client.pipeline()

    pipe.execute()
    print("\n>>> Đang tính toán SẢN PHẨM TƯƠNG TỰ (Item-to-Item) và đẩy lên Redis...")
    model = trainer.wrapper.get_internal_model()
    # Lấy Vector đặc trưng của toàn bộ sản phẩm
    _, item_representations = model.get_item_representations(features=safe_features)

    # Tính ma trận độ tương đồng giữa tất cả sản phẩm với nhau (Cosine Similarity)
    # Sản phẩm càng giống nhau (cùng category, brand, hoặc hay được mua cùng nhau) điểm càng gần 1
    similarity_matrix = cosine_similarity(item_representations)

    pipe = r_client.pipeline()
    count_item = 0
    num_items = similarity_matrix.shape[0]

    for item_idx in range(num_items):
        item_scores = similarity_matrix[item_idx]
        similar_indices = np.argsort(item_scores)[::-1][1:13]
        current_sku = str(prep.idx_to_item[item_idx])
        similar_skus = [str(prep.idx_to_item[idx]) for idx in similar_indices]
        pipe.set(f"item:similar:{current_sku}", json.dumps(similar_skus))

        count_item += 1
        if count_item % 500 == 0:
            pipe.execute()
            pipe = r_client.pipeline()

    pipe.execute()
    print(">>> Đã tạo xong danh sách Sản phẩm tương tự!")
    print("\n>>> Đang tính toán Bảng Xếp Hạng Sản Phẩm theo từng Danh mục...")

    # 1. Gộp bảng Tương tác và bảng Thông tin SP để lấy catId
    merged_df = interactions_df.merge(product_meta_df[['item_id', 'catId']], on='item_id', how='left')

    # 2. Tính tổng điểm cho từng sản phẩm
    popular_df = merged_df.groupby(['catId', 'item_id'])['rating'].sum().reset_index()

    # 3. Sắp xếp điểm từ cao xuống thấp và Lấy Top 12 cho MỖI catId
    top_per_cat = popular_df.sort_values(by=['catId', 'rating'], ascending=[True, False])
    top_per_cat = top_per_cat.groupby('catId').head(12)

    # 4. Đẩy lên Redis (Tạo nhiều Key, mỗi Key là 1 Danh mục)
    pipe = r_client.pipeline()
    count_cats = 0

    for cat_id, group in top_per_cat.groupby('catId'):
        if pd.notna(cat_id) and str(cat_id).strip() != "":
            sku_list = group['item_id'].astype(str).tolist()
            pipe.set(f"category:popular:{cat_id}", json.dumps(sku_list))
            count_cats += 1

    pipe.execute()
    print(f">>> Đã đẩy Bảng xếp hạng cho {count_cats} Danh mục lên Redis!")
    print("\n✅ HOÀN TẤT! HÃY KIỂM TRA LẠI KẾT QUẢ ĐỂ THẤY SỰ KHÁC BIỆT.")

if __name__ == "__main__":
    run()