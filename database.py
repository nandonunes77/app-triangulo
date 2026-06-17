import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "eventos.db")

# ─── Dados de teste ──────────────────────────────────────

SEED_EVENTOS = [
    {
        "nome": "Festival de Verão 2026",
        "data": "2026-01-15",
        "hora": "16:00",
        "cidade": "Salvador",
        "estado": "BA",
        "local": "Arena Fonte Nova",
        "atracoes": "Anitta, Ludmilla, Ivete Sangalo",
        "descricao": "O maior festival de verão do Brasil. Shows, DJs e muita energia na Arena Fonte Nova.",
        "link_bilheteria": "https://www.sympla.com.br/festival-de-verao",
    },
    {
        "nome": "Rock in Rio - Palco Mundo",
        "data": "2026-09-20",
        "hora": "18:00",
        "cidade": "Rio de Janeiro",
        "estado": "RJ",
        "local": "Parque Olímpico",
        "atracoes": "Iron Maiden, Metallica, System of a Down",
        "descricao": "A lendária edição do Rock in Rio com as maiores bandas de rock do planeta.",
        "link_bilheteria": "https://www.ingresso.com/rock-in-rio",
    },
    {
        "nome": "Sertanejo Universitário",
        "data": "2026-03-08",
        "hora": "22:00",
        "cidade": "Goiânia",
        "estado": "GO",
        "local": "Arena Sertaneja",
        "atracoes": "Marília Mendonça, Gusttavo Lima, Luan Santana",
        "descricao": "Noite especial com os maiores nomes do sertanejo universitário.",
        "link_bilheteria": "",
    },
    {
        "nome": "Eletronic Carnival",
        "data": "2026-02-14",
        "hora": "23:00",
        "cidade": "São Paulo",
        "estado": "SP",
        "local": "Anhembi Sambódromo",
        "atracoes": "Alesso, Vintage Culture, Cat Dealers",
        "descricao": "Festival de música eletrônica com DJs nacionais e internacionais.",
        "link_bilheteria": "https://www.electroniccarnival.com.br",
    },
    {
        "nome": "Jazz no Parque",
        "data": "2026-05-22",
        "hora": "19:00",
        "cidade": "Curitiba",
        "estado": "PR",
        "local": "Passeio Público",
        "atracoes": "Quinteto Curitiba Jazz, Trio Ellington",
        "descricao": "Uma noite sofisticada de jazz ao ar livre no Passeio Público de Curitiba.",
        "link_bilheteria": "",
    },
    {
        "nome": "Funk Experience",
        "data": "2026-07-10",
        "hora": "23:00",
        "cidade": "Belo Horizonte",
        "estado": "MG",
        "local": "Expominas",
        "atracoes": "Kevin o Chris, DJ Ivis, MC Hariel",
        "descricao": "A maior experiência funk de Minas Gerais. Venha curtir os maiores hits do funk carioca.",
        "link_bilheteria": "https://www.funkexperience.com.br",
    },
    {
        "nome": "Forró Pé de Serra",
        "data": "2026-06-24",
        "hora": "20:00",
        "cidade": "Recife",
        "estado": "PE",
        "local": "Marco Zero",
        "atracoes": "Trio Nordestino, Marinês, Dominguinhos Jr.",
        "descricao": "Forró raiz no coração do Recife. Sanfona, triângulo e zabumba.",
        "link_bilheteria": "",
    },
    {
        "nome": "Pagodão do Triângulo",
        "data": "2026-08-15",
        "hora": "21:00",
        "cidade": "Uberlândia",
        "estado": "MG",
        "local": "Arena Triângulo",
        "atracoes": "Ferrugem, Sorriso Maroto, Thiaguinho",
        "descricao": "O melhor pagode do Triângulo Mineiro em uma noite inesquecível.",
        "link_bilheteria": "https://www.sympla.com.br/pagodao-triangulo",
    },
    {
        "nome": "MPB ao Vivo",
        "data": "2026-11-05",
        "hora": "20:00",
        "cidade": "Brasília",
        "estado": "DF",
        "local": "Teatro Nacional",
        "atracoes": "Caetano Veloso, Maria Bethânia, Gilberto Gil",
        "descricao": "Show exclusivo com lendas da MPB no Teatro Nacional de Brasília.",
        "link_bilheteria": "",
    },
    {
        "nome": "Réveillon Copacabana",
        "data": "2026-12-31",
        "hora": "22:00",
        "cidade": "Rio de Janeiro",
        "estado": "RJ",
        "local": "Praia de Copacabana",
        "atracoes": "Roberto Carlos, Claudia Leitte, Grupo Revelação",
        "descricao": "A maior festa de Réveillon do Brasil na praia de Copacabana com fogos de artifício.",
        "link_bilheteria": "https://www.ingresso.com/reveillon-copa",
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
