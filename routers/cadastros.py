"""Cadastros de apoio à logística: transportadoras, clientes, produtos e depósitos."""

from fastapi import APIRouter, HTTPException, Query

from database import query
from sqlutil import like_contains, montar_where, paginar

router = APIRouter()

# ---------------- Transportadoras (e073tra) ----------------

_COLS_TRA = (
    "codtra, nomtra, apetra, tiptra, cgccpf, cidtra, sigufs, fontra, "
    "sittra, pesmax, volmax, vlrkmt, nrntrc, plavei, codvia"
)


@router.get("/transportadoras", tags=["transportadoras"], summary="Lista transportadoras")
def listar_transportadoras(
    q: str | None = Query(None, min_length=1, description="Busca em nome/apelido (contém)"),
    sittra: str | None = Query(None, description="Situação (valor cru do ERP)"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=200),
):
    condicoes: list[str] = []
    params: list = []
    if q is not None:
        condicoes.append("(nomtra LIKE ? OR apetra LIKE ?)")
        params += [like_contains(q), like_contains(q)]
    if sittra is not None:
        condicoes.append("sittra = ?")
        params.append(sittra)
    sql = (
        f"SELECT {_COLS_TRA}, COUNT(*) OVER() AS _total FROM e073tra"
        + montar_where(condicoes)
        + " ORDER BY nomtra, codtra"
    )
    return paginar(sql, params, pagina, tamanho)


@router.get("/transportadoras/{codtra}", tags=["transportadoras"], summary="Uma transportadora")
def obter_transportadora(codtra: int):
    linhas = query(f"SELECT {_COLS_TRA} FROM e073tra WHERE codtra = ?", (codtra,))
    if not linhas:
        raise HTTPException(status_code=404, detail="Transportadora não encontrada")
    return linhas[0]


# ---------------- Clientes (e085cli) ----------------

_COLS_CLI = "codcli, nomcli, apecli, tipcli, cgccpf, sitcli, cidcli, sigufs, clitra"


@router.get("/clientes", tags=["clientes"], summary="Lista clientes")
def listar_clientes(
    q: str | None = Query(None, min_length=1, description="Busca em nome/apelido (contém)"),
    sitcli: str | None = Query(None, description="Situação (valor cru do ERP)"),
    uf: str | None = Query(None, min_length=2, max_length=2, description="UF (sigufs)"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=200),
):
    condicoes: list[str] = []
    params: list = []
    if q is not None:
        condicoes.append("(nomcli LIKE ? OR apecli LIKE ?)")
        params += [like_contains(q), like_contains(q)]
    if sitcli is not None:
        condicoes.append("sitcli = ?")
        params.append(sitcli)
    if uf is not None:
        condicoes.append("sigufs = ?")
        params.append(uf.upper())
    sql = (
        f"SELECT {_COLS_CLI}, COUNT(*) OVER() AS _total FROM e085cli"
        + montar_where(condicoes)
        + " ORDER BY nomcli, codcli"
    )
    return paginar(sql, params, pagina, tamanho)


@router.get("/clientes/{codcli}", tags=["clientes"], summary="Um cliente, com endereço de entrega")
def obter_cliente(codcli: int):
    linhas = query(
        "SELECT c.codcli, c.nomcli, c.apecli, c.tipcli, c.cgccpf, c.sitcli, "
        "c.cidcli, c.sigufs, c.foncli, c.clitra, t.nomtra AS _nomtra_padrao, "
        "c.tement, c.endent, c.cident, c.estent, c.cepent "
        "FROM e085cli c "
        "LEFT JOIN e073tra t ON t.codtra = c.clitra "
        "WHERE c.codcli = ?",
        (codcli,),
    )
    if not linhas:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")
    cliente = linhas[0]
    cliente["endereco_entrega"] = {
        "tem_endereco": cliente.pop("tement"),
        "endereco": cliente.pop("endent"),
        "cidade": cliente.pop("cident"),
        "uf": cliente.pop("estent"),
        "cep": cliente.pop("cepent"),
    }
    cliente["transportadora_padrao"] = {
        "codtra": cliente.pop("clitra"),
        "nomtra": cliente.pop("_nomtra_padrao"),
    }
    return cliente


# ---------------- Produtos (e075pro) ----------------

_COLS_PRO = "codemp, codpro, despro, codfam, unimed, tippro, sitpro, pesbru, pesliq"


@router.get("/produtos", tags=["produtos"], summary="Lista produtos")
def listar_produtos(
    q: str | None = Query(None, min_length=1, description="Busca em descrição/código (contém)"),
    sitpro: str | None = Query(None, description="Situação (valor cru do ERP)"),
    codemp: int | None = Query(None, description="Empresa"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=200),
):
    condicoes: list[str] = []
    params: list = []
    if q is not None:
        condicoes.append("(despro LIKE ? OR codpro LIKE ?)")
        params += [like_contains(q), like_contains(q)]
    if sitpro is not None:
        condicoes.append("sitpro = ?")
        params.append(sitpro)
    if codemp is not None:
        condicoes.append("codemp = ?")
        params.append(codemp)
    sql = (
        f"SELECT {_COLS_PRO}, COUNT(*) OVER() AS _total FROM e075pro"
        + montar_where(condicoes)
        + " ORDER BY codemp, codpro"
    )
    return paginar(sql, params, pagina, tamanho)


@router.get("/produtos/{codemp}/{codpro}", tags=["produtos"], summary="Um produto")
def obter_produto(codemp: int, codpro: str):
    linhas = query(
        f"SELECT {_COLS_PRO} FROM e075pro WHERE codemp = ? AND codpro = ?",
        (codemp, codpro),
    )
    if not linhas:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return linhas[0]


# ---------------- Depósitos (e205dep) ----------------

_COLS_DEP = "codemp, coddep, desdep, abrdep, tipdep, codfil, sitdep, depven"


@router.get("/depositos", tags=["depositos"], summary="Lista depósitos")
def listar_depositos(
    codemp: int | None = Query(None, description="Empresa"),
    codfil: int | None = Query(None, description="Filial (mora no depósito, não no saldo)"),
    sitdep: str | None = Query(None, description="Situação (valor cru do ERP)"),
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(50, ge=1, le=200),
):
    condicoes: list[str] = []
    params: list = []
    if codemp is not None:
        condicoes.append("codemp = ?")
        params.append(codemp)
    if codfil is not None:
        condicoes.append("codfil = ?")
        params.append(codfil)
    if sitdep is not None:
        condicoes.append("sitdep = ?")
        params.append(sitdep)
    sql = (
        f"SELECT {_COLS_DEP}, COUNT(*) OVER() AS _total FROM e205dep"
        + montar_where(condicoes)
        + " ORDER BY codemp, coddep"
    )
    return paginar(sql, params, pagina, tamanho)


@router.get("/depositos/{codemp}/{coddep}", tags=["depositos"], summary="Um depósito")
def obter_deposito(codemp: int, coddep: str):
    linhas = query(
        f"SELECT {_COLS_DEP} FROM e205dep WHERE codemp = ? AND coddep = ?",
        (codemp, coddep),
    )
    if not linhas:
        raise HTTPException(status_code=404, detail="Depósito não encontrado")
    return linhas[0]
