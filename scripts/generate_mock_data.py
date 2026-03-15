# scripts/generate_mock_data.py
import sys
import os
import uuid
import random
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import create_engine

sys.path.append(os.getcwd())
from app.config import Config

# 1. Định nghĩa các nhóm User
USERS_TIEU_DUNG = ['68ce6105adc40ab228a4a849', '27006628', '740f31f9', '6bbf1daa', 'd4ef413d', '92da5dd4', '817e7b64',
                   'af57894e']
USERS_DAU_NHOT = ['4a9fa0ba', 'f82fe8f8', 'b30345ae', '2bea78d7', 'f645b8c8']
USERS_PHU_TUNG = ['e6daf3ff', '15c38fc2', '385b8de0', '67788efa', '6c762eed', 'c80e8659', '83c02cbf']

# 2. Định nghĩa các nhóm Sản phẩm (Mã SKU)
PROD_TIEU_DUNG = ['64330150', '64330148', '64330126', '64354187', '64308738', '62712873']
PROD_DAU_NHOT = ['CT.N01', 'MK.K07', 'CT.N96', 'SE.N02', 'CT.N02.2', 'CT.N08', 'THS.N01', 'M31001', 'MT08', 'YA.Y04']
PROD_PHU_TUNG = ['KD.R14', 'LV.NI02', 'CS.R01', 'YK.R14', 'KD.V22', 'THS.C05']


def get_product_preference(user_id):
    """Trộn dữ liệu: 80% mua đồ đúng sở thích, 20% mua linh tinh"""
    if user_id in USERS_TIEU_DUNG:
        return random.choice(PROD_TIEU_DUNG) if random.random() < 0.8 else random.choice(PROD_DAU_NHOT + PROD_PHU_TUNG)
    elif user_id in USERS_DAU_NHOT:
        return random.choice(PROD_DAU_NHOT) if random.random() < 0.8 else random.choice(PROD_TIEU_DUNG + PROD_PHU_TUNG)
    else:
        return random.choice(PROD_PHU_TUNG) if random.random() < 0.8 else random.choice(PROD_TIEU_DUNG + PROD_DAU_NHOT)


def generate():
    print(">>> Đang tạo 1000 dữ liệu giả lập có chủ đích (Personalization)...")
    all_users = USERS_TIEU_DUNG + USERS_DAU_NHOT + USERS_PHU_TUNG

    views = []
    carts = []

    now = datetime.now()

    # Tạo 800 lượt xem (Product Views)
    for _ in range(800):
        uid = random.choice(all_users)
        pid = get_product_preference(uid)
        views.append({
            "event_id": str(uuid.uuid4()),
            "user_id": uid,
            "product_id": pid,
            "product_name": f"Tên SP {pid}",
            "product_price": random.randint(10, 500) * 1000,
            "category": "MOCK_DATA",
            "view_duration": random.randint(5, 120),
            "viewed_at": now - timedelta(minutes=random.randint(1, 10000)),
            "device_type": random.choice(["MOBILE", "DESKTOP"])
        })

    # Tạo 200 lượt thêm vào giỏ (Cart Events)
    for _ in range(200):
        uid = random.choice(all_users)
        pid = get_product_preference(uid)
        carts.append({
            "event_id": str(uuid.uuid4()),
            "user_id": uid,
            "product_id": pid,
            "quantity": random.randint(1, 3),
            "price": random.randint(10, 500) * 1000,
            "action_type": "ADD_TO_CART",
            "event_timestamp": now - timedelta(minutes=random.randint(1, 10000))
        })

    # Đẩy lên PostgreSQL
    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)

    print(">>> Đang Insert vào bảng product_views...")
    pd.DataFrame(views).to_sql('product_views', engine, if_exists='append', index=False)

    print(">>> Đang Insert vào bảng cart_events...")
    pd.DataFrame(carts).to_sql('cart_events', engine, if_exists='append', index=False)

    print("✅ HOÀN TẤT! Đã bơm thành công 1000 dòng dữ liệu vào Database.")


if __name__ == "__main__":
    generate()