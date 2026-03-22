import pandas as pd
from sqlalchemy import create_engine
from pymongo import MongoClient
import redis
import pickle
from app.config import Config


class DataLoader:
    def __init__(self):
        self.pg_engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
        self.mongo_client = MongoClient(Config.MONGO_URI)
        self.mongo_db = self.mongo_client[Config.MONGO_DB_NAME]

        self.redis_client = redis.Redis(
            host=Config.REDIS_HOST,
            port=Config.REDIS_PORT,
            password=Config.REDIS_PASS,
        )

    def load_data(self, use_cache=True, cache_ttl=3600):
        cache_key = Config.REDIS_CACHE_DF

        if use_cache:
            cached_data = self.redis_client.get(cache_key)
            if cached_data:
                print(">>> Vui quá! Load dữ liệu siêu nhanh từ Redis Cache...")
                return pickle.loads(cached_data)

        print(">>> Truy vấn Interactions từ Postgres...")
        interactions_query = f"""
        SELECT user_id, product_id as item_id, {Config.WEIGHT_CART} as rating 
        FROM cart_events 
        WHERE user_id IS NOT NULL AND product_id IS NOT NULL
        UNION ALL
        SELECT user_id, product_id as item_id, {Config.WEIGHT_VIEW} as rating 
        FROM product_views
        WHERE user_id IS NOT NULL AND product_id IS NOT NULL
        """
        interactions_df = pd.read_sql(interactions_query, self.pg_engine)
        interactions_df['item_id'] = interactions_df['item_id'].astype(str)

        print(">>> Truy vấn Product Metadata từ MongoDB...")
        products_collection = self.mongo_db['products']
        projection = {"_id": 0, "brand1": 1, "catId": 1, "catName": 1, "subCat": 1, "brand": 1, "name": 1}

        products_list = list(products_collection.find({}, projection))
        if not products_list:
            raise Exception("Không tìm thấy sản phẩm nào trong MongoDB!")

        product_meta_df = pd.DataFrame(products_list)

        product_meta_df.rename(columns={'brand1': 'item_id'}, inplace=True)
        product_meta_df['item_id'] = product_meta_df['item_id'].astype(str)

        print(">>> Lưu kết quả query vào Redis Cache...")
        data_to_cache = (interactions_df, product_meta_df)
        self.redis_client.setex(cache_key, cache_ttl, pickle.dumps(data_to_cache))

        return interactions_df, product_meta_df