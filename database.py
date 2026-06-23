import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "eventos.db")

# ─── Dados de teste (eventos reais) ─────────────────────

SEED_EVENTOS = [
    {
        "nome": "Geriatricus - Montes Claros",
        "datas": [
            {"data": "2026-09-18", "hora": "20:00", "atracoes": "Geriatricus (espetáculo de humor e rock)"},
        ],
        "cidade": "Montes Claros",
        "estado": "MG",
        "local": "Espaço Vision",
        "descricao": "Montes Claros se prepara para receber o espetáculo Geriatricus, um dos shows de humor mais irreverentes e nostálgicos da atualidade. Um trio que mistura piadas afiadas com uma pitada de flashbacks, personagens caricatos e muita energia, provando que idade é só um número quando o assunto é arrancar gargalhadas.",
        "link_bilheteria": "https://www.guichelive.com.br/geriatricus-montes-claros_51842",
    },
    {
        "nome": "Ralf - 40 Anos de Sucesso",
        "datas": [
            {"data": "2026-11-29", "hora": "21:00", "atracoes": "Ralf (ex-dupla Chrystian & Ralf)"},
        ],
        "cidade": "Goiânia",
        "estado": "GO",
        "local": "Exposições",
        "descricao": "Show comemorativo dos 40 anos de carreira do cantor Ralf, eternizado como uma das vozes da consagrada dupla Chrystian & Ralf, com repertório repleto de clássicos do sertanejo que atravessaram gerações.",
        "link_bilheteria": "https://baladapp.com.br/pt-BR/eventos/ralf-40-anos-de-sucesso/8622",
    },
    {
        "nome": "Capital Inicial em Uberlândia",
        "datas": [
            {"data": "2026-07-03", "hora": "20:00", "atracoes": "Capital Inicial"},
        ],
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "descricao": "Uberlândia vai tremer com um dos maiores nomes do rock nacional! O Capital Inicial desembarca na cidade para uma apresentação histórica no Castelli Master, prometendo uma noite cheia de energia, nostalgia e grandes sucessos como Primeiros Erros, À Sua Maneira, Natasha, Independência e Tudo Que Vai.",
        "link_bilheteria": "https://baladapp.com.br/pt-BR/evento/8395/comprar",
    },
    {
        "nome": "Victor & Leo Turnê Essência",
        "datas": [
            {"data": "2026-10-17", "hora": "20:00", "atracoes": "Victor & Leo"},
            {"data": "2026-10-18", "hora": "20:00", "atracoes": "Victor & Leo"},
        ],
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "descricao": "Turnê \"Essência\" da dupla Victor & Leo, reunindo canções que marcaram a música sertaneja e a vida de diversas gerações de brasileiros — hits como Borboletas, Deus e Eu no Sertão, Fada, Na Linha do Tempo, entre outras.",
        "link_bilheteria": "https://www.ticket360.com.br/ingressos/33224/ingressos-para-victor-e-leo-turne-essencia",
    },
    {
        "nome": "Turnê 25 Anos - Ana Carolina",
        "datas": [
            {"data": "2026-07-31", "hora": "21:00", "atracoes": "Ana Carolina"},
        ],
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "descricao": "Turnê de comemoração de 25 anos de carreira da cantora Ana Carolina, com show em Uberlândia no Castelli Master. Uma noite inesquecível com os maiores sucessos de uma das vozes mais marcantes da MPB.",
        "link_bilheteria": "https://www.meubilhete.com.br/turne-25-anos-ana-carolina",
    },
]


