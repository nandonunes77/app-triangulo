"""
test_database.py — Testes para database.py
"""
import sqlite3
import pytest
import database as db_mod


# ─── get_conexao ──────────────────────────────────────────

class TestGetConexao:
    def test_retorna_conexao(self, db_temp):
        conn = db_mod.get_conexao()
        assert isinstance(conn, sqlite3.Connection)
        conn.close()

    def test_row_factory_eh_Row(self, db_temp):
        conn = db_mod.get_conexao()
        assert conn.row_factory == sqlite3.Row
        conn.close()

    def test_pragmas_configurados(self, db_temp):
        conn = db_mod.get_conexao()
        fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        assert fk == 1
        conn.close()


# ─── criar_tabela ─────────────────────────────────────────

class TestCriarTabela:
    def test_cria_tabela_eventos(self, db_temp):
        db_mod.criar_tabela()
        conn = sqlite3.connect(db_temp)
        tabelas = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        assert "eventos" in tabelas
        conn.close()

    def test_cria_tabela_eventos_datas(self, db_temp):
        db_mod.criar_tabela()
        conn = sqlite3.connect(db_temp)
        tabelas = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        assert "eventos_datas" in tabelas
        conn.close()

    def test_colunas_tabela_eventos(self, db_temp):
        db_mod.criar_tabela()
        conn = sqlite3.connect(db_temp)
        colunas = [r[1] for r in conn.execute("PRAGMA table_info(eventos)").fetchall()]
        esperadas = ["id", "nome", "cidade", "estado", "local", "descricao", "link_bilheteria", "criado_em"]
        for col in esperadas:
            assert col in colunas, f"Coluna '{col}' não encontrada em eventos"
        conn.close()

    def test_colunas_tabela_eventos_datas(self, db_temp):
        db_mod.criar_tabela()
        conn = sqlite3.connect(db_temp)
        colunas = [r[1] for r in conn.execute("PRAGMA table_info(eventos_datas)").fetchall()]
        esperadas = ["id", "evento_id", "data", "hora", "atracoes"]
        for col in esperadas:
            assert col in colunas, f"Coluna '{col}' não encontrada em eventos_datas"
        conn.close()

    def test_idempotente_nao_duplica(self, db_temp):
        db_mod.criar_tabela()
        db_mod.criar_tabela()  # segunda chamada não deve falhar
        conn = sqlite3.connect(db_temp)
        tabelas = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='eventos'"
        ).fetchall()]
        assert len(tabelas) == 1
        conn.close()


# ─── seed_eventos ─────────────────────────────────────────

class TestSeedEventos:
    def test_insere_eventos_quando_tabela_vazia(self, banco_pronto):
        conn = sqlite3.connect(banco_pronto)
        conn.row_factory = sqlite3.Row
        total = conn.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
        assert total == len(db_mod.SEED_EVENTOS)
        conn.close()

    def test_insere_datas_para_cada_evento(self, banco_pronto):
        conn = sqlite3.connect(banco_pronto)
        conn.row_factory = sqlite3.Row
        total_datas = conn.execute("SELECT COUNT(*) FROM eventos_datas").fetchone()[0]
        esperado = sum(len(e["datas"]) for e in db_mod.SEED_EVENTOS)
        assert total_datas == esperado
        conn.close()

    def test_nao_insere_novamente_se_tabela_populada(self, banco_pronto):
        db_mod.seed_eventos()  # segunda chamada
        conn = sqlite3.connect(banco_pronto)
        conn.row_factory = sqlite3.Row
        total = conn.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
        assert total == len(db_mod.SEED_EVENTOS)  # não duplicou
        conn.close()

    def test_primeiro_evento_correto(self, banco_pronto):
        conn = sqlite3.connect(banco_pronto)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM eventos ORDER BY id ASC").fetchone()
        assert row["nome"] == db_mod.SEED_EVENTOS[0]["nome"]
        assert row["cidade"] == db_mod.SEED_EVENTOS[0]["cidade"]
        conn.close()


# ─── buscar_datas_evento ──────────────────────────────────

