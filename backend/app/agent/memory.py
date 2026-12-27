from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.agent.config import CHECKPOINT_DATABASE_URL


async def create_checkpointer():
    pool = AsyncConnectionPool(
        conninfo=CHECKPOINT_DATABASE_URL,
        max_size=10,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
        },
        open=False,
    )

    await pool.open()

    checkpointer = AsyncPostgresSaver(pool)

    await checkpointer.setup()

    return pool, checkpointer