"""Conexão com o SQL Server do ERP Senior Sapiens (pyodbc + .env).

Uso:
    from database import query
    linhas = query("SELECT TOP (?) codemp, numped FROM e120ped ORDER BY numped DESC", (10,))
"""

import os
import time

import pyodbc
from dotenv import load_dotenv

load_dotenv()

# Códigos SQLSTATE transientes (queda de link/VPN, timeout de login):
# re-tentar vale a pena; qualquer outro erro (senha, SQL inválido) estoura direto.
_SQLSTATES_TRANSIENTES = ("08001", "08S01", "08004", "HYT00", "HYT01")

_TIMEOUT = int(os.getenv("DB_CONNECT_TIMEOUT", "15"))
_RETRIES = int(os.getenv("DB_CONNECT_RETRIES", "3"))
_BACKOFF = float(os.getenv("DB_CONNECT_BACKOFF", "2"))


def _connection_string() -> str:
    driver = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("SQL_SERVER", "")
    port = os.getenv("SQL_PORT", "1433")
    database = os.getenv("SQL_DATABASE", "")
    user = os.getenv("SQL_USER", "")
    # Chaves entre {} aceitam caracteres especiais; '}' literal vira '}}'.
    password = os.getenv("SQL_PASSWORD", "").replace("}", "}}")
    trust = os.getenv("SQL_TRUST_CERTIFICATE", "yes")
    encrypt = os.getenv("SQL_ENCRYPT", "no")
    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={server},{port};"
        f"DATABASE={database};"
        f"UID={user};"
        f"PWD={{{password}}};"
        f"TrustServerCertificate={trust};"
        f"Encrypt={encrypt};"
    )


def get_connection() -> pyodbc.Connection:
    """Abre uma conexão, re-tentando com backoff em erro transiente de rede."""
    ultimo_erro: Exception | None = None
    for tentativa in range(1, _RETRIES + 1):
        try:
            return pyodbc.connect(_connection_string(), timeout=_TIMEOUT)
        except pyodbc.Error as erro:
            sqlstate = (erro.args[0] if erro.args else "") or ""
            if not any(sqlstate.startswith(codigo) for codigo in _SQLSTATES_TRANSIENTES):
                raise
            ultimo_erro = erro
            if tentativa < _RETRIES:
                time.sleep(_BACKOFF * tentativa)
    raise ultimo_erro  # type: ignore[misc]


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Executa um SELECT parametrizado e devolve as linhas como lista de dicts."""
    with get_connection() as conexao:
        cursor = conexao.cursor()
        cursor.execute(sql, params)
        colunas = [descricao[0] for descricao in cursor.description]
        return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]
