"""Construção segura de SQL dinâmico: LIKE escapado, WHERE por lista e paginação OFFSET/FETCH."""

from typing import Any

from database import query


def like_contains(termo: str) -> str:
    """Escapa curingas do LIKE (sintaxe T-SQL de colchetes; '[' primeiro) e envolve com %...%."""
    escapado = termo.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]")
    return f"%{escapado}%"


def montar_where(condicoes: list[str]) -> str:
    """' WHERE c1 AND c2 ...' ou '' — os fragmentos devem ser literais do código-fonte."""
    return (" WHERE " + " AND ".join(condicoes)) if condicoes else ""


def paginar(sql_base: str, params: list[Any], pagina: int, tamanho: int) -> dict:
    """Executa a listagem e monta o envelope padrão {pagina, tamanho, total, itens}.

    sql_base deve conter COUNT(*) OVER() AS _total no SELECT e terminar no ORDER BY
    determinístico (OFFSET pode repetir/pular linhas entre páginas sem ele).
    """
    offset = (pagina - 1) * tamanho
    linhas = query(
        sql_base + " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        (*params, offset, tamanho),
    )
    total = int(linhas[0]["_total"]) if linhas else 0
    for linha in linhas:
        linha.pop("_total", None)
    return {"pagina": pagina, "tamanho": tamanho, "total": total, "itens": linhas}
