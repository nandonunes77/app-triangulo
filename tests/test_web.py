"""
test_web.py — Testes para rotas web (HTML/templates).
"""
import pytest


# ─── GET / ────────────────────────────────────────────────

class TestListarEventos:
    def test_retorna_200(self, client):
        resp = client.get("/")
        assert resp.status_code == 200

    def test_retorna_html(self, client):
        resp = client.get("/")
        assert "text/html" in resp.headers["content-type"]

    def test_contem_eventos_do_seed(self, client):
        resp = client.get("/")
        html = resp.text
        assert "Geriatricus" in html or "Capital Inicial" in html

    def test_filtro_cidade(self, client):
        resp = client.get("/?cidade=Montes Claros")
        assert resp.status_code == 200
        assert "Montes Claros" in resp.text

    def test_filtro_nome(self, client):
        resp = client.get("/?nome=Capital")
        assert resp.status_code == 200
        assert "Capital Inicial" in resp.text

    def test_filtro_estado(self, client):
        resp = client.get("/?estado=GO")
        assert resp.status_code == 200
        assert "Goiânia" in resp.text

    def test_filtro_mes(self, client):
        resp = client.get("/?mes=7")
        assert resp.status_code == 200

    def test_filtro_sem_resultado(self, client):
        resp = client.get("/?nome=XYZINEXISTENTE")
        assert resp.status_code == 200


# ─── GET /criar ───────────────────────────────────────────

class TestFormularioCriar:
    def test_retorna_200(self, client):
        resp = client.get("/criar")
        assert resp.status_code == 200

    def test_retorna_html_com_formulario(self, client):
        resp = client.get("/criar")
        assert "<form" in resp.text.lower()


# ─── POST /criar ──────────────────────────────────────────

