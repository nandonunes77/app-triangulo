"""
test_api.py — Testes para endpoints da API REST.
"""
import pytest
from unittest.mock import patch, MagicMock


# ─── GET /api/eventos ─────────────────────────────────────

class TestApiListarEventos:
    def test_retorna_200(self, client):
        resp = client.get("/api/eventos")
        assert resp.status_code == 200

    def test_retorna_json_com_campos(self, client):
        resp = client.get("/api/eventos")
        dados = resp.json()
        assert "total" in dados
        assert "limite" in dados
        assert "offset" in dados
        assert "eventos" in dados

    def test_retorna_eventos_do_seed(self, client):
        resp = client.get("/api/eventos")
        dados = resp.json()
        assert dados["total"] == 5  # seed tem 5 eventos

    def test_filtro_cidade(self, client):
        resp = client.get("/api/eventos?cidade=Montes Claros")
        dados = resp.json()
        assert dados["total"] >= 1
        for ev in dados["eventos"]:
            assert "Montes Claros" in ev["cidade"]

    def test_filtro_estado(self, client):
        resp = client.get("/api/eventos?estado=GO")
        dados = resp.json()
        assert dados["total"] >= 1
        for ev in dados["eventos"]:
            assert ev["estado"] == "GO"

    def test_filtro_nome(self, client):
        resp = client.get("/api/eventos?nome=Capital")
        dados = resp.json()
        assert dados["total"] >= 1
        assert "Capital" in dados["eventos"][0]["nome"]

    def test_filtro_mes(self, client):
        resp = client.get("/api/eventos?mes=7")
        dados = resp.json()
        assert dados["total"] >= 1  # Capital Inicial em julho

    def test_filtro_ano(self, client):
        resp = client.get("/api/eventos?ano=2026")
        dados = resp.json()
        assert dados["total"] == 5

    def test_filtro_dia(self, client):
        resp = client.get("/api/eventos?dia=3")
        dados = resp.json()
        assert dados["total"] >= 1

    def test_filtro_atracoes(self, client):
        resp = client.get("/api/eventos?atracoes=Victor")
        dados = resp.json()
        assert dados["total"] >= 1

    def test_limite(self, client):
        resp = client.get("/api/eventos?limite=2")
        dados = resp.json()
        assert len(dados["eventos"]) == 2
        assert dados["total"] == 5

    def test_offset(self, client):
        resp1 = client.get("/api/eventos?limite=2&offset=0")
        resp2 = client.get("/api/eventos?limite=2&offset=2")
        ids1 = [e["id"] for e in resp1.json()["eventos"]]
        ids2 = [e["id"] for e in resp2.json()["eventos"]]
        assert set(ids1).isdisjoint(set(ids2))

    def test_filtro_sem_resultado(self, client):
        resp = client.get("/api/eventos?nome=EventoInexistenteXYZ")
        dados = resp.json()
        assert dados["total"] == 0
        assert dados["eventos"] == []

    def test_eventos_incluem_datas(self, client):
        resp = client.get("/api/eventos?nome=Victor")
        evento = resp.json()["eventos"][0]
        assert "datas" in evento
        assert len(evento["datas"]) == 2


# ─── GET /api/eventos/{id} ────────────────────────────────

class TestApiDetalhesEvento:
    def test_retorna_evento_existente(self, client):
        resp = client.get("/api/eventos/1")
        assert resp.status_code == 200
        dados = resp.json()
        assert dados["id"] == 1
        assert dados["nome"] != ""

    def test_retorna_datas_do_evento(self, client):
        resp = client.get("/api/eventos/1")
        dados = resp.json()
        assert "datas" in dados
        assert isinstance(dados["datas"], list)
        assert len(dados["datas"]) >= 1

    def test_retorna_404_para_id_inexistente(self, client):
        resp = client.get("/api/eventos/99999")
        assert resp.status_code == 404
        assert "erro" in resp.json()


# ─── GET /api/proximo ─────────────────────────────────────

class TestApiProximoEvento:
    def test_retorna_proximo_evento(self, client):
        resp = client.get("/api/proximo")
        assert resp.status_code == 200
        dados = resp.json()
        # Todos os eventos do seed são futuros (2026), então deve retornar um
        assert "nome" in dados or "mensagem" in dados

    def test_retorna_mensagem_quando_sem_eventos_futuros(self, client):
        # Limpa todas as datas futuras
        from database import get_conexao
        conn = get_conexao()
        conn.execute("DELETE FROM eventos_datas")
        conn.execute("DELETE FROM eventos")
        conn.commit()
        conn.close()

        resp = client.get("/api/proximo")
        dados = resp.json()
        assert "mensagem" in dados


# ─── GET /api/extrair ─────────────────────────────────────

class TestApiExtrair:
    @patch("main.extrair_evento")
    def test_extrair_url_valida(self, mock_extrair, client):
        mock_extrair.return_value = {
            "sucesso": True,
            "fonte": "guiche_live",
            "nome": "Show Teste",
            "data": "2026-08-15",
            "hora": "20:00",
            "local": "Arena",
            "cidade": "BH",
            "estado": "MG",
            "descricao": "Desc",
            "atracoes": "Artista",
        }
        resp = client.get("/api/extrair?url=https://www.guichelive.com.br/teste")
        assert resp.status_code == 200
        dados = resp.json()
        assert dados["sucesso"] is True
        assert dados["nome"] == "Show Teste"
        mock_extrair.assert_called_once()

    @patch("main.extrair_evento")
    def test_extrair_url_com_erro(self, mock_extrair, client):
        mock_extrair.side_effect = Exception("Erro de rede")
        resp = client.get("/api/extrair?url=https://www.guichelive.com.br/erro")
        assert resp.status_code == 500
        dados = resp.json()
        assert dados["sucesso"] is False
        assert "erro" in dados

    def test_extrair_sem_url_retorna_422(self, client):
        resp = client.get("/api/extrair")
        assert resp.status_code == 422
