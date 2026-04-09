from fastapi import FastAPI
from user import UserV2, benchmark_v2

app = FastAPI(title="Pydantic V2 API", description="API for Pydantic V2", version="2.0.0")


@app.get("/")
def root():
    return {"app": "Pydantic V2 API"}


@app.post("/users")
def create_user(user: UserV2):
    return {"user": user.dict()}

@app.get("/users")
def get_users(count: int = 1000):
    return benchmark_v2(count)
