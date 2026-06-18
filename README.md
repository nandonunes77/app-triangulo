# 🎪 Triângulo Entretenimento — App de Eventos

Aplicação web para cadastro e gerenciamento de eventos/shows da empresa **Triângulo Entretenimento**.

![Stack](https://img.shields.io/badge/Python-FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![DB](https://img.shields.io/badge/Database-SQLite-003B57?style=flat&logo=sqlite&logoColor=white)
![Frontend](https://img.shields.io/badge/Frontend-Tailwind_CSS-38B2AC?style=flat&logo=tailwind-css&logoColor=white)

---

## 📸 Preview

| Sidebar | Lista de Eventos | Calendário |
|---------|-----------------|------------|
| Menu lateral escuro com logo | Cards com filtros de busca | Calendário mensal com indicadores |

---

## 🚀 Funcionalidades

### CRUD de Eventos
- Cadastrar eventos com: nome, data, hora, cidade, estado, local, atrações, descrição e link da bilheteria
- Editar e excluir eventos existentes
- Página de detalhes com todas as informações

### Extração Automática de Dados
- Ao colar uma URL de bilheteria, o app **extrai automaticamente** os dados do evento
- Suporta 5 plataformas de bilheteria:
  - **Guiche Live** — via JSON-LD
  - **Ticket360** — via JSON-LD
  - **Baladapp** — via Jina AI Reader
  - **Meu Bilhete** — via Jina AI Reader
  - Sites genéricos — fallback para meta tags

### Filtros de Busca
- Por **nome** do evento
- Por **artista / atrações**
- Por **cidade**
- Por **estado** (select com todos os UFs)
- Por **dia**, **mês** e **ano**

### Calendário Mensal
- Grade visual com os dias do mês
- Dias com eventos destacados em vermelho com badge de quantidade
- Navegação entre meses (anterior / próximo)
- Lista de eventos do mês ao lado do calendário

### Interface
- **Sidebar** escura estilo dashboard (inspirada no DeepSeek)
- **Logo** da empresa Triângulo Entretenimento
- **Responsivo** — funciona em desktop e mobile (menu hamburger)
- **Cores da empresa**: vermelho, branco e preto
- **Datas em formato brasileiro** (DD/MM/YYYY)

---

## 🛠️ Stack

| Camada | Tecnologia |
|--------|-----------|
| Backend | Python 3 + FastAPI |
| Templates | Jinja2 |
| Banco de dados | SQLite |
| Frontend | HTML + Tailwind CSS (CDN) + JavaScript |
| Extração de dados | requests + Jina AI Reader |

---

## 📁 Estrutura do Projeto

```
app-triangulo/
├── main.py                 # Servidor FastAPI — rotas, filtros, calendário, API
├── database.py             # SQLite, tabela, migração, seed de eventos reais
├── extrator.py             # Extração de dados de URLs de bilheterias
├── requirements.txt        # Dependências Python
├── .gitignore              # Arquivos ignorados pelo Git
├── static/
│   ├── css/style.css       # Estilos: sidebar, cards, calendário, responsivo
│   ├── js/app.js           # Menu mobile, loading, confirmação de exclusão
│   └── img/
│       ├── logo.png        # Logo com fundo removido
│       └── logo-original.png
└── templates/
    ├── base.html           # Layout base: sidebar + Tailwind config
    ├── index.html          # Listagem com filtros + cards clicáveis
    ├── criar.html          # Formulário de cadastro + extrator
    ├── editar.html         # Formulário de edição + extrator
    ├── detalhes.html       # Página de detalhes do evento
    └── calendario.html     # Calendário mensal com eventos
```

---

## ⚡ Como Rodar

### Pré-requisitos
- Python 3.10+
- pip

### Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/nandonunes77/app-triangulo.git
cd app-triangulo

# 2. Crie o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Inicie o servidor
uvicorn main:app --reload --port 8000
```

### Acessar

Abra no navegador: **http://localhost:8000**

---

## 📡 API

### Extrair dados de URL

```
GET /api/extrair?url={url_da_bilheteria}
```

**Exemplo:**
```bash
curl "http://localhost:8000/api/extrair?url=https://www.ticket360.com.br/evento/33224/ingressos-para-victor-e-leo-turne-essencia"
```

**Resposta:**
```json
{
  "sucesso": true,
  "fonte": "ticket360",
  "nome": "Victor & Leo Turnê Essência",
  "data": "2026-10-17",
  "hora": "20:00",
  "local": "Castelli Master",
  "cidade": "Uberlândia",
  "estado": "MG",
  "descricao": "...",
  "atracoes": "Victor & Leo"
}
```

---

## 🗄️ Banco de Dados

**Arquivo:** `eventos.db` (SQLite, criado automaticamente)

### Tabela `eventos`

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| id | INTEGER PK | ID auto-incremento |
| nome | TEXT | Nome do evento |
| data | DATE | Data (YYYY-MM-DD) |
| hora | TEXT | Horário |
| cidade | TEXT | Cidade |
| estado | TEXT | UF (2 letras) |
| local | TEXT | Local/venue |
| atracoes | TEXT | Lista de atrações |
| descricao | TEXT | Descrição adicional |
| link_bilheteria | TEXT | URL para compra de ingressos |
| criado_em | TIMESTAMP | Data de criação (auto) |

### Seed

O banco é populado automaticamente com **5 eventos reais** da Triângulo Entretenimento ao iniciar (somente se a tabela estiver vazia).

### Migração

O sistema de migração (`migrar_tabela()`) adiciona colunas novas automaticamente sem perder dados existentes.

---

## 🎨 Customização

### Cores da empresa

Definidas no Tailwind config dentro de `templates/base.html`:

```javascript
colors: {
    triangulo: {
        vermelho: '#DC2626',
        vermelho_hover: '#B91C1C',
        preto: '#1A1A1A',
    }
}
```

### Logo

Substitua `static/img/logo.png` pelo logo desejado. O logo atual é usado na sidebar e no header mobile.

### Fundo da página

A cor de fundo é definida em:
- `templates/base.html` → `style="background-color: #F1F1F1;"` no `<body>`
- `static/css/style.css` → `.main-content { background-color: #F1F1F1; }`

---

## 📋 Rotas

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/` | Listagem com filtros |
| GET | `/criar` | Formulário de novo evento |
| POST | `/criar` | Salvar novo evento |
| GET | `/evento/{id}` | Página de detalhes |
| GET | `/editar/{id}` | Formulário de edição |
| POST | `/editar/{id}` | Salvar alterações |
| POST | `/excluir/{id}` | Excluir evento |
| GET | `/calendario` | Calendário mensal |
| GET | `/api/extrair?url=` | Extrair dados de URL |

---

## 🔧 Dependências

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
jinja2==3.1.4
python-multipart==0.0.12
requests>=2.31.0
```

---

## 📌 Notas

- O **banco SQLite** (`eventos.db`) está no `.gitignore` — não sobe para o GitHub
- O **Tailwind CSS** é carregado via CDN (sem build step)
- A **extração via Jina AI Reader** depende do serviço externo `r.jina.ai`
- O **seed de eventos** só roda quando o banco é criado do zero (tabela vazia)
- Exclusão de eventos é **permanente** (DELETE no banco)

---

## 📄 Licença

Projeto de uso interno — Triângulo Entretenimento.
