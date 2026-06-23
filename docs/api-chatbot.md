# API Triângulo Entretenimento — Documentação para Chatbot

> **URL base:** `http://localhost:3000` (ou o IP/porta onde o app estiver rodando)
>
> **Formato:** Todas as respostas são JSON
>
> **Autenticação:** Nenhuma (uso interno)

---

## Endpoints

### 1. Listar eventos

```
GET /api/eventos
```

**Parâmetros opcionais (query string):**

| Parâmetro | Tipo | Exemplo | Descrição |
|-----------|------|---------|-----------|
| `nome` | string | `?nome=Capital` | Busca parcial no nome |
| `atracoes` | string | `?atracoes=Ana` | Busca parcial nas atrações |
| `cidade` | string | `?cidade=Uberlândia` | Busca parcial na cidade |
| `estado` | string | `?estado=MG` | UF exata (2 letras, maiúsculo) |
| `dia` | int | `?dia=15` | Dia do mês (1-31) |
| `mes` | int | `?mes=7` | Mês (1-12) |
| `ano` | int | `?ano=2026` | Ano |
| `limite` | int | `?limite=10` | Máximo de resultados (padrão: 100) |
| `offset` | int | `?offset=0` | Pular N resultados (paginação) |

**Exemplos:**

```
GET /api/eventos                              → Todos os eventos
GET /api/eventos?cidade=Uberlândia            → Eventos em Uberlândia
GET /api/eventos?estado=MG&mes=7              → Eventos em MG no mês de julho
GET /api/eventos?nome=Rock                    → Eventos com "Rock" no nome
GET /api/eventos?limite=3&offset=0            → Primeiros 3 eventos
```

**Resposta (200):**

```json
{
  "total": 5,
  "limite": 100,
  "offset": 0,
  "eventos": [
    {
      "id": 3,
      "nome": "Capital Inicial em Uberlândia",
      "data": "2026-07-03",
      "hora": "20:00",
      "cidade": "Uberlândia",
      "estado": "MG",
      "local": "Castelli Master",
      "atracoes": "Capital Inicial",
      "descricao": "Uberlândia vai tremer com...",
      "link_bilheteria": "https://baladapp.com.br/...",
      "criado_em": "2026-06-17 14:11:59"
    }
  ]
}
```

---

### 2. Detalhes de um evento

```
GET /api/eventos/{id}
```

**Exemplo:**

```
GET /api/eventos/3
```

**Resposta (200):**

```json
{
  "id": 3,
  "nome": "Capital Inicial em Uberlândia",
  "data": "2026-07-03",
  "hora": "20:00",
  "cidade": "Uberlândia",
  "estado": "MG",
  "local": "Castelli Master",
  "atracoes": "Capital Inicial",
  "descricao": "Uberlândia vai tremer com um dos maiores nomes do rock nacional...",
  "link_bilheteria": "https://baladapp.com.br/pt-BR/evento/8395/comprar",
  "criado_em": "2026-06-17 14:11:59"
}
```

**Resposta (404):**

```json
{
  "erro": "Evento não encontrado"
}
```

---

### 3. Próximo evento

```
GET /api/proximo
```

Retorna o evento futuro mais próximo (data >= hoje).

**Resposta (200):**

```json
{
  "id": 3,
  "nome": "Capital Inicial em Uberlândia",
  "data": "2026-07-03",
  "hora": "20:00",
  "cidade": "Uberlândia",
  "estado": "MG",
  "local": "Castelli Master",
  "atracoes": "Capital Inicial",
  "descricao": "...",
  "link_bilheteria": "...",
  "criado_em": "2026-06-17 14:11:59"
}
```

Se não houver eventos futuros:

```json
{
  "mensagem": "Nenhum evento futuro encontrado"
}
```

---

### 4. Extrair dados de URL (opcional)

```
GET /api/extrair?url={url_da_bilheteria}
```

Extrai dados de uma URL de bilheteria (GuicheLive, Ticket360, Baladapp, MeuBilhete).

**Exemplo:**

```
GET /api/extrair?url=https://www.ticket360.com.br/evento/33224/ingressos-para-victor-e-leo-turne-essencia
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

## Campos do evento

| Campo | Tipo | Sempre presente? | Descrição |
|-------|------|-----------------|-----------|
| `id` | int | Sim | ID único do evento |
| `nome` | string | Sim | Nome do evento |
| `data` | string | Sim | Data em formato `YYYY-MM-DD` |
| `hora` | string | Não | Horário em formato `HH:MM` |
| `cidade` | string | Não | Cidade do evento |
| `estado` | string | Não | UF (2 letras maiúsculas) |
| `local` | string | Sim | Nome do local/venue |
| `atracoes` | string | Não | Lista de atrações |
| `descricao` | string | Não | Descrição do evento |
| `link_bilheteria` | string | Não | URL para compra de ingressos |
| `criado_em` | string | Sim | Timestamp de criação |

---

## Exemplos de código Python

### Listar todos os eventos

```python
import requests

