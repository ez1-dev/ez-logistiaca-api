"""Rotas de infraestrutura — registradas fora do /api (nunca terão auth)."""

from fastapi import APIRouter, Request

from database import query

router = APIRouter(tags=["infra"])


@router.get("/", summary="Cartão de visita da API")
def raiz(request: Request):
    return {
        "api": request.app.title,
        "versao": request.app.version,
        "docs": "/docs",
        "dominios": [
            "/api/pedidos",
            "/api/transportadoras",
            "/api/clientes",
            "/api/produtos",
            "/api/depositos",
        ],
    }


@router.get("/health", summary="Vida da API (não toca o banco)")
def health():
    return {"status": "ok"}


@router.get("/health/db", summary="Prova a conexão com o SQL Server")
def health_db():
    linha = query(
        "SELECT @@SERVERNAME AS servidor, DB_NAME() AS banco, GETDATE() AS hora_servidor"
    )[0]
    return {"status": "ok", **linha}
