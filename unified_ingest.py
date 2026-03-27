import json
import time
import uuid
import os
import redis
from pathlib import Path
from config import config

class UnifiedIngest:
    def __init__(self):
        self.redis_client = None
        self.use_redis = False
        
        # Try connecting to Redis
        try:
            self.redis_client = redis.from_url(config.redis_url, decode_responses=True)
            self.redis_client.ping()
            self.use_redis = True
            print("Connected to Redis for ingestion queue.")
        except Exception as e:
            print(f"Redis unavailable ({e}). Using file-based queue.")
            self.use_redis = False
            self.queue_dir = config.vault_path / "Inbox" / "queue"
            self.queue_dir.mkdir(parents=True, exist_ok=True)

    def push(self, data):
        """
        Push a dictionary of data to the queue.
        Required keys: type, content, source
        """
        item_id = str(uuid.uuid4())
        data['id'] = item_id
        data['timestamp'] = time.time()
        
        if self.use_redis:
            self.redis_client.rpush("task_queue", json.dumps(data))
        else:
            file_path = self.queue_dir / f"{item_id}.json"
            with open(file_path, "w") as f:
                json.dump(data, f)
        
        print(f"Ingested item {item_id} from {data.get('source', 'unknown')}")
        return item_id

    def pop(self):
        """
        Pop an item from the queue. Returns None if empty.
        """
        if self.use_redis:
            item = self.redis_client.lpop("task_queue")
            if item:
                return json.loads(item)
            return None
        else:
            # File-based FIFO
            files = sorted(list(self.queue_dir.glob("*.json")), key=lambda f: f.stat().st_mtime)
            if not files:
                return None
            
            first_file = files[0]
            try:
                with open(first_file, "r") as f:
                    data = json.load(f)
                first_file.unlink() # Delete after reading
                return data
            except Exception as e:
                print(f"Error reading queue file {first_file}: {e}")
                return None

ingestor = UnifiedIngest()
