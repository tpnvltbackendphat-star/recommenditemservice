# scripts/run_scheduler.py
import time
import traceback
import sys
import os
from datetime import datetime

sys.path.append(os.getcwd())
from scripts.run_pipeline import run as run_recommender_pipeline


def job():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🚀 BẮT ĐẦU CHẠY PIPELINE CÁ NHÂN HÓA...", flush=True)
    try:
        run_recommender_pipeline()
        print(
            f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ✅ PIPELINE CHẠY THÀNH CÔNG! Chờ 25 phút cho lần tiếp theo...",
            flush=True)
    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ❌ LỖI KHI CHẠY PIPELINE: {e}", flush=True)
        traceback.print_exc()
        print("=> Hệ thống sẽ thử lại ở chu kỳ tiếp theo.", flush=True)


if __name__ == "__main__":
    print("==========================================================", flush=True)
    print(" AI RECOMMENDER SCHEDULER KHỞI ĐỘNG (CHU KỲ: 30 PHÚT/LẦN) ", flush=True)
    print("==========================================================", flush=True)

    job()

    while True:
        time.sleep(1800)
        job()