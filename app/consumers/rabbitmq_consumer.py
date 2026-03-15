import pika
import json
import logging
from app.config import Config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RabbitMQConsumer:
    def __init__(self):
        self.connection = None
        self.channel = None
        self.queue_name = Config.RABBITMQ_QUEUE

    def get_amqp_url(self):
        return (f"amqps://{Config.RABBITMQ_USER}:{Config.RABBITMQ_PASS}"
                f"@{Config.RABBITMQ_HOST}/{Config.RABBITMQ_VHOST}")

    def connect(self):
        if not self.connection or self.connection.is_closed:
            try:
                url = self.get_amqp_url()
                params = pika.URLParameters(url)

                params.socket_timeout = 30
                params.heartbeat = 60

                self.connection = pika.BlockingConnection(params)
                self.channel = self.connection.channel()

                self.channel.basic_qos(prefetch_count=500)

                self.channel.queue_declare(queue=self.queue_name, durable=True)
                logger.info("Successfully connected to CloudAMQP via SSL")

            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ: {e}")
                raise e

    def process_messages(self, limit=50):
        self.connect()
        events = []
        for _ in range(limit):
            method_frame, header_frame, body = self.channel.basic_get(
                queue=self.queue_name,
                auto_ack=True
            )
            if method_frame:
                try:
                    payload = json.loads(body)

                    user_id = payload.get("user_id")
                    item_id = payload.get("product_id")
                    action = payload.get("action_type", "VIEW")

                    if user_id and item_id:
                        weight = Config.WEIGHT_VIEW
                        if action == "ADD_TO_CART":
                            weight = Config.WEIGHT_CART

                        events.append({
                            "user_id": user_id,
                            "item_id": item_id,
                            "rating": weight
                        })
                except Exception as e:
                    logger.warning(f"Error parsing message body: {body} | Error: {e}")
            else:
                break

        return events

    def close(self):
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("RabbitMQ connection closed")