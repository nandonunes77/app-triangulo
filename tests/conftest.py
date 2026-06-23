"""
conftest.py — Fixtures compartilhados para a suite de testes.
"""
import sqlite3
import tempfile
import os
import pytest
from unittest.mock import patch

import database as db_mod


@pytest.fixture
def db_temp(tmp_path):
    """Cria um banco SQLite temporário e aponta database.py para ele."""
    db_file = str(tmp_path / "test_eventos.db")

    # Monkey-patch o DB_PATH do módulo database
    original = db_mod.DB_PATH
    db_mod.DB_PATH = db_file

    yield db_file

    db_mod.DB_PATH = original


@pytest.fixture
def conexao(db_temp):
    """Conexão aberta para o banco temporário."""
    conn = sqlite3.connect(db_temp)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    yield conn
    conn.close()


@pytest.fixture
def banco_pronto(db_temp):
    """Cria tabelas e faz seed no banco temporário."""
    db_mod.criar_tabela()
    db_mod.migrar_tabela()
    db_mod.seed_eventos()
    return db_temp


@pytest.fixture
def client(banco_pronto):
    """TestClient do FastAPI com banco temporário preparado."""
    from fastapi.testclient import TestClient
    from main import app
    return TestClient(app)


@pytest.fixture
def conexao_com_dados(banco_pronto):
    """Conexão aberta com tabelas criadas e seed aplicado."""
    conn = sqlite3.connect(banco_pronto)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    yield conn
    conn.close()


@pytest.fixture
def conexao_vazia(db_temp):
    """Conexão com tabelas criadas mas sem dados (seed não aplicado)."""
    db_mod.criar_tabela()
    conn = sqlite3.connect(db_temp)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    yield conn
    conn.close()


@pytest.fixture
def inserir_evento(conexao_vazia):
    """Helper que insere um evento e retorna seu id."""
    conn = conexao_vazia

    def _inserir(
        nome="Evento Teste",
        cidade="Uberlândia",
        estado="MG",
        local="Local Teste",
        descricao="Descrição teste",
        link_bilheteria="https://exemplo.com",
        datas=None,
    ):
        cursor = conn.execute(
            """INSERT INTO eventos (nome, cidade, estado, local, descricao, link_bilheteria)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (nome, cidade, estado, local, descricao, link_bilheteria),
        )
        evento_id = cursor.lastrowid
        if datas is None:
            datas = [{"data": "2026-12-25", "hora": "20:00", "atracoes": "Artista"}]
        for dt in datas:
            conn.execute(
                """INSERT INTO eventos_datas (evento_id, data, hora, atracoes)
                   VALUES (?, ?, ?, ?)""",
                (evento_id, dt["data"], dt.get("hora", ""), dt.get("atracoes", "")),
            )
        conn.commit()
        return evento_id

    return _inserir