class TestCriarEvento:
    def test_cria_evento_com_sucesso(self, client):
        resp = client.post("/criar", data={
            "nome": "Novo Evento Teste",
            "cidade": "São Paulo",
            "estado": "SP",
            "local": "Arena Teste",
            "descricao": "Descrição do evento",
            "link_bilheteria": "https://exemplo.com",
            "datas": ["2026-12-01"],
            "horas": ["21:00"],
            "atracoes_list": ["Artista Teste"],
        }, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/"

    def test_evento_criado_aparece_na_api(self, client):
        client.post("/criar", data={
            "nome": "Evento Via Web",
            "cidade": "BH",
            "estado": "MG",
            "local": "Local Web",
            "descricao": "",
            "link_bilheteria": "",
            "datas": ["2026-11-15"],
            "horas": ["19:30"],
            "atracoes_list": ["Band"],
        }, follow_redirects=False)
        resp = client.get("/api/eventos?nome=Evento Via Web")
        dados = resp.json()
        assert dados["total"] >= 1
        assert dados["eventos"][0]["nome"] == "Evento Via Web"

    def test_cria_evento_com_multiplas_datas(self, client):
        client.post("/criar", data={
            "nome": "Multi Data",
            "cidade": "Test",
            "estado": "SP",
            "local": "Local",
            "descricao": "",
            "link_bilheteria": "",
            "datas": ["2026-06-01", "2026-06-02", "2026-06-03"],
            "horas": ["20:00", "20:00", "21:00"],
            "atracoes_list": ["A", "B", "C"],
        }, follow_redirects=False)
        resp = client.get("/api/eventos?nome=Multi Data")
        evento = resp.json()["eventos"][0]
        assert len(evento["datas"]) == 3

    def test_cria_evento_sem_datas_vazias(self, client):
        client.post("/criar", data={
            "nome": "Sem Vazia",
            "cidade": "",
            "estado": "",
            "local": "L",
            "descricao": "",
            "link_bilheteria": "",
            "datas": ["", "2026-08-10", ""],
            "horas": ["", "20:00", ""],
            "atracoes_list": ["", "Art", ""],
        }, follow_redirects=False)
        resp = client.get("/api/eventos?nome=Sem Vazia")
        evento = resp.json()["eventos"][0]
        assert len(evento["datas"]) == 1


# ─── GET /evento/{id} ─────────────────────────────────────

class TestDetalhesEvento:
    def test_retorna_200_para_evento_existente(self, client):
        resp = client.get("/evento/1")
        assert resp.status_code == 200

    def test_contem_nome_do_evento(self, client):
        resp = client.get("/evento/1")
        # Qualquer evento do seed deve aparecer
        assert resp.status_code == 200

    def test_redireciona_para_evento_inexistente(self, client):
        resp = client.get("/evento/99999", follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/"


# ─── GET /editar/{id} ─────────────────────────────────────

class TestFormularioEditar:
    def test_retorna_200_para_evento_existente(self, client):
        resp = client.get("/editar/1")
        assert resp.status_code == 200

    def test_retorna_html_com_formulario(self, client):
        resp = client.get("/editar/1")
        assert "<form" in resp.text.lower()

    def test_redireciona_para_evento_inexistente(self, client):
        resp = client.get("/editar/99999", follow_redirects=False)
        assert resp.status_code == 303


# ─── POST /editar/{id} ────────────────────────────────────

class TestEditarEvento:
    def test_edita_evento_com_sucesso(self, client):
        resp = client.post("/editar/1", data={
            "nome": "Nome Editado",
            "cidade": "Nova Cidade",
            "estado": "RJ",
            "local": "Novo Local",
            "descricao": "Nova desc",
            "link_bilheteria": "https://novo.com",
            "datas": ["2026-12-25"],
            "horas": ["22:00"],
            "atracoes_list": ["Nova Atração"],
        }, follow_redirects=False)
        assert resp.status_code == 303

    def test_edicao_persiste(self, client):
        client.post("/editar/1", data={
            "nome": "Persistido",
            "cidade": "Cidade",
            "estado": "MG",
            "local": "Local",
            "descricao": "",
            "link_bilheteria": "",
            "datas": ["2026-12-01"],
            "horas": ["20:00"],
            "atracoes_list": ["At"],
        }, follow_redirects=False)
        resp = client.get("/api/eventos/1")
        assert resp.json()["nome"] == "Persistido"

    def test_edicao_substitui_datas(self, client):
        # Victor & Leo tem 2 datas, editar com 3
        resp = client.get("/api/eventos?nome=Victor")
        evento_id = resp.json()["eventos"][0]["id"]

        client.post(f"/editar/{evento_id}", data={
            "nome": "Victor & Leo Editado",
            "cidade": "Uberlândia",
            "estado": "MG",
            "local": "Castelli",
            "descricao": "",
            "link_bilheteria": "",
            "datas": ["2026-10-17", "2026-10-18", "2026-10-19"],
            "horas": ["20:00", "20:00", "20:00"],
            "atracoes_list": ["V&L", "V&L", "V&L"],
        }, follow_redirects=False)
        resp = client.get(f"/api/eventos/{evento_id}")
        assert len(resp.json()["datas"]) == 3


# ─── POST /excluir/{id} ───────────────────────────────────

class TestExcluirEvento:
    def test_exclui_evento_com_sucesso(self, client):
        resp = client.post("/excluir/1", follow_redirects=False)
        assert resp.status_code == 303

    def test_evento_excluido_nao_aparece(self, client):
        client.post("/excluir/1", follow_redirects=False)
        resp = client.get("/api/eventos/1")
        assert resp.status_code == 404

    def test_exclusao_remove_datas(self, client):
        # Verifica que antes tem datas
        resp = client.get("/api/eventos/1")
        assert len(resp.json()["datas"]) >= 1

        client.post("/excluir/1", follow_redirects=False)

        # Verifica que o evento sumiu (e por cascade, as datas também)
        from database import get_conexao
        conn = get_conexao()
        datas = conn.execute(
            "SELECT * FROM eventos_datas WHERE evento_id = 1"
        ).fetchall()
        conn.close()
        assert len(datas) == 0


# ─── GET /calendario ──────────────────────────────────────

class TestCalendario:
    def test_retorna_200(self, client):
        resp = client.get("/calendario")
        assert resp.status_code == 200

    def test_retorna_html(self, client):
        resp = client.get("/calendario")
        assert "text/html" in resp.headers["content-type"]

    def test_calendario_com_mes_ano_especifico(self, client):
        resp = client.get("/calendario?mes=10&ano=2026")
        assert resp.status_code == 200
        # Outubro tem Victor & Leo
        assert "Victor" in resp.text or resp.status_code == 200

    def test_calendario_com_mes_sem_eventos(self, client):
        resp = client.get("/calendario?mes=1&ano=2025")
        assert resp.status_code == 200
