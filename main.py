from fastapi import FastAPI, Request, Form, Query
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import calendar
from datetime import datetime, date
from database import get_conexao, criar_tabela, migrar_tabela, seed_eventos
from extrator import extrair_evento

app = FastAPI(title="Triângulo Entretenimento")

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


@app.on_event("startup")
def startup():
    criar_tabela()
    migrar_tabela()
    seed_eventos()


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
    query = "SELECT * FROM eventos WHERE 1=1"
    params = []

    if nome:
        query += " AND nome LIKE ?"
        params.append(f"%{nome}%")
    if atracoes:
        query += " AND atracoes LIKE ?"
        params.append(f"%{atracoes}%")
    if cidade:
        query += " AND cidade LIKE ?"
        params.append(f"%{cidade}%")
    if estado:
        query += " AND estado = ?"
        params.append(estado)

    # Filtros de data — extraem partes da coluna `data` (formato YYYY-MM-DD)
    if dia:
        query += " AND CAST(strftime('%d', data) AS INTEGER) = ?"
        params.append(int(dia))
    if mes:
        query += " AND CAST(strftime('%m', data) AS INTEGER) = ?"
        params.append(int(mes))
    if ano:
        query += " AND CAST(strftime('%Y', data) AS INTEGER) = ?"
        params.append(int(ano))

    query += " ORDER BY data DESC"
    eventos = conn.execute(query, params).fetchall()
    conn.close()
    return templates.TemplateResponse(
        "index.html", {
            "request": request,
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
        "criar.html", {"request": request}
    )


@app.get("/evento/{evento_id}")
def detalhes_evento(request: Request, evento_id: int):
    conn = get_conexao()
    evento = conn.execute(
        "SELECT * FROM eventos WHERE id = ?", (evento_id,)
    ).fetchone()
    conn.close()
    if not evento:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(
        "detalhes.html", {"request": request, "evento": evento}
    )


@app.get("/editar/{evento_id}")
def formulario_editar(request: Request, evento_id: int):
    conn = get_conexao()
    evento = conn.execute(
        "SELECT * FROM eventos WHERE id = ?", (evento_id,)
    ).fetchone()
    conn.close()
    if not evento:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(
        "editar.html", {"request": request, "evento": evento}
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

    # Busca eventos do mês
    conn = get_conexao()
    eventos_mes = conn.execute(
        """SELECT * FROM eventos
           WHERE CAST(strftime('%m', data) AS INTEGER) = ?
             AND CAST(strftime('%Y', data) AS INTEGER) = ?
           ORDER BY data, hora""",
        (mes, ano),
    ).fetchall()
    conn.close()

    # Mapeia dia → lista de eventos
    eventos_por_dia = {}
    for ev in eventos_mes:
        dia = int(ev["data"].split("-")[2])
        if dia not in eventos_por_dia:
            eventos_por_dia[dia] = []
        eventos_por_dia[dia].append(ev)

    # Navegação mês anterior / próximo
    mes_ant = mes - 1 if mes > 1 else 12
    ano_ant = ano if mes > 1 else ano - 1
    mes_prox = mes + 1 if mes < 12 else 1
    ano_prox = ano if mes < 12 else ano + 1

    return templates.TemplateResponse(
        "calendario.html", {
            "request": request,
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
    data: str = Form(...),
    hora: str = Form(""),
    cidade: str = Form(""),
    estado: str = Form(""),
    local: str = Form(...),
    atracoes: str = Form(...),
    descricao: str = Form(""),
    link_bilheteria: str = Form(""),
):
    conn = get_conexao()
    conn.execute(
        """INSERT INTO eventos (nome, data, hora, cidade, estado, local, atracoes, descricao, link_bilheteria)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (nome, data, hora, cidade, estado, local, atracoes, descricao, link_bilheteria),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)


@app.post("/editar/{evento_id}")
def editar_evento(
    evento_id: int,
    nome: str = Form(...),
    data: str = Form(...),
    hora: str = Form(""),
    cidade: str = Form(""),
    estado: str = Form(""),
    local: str = Form(...),
    atracoes: str = Form(...),
    descricao: str = Form(""),
    link_bilheteria: str = Form(""),
):
    conn = get_conexao()
    conn.execute(
        """UPDATE eventos
           SET nome=?, data=?, hora=?, cidade=?, estado=?, local=?, atracoes=?, descricao=?, link_bilheteria=?
           WHERE id=?""",
        (nome, data, hora, cidade, estado, local, atracoes, descricao, link_bilheteria, evento_id),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)


@app.post("/excluir/{evento_id}")
def excluir_evento(evento_id: int):
    conn = get_conexao()
    conn.execute("DELETE FROM eventos WHERE id = ?", (evento_id,))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)