resp = requests.get("http://localhost:3000/api/eventos")
dados = resp.json()

print(f"Total: {dados['total']} eventos")
for evento in dados["eventos"]:
    print(f"  - {evento['nome']} | {evento['data']} | {evento['local']}, {evento['cidade']}/{evento['estado']}")
```

### Buscar por cidade

```python
resp = requests.get("http://localhost:3000/api/eventos", params={
    "cidade": "Uberlândia"
})
for evento in resp.json()["eventos"]:
    print(f"{evento['nome']} em {evento['data']}")
```

### Buscar por mês

```python
resp = requests.get("http://localhost:3000/api/eventos", params={"mes": 7})
eventos_julho = resp.json()["eventos"]
```

### Pegar próximo evento

```python
resp = requests.get("http://localhost:3000/api/proximo")
proximo = resp.json()

if "nome" in proximo:
    print(f"Próximo show: {proximo['nome']}")
    print(f"Data: {proximo['data']}")
    print(f"Local: {proximo['local']}, {proximo['cidade']}/{proximo['estado']}")
    print(f"Ingressos: {proximo['link_bilheteria']}")
else:
    print(proximo.get("mensagem", "Nenhum evento encontrado"))
```

### Detalhes de um evento

```python
evento_id = 3
resp = requests.get(f"http://localhost:3000/api/eventos/{evento_id}")
evento = resp.json()

if "erro" not in evento:
    print(f"Evento: {evento['nome']}")
    print(f"Data: {evento['data']} às {evento['hora']}")
    print(f"Local: {evento['local']}")
    print(f"Cidade: {evento['cidade']}/{evento['estado']}")
    print(f"Atrações: {evento['atracoes']}")
    print(f"Descrição: {evento['descricao']}")
    print(f"Ingressos: {evento['link_bilheteria']}")
```

### Gerar resposta para o usuário (exemplo de integração)

```python
import requests

def responder_sobre_eventos(pergunta_usuario):
    """Exemplo: o bot analisa a pergunta e busca os dados na API."""

    # Pergunta: "Quais shows tem em Uberlândia?"
    if "uberlândia" in pergunta_usuario.lower():
        resp = requests.get("http://localhost:3000/api/eventos", params={"cidade": "Uberlândia"})
        eventos = resp.json()["eventos"]

        if not eventos:
            return "Não encontrei eventos em Uberlândia no momento."

        resposta = f"Encontrei {len(eventos)} eventos em Uberlândia:\n\n"
        for e in eventos:
            resposta += f"🎤 {e['nome']}\n"
            resposta += f"   📅 {e['data']} às {e['hora']}\n"
            resposta += f"   📍 {e['local']}\n"
            if e['link_bilheteria']:
                resposta += f"   🎫 {e['link_bilheteria']}\n"
            resposta += "\n"
        return resposta

    # Pergunta: "Qual o próximo show?"
    elif "próximo" in pergunta_usuario.lower() or "proximo" in pergunta_usuario.lower():
        resp = requests.get("http://localhost:3000/api/proximo")
        e = resp.json()

        if "nome" not in e:
            return e.get("mensagem", "Nenhum evento futuro encontrado.")

        return (
            f"🎤 O próximo evento é:\n\n"
            f"**{e['nome']}**\n"
            f"📅 {e['data']} às {e['hora']}\n"
            f"📍 {e['local']}, {e['cidade']}/{e['estado']}\n"
            f"🎫 {e['link_bilheteria']}\n"
        )

    # Pergunta genérica: lista todos
    else:
        resp = requests.get("http://localhost:3000/api/eventos")
        eventos = resp.json()["eventos"]

        resposta = f"Tempos {len(eventos)} eventos cadastrados:\n\n"
        for e in eventos:
            resposta += f"🎤 {e['nome']} — {e['data']} — {e['cidade']}/{e['estado']}\n"
        return resposta
```

---

## Observações importantes

1. **O app precisa estar rodando** para a API funcionar. Inicie com:
   ```bash
   cd /home/nando/app-triangulo && source .venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 3000
   ```

2. **Datas** vêm no formato `YYYY-MM-DD` (ISO). Para mostrar ao usuário em formato brasileiro, converta:
   ```python
   from datetime import datetime
   data_br = datetime.strptime(evento["data"], "%Y-%m-%d").strftime("%d/%m/%Y")
   ```

3. **Campos vazios** — `hora`, `cidade`, `estado`, `descricao`, `link_bilheteria` podem vir como string vazia `""`. Verifique antes de usar.

4. **Sem autenticação** — qualquer máquina na mesma rede pode consultar a API.

5. **O banco é SQLite** — se o app for reiniciado, os dados persistem no arquivo `eventos.db`. Se o arquivo for deletado, o seed recria com os 5 eventos de exemplo.
