# ez-logistiaca-api

API em Python (FastAPI) conectada ao SQL Server do ERP Senior Sapiens
(`172.16.137.100`, base `sapiens`, via VPN).

## Preparar o ambiente (uma vez)

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env   # e preencha a senha real
```

Requisitos da máquina: Python 3.13+ (launcher `py`) e o
**ODBC Driver 17 for SQL Server** instalado.

## Rodar

```powershell
.\.venv\Scripts\python main.py
```

Sobe em `http://localhost:8071` (porta no `.env`; 8070 é a app_unico).
Documentação interativa: `http://localhost:8071/docs`.

## Endpoints

| Rota | O que faz |
|---|---|
| `GET /health` | Vida da API (não toca o banco) |
| `GET /health/db` | Testa a conexão: servidor, base e hora do SQL Server |
| `GET /pedidos?limite=10` | Últimos pedidos do ERP (`e120ped`), só leitura |

## Convenções

- **Somente leitura** no banco: os endpoints executam apenas `SELECT`
  parametrizado. Escrita no ERP é feita via web services SOAP/SID
  (fora desta API), nunca por SQL direto — triggers do Sapiens são o
  motor contábil/replicação.
- A conexão re-tenta com backoff em erros transientes (`08xxx`/`HYTxx`)
  porque o link VPN oscila — mesmos parâmetros da app_unico
  (`DB_CONNECT_TIMEOUT/RETRIES/BACKOFF` no `.env`).
- `.env` contém segredos e **não** é versionado (`.gitignore`).
