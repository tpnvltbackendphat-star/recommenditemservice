# app/consumers/click_consumer.py
from app.config import Config
import pandas as pd
import json
import time

try:
    from kafka import KafkaConsumer
except Exception:
    KafkaConsumer = None

class ClickConsumer:
    """
    Provides a unified interface:
    - mock mode: simulate mini-batches from movielens/train or from a test file
    - kafka mode: real kafka consumer (requires kafka-python and running broker)
    """
    def __init__(self, mode=None, batch_size=None, test_pairs=None):
        self.mode = mode or Config.KAFKA_MODE
        self.batch_size = batch_size or Config.INCREMENTAL_BATCH_SIZE
        self.test_pairs = test_pairs

        if self.mode == "kafka":
            if KafkaConsumer is None:
                raise RuntimeError("kafka-python not installed")
            self.consumer = KafkaConsumer(
                Config.KAFKA_TOPIC,
                bootstrap_servers=Config.KAFKA_BROKER,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset="earliest",
                enable_auto_commit=True,
                group_id="recommender-group"
            )
        else:
            # mock: if test_pairs provided, use it once; otherwise we will generate nothing
            self._buffer = []
            if self.test_pairs:
                self._buffer = list(self.test_pairs)

    def poll(self, timeout=5):
        """
        Returns a list of event dicts up to batch_size.
        """
        if self.mode == "kafka":
            events = []
            start = time.time()
            for message in self.consumer:
                events.append(message.value)
                if len(events) >= self.batch_size:
                    break
                if time.time() - start > timeout:
                    break
            return events
        else:
            # mock: pop up to batch_size events from buffer
            if not self._buffer:
                return []
            batch = self._buffer[:self.batch_size]
            self._buffer = self._buffer[self.batch_size:]
            return batch
