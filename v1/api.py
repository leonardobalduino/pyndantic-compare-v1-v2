from fastapi import FastAPI
from user import UserV1, benchmark_v1

app = FastAPI(title="Pydantic V1 API", description="API for Pydantic V1", version="1.0.0")


@app.get("/")
def root():
    return {"I am": "Pydantic V1 API"}


@app.post("/users")
def create_user(user: UserV1):
    return {"user": user.dict()}

@app.get("/users")
def get_users(count: int = 1000):
    return benchmark_v1(count)