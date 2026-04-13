from fastapi import FastAPI
from redis import Redis
import os, time, uuid

app = FastAPI()
redis = Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    decode_responses=True
)

@app.get("/health")
def health():
    return {"status": "ok", "timestamp": time.time()}

@app.post("/work")
def enqueue_job():
    job_id = f"job:{uuid.uuid4()}"
    redis.rpush("jobs", job_id)
    return {"job_id": job_id, "status": "queued"}

@app.get("/error")
def trigger_error():
    raise RuntimeError("Simulated error — used for incident drills")
