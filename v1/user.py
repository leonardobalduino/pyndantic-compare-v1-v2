import time
from pydantic import BaseModel, validator, Field

class UserV1(BaseModel):
    id: int
    username: str = Field(..., regex=r"^[a-z0-9]+$", example="user123")
    email: str = Field(..., example="test@email.com")
    age: int | None # Novo campo opcional

    @validator("username")
    def name_must_be_lowercase(cls, v):
        return v.lower()

    class Config:
        orm_mode = True # Configuração via classe interna


def number_of_users() -> int:  
    import argparse

    parser = argparse.ArgumentParser(description="Script para teste de carga no endpoint de conversão DOCX para PDF")
    parser.add_argument("-n", "--num-users", type=int, default=10, help="Número de usuários (padrão: 10)")
    args = parser.parse_args()
    return args.num_users

def create_users(count: int = 1000) -> list[dict]:
    return [
        {
            "id": i, 
            "username": f"user{i}", 
            "email": f"TEST{i}@ex.com",
        } for i in range(count)
    ]

def benchmark_v1(count: int | None = None) -> dict:
    # Dados de teste
    count = count or number_of_users()
    raw_data = create_users(count)

    # No V1: parse_obj e dict()
    result = {
        "initial_message": "Benchmark V1...",
        "process_message": f"Processando '{count}' registros...",
        "total_time": None,
    }
    print(result["initial_message"])
    print(result["process_message"])
    start = time.perf_counter()
    models = [UserV1.parse_obj(d) for d in raw_data]
    _ = [m.dict() for m in models]    
    result["total_time"] = round(time.perf_counter() - start, 4)
    print(result["total_time"])
    return result
    


if __name__ == "__main__":
    benchmark_v1()

# make benchmark NUM_USERS=1
