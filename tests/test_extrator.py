"""
test_extrator.py — Testes para extrator.py
"""
import pytest
from unittest.mock import patch, MagicMock
import extrator


# ─── detectar_fonte ───────────────────────────────────────

class TestDetectarFonte:
    def test_guichelive(self):
        assert extrator.detectar_fonte("https://www.guichelive.com.br/evento/123") == "guiche_live"

    def test_guicheweb(self):
        assert extrator.detectar_fonte("https://www.guicheweb.com.br/evento") == "guiche_live"

    def test_ticket360(self):
        assert extrator.detectar_fonte("https://www.ticket360.com.br/ingressos/123") == "ticket360"

    def test_baladapp(self):
        assert extrator.detectar_fonte("https://baladapp.com.br/pt-BR/eventos/show") == "baladapp"

    def test_meubilhete(self):
        assert extrator.detectar_fonte("https://www.meubilhete.com.br/evento") == "meu_bilhete"

    def test_desconhecido(self):
        assert extrator.detectar_fonte("https://www.google.com") == "desconhecido"

    def test_case_insensitive(self):
        assert extrator.detectar_fonte("https://WWW.TICKET360.COM.BR/teste") == "ticket360"

    def test_url_vazia(self):
        assert extrator.detectar_fonte("") == "desconhecido"


# ─── extrair_jsonld ───────────────────────────────────────

class TestExtrairJsonld:
    def test_extrai_evento_basico(self):
        html = '''
        <html><head>
        <script type="application/ld+json">
        {
            "@type": "MusicEvent",
            "name": "Show Legal",
            "startDate": "2026-08-15T20:00",
            "location": {
                "name": "Arena X",
                "address": {
                    "addressLocality": "Belo Horizonte",
                    "addressRegion": "MG"
                }
            },
            "description": "Um show legal",
            "performer": {"name": "Banda Y"}
        }
        </script></head></html>
        '''
        resultado = extrator.extrair_jsonld(html)
        assert resultado is not None
        assert resultado["nome"] == "Show Legal"
        assert resultado["data"] == "2026-08-15"
        assert resultado["hora"] == "20:00"
        assert resultado["local"] == "Arena X"
        assert resultado["cidade"] == "Belo Horizonte"
        assert resultado["estado"] == "MG"
        assert resultado["atracoes"] == "Banda Y"

    def test_retorna_none_sem_jsonld(self):
        html = "<html><body>Sem JSON-LD</body></html>"
        assert extrator.extrair_jsonld(html) is None

    def test_retorna_none_com_jsonld_invalido(self):
        html = '<script type="application/ld+json">{invalid json}</script>'
        assert extrator.extrair_jsonld(html) is None

    def test_retorna_none_sem_event_type(self):
        html = '''
        <script type="application/ld+json">
        {"@type": "Organization", "name": "Org"}
        </script>
        '''
        assert extrator.extrair_jsonld(html) is None

    def test_jsonld_como_lista(self):
        html = '''
        <script type="application/ld+json">
        [
            {"@type": "Organization", "name": "Org"},
            {"@type": "Event", "name": "Evt", "startDate": "2026-01-01",
             "location": {"name": "L", "address": {"addressLocality": "C", "addressRegion": "ST"}}}
        ]
        </script>
        '''
        resultado = extrator.extrair_jsonld(html)
        assert resultado is not None
        assert resultado["nome"] == "Evt"

    def test_uf_nome_completo(self):
        html = '''
        <script type="application/ld+json">
        {
            "@type": "Event",
            "name": "Teste",
            "startDate": "2026-01-01",
            "location": {"name": "L", "address": {"addressLocality": "C", "addressRegion": "Minas Gerais"}}
        }
        </script>
        '''
        resultado = extrator.extrair_jsonld(html)
        assert resultado["estado"] == "MG"


# ─── parsear_evento_jsonld ────────────────────────────────

class TestParsearEventoJsonld:
    def test_campos_basicos(self):
        data = {
            "@type": "MusicEvent",
            "name": "Festa",
            "startDate": "2026-07-20T22:00",
            "location": {
                "name": "Club",
                "address": {"addressLocality": "SP", "addressRegion": "SP"}
            },
            "description": "Desc",
            "performer": {"name": "DJ"},
        }
        resultado = extrator.parsear_evento_jsonld(data)
        assert resultado["nome"] == "Festa"
        assert resultado["data"] == "2026-07-20"
        assert resultado["hora"] == "22:00"
        assert resultado["local"] == "Club"
        assert resultado["cidade"] == "SP"
        assert resultado["estado"] == "SP"
        assert resultado["atracoes"] == "DJ"

    def test_performer_como_lista(self):
        data = {
            "name": "Show",
            "startDate": "2026-01-01",
            "location": {},
            "performer": [{"name": "Artista 1"}, {"name": "Artista 2"}],
        }
        resultado = extrator.parsear_evento_jsonld(data)
        assert resultado["atracoes"] == "Artista 1"

    def test_performer_nao_dict(self):
        data = {
            "name": "Show",
            "startDate": "2026-01-01",
            "location": {},
            "performer": "string",
        }
        resultado = extrator.parsear_evento_jsonld(data)
        assert resultado["atracoes"] == ""

    def test_sem_location(self):
        data = {
            "name": "Show",
            "startDate": "2026-01-01",
        }
        resultado = extrator.parsear_evento_jsonld(data)
        assert resultado["local"] == ""
        assert resultado["cidade"] == ""

    def test_doorTime_sobrescreve_hora(self):
        data = {
            "name": "Show",
            "startDate": "2026-01-01T20:00",
            "doorTime": "2026-01-01T19:00",
            "location": {},
        }
        resultado = extrator.parsear_evento_jsonld(data)
        assert resultado["hora"] == "19:00"

    def test_ofertas_setores(self):
        data = {
            "name": "Show",
            "startDate": "2026-01-01",
            "location": {},
            "offers": {
                "offers": [
                    {"name": "Pista", "price": "100"},
                    {"name": "VIP", "price": "200"},
                ]
            },
        }
        resultado = extrator.parsear_evento_jsonld(data)
        # setores não fazem parte do resultado final mas não deve dar erro
        assert resultado["nome"] == "Show"


