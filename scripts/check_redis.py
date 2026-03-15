import sys
import os
import json
import redis

sys.path.append(os.getcwd())
from app.config import Config


def view_redis_data():
    print("\n" + "=" * 70)
    print(" KẾT QUẢ GỢI Ý ĐÃ ĐƯỢC HUẤN LUYỆN VÀ LƯU TRÊN REDIS ")
    print("=" * 70)

    r = redis.Redis(
        host=Config.REDIS_HOST,
        port=Config.REDIS_PORT,
        password=Config.REDIS_PASS,
        decode_responses=True
    )

    user_keys = r.keys(f"{Config.REDIS_KEY_RECOMMEND}*")

    if not user_keys:
        print("❌ Không tìm thấy dữ liệu gợi ý nào!")
        return

    print(f"✅ Hệ thống đã tạo gợi ý cho {len(user_keys)} Users.\n")

    for key in user_keys:
        user_id = key.replace(Config.REDIS_KEY_RECOMMEND, "")
        print(f"👤 User ID: {user_id}")

        product_ids_json = r.get(key)
        if product_ids_json:
            product_ids = json.loads(product_ids_json)
            print(f"   🛒 Top {len(product_ids)} Sản phẩm dành riêng cho User này:")

            for i, pid in enumerate(product_ids, 1):
                prod_key = f"{Config.REDIS_KEY_PRODUCT}{pid}"
                prod_info_json = r.get(prod_key)

                if prod_info_json:
                    info = json.loads(prod_info_json)
                    name = info.get('name', 'Chưa cập nhật tên')
                    cat = info.get('category', '')
                    brand = info.get('brand', '')

                    tags = f"[{cat}]" if cat else ""
                    tags += f" [{brand}]" if brand else ""

                    print(f"      {i}. {name} {tags} (ID: {pid})")
                else:
                    print(f"      {i}. [Sản phẩm ID: {pid}]")
        print("-" * 70)

if __name__ == "__main__":
    view_redis_data()