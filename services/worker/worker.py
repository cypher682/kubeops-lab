import os, time, logging
import redis
import psycopg2

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("worker")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
PG_HOST = os.getenv("PG_HOST", "postgres")
PG_PORT = int(os.getenv("PG_PORT", 5432))
PG_DB = os.getenv("PG_DB", "kubeops")
PG_USER = os.getenv("PG_USER", "kubeops")
PG_PASS = os.getenv("PG_PASS", "kubeops123")

def get_pg():
    return psycopg2.connect(
        host=PG_HOST, port=PG_PORT,
        dbname=PG_DB, user=PG_USER, password=PG_PASS
    )

def init_db(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id SERIAL PRIMARY KEY,
                job_id TEXT NOT NULL,
                status TEXT NOT NULL,
                processed_at TIMESTAMP DEFAULT NOW()
            )
        """)
        conn.commit()
    log.info("DB initialized")

def process_job(job_id, conn):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO jobs (job_id, status) VALUES (%s, %s)",
            (job_id, "completed")
        )
        conn.commit()
    log.info(f"Processed {job_id}")

def main():
    log.info("Worker starting...")
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

    # Wait for Postgres to be ready
    conn = None
    for attempt in range(10):
        try:
            conn = get_pg()
            init_db(conn)
            break
        except Exception as e:
            log.warning(f"Postgres not ready ({attempt+1}/10): {e}")
            time.sleep(3)

    if not conn:
        log.error("Could not connect to Postgres. Exiting.")
        return

    log.info("Worker ready. Listening for jobs...")
    while True:
        try:
            open("/tmp/alive", "w").close()
            job = r.blpop("jobs", timeout=5)
            if job:
                _, job_id = job
                process_job(job_id, conn)
        except Exception as e:
            log.error(f"Error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()
