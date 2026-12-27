from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.evaluation import router as evaluation_router
from app.api.restaurants import router as restaurants_router
from app.api.menu import router as menu_router
from app.api.cart import router as cart_router
from app.api.checkout import router as checkout_router
from app.api.orders import router as orders_router
from app.api.genie import router as genie_router

from app.agent.memory import create_checkpointer


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool, checkpointer = await create_checkpointer()

    app.state.checkpoint_pool = pool
    app.state.checkpointer = checkpointer

    yield

    await pool.close()


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://twiggy-genie-alpha-three-22.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(auth_router)
app.include_router(evaluation_router)
app.include_router(restaurants_router)
app.include_router(menu_router)
app.include_router(cart_router)
app.include_router(checkout_router)
app.include_router(orders_router)
app.include_router(genie_router)