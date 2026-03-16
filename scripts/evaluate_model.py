import sys
import os
import numpy as np
from scipy import sparse
from lightfm.evaluation import auc_score
from lightfm.cross_validation import random_train_test_split

sys.path.append(os.getcwd())
from app.data.loader import DataLoader
from app.data.preprocess import Preprocessor
from app.models.trainer import TrainerService
from app.config import Config


def make_coo_safe(mat):
    mat = mat.tocoo()
    return sparse.coo_matrix((mat.data.astype(np.float32), (mat.row.astype(np.int32), mat.col.astype(np.int32))),
                             shape=mat.shape)


def make_csr_safe(mat):
    mat = mat.tocsr()
    return sparse.csr_matrix((mat.data.astype(np.float32), mat.indices.astype(np.int32), mat.indptr.astype(np.int32)),
                             shape=mat.shape)


def evaluate():
    print("\n" + "=" * 50)
    print(" BẮT ĐẦU ĐÁNH GIÁ MÔ HÌNH (EVALUATION) ")
    print("=" * 50)

    dl = DataLoader()
    interactions_df, product_meta_df = dl.load_data(use_cache=False)
    prep = Preprocessor()
    prep.fit_mappings(interactions_df, product_meta_df)

    raw_interactions = prep.create_interaction_matrix(interactions_df)
    raw_features = prep.build_item_features(product_meta_df)

    safe_interactions = make_coo_safe(raw_interactions)
    safe_features = make_csr_safe(raw_features)

    print(f">>> Đang chia dữ liệu (80% Train, 20% Test) từ {safe_interactions.nnz} tương tác...")
    try:
        train_data, test_data = random_train_test_split(safe_interactions, test_percentage=0.2)
        train_data = make_coo_safe(train_data)
        test_data = make_coo_safe(test_data)
    except Exception as e:
        print("Dữ liệu quá nhỏ để chia Test. Sẽ dùng toàn bộ làm Train.")
        train_data = safe_interactions
        test_data = safe_interactions

    print(f">>> Đang huấn luyện với thuật toán: {Config.MODEL_PARAMS['loss']}...")
    trainer = TrainerService(model_params=Config.MODEL_PARAMS)
    trainer.initial_train(train_data, item_features=safe_features, epochs=Config.TRAIN_EPOCHS, num_threads=1)
    model = trainer.wrapper.get_internal_model()

    print(">>> Đang chấm điểm Mô hình...")

    train_auc = auc_score(model, train_data, item_features=safe_features, num_threads=1).mean()
    print(f"\n📊 CHỈ SỐ HUẤN LUYỆN (TRAIN AUC): {train_auc:.4f}")

    if test_data.nnz > 0:
        test_auc = auc_score(model, test_data, train_interactions=train_data, item_features=safe_features,
                             num_threads=1).mean()
        print(f"📊 CHỈ SỐ THỰC TẾ (TEST AUC): {test_auc:.4f}")

    print("\n💡 Ý nghĩa chỉ số AUC:")
    print(" - < 0.6: Model chưa học được gì (Đoán ngẫu nhiên)")
    print(" - 0.7 -> 0.8: Model học ở mức Khá (Bắt đầu cá nhân hóa)")
    print(" - > 0.85: Model học Rất Tốt!")
    print("=" * 50)


if __name__ == "__main__":
    evaluate()