def get_conexao():
    """Retorna uma conexão com o banco SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def criar_tabela():
    """Cria as tabelas de eventos e eventos_datas se não existirem."""
    conn = get_conexao()

    # Tabela principal de eventos (sem data, hora, atracoes — agora em eventos_datas)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cidade TEXT NOT NULL DEFAULT '',
            estado TEXT NOT NULL DEFAULT '',
            local TEXT NOT NULL,
            descricao TEXT DEFAULT '',
            link_bilheteria TEXT DEFAULT '',
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Tabela de datas do evento (1 evento → N datas)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eventos_datas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evento_id INTEGER NOT NULL,
            data DATE NOT NULL,
            hora TEXT DEFAULT '',
            atracoes TEXT DEFAULT '',
            FOREIGN KEY (evento_id) REFERENCES eventos(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def migrar_tabela():
    """Migra dados da tabela antiga para a nova estrutura, se necessário."""
    conn = get_conexao()

    # Verifica se a tabela eventos_datas já existe
    tabelas = [row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()]

    if "eventos_datas" not in tabelas:
        # Cria a tabela eventos_datas
        conn.execute("""
            CREATE TABLE IF NOT EXISTS eventos_datas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_id INTEGER NOT NULL,
                data DATE NOT NULL,
                hora TEXT DEFAULT '',
                atracoes TEXT DEFAULT '',
                FOREIGN KEY (evento_id) REFERENCES eventos(id) ON DELETE CASCADE
            )
        """)

        # Migra dados existentes: copia data/hora/atracoes da tabela eventos para eventos_datas
        colunas = [row[1] for row in conn.execute("PRAGMA table_info(eventos)").fetchall()]

        if "data" in colunas:
            rows = conn.execute("SELECT id, data, hora, atracoes FROM eventos").fetchall()
            for row in rows:
                conn.execute(
                    "INSERT INTO eventos_datas (evento_id, data, hora, atracoes) VALUES (?, ?, ?, ?)",
                    (row["id"], row["data"], row["hora"] or "", row["atracoes"] or ""),
                )

            # Remove as colunas antigas da tabela eventos (SQLite não suporta DROP COLUMN antes de 3.35)
            # Recria a tabela sem as colunas
            conn.execute("""
                CREATE TABLE eventos_novo (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    cidade TEXT NOT NULL DEFAULT '',
                    estado TEXT NOT NULL DEFAULT '',
                    local TEXT NOT NULL,
                    descricao TEXT DEFAULT '',
                    link_bilheteria TEXT DEFAULT '',
                    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                INSERT INTO eventos_novo (id, nome, cidade, estado, local, descricao, link_bilheteria, criado_em)
                SELECT id, nome, cidade, estado, local, descricao, link_bilheteria, criado_em FROM eventos
            """)
            conn.execute("DROP TABLE eventos")
            conn.execute("ALTER TABLE eventos_novo RENAME TO eventos")

        conn.commit()

    # Garante colunas novas se o banco já existir de uma versão anterior
    colunas = [row[1] for row in conn.execute("PRAGMA table_info(eventos)").fetchall()]
    if "cidade" not in colunas:
        conn.execute("ALTER TABLE eventos ADD COLUMN cidade TEXT NOT NULL DEFAULT ''")
    if "estado" not in colunas:
        conn.execute("ALTER TABLE eventos ADD COLUMN estado TEXT NOT NULL DEFAULT ''")
    if "link_bilheteria" not in colunas:
        conn.execute("ALTER TABLE eventos ADD COLUMN link_bilheteria TEXT DEFAULT ''")

    conn.commit()
    conn.close()


def seed_eventos():
    """Insere eventos de teste se a tabela estiver vazia."""
    conn = get_conexao()
    total = conn.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
    if total == 0:
        for evento in SEED_EVENTOS:
            cursor = conn.execute(
                """INSERT INTO eventos (nome, cidade, estado, local, descricao, link_bilheteria)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (evento["nome"], evento["cidade"], evento["estado"],
                 evento["local"], evento["descricao"], evento["link_bilheteria"]),
            )
            evento_id = cursor.lastrowid
            for dt in evento["datas"]:
                conn.execute(
                    """INSERT INTO eventos_datas (evento_id, data, hora, atracoes)
                       VALUES (?, ?, ?, ?)""",
                    (evento_id, dt["data"], dt["hora"], dt["atracoes"]),
                )
        conn.commit()
    conn.close()


def buscar_datas_evento(conn, evento_id):
    """Busca todas as datas de um evento."""
    return conn.execute(
        "SELECT * FROM eventos_datas WHERE evento_id = ? ORDER BY data ASC",
        (evento_id,),
    ).fetchall()


def evento_para_dict(row, datas=None) -> dict:
    """Converte uma row do SQLite em dict serializável, incluindo datas."""
    evento = {
        "id": row["id"],
        "nome": row["nome"],
        "cidade": row["cidade"],
        "estado": row["estado"],
        "local": row["local"],
        "descricao": row["descricao"],
        "link_bilheteria": row["link_bilheteria"],
        "criado_em": str(row["criado_em"]) if row["criado_em"] else None,
    }
    if datas is not None:
        evento["datas"] = [
            {"id": d["id"], "data": d["data"], "hora": d["hora"], "atracoes": d["atracoes"]}
            for d in datas
        ]
    return evento
