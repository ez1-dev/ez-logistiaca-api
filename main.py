"""ez-logistiaca-api — API FastAPI somente-leitura sobre o SQL Server do ERP Senior Sapiens.

Todo acesso ao banco é SELECT parametrizado (ver README); escrita no ERP é via SOAP/SID,
fora desta API.
"""

import logging
import os

import pyodbc
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from routers import api_router, health

load_dotenv()

logger = logging.getLogger("uvicorn.error")

app = FastAPI(
    title="EZ Logística API",
    description="Consultas ao ERP Senior Sapiens (SQL Server) — somente leitura.",
    version="0.2.0",
)


@app.exception_handler(pyodbc.Error)
async def erro_de_banco(request: Request, exc: pyodbc.Error):
    # Mensagem genérica para o cliente; a causa real (que pode expor a connection
    # string) fica só no log do servidor.
    logger.error("Erro de banco em %s", request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "Banco do ERP indisponível no momento (VPN/SQL Server). Tente novamente."},
    )


app.include_router(health.router)
app.include_router(api_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("API_PORT", "8071")))