# ─── extrair_markdown ─────────────────────────────────────

class TestExtrairMarkdown:
    def test_extrai_titulo(self):
        md = "Title: Show Incrível\n\nConteúdo qualquer"
        resultado = extrator.extrair_markdown(md)
        assert resultado["nome"] == "Show Incrível"

    def test_extrai_data_portugues(self):
        md = "Title: Show\n18 de setembro de 2026"
        resultado = extrator.extrair_markdown(md)
        assert resultado["data"] == "2026-09-18"

    def test_extrai_hora_formato_h(self):
        md = "Title: Show\n20h30 no local"
        resultado = extrator.extrair_markdown(md)
        assert resultado["hora"] == "20:30"

    def test_extrai_hora_formato_dois_pontos(self):
        md = "Title: Show\nàs 21:00"
        resultado = extrator.extrair_markdown(md)
        assert resultado["hora"] == "21:00"

    def test_extrai_cidade_uf(self):
        md = "Title: Show\n18 de setembro, 20h00\n\nUberlândia - MG"
        resultado = extrator.extrair_markdown(md)
        assert resultado["cidade"] == "Uberlândia"
        assert resultado["estado"] == "MG"

    def test_extrai_descricao(self):
        md = "Title: Show\nMarkdown Content:\nUma descrição bem legal do evento"
        resultado = extrator.extrair_markdown(md)
        assert "descrição" in resultado["descricao"].lower()

    def test_retorna_vazio_sem_dados(self):
        md = ""
        resultado = extrator.extrair_markdown(md)
        assert resultado["nome"] == ""
        assert resultado["data"] == ""

    def test_meses_em_minusculas(self):
        md = "Title: X\n15 de JANEIRO"
        resultado = extrator.extrair_markdown(md)
        assert resultado["data"] == "2026-01-15"


# ─── extrair_evento ───────────────────────────────────────

class TestExtrairEvento:
    @patch("extrator.fetch_html")
    def test_guichelive_com_jsonld(self, mock_fetch):
        mock_fetch.return_value = '''
        <script type="application/ld+json">
        {"@type": "Event", "name": "Show GCL", "startDate": "2026-09-18T20:00",
         "location": {"name": "Espaço", "address": {"addressLocality": "MC", "addressRegion": "MG"}},
         "performer": {"name": "Artista"}}
        </script>
        '''
        resultado = extrator.extrair_evento("https://www.guichelive.com.br/teste")
        assert resultado["sucesso"] is True
        assert resultado["nome"] == "Show GCL"
        assert resultado["fonte"] == "guiche_live"

    @patch("extrator.fetch_jina")
    @patch("extrator.fetch_html")
    def test_baladapp_via_jina(self, mock_html, mock_jina):
        mock_jina.return_value = "Title: Show Baladapp\n17 de outubro\nUberlândia - MG\n20h00"
        resultado = extrator.extrair_evento("https://baladapp.com.br/evento")
        assert resultado["sucesso"] is True
        assert resultado["fonte"] == "baladapp"
        assert resultado["nome"] == "Show Baladapp"

    @patch("extrator.fetch_jina")
    @patch("extrator.fetch_html")
    def test_fallback_para_desconhecido(self, mock_html, mock_jina):
        mock_jina.return_value = "Title: Evento Genérico\n10 de março"
        resultado = extrator.extrair_evento("https://site-qualquer.com/evento")
        assert resultado["sucesso"] is True

    @patch("extrator.fetch_jina")
    @patch("extrator.fetch_html")
    def test_retorna_falha_quando_nao_consegue(self, mock_html, mock_jina):
        mock_jina.side_effect = Exception("timeout")
        mock_html.side_effect = Exception("timeout")
        resultado = extrator.extrair_evento("https://www.guichelive.com.br/falha")
        assert resultado["sucesso"] is False
        assert "erro" in resultado

    @patch("extrator.fetch_html")
    def test_ticket360_com_jsonld(self, mock_fetch):
        mock_fetch.return_value = '''
        <script type="application/ld+json">
        {"@type": "MusicEvent", "name": "Show T360", "startDate": "2026-11-01T21:00",
         "location": {"name": "Local", "address": {"addressLocality": "SP", "addressRegion": "São Paulo"}},
         "performer": {"name": "Banda"}}
        </script>
        '''
        resultado = extrator.extrair_evento("https://www.ticket360.com.br/ingressos/123")
        assert resultado["sucesso"] is True
        assert resultado["estado"] == "SP"
