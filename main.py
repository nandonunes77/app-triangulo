from fastapi import FastAPI, Request, Form, Query
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import calendar
from datetime import datetime, date
from database import get_conexao, criar_tabela, migrar_tabela, seed_eventos, buscar_datas_evento, evento_para_dict
from extrator import extrair_evento
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    criar_tabela()
    migrar_tabela()
    seed_eventos()
    yield

app = FastAPI(title="Triângulo Entretenimento", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Filtro Jinja2 para formatar data YYYY-MM-DD → DD/MM/YYYY
def formatar_data(data_str):
    if not data_str or len(data_str) < 10:
        return data_str
    partes = data_str.split("-")
    if len(partes) == 3:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return data_str


templates.env.filters["data_br"] = formatar_data


# ─── API ─────────────────────────────────────────────────


@app.get("/api/extrair")
def api_extrair(url: str = Query(...)):
    """Extrai dados de evento a partir de uma URL de bilheteria."""
    try:
        dados = extrair_evento(url)
        return JSONResponse(content=dados)
    except Exception as e:
        return JSONResponse(
            content={"sucesso": False, "erro": str(e)},
            status_code=500,
        )


def _buscar_eventos_com_datas(conn, where_sql="", params=None, limite=None, offset=None):
    """Busca eventos com filtro, retornando lista de dicts com datas incluídas."""
    if params is None:
        params = []

    query = f"SELECT * FROM eventos {where_sql}"
    if limite is not None:
        count_query = f"SELECT COUNT(*) FROM eventos {where_sql}"
        total = conn.execute(count_query, params).fetchone()[0]
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params_full = params + [limite, offset]
    else:
        total = None
        query += " ORDER BY id DESC"
        params_full = params

    rows = conn.execute(query, params_full).fetchall()

    # Buscar datas de cada evento
    eventos = []
    for row in rows:
        datas = buscar_datas_evento(conn, row["id"])
        eventos.append(evento_para_dict(row, datas))

    if total is not None:
        return eventos, total
    return eventos


def _buscar_eventos_datas_por_filtros(conn, nome="", atracoes="", cidade="", estado="",
                                       dia="", mes="", ano=""):
    """Busca eventos filtrando por campos que agora vivem em ambas as tabelas.
    Para filtros de data/hora/atracoes, faz JOIN com eventos_datas.
    Retorna lista de dicts com datas."""

    # Filtros na tabela eventos
    condicoes_evento = []
    params_evento = []
    if nome:
        condicoes_evento.append("e.nome LIKE ?")
        params_evento.append(f"%{nome}%")
    if cidade:
        condicoes_evento.append("e.cidade LIKE ?")
        params_evento.append(f"%{cidade}%")
    if estado:
        condicoes_evento.append("e.estado = ?")
        params_evento.append(estado.upper())

    # Filtros na tabela eventos_datas (data, atrações)
    condicoes_datas = []
    params_datas = []
    if atracoes:
        condicoes_datas.append("ed.atracoes LIKE ?")
        params_datas.append(f"%{atracoes}%")
    if dia:
        condicoes_datas.append("CAST(strftime('%d', ed.data) AS INTEGER) = ?")
        params_datas.append(int(dia))
    if mes:
        condicoes_datas.append("CAST(strftime('%m', ed.data) AS INTEGER) = ?")
        params_datas.append(int(mes))
    if ano:
        condicoes_datas.append("CAST(strftime('%Y', ed.data) AS INTEGER) = ?")
        params_datas.append(int(ano))

    # Se há filtros em eventos_datas, faz JOIN; senão, busca direto
    if condicoes_datas:
        where = " AND ".join(condicoes_evento + condicoes_datas)
        query = f"""
            SELECT DISTINCT e.*
            FROM eventos e
            JOIN eventos_datas ed ON ed.evento_id = e.id
            WHERE {where}
            ORDER BY (SELECT MIN(data) FROM eventos_datas WHERE evento_id = e.id) ASC
        """
        params = params_evento + params_datas
        rows = conn.execute(query, params).fetchall()
    else:
        where = " AND ".join(condicoes_evento) if condicoes_evento else "1=1"
        query = f"""
            SELECT e.*
            FROM eventos e
            WHERE {where}
            ORDER BY (SELECT MIN(data) FROM eventos_datas WHERE evento_id = e.id) ASC
        """
        params = params_evento
        rows = conn.execute(query, params).fetchall()

    # Buscar datas de cada evento
    eventos = []
    for row in rows:
        datas = buscar_datas_evento(conn, row["id"])
        eventos.append(evento_para_dict(row, datas))

    return eventos


@app.get("/api/eventos")
def api_listar_eventos(
    nome: str = "",
    atracoes: str = "",
    cidade: str = "",
    estado: str = "",
    dia: str = "",
    mes: str = "",
    ano: str = "",
    limite: int = 100,
    offset: int = 0,
):
    """Lista eventos com filtros opcionais. Retorna JSON."""
    conn = get_conexao()
    eventos = _buscar_eventos_datas_por_filtros(
        conn, nome, atracoes, cidade, estado, dia, mes, ano
    )
    total = len(eventos)
    eventos_paginados = eventos[offset:offset + limite]
    conn.close()

    return JSONResponse(content={
        "total": total,
        "limite": limite,
        "offset": offset,
        "eventos": eventos_paginados,
    })


@app.get("/api/eventos/{evento_id}")
def api_detalhes_evento(evento_id: int):
    """Retorna os detalhes de um evento específico com suas datas. Retorna JSON."""
    conn = get_conexao()
    row = conn.execute(
        "SELECT * FROM eventos WHERE id = ?", (evento_id,)
    ).fetchone()
    if not row:
        conn.close()
        return JSONResponse(
            content={"erro": "Evento não encontrado"},
            status_code=404,
        )
    datas = buscar_datas_evento(conn, evento_id)
    conn.close()
    return JSONResponse(content=evento_para_dict(row, datas))


@app.get("/api/proximo")
def api_proximo_evento():
    """Retorna o próximo evento (data >= hoje)."""
    conn = get_conexao()
    # Busca o evento cuja data mais próxima futura está em eventos_datas
    row = conn.execute("""
        SELECT e.* FROM eventos e
        JOIN eventos_datas ed ON ed.evento_id = e.id
        WHERE ed.data >= date('now')
        ORDER BY ed.data ASC
        LIMIT 1
    """).fetchone()
    if not row:
        conn.close()
        return JSONResponse(content={"mensagem": "Nenhum evento futuro encontrado"})
    datas = buscar_datas_evento(conn, row["id"])
    conn.close()
    return JSONResponse(content=evento_para_dict(row, datas))


# ─── Páginas ─────────────────────────────────────────────


@app.get("/")
def listar_eventos(
    request: Request,
    nome: str = "",
    atracoes: str = "",
    cidade: str = "",
    estado: str = "",
    dia: str = "",
    mes: str = "",
    ano: str = "",
):
    conn = get_conexao()
    eventos = _buscar_eventos_datas_por_filtros(
        conn, nome, atracoes, cidade, estado, dia, mes, ano
    )
    conn.close()
    return templates.TemplateResponse(
        request, "index.html", {
            "eventos": eventos,
            "filtros": {
                "nome": nome, "atracoes": atracoes,
                "cidade": cidade, "estado": estado,
                "dia": dia, "mes": mes, "ano": ano,
            },
        }
    )


@app.get("/criar")
def formulario_criar(request: Request):
    return templates.TemplateResponse(
        request, "criar.html", {}
    )


@app.get("/evento/{evento_id}")
def detalhes_evento(request: Request, evento_id: int):
    conn = get_conexao()
    evento = conn.execute(
        "SELECT * FROM eventos WHERE id = ?", (evento_id,)
    ).fetchone()
    if not evento:
        conn.close()
        return RedirectResponse("/", status_code=303)
    datas = buscar_datas_evento(conn, evento_id)
    conn.close()
    # Passamos evento como dict e datas como lista
    evento_dict = dict(evento)
    return templates.TemplateResponse(
        request, "detalhes.html", {"evento": evento_dict, "datas": datas}
    )


@app.get("/editar/{evento_id}")
def formulario_editar(request: Request, evento_id: int):
    conn = get_conexao()
    evento = conn.execute(
        "SELECT * FROM eventos WHERE id = ?", (evento_id,)
    ).fetchone()
    if not evento:
        conn.close()
        return RedirectResponse("/", status_code=303)
    datas = buscar_datas_evento(conn, evento_id)
    conn.close()
    evento_dict = dict(evento)
    return templates.TemplateResponse(
        request, "editar.html", {"evento": evento_dict, "datas": datas}
    )


@app.get("/calendario")
def calendario(request: Request, mes: int = 0, ano: int = 0):
    hoje = date.today()
    if not mes:
        mes = hoje.month
    if not ano:
        ano = hoje.year

    # Gera a grade do calendário
    cal = calendar.monthcalendar(ano, mes)

    # Nome do mês em português
    MESES_PT = [
        "", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
    ]
    nome_mes = MESES_PT[mes]

    # Busca eventos do mês via JOIN com eventos_datas
    conn = get_conexao()
    eventos_mes_rows = conn.execute("""
        SELECT DISTINCT e.*, ed.data as data_evento, ed.hora as hora_evento, ed.atracoes as atracoes_evento
        FROM eventos e
        JOIN eventos_datas ed ON ed.evento_id = e.id
        WHERE CAST(strftime('%m', ed.data) AS INTEGER) = ?
          AND CAST(strftime('%Y', ed.data) AS INTEGER) = ?
        ORDER BY ed.data, ed.hora
    """, (mes, ano)).fetchall()
    conn.close()

    # Mapeia dia → lista de eventos (com a data específica daquela ocorrência)
    eventos_por_dia = {}
    for ev in eventos_mes_rows:
        dia = int(ev["data_evento"].split("-")[2])
        if dia not in eventos_por_dia:
            eventos_por_dia[dia] = []
        eventos_por_dia[dia].append(ev)

    # Navegação mês anterior / próximo
    mes_ant = mes - 1 if mes > 1 else 12
    ano_ant = ano if mes > 1 else ano - 1
    mes_prox = mes + 1 if mes < 12 else 1
    ano_prox = ano if mes < 12 else ano + 1

    return templates.TemplateResponse(
        request, "calendario.html", {
            "calendario": cal,
            "mes": mes,
            "ano": ano,
            "nome_mes": nome_mes,
            "hoje": hoje,
            "eventos_por_dia": eventos_por_dia,
            "mes_ant": mes_ant,
            "ano_ant": ano_ant,
            "mes_prox": mes_prox,
            "ano_prox": ano_prox,
        }
    )


# ─── Ações ───────────────────────────────────────────────


@app.post("/criar")
def criar_evento(
    nome: str = Form(...),
    cidade: str = Form(""),
    estado: str = Form(""),
    local: str = Form(...),
    descricao: str = Form(""),
    link_bilheteria: str = Form(""),
    datas: list[str] = Form(...),
    horas: list[str] = Form([]),
    atracoes_list: list[str] = Form([]),
):
    """Cria um evento com múltiplas datas."""
    conn = get_conexao()
    cursor = conn.execute(
        """INSERT INTO eventos (nome, cidade, estado, local, descricao, link_bilheteria)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (nome, cidade, estado, local, descricao, link_bilheteria),
    )
    evento_id = cursor.lastrowid

    # Insere cada data
    for i, data_str in enumerate(datas):
        hora = horas[i] if i < len(horas) else ""
        atracao = atracoes_list[i] if i < len(atracoes_list) else ""
        if data_str.strip():  # Ignora datas vazias
            conn.execute(
                """INSERT INTO eventos_datas (evento_id, data, hora, atracoes)
                   VALUES (?, ?, ?, ?)""",
                (evento_id, data_str.strip(), hora.strip(), atracao.strip()),
            )

    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)


@app.post("/editar/{evento_id}")
def editar_evento(
    evento_id: int,
    nome: str = Form(...),
    cidade: str = Form(""),
    estado: str = Form(""),
    local: str = Form(...),
    descricao: str = Form(""),
    link_bilheteria: str = Form(""),
    datas: list[str] = Form(...),
    horas: list[str] = Form([]),
    atracoes_list: list[str] = Form([]),
):
    """Edita um evento, substituindo todas as suas datas."""
    conn = get_conexao()

    # Atualiza dados do evento
    conn.execute(
        """UPDATE eventos
           SET nome=?, cidade=?, estado=?, local=?, descricao=?, link_bilheteria=?
           WHERE id=?""",
        (nome, cidade, estado, local, descricao, link_bilheteria, evento_id),
    )

    # Remove todas as datas antigas
    conn.execute("DELETE FROM eventos_datas WHERE evento_id = ?", (evento_id,))

    # Insere as datas atualizadas
    for i, data_str in enumerate(datas):
        hora = horas[i] if i < len(horas) else ""
        atracao = atracoes_list[i] if i < len(atracoes_list) else ""
        if data_str.strip():
            conn.execute(
                """INSERT INTO eventos_datas (evento_id, data, hora, atracoes)
                   VALUES (?, ?, ?, ?)""",
                (evento_id, data_str.strip(), hora.strip(), atracao.strip()),
            )

    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)


@app.post("/excluir/{evento_id}")
def excluir_evento(evento_id: int):
    conn = get_conexao()
    # Remove datas primeiro (cascade deve cuidar, mas garantimos)
    conn.execute("DELETE FROM eventos_datas WHERE evento_id = ?", (evento_id,))
    conn.execute("DELETE FROM eventos WHERE id = ?", (evento_id,))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)