class TestBuscarDatasEvento:
    def test_retorna_datas_de_evento_existente(self, conexao_com_dados):
        conn = conexao_com_dados
        # Victor & Leo tem 2 datas
        evento = conn.execute(
            "SELECT id FROM eventos WHERE nome LIKE '%Victor & Leo%'"
        ).fetchone()
        assert evento is not None
        datas = db_mod.buscar_datas_evento(conn, evento["id"])
        assert len(datas) == 2

    def test_retorna_lista_vazia_para_evento_sem_datas(self, conexao_vazia, inserir_evento):
        evento_id = inserir_evento(datas=[])
        # Remover datas manualmente caso inserir_evento insira
        conexao_vazia.execute("DELETE FROM eventos_datas WHERE evento_id = ?", (evento_id,))
        conexao_vazia.commit()
        datas = db_mod.buscar_datas_evento(conexao_vazia, evento_id)
        assert len(datas) == 0

    def test_retorna_vazio_para_id_inexistente(self, conexao_com_dados):
        datas = db_mod.buscar_datas_evento(conexao_com_dados, 99999)
        assert len(datas) == 0

    def test_datas_ordenadas_por_data_asc(self, conexao_com_dados):
        conn = conexao_com_dados
        evento = conn.execute(
            "SELECT id FROM eventos WHERE nome LIKE '%Victor & Leo%'"
        ).fetchone()
        datas = db_mod.buscar_datas_evento(conn, evento["id"])
        datas_str = [d["data"] for d in datas]
        assert datas_str == sorted(datas_str)


# ─── evento_para_dict ─────────────────────────────────────

class TestEventoParaDict:
    def test_retorna_dict_com_campos_esperados(self, conexao_com_dados):
        conn = conexao_com_dados
        row = conn.execute("SELECT * FROM eventos LIMIT 1").fetchone()
        resultado = db_mod.evento_para_dict(row)
        campos = ["id", "nome", "cidade", "estado", "local", "descricao", "link_bilheteria", "criado_em"]
        for campo in campos:
            assert campo in resultado

    def test_inclui_datas_quando_fornecidas(self, conexao_com_dados):
        conn = conexao_com_dados
        row = conn.execute("SELECT * FROM eventos LIMIT 1").fetchone()
        datas = db_mod.buscar_datas_evento(conn, row["id"])
        resultado = db_mod.evento_para_dict(row, datas)
        assert "datas" in resultado
        assert len(resultado["datas"]) == len(datas)

    def test_sem_datas_quando_nao_fornecidas(self, conexao_com_dados):
        conn = conexao_com_dados
        row = conn.execute("SELECT * FROM eventos LIMIT 1").fetchone()
        resultado = db_mod.evento_para_dict(row)
        assert "datas" not in resultado

    def test_datas_com_campos_corretos(self, conexao_com_dados):
        conn = conexao_com_dados
        row = conn.execute("SELECT * FROM eventos LIMIT 1").fetchone()
        datas = db_mod.buscar_datas_evento(conn, row["id"])
        resultado = db_mod.evento_para_dict(row, datas)
        if resultado["datas"]:
            d = resultado["datas"][0]
            assert "id" in d
            assert "data" in d
            assert "hora" in d
            assert "atracoes" in d


# ─── migrar_tabela ────────────────────────────────────────

class TestMigrarTabela:
    def test_migracao_adiciona_colunas_faltantes(self, db_temp):
        """Simula banco com tabelas criadas mas sem colunas novas (cidade, estado, link_bilheteria)."""
        conn = sqlite3.connect(db_temp)
        conn.row_factory = sqlite3.Row
        # Cria tabelas no formato atual mas removendo colunas que migrar_tabela adiciona
        conn.execute("""
            CREATE TABLE eventos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                local TEXT NOT NULL,
                descricao TEXT DEFAULT '',
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE eventos_datas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_id INTEGER NOT NULL,
                data DATE NOT NULL,
                hora TEXT DEFAULT '',
                atracoes TEXT DEFAULT '',
                FOREIGN KEY (evento_id) REFERENCES eventos(id) ON DELETE CASCADE
            )
        """)
        conn.execute("INSERT INTO eventos (nome, local) VALUES (?, ?)", ("Evento Teste", "Local"))
        conn.commit()
        conn.close()

        db_mod.migrar_tabela()

        conn = sqlite3.connect(db_temp)
        conn.row_factory = sqlite3.Row
        colunas = [r[1] for r in conn.execute("PRAGMA table_info(eventos)").fetchall()]
        assert "cidade" in colunas
        assert "estado" in colunas
        assert "link_bilheteria" in colunas

        # Verifica que o dado existente não foi perdido
        row = conn.execute("SELECT * FROM eventos WHERE id=1").fetchone()
        assert row["nome"] == "Evento Teste"
        assert row["cidade"] == ""  # valor padrão
        assert row["estado"] == ""
        conn.close()

    def test_migracao_idempotente(self, db_temp):
        """Migração rodada duas vezes não quebra."""
        db_mod.criar_tabela()
        db_mod.migrar_tabela()
        db_mod.migrar_tabela()  # segunda vez

        conn = sqlite3.connect(db_temp)
        conn.row_factory = sqlite3.Row
        tabelas = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        assert "eventos_datas" in tabelas
        assert "eventos" in tabelas
        conn.close()
