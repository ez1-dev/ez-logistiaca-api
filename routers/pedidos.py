"""Pedidos de venda — capa e120ped + itens e120ipd, somente leitura."""

from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from database import query
from sqlutil import montar_where, paginar

router = APIRouter(prefix="/pedidos", tags=["pedidos"])

_COLUNAS_CAPA = (
    "p.codemp, p.codfil, p.numped, p.datemi, p.datprv, p.codcli, c.nomcli, "
    "p.sitped, p.codtra, t.nomtra, p.codvia, p.plavei, p.ciffob, "
    "p.vlrfre, p.vlrliq, p.pedcli, p.codrep, p.codcpg"
)
# codtra é nullable — LEFT JOIN para não sumir pedido sem transportadora.
_FROM_CAPA = (
    " FROM e120ped p"
    " LEFT JOIN e085cli c ON c.codcli = p.codcli"
    " LEFT JOIN e073tra t ON t.codtra = p.codtra"
)


@router.get("", summary="Lista pedidos (capa) com filtros e paginação")
def listar_pedidos(
    data_de: date | None = Query(None, description="Emissão a partir de (datemi >=)"),
    data_ate: date | None = Query(None, description="Emissão até este dia, inclusivo"),
    codcli: int | None = Query(None, description="Código do cliente"),
    sitped: int | None = Query(None, description="Situação do pedido (valor cru do ERP)"),
    codemp: int | None = Query(None, description="Empresa"),
    codfil: int | None = Query(None, description="Filial"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=200),
):
    condicoes: list[str] = []
    params: list = []
    if data_de is not None:
        condicoes.append("p.datemi >= ?")
        params.append(data_de)
    if data_ate is not None:
        condicoes.append("p.datemi < ?")
        params.append(data_ate + timedelta(days=1))
    if codcli is not None:
        condicoes.append("p.codcli = ?")
        params.append(codcli)
    if sitped is not None:
        condicoes.append("p.sitped = ?")
        params.append(sitped)
    if codemp is not None:
        condicoes.append("p.codemp = ?")
        params.append(codemp)
    if codfil is not None:
        condicoes.append("p.codfil = ?")
        params.append(codfil)
    sql = (
        f"SELECT {_COLUNAS_CAPA}, COUNT(*) OVER() AS _total"
        + _FROM_CAPA
        + montar_where(condicoes)
        + " ORDER BY p.numped DESC, p.codemp, p.codfil"
    )
    return paginar(sql, params, pagina, tamanho)


@router.get("/{codemp}/{codfil}/{numped}", summary="Capa de um pedido")
def obter_pedido(codemp: int, codfil: int, numped: int):
    linhas = query(
        f"SELECT {_COLUNAS_CAPA}, p.obsped"
        + _FROM_CAPA
        + " WHERE p.codemp = ? AND p.codfil = ? AND p.numped = ?",
        (codemp, codfil, numped),
    )
    if not linhas:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return linhas[0]


@router.get("/{codemp}/{codfil}/{numped}/itens", summary="Itens de um pedido")
def listar_itens(codemp: int, codfil: int, numped: int):
    # Distingue pedido inexistente (404) de pedido sem itens (200 com lista vazia).
    capa = query(
        "SELECT 1 AS existe FROM e120ped WHERE codemp = ? AND codfil = ? AND numped = ?",
        (codemp, codfil, numped),
    )
    if not capa:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    itens = query(
        "SELECT i.seqipd, i.codpro, i.codder, pr.despro, i.coddep, i.unimed, "
        "i.qtdped, i.qtdfat, i.qtdcan, i.qtdabe, i.qtdaen, i.qtdres, "
        "i.preuni, i.vlrbru, i.vlrdsc, i.vlrtot, i.sitipd, i.itecan, "
        "i.datent, i.usu_numsep "
        "FROM e120ipd i "
        "LEFT JOIN e075pro pr ON pr.codemp = i.codemp AND pr.codpro = i.codpro "
        "WHERE i.codemp = ? AND i.codfil = ? AND i.numped = ? "
        "ORDER BY i.seqipd",
        (codemp, codfil, numped),
    )
    return {"codemp": codemp, "codfil": codfil, "numped": numped, "itens": itens}
