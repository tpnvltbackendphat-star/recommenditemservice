# scripts/generate_mock_data.py
import sys
import os
import uuid
import random
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text

sys.path.append(os.getcwd())
from app.config import Config

# 1. Giữ nguyên 3 nhóm User
USERS_TIEU_DUNG = ['68ce6105adc40ab228a4a849', '27006628', '740f31f9', '6bbf1daa', 'd4ef413d', '92da5dd4', '817e7b64',
                   'af57894e']
USERS_DAU_NHOT = ['4a9fa0ba', 'f82fe8f8', 'b30345ae', '2bea78d7', 'f645b8c8']
USERS_PHU_TUNG = ['e6daf3ff', '15c38fc2', '385b8de0', '67788efa', '6c762eed', 'c80e8659', '83c02cbf']

# 2. CẬP NHẬT MÃ SẢN PHẨM THEO Ý SẾP (10 Sản phẩm chiến lược)
PROD_TIEU_DUNG = [
    '64762492',  # OMO Bột Giặt Đỏ 100g
    '64762493',  # OMO Bột Giặt Đỏ 350g
    '69786146',  # P/S Ngừa Sâu Răng 100g
    '68827856',  # P/S Trà Xanh 230g
    '62769848',  # POND'S Kem Dưỡng
    '68875672'  # Hazeline Sữa rửa mặt
]

PROD_DAU_NHOT = [
    'MT08',  # Nhớt MOTUL MOTO 4T 20W50 0.8L
    'SE.N31.4'  # Nhớt Shell Helix ULTRA 5W30 SP 4L
]

PROD_PHU_TUNG = [
    'KD.V06.2',  # Vỏ KENDA 2.75-17
    'LV.NI02'  # Niềng Sau UNION HI
]


def get_product_preference(user_id):
    """Trộn dữ liệu: 85% mua đồ đúng sở thích (Đồ sếp chỉ định), 15% mua linh tinh"""
    if user_id in USERS_TIEU_DUNG:
        return random.choice(PROD_TIEU_DUNG) if random.random() < 0.85 else random.choice(PROD_DAU_NHOT + PROD_PHU_TUNG)
    elif user_id in USERS_DAU_NHOT:
        return random.choice(PROD_DAU_NHOT) if random.random() < 0.85 else random.choice(PROD_TIEU_DUNG + PROD_PHU_TUNG)
    else:
        return random.choice(PROD_PHU_TUNG) if random.random() < 0.85 else random.choice(PROD_TIEU_DUNG + PROD_DAU_NHOT)


def generate():
    print(">>> Đang XÓA dữ liệu fake cũ và TẠO dữ liệu MỚI (Ưu tiên sản phẩm sếp chỉ định)...")

    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)

    # [LƯU Ý] XÓA DỮ LIỆU FAKE CŨ (Dựa vào category='MOCK_DATA' để không xóa nhầm đồ thật)
    with engine.connect() as conn:
        # ---- SỬA 3 DÒNG NÀY ----
        conn.execute(text("DELETE FROM product_views WHERE category = 'MOCK_DATA'"))
        conn.execute(text("DELETE FROM cart_events WHERE action_type = 'MOCK_CART'"))
        conn.commit()
        # ------------------------
        print("Đã xóa sạch dữ liệu Fake cũ.")

    all_users = USERS_TIEU_DUNG + USERS_DAU_NHOT + USERS_PHU_TUNG
    views = []
    carts = []
    now = datetime.now()

    # Tạo 1200 lượt xem (Tập trung mạnh vào 10 món này)
    for _ in range(1200):
        uid = random.choice(all_users)
        pid = get_product_preference(uid)
        views.append({
            "event_id": str(uuid.uuid4()),
            "user_id": uid,
            "product_id": pid,
            "product_name": f"Tên SP {pid}",
            "product_price": 50000,
            "category": "MOCK_DATA",
            "view_duration": random.randint(10, 120),
            "viewed_at": now - timedelta(minutes=random.randint(1, 10000)),
            "device_type": "MOBILE"
        })

    # Tạo 300 lượt thêm giỏ hàng (Điểm 5.0 - rất mạnh)
    for _ in range(300):
        uid = random.choice(all_users)
        pid = get_product_preference(uid)
        carts.append({
            "event_id": str(uuid.uuid4()),
            "user_id": uid,
            "product_id": pid,
            "quantity": random.randint(1, 2),
            "price": 50000,
            "action_type": "MOCK_CART",  # Đánh dấu là fake để dễ quản lý
            "event_timestamp": now - timedelta(minutes=random.randint(1, 10000))
        })

    print(">>> Đang bơm dữ liệu VIP của sếp vào Postgres...")
    pd.DataFrame(views).to_sql('product_views', engine, if_exists='append', index=False)
    pd.DataFrame(carts).to_sql('cart_events', engine, if_exists='append', index=False)

    print("✅ HOÀN TẤT! 10 sản phẩm sếp chọn đã sẵn sàng để leo Top!")


if __name__ == "__main__":
    generate()