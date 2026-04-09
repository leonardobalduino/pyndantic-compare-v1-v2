# Pydantic V2 — Exemplo

Demonstração de uso do **Pydantic 2.x** com FastAPI, incluindo benchmarks de validação de modelos. O V2 utiliza um core escrito em Rust, o que resulta em ganhos significativos de performance em relação ao V1.

## Dependências

| Pacote | Versão |
|---|---|
| pydantic | 2.12.5 |
| fastapi | 0.135.2 |
| uvicorn | 0.42.0 |
| httpx | 0.28.1 |

```bash
pip install -r requirements.txt
```

## Modelo

```python
class UserV2(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str = Field(..., pattern=r"^[a-z0-9]+$")
    email: str
    age: int | None = None

    @field_validator("username")
    @classmethod
    def name_must_be_lowercase(cls, v: str) -> str:
        return v.lower()
```

### Mudanças em relação ao Pydantic V1

| V1 | V2 |
|---|---|
| `class Config` | `model_config = ConfigDict(...)` |
| `orm_mode = True` | `from_attributes=True` |
| `@validator` | `@field_validator` + `@classmethod` |
| `Field(regex=...)` | `Field(pattern=...)` |
| `parse_obj()` | `model_validate()` |
| `.dict()` | `.model_dump()` |
| Core Python | Core Rust (pydantic-core) |

## API

A API FastAPI expõe dois endpoints:

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Health check |
| POST | `/users` | Cria um usuário |

**Exemplo de payload:**

```json
{
  "id": 1,
  "username": "user123",
  "email": "user@example.com",
  "age": 30
}
```

## Comandos

### Subir a API

```bash
make run
# uvicorn api:app --port 8001 --reload
```

### Benchmark de validação (Python)

```bash
make benchmark NUM_USERS=1000
```

### Benchmark da API (HTTP)

```bash
make benchmark-api NUM_REQUESTS=50 CONCURRENCY=5
```

> A API sobe na porta **8001** por padrão.
