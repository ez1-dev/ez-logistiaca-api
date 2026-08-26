# ez-logistiaca-api

API em Python (FastAPI) somente-leitura sobre o SQL Server do ERP Senior Sapiens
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

## Rotas

Listas retornam o envelope `{"pagina", "tamanho", "total", "itens"}`
(`tamanho` máx. 200; `total` calculado na mesma query). Detalhes retornam 404
quando o registro não existe. Campos de situação (`sitped`, `sittra`, …) são
expostos com o valor cru do ERP (domínio não documentado no dicionário).

| Rota | Filtros | Fonte |
|---|---|---|
| `GET /health` · `/health/db` | — | vida da API / conexão com o SQL Server |
| `GET /api/pedidos` | `data_de`, `data_ate` (emissão, inclusivo), `codcli`, `sitped`, `codemp`, `codfil` | `e120ped` + nome do cliente e da transportadora |
| `GET /api/pedidos/{codemp}/{codfil}/{numped}` | — | capa completa (com `obsped`) |
| `GET /api/pedidos/{codemp}/{codfil}/{numped}/itens` | — | `e120ipd` + descrição do produto; inclui `usu_numsep` |
| `GET /api/transportadoras[/{codtra}]` | `q` (nome/apelido), `sittra` | `e073tra` |
| `GET /api/clientes[/{codcli}]` | `q`, `sitcli`, `uf` | `e085cli`; detalhe traz `endereco_entrega` e `transportadora_padrao` |
| `GET /api/produtos[/{codemp}/{codpro}]` | `q` (descrição/código), `sitpro`, `codemp` | `e075pro` |
| `GET /api/depositos[/{codemp}/{coddep}]` | `codemp`, `codfil`, `sitdep` | `e205dep` (a filial do estoque mora aqui) |

## Estrutura

```
main.py            app, handler global de erro de banco (503 genérico), includes
database.py        conexão pyodbc + retry/backoff p/ VPN oscilante + query()
sqlutil.py         like_contains (escape LIKE), montar_where, paginar
routers/
  __init__.py      api_router (prefixo /api) + API_DEPENDENCIES (ponto p/ auth futura)
  health.py        /, /health, /health/db (fora do /api)
  pedidos.py       pedidos capa + itens
  cadastros.py     transportadoras, clientes, produtos, depósitos
```

## Convenções

- **Somente leitura** no banco: os endpoints executam apenas `SELECT`
  parametrizado (valores nunca entram por f-string). Escrita no ERP é feita via
  web services SOAP/SID (fora desta API) — triggers do Sapiens são o motor
  contábil/replicação.
- A conexão re-tenta com backoff em erros transientes (`08xxx`/`HYTxx`)
  porque o link VPN oscila (`DB_CONNECT_*` no `.env`).
- Nomes de tabela/coluna só entram no código depois de confirmados no
  dicionário real (skill `senior-sapiens-erp`).
- `.env` contém segredos e **não** é versionado (`.gitignore`).
- Próximos domínios já mapeados: expedição (`e140nfv`/`e140ipv`, liga no pedido
  por `filped+numped+seqipd`) e estoque (`e210est` — sem `codfil`; join com
  `e205dep`). Novo domínio = novo arquivo em `routers/` + 1 include no
  `__init__.py`.
