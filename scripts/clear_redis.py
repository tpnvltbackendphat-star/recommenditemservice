# scripts/clear_redis.py
import sys
import os
import redis

sys.path.append(os.getcwd())
from app.config import Config


def flush_all_redis():
    print(">>> Đang kết nối tới Redis...")
    r_client = redis.Redis(
        host=Config.REDIS_HOST,
        port=Config.REDIS_PORT,
        password=Config.REDIS_PASS,
        decode_responses=True
    )

    # 1. Tìm tất cả các key gợi ý cũ
    recommend_keys = r_client.keys(f"{Config.REDIS_KEY_RECOMMEND}*")
    similar_keys = r_client.keys("item:similar:*")
    cache_keys = r_client.keys(Config.REDIS_CACHE_DF)

    all_keys_to_delete = recommend_keys + similar_keys + cache_keys

    if not all_keys_to_delete:
        print("✅ Redis đã sạch sẽ, không có key cũ nào bị kẹt.")
        return

    # 2. Xóa sổ toàn bộ
    print(f">>> Đang XÓA {len(all_keys_to_delete)} keys cũ rích khỏi Redis...")
    r_client.delete(*all_keys_to_delete)
    print("✅ Đã dọn dẹp xong! Redis hiện tại hoàn toàn trống rỗng.")


if __name__ == "__main__":
    flush_all_redis()