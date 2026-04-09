# Pydantic V1 — Exemplo

Demonstração de uso do **Pydantic 1.x** com FastAPI, incluindo benchmarks de validação de modelos.

## Dependências

| Pacote | Versão |
|---|---|
| pydantic | 1.10.26 |
| fastapi | 0.109.0 |
| uvicorn | 0.42.0 |
| httpx | 0.28.1 |

```bash
pip install -r requirements.txt
```

## Modelo

```python
class UserV1(BaseModel):
    id: int
    username: str = Field(..., regex=r"^[a-z0-9]+$")
    email: str
    age: int | None

    @validator("username")
    def name_must_be_lowercase(cls, v):
        return v.lower()

    class Config:
        orm_mode = True
```

### Características do Pydantic V1

- Configuração via classe interna `Config`
- Validadores com `@validator`
- `Field(regex=...)` para validação de padrão
- Parsing com `parse_obj()`
- Serialização com `.dict()`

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
# uvicorn api:app --port 8000 --reload
```

### Benchmark de validação (Python)

```bash
make benchmark NUM_USERS=1000
```

### Benchmark da API (HTTP)

```bash
make benchmark-api NUM_REQUESTS=50 CONCURRENCY=5
```

> A API sobe na porta **8000** por padrão.
