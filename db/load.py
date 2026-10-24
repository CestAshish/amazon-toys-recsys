import io
import os
import time
from pathlib import Path

import pandas as pd
import psycopg

DATA = Path(os.getenv("DATA_DIR", "data/processed"))
URL = os.environ["DATABASE_URL"]
SCHEMA = Path(__file__).with_name("schema.sql")


def connect():
    for _ in range(30):  # the database may need a few seconds to accept connections
        try:
            return psycopg.connect(URL)
        except psycopg.OperationalError:
            time.sleep(2)
    raise RuntimeError("database not reachable")


def copy(conn, table, df, chunk=200_000):
    cols = ",".join(df.columns)
    with conn.cursor() as cur, cur.copy(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv)") as cp:
        for start in range(0, len(df), chunk):
            buf = io.StringIO()
            df.iloc[start:start + chunk].to_csv(buf, index=False, header=False)
            cp.write(buf.getvalue())


def main():
    conn = connect()
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('interactions')")
        if cur.fetchone()[0] is not None:
            cur.execute("SELECT count(*) FROM interactions")
            if cur.fetchone()[0] > 0:
                print("Tables already loaded, nothing to do.")
                return
        cur.execute(SCHEMA.read_text())
    conn.commit()

    items = pd.read_parquet(DATA / "items.parquet")[
        ["item_idx", "parent_asin", "title", "image_url", "category_l2", "store", "price"]]
    users = pd.read_parquet(DATA / "users.parquet")[["user_idx", "user_id"]]
    inter = pd.read_parquet(DATA / "interactions.parquet",
                            columns=["user_idx", "item_idx", "rating", "timestamp"])
    inter["ts"] = pd.to_datetime(inter.pop("timestamp"), unit="ms")

    copy(conn, "items", items)
    copy(conn, "users", users)
    copy(conn, "interactions", inter[["user_idx", "item_idx", "rating", "ts"]])
    with conn.cursor() as cur:
        cur.execute("CREATE INDEX interactions_user_idx ON interactions (user_idx)")
        cur.execute("SELECT count(*) FROM interactions")
        print("interactions loaded:", cur.fetchone()[0])
    conn.commit()


if __name__ == "__main__":
    main()
