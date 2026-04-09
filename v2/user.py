import time
from pydantic import BaseModel, field_validator, Field, ConfigDict

class UserV2(BaseModel):
    model_config = ConfigDict(from_attributes=True) # Configuração via objeto
    
    id: int
    username: str = Field(..., pattern=r"^[a-z0-9]+$", examples=["user123"]) # 'regex' virou 'pattern'
    email: str = Field(..., examples=["test@email.com"])
    age: int | None = None # Novo campo opcional

    @field_validator("username")
    @classmethod # Obrigatório ser classmethod no V2
    def name_must_be_lowercase(cls, v: str) -> str:
        return v.lower()
    

def number_of_users() -> int:  
    import argparse

    parser = argparse.ArgumentParser(description="Script para teste de carga no endpoint de conversão DOCX para PDF")
    parser.add_argument("-n", "--num-users", type=int, default=10, help="Número de usuários (padrão: 10)")
    args = parser.parse_args()
    return args.num_users

def create_users(count=1000):    
    return [
        {
            "id": i, 
            "username": f"user{i}", 
            "email": f"TEST{i}@ex.com",
        } for i in range(count)
    ]

def benchmark_v2(count: int | None = None) -> dict:
    # Dados de teste
    count = count or number_of_users()
    raw_data = create_users(count)

    # No V2: parse_obj e dict()
    result = {
        "initial_message": "Benchmark V2...",
        "process_message": f"Processando '{count}' registros...",
        "total_time": None,
    }
    print(result["initial_message"])
    print(result["process_message"])
    start = time.perf_counter()
    models = [UserV2.parse_obj(d) for d in raw_data]
    _ = [m.dict() for m in models]    
    result["total_time"] = round(time.perf_counter() - start, 4)
    print(result["total_time"])
    return result


if __name__ == "__main__":
    benchmark_v2()

# make benchmark NUM_USERS=1
