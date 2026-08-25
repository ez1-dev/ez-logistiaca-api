"""ez-logistiaca-api — API FastAPI sobre o SQL Server do ERP Senior Sapiens.

Somente leitura: todo acesso ao banco é SELECT parametrizado (ver README).
"""

import os

import pyodbc
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query

from database import query

load_dotenv()

app = FastAPI(
    title="EZ Logística API",
    description="Consultas ao ERP Senior Sapiens (SQL Server) — somente leitura.",
    version="0.1.0",
)


@app.get("/")
def raiz():
    return {"api": "ez-logistiaca-api", "docs": "/docs", "health": "/health"}


@app.get("/health")
def health():
    """Vida da API — não toca o banco."""
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    """Prova a conexão com o banco: servidor, base e hora do SQL Server."""
    try:
        linha = query(
            "SELECT @@SERVERNAME AS servidor, DB_NAME() AS banco, GETDATE() AS hora_servidor"
        )[0]
    except pyodbc.Error as erro:
        raise HTTPException(status_code=503, detail=f"Banco indisponível: {erro}")
    return {"status": "ok", **linha}


@app.get("/pedidos")
def pedidos(limite: int = Query(10, ge=1, le=100, description="Quantidade de pedidos")):
    """Últimos pedidos de venda do ERP (capa — tabela e120ped)."""
    try:
        linhas = query(
            "SELECT TOP (?) codemp, codfil, numped, codcli, datemi, sitped "
            "FROM e120ped ORDER BY numped DESC",
            (limite,),
        )
    except pyodbc.Error as erro:
        raise HTTPException(status_code=503, detail=f"Banco indisponível: {erro}")
    return {"total": len(linhas), "pedidos": linhas}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("API_PORT", "8071")))
