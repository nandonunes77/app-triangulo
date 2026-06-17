import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "eventos.db")

# ─── Dados de teste (eventos reais) ─────────────────────

SEED_EVENTOS = [
    {
        "nome": "Geriatricus - Montes Claros",
        "data": "2026-09-18",
        "hora": "20:00",
        "cidade": "Montes Claros",
        "estado": "MG",
        "local": "Espaço Vision",
        "atracoes": "Geriatricus (espetáculo de humor e rock)",
        "descricao": "Montes Claros se prepara para receber o espetáculo Geriatricus, um dos shows de humor mais irreverentes e nostálgicos da atualidade. Um trio que mistura piadas afiadas com uma pitada de flashbacks, personagens caricatos e muita energia, provando que idade é só um número quando o assunto é arrancar gargalhadas.",
        "link_bilheteria": "https://www.guichelive.com.br/geriatricus-montes-claros_51842",
    },
    {
        "nome": "Ralf - 40 Anos de Sucesso",
        "data": "2026-11-29",
        "hora": "21:00",
        "cidade": "Goiânia",
        "estado": "GO",
        "local": "Exposições",
        "atracoes": "Ralf (ex-dupla Chrystian & Ralf)",
        "descricao": "Show comemorativo dos 40 anos de carreira do cantor Ralf, eternizado como uma das vozes da consagrada dupla Chrystian & Ralf, com repertório repleto de clássicos do sertanejo que atravessaram gerações.",
        "link_bilheteria": "https://baladapp.com.br/pt-BR/eventos/ralf-40-anos-de-sucesso/8622",
    },
    {
        "nome": "Capital Inicial em Uberlândia",
        "data": "2026-07-03",
        "hora": "20:00",
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "atracoes": "Capital Inicial",
        "descricao": "Uberlândia vai tremer com um dos maiores nomes do rock nacional! O Capital Inicial desembarca na cidade para uma apresentação histórica no Castelli Master, prometendo uma noite cheia de energia, nostalgia e grandes sucessos como Primeiros Erros, À Sua Maneira, Natasha, Independência e Tudo Que Vai.",
        "link_bilheteria": "https://baladapp.com.br/pt-BR/evento/8395/comprar",
    },
    {
        "nome": "Victor & Leo Turnê Essência",
        "data": "2026-10-17",
        "hora": "20:00",
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "atracoes": "Victor & Leo",
        "descricao": "Turnê \"Essência\" da dupla Victor & Leo, reunindo canções que marcaram a música sertaneja e a vida de diversas gerações de brasileiros — hits como Borboletas, Deus e Eu no Sertão, Fada, Na Linha do Tempo, entre outras.",
        "link_bilheteria": "https://www.ticket360.com.br/ingressos/33224/ingressos-para-victor-e-leo-turne-essencia",
    },
    {
        "nome": "Turnê 25 Anos - Ana Carolina",
        "data": "2026-07-31",
        "hora": "21:00",
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Castelli Master",
        "atracoes": "Ana Carolina",
        "descricao": "Turnê de comemoração de 25 anos de carreira da cantora Ana Carolina, com show em Uberlândia no Castelli Master. Uma noite inesquecível com os maiores sucessos de uma das vozes mais marcantes da MPB.",
        "link_bilheteria": "https://www.meubilhete.com.br/turne-25-anos-ana-carolina",
    },
]


def get_conexao():
    """Retorna uma conexão com o banco SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def criar_tabela():
    """Cria a tabela de eventos se não existir."""
    conn = get_conexao()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            data DATE NOT NULL,
            hora TEXT,
            cidade TEXT NOT NULL DEFAULT '',
            estado TEXT NOT NULL DEFAULT '',
            local TEXT NOT NULL,
            atracoes TEXT NOT NULL,
            descricao TEXT DEFAULT '',
            link_bilheteria TEXT DEFAULT '',
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def migrar_tabela():
    """Adiciona colunas novas se o banco já existir de uma versão anterior."""
    conn = get_conexao()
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
            conn.execute(
                """INSERT INTO eventos (nome, data, hora, cidade, estado, local, atracoes, descricao, link_bilheteria)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (evento["nome"], evento["data"], evento["hora"],
                 evento["cidade"], evento["estado"], evento["local"],
                 evento["atracoes"], evento["descricao"], evento["link_bilheteria"]),
            )
        conn.commit()
    conn.close()
