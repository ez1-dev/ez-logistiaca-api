"""Agregador das rotas de negócio sob /api — e ponto único para plugar auth no futuro."""

from fastapi import APIRouter

from . import cadastros, pedidos

# Auth futura: acrescentar a dependency aqui (ex.: Depends(exigir_api_key)) protege todo o
# /api de uma vez; /health* fica fora de propósito (probes não devem exigir auth).
API_DEPENDENCIES: list = []

api_router = APIRouter(prefix="/api", dependencies=API_DEPENDENCIES)
api_router.include_router(pedidos.router)
api_router.include_router(cadastros.router)
