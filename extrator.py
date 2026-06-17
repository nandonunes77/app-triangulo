"""
extrator.py — Extrai dados de eventos a partir de URLs de bilheterias.

Suporta:
- JSON-LD (Guiche Live, Ticket360)
- Jina AI Reader (Baladapp, Meu Bilhete)
- Fallback: meta tags OG
"""

import re
import json
from datetime import datetime
import requests

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4,
    "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
    "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}

UF_MAP = {
    "acre": "AC", "alagoas": "AL", "amapá": "AP", "amazonas": "AM",
    "bahia": "BA", "ceará": "CE", "distrito federal": "DF", "espírito santo": "ES",
    "goiás": "GO", "maranhão": "MA", "mato grosso": "MT", "mato grosso do sul": "MS",
    "minas gerais": "MG", "pará": "PA", "paraíba": "PB", "paraná": "PR",
    "pernambuco": "PE", "piauí": "PI", "rio de janeiro": "RJ",
    "rio grande do norte": "RN", "rio grande do sul": "RS", "rondônia": "RO",
    "roraima": "RR", "santa catarina": "SC", "são paulo": "SP",
    "sergipe": "SE", "tocantins": "TO",
}


# ─── Fetch helpers ───────────────────────────────────────


def fetch_html(url: str, timeout: int = 30) -> str:
    """Faz GET e retorna o HTML."""
    resp = requests.get(
        url, headers={"User-Agent": USER_AGENT}, timeout=timeout
    )
    resp.raise_for_status()
    return resp.text


def fetch_jina(url: str, timeout: int = 60) -> str:
    """Faz GET via Jina AI Reader e retorna markdown."""
    resp = requests.get(
        f"https://r.jina.ai/{url}",
        headers={
            "Accept": "text/plain",
            "X-Timeout": "30",
            "User-Agent": USER_AGENT,
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.text


# ─── JSON-LD extraction ─────────────────────────────────


def extrair_jsonld(html: str) -> dict | None:
    """Extrai dados de blocos JSON-LD com @type Event/MusicEvent."""
    matches = re.findall(
        r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
        html, re.DOTALL,
    )
    for m in matches:
        try:
            data = json.loads(m)
        except json.JSONDecodeError:
            continue

        # Pode ser dict ou lista
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            tipo = str(item.get("@type", ""))
            if "Event" in tipo:
                return parsear_evento_jsonld(item)
    return None


def parsear_evento_jsonld(data: dict) -> dict:
    """Mapeia campos do JSON-LD schema.org Event para o formato do app."""
    loc = data.get("location", {}) or {}
    addr = loc.get("address", {}) or {}
    offers = data.get("offers", {}) or {}

    # Preços — pode ser AggregateOffer ou Offer simples
    preco_min = offers.get("lowPrice") or offers.get("price")
    preco_max = offers.get("highPrice") or offers.get("price")

    # Data e hora
    start = data.get("startDate", "")
    data_iso = start[:10] if len(start) >= 10 else ""
    hora = ""
    if "T" in start:
        partes = start.split("T")
        if len(partes) > 1:
            hora = partes[1][:5]  # HH:MM

    # doorTime pode ter a hora de abertura
    door = data.get("doorTime", "")
    if door and "T" in door:
        hora_door = door.split("T")[1][:5]
        if hora_door:
            hora = hora_door

    # UF — pode vir como nome completo
    uf_raw = addr.get("addressRegion", "") or ""
    uf = UF_MAP.get(uf_raw.lower(), uf_raw.upper()[:2])

    # Setores
    setores = []
    offers_list = offers.get("offers", [])
    if isinstance(offers_list, list):
        for o in offers_list:
            if isinstance(o, dict) and o.get("name"):
                setores.append(o["name"])

    # performer pode ser dict ou lista
    performer = data.get("performer", {})
    if isinstance(performer, list) and performer:
        performer = performer[0]
    elif not isinstance(performer, dict):
        performer = {}

    return {
        "nome": data.get("name", ""),
        "data": data_iso,
        "hora": hora,
        "local": loc.get("name", ""),
        "cidade": addr.get("addressLocality", ""),
        "estado": uf,
        "descricao": data.get("description", ""),
        "atracoes": performer.get("name", ""),
    }


# ─── Markdown extraction (Jina AI) ──────────────────────


def extrair_markdown(md: str) -> dict:
    """Extrai dados de markdown retornado pelo Jina AI Reader."""
    resultado = {
        "nome": "", "data": "", "hora": "", "local": "",
        "cidade": "", "estado": "", "descricao": "", "atracoes": "",
    }

    # Título
    title = re.search(r"^Title:\s*(.+)$", md, re.MULTILINE)
    if title:
        resultado["nome"] = title.group(1).strip()

    # Data em portugues: "18 de setembro", "31 de julho"
    data_match = re.search(
        r"(\d{1,2})\s+de\s+(janeiro|fevereiro|março|abril|maio|junho|"
        r"julho|agosto|setembro|outubro|novembro|dezembro)",
        md, re.IGNORECASE,
    )
    if data_match:
        dia = int(data_match.group(1))
        mes = MESES.get(data_match.group(2).lower(), 0)
        if mes:
            # Assume 2026 como ano padrão para eventos
            resultado["data"] = f"2026-{mes:02d}-{dia:02d}"

    # Hora: "20h00", "20:00", "às 21h"
    hora_match = re.search(r"(\d{1,2})[h:](\d{2})", md)
    if hora_match:
        resultado["hora"] = f"{int(hora_match.group(1)):02d}:{hora_match.group(2)}"

    # Local — procura por linhas com "Local:" ou palavras-chave
    local_match = re.search(
        r"(?:local|local:|palco|arena|teatro|espaço|castelli)\s*[:\-]?\s*(.+)",
        md, re.IGNORECASE,
    )
    if local_match:
        resultado["local"] = local_match.group(1).strip()[:100]

    # Cidade/Estado — procura por padrão "Cidade - UF" ou "Cidade/UF"
    cidade_match = re.search(
        r"([A-ZÀ-Ú][a-zà-ú]+(?:\s+[A-ZÀ-Ú][a-zà-ú]+)*)\s*[-/]\s*([A-Z]{2})",
        md,
    )
    if cidade_match:
        resultado["cidade"] = cidade_match.group(1).strip()
        resultado["estado"] = cidade_match.group(2).upper()

    # Descrição — primeiros 300 chars do conteúdo após "Markdown Content:"
    content_match = re.search(r"Markdown Content:\s*(.*)", md, re.DOTALL)
    if content_match:
        texto = content_match.group(1).strip()
        # Remove linhas de setores e classificação
        texto = re.sub(r"\*\*[^*]+\*\*", "", texto)
        texto = re.sub(r"\n{2,}", "\n", texto).strip()
        resultado["descricao"] = texto[:500]

    return resultado


# ─── Detecção de fonte ───────────────────────────────────


def detectar_fonte(url: str) -> str:
    """Detecta qual site a URL pertence."""
    url_lower = url.lower()
    if "guichelive" in url_lower or "guicheweb" in url_lower:
        return "guiche_live"
    if "ticket360" in url_lower:
        return "ticket360"
    if "baladapp" in url_lower:
        return "baladapp"
    if "meubilhete" in url_lower:
        return "meu_bilhete"
    return "desconhecido"


# ─── Extrator principal ─────────────────────────────────


def extrair_evento(url: str) -> dict:
    """
    Extrai dados de um evento a partir da URL.
    Retorna dict com campos: nome, data, hora, local, cidade, estado, descricao, atracoes
    """
    fonte = detectar_fonte(url)

    # Sites com JSON-LD (Guiche Live, Ticket360)
    if fonte in ("guiche_live", "ticket360"):
        try:
            html = fetch_html(url)
            dados = extrair_jsonld(html)
            if dados:
                return {"sucesso": True, "fonte": fonte, **dados}
        except Exception as e:
            pass  # Fallback para Jina

    # Sites com SPA (Baladapp, Meu Bilhete) ou fallback
    try:
        md = fetch_jina(url)
        dados = extrair_markdown(md)
        if dados.get("nome"):
            return {"sucesso": True, "fonte": fonte, **dados}
    except Exception:
        pass

    # Último fallback: tentar JSON-LD em qualquer site
    try:
        html = fetch_html(url)
        dados = extrair_jsonld(html)
        if dados:
            return {"sucesso": True, "fonte": fonte, **dados}
    except Exception:
        pass

    return {
        "sucesso": False,
        "fonte": fonte,
        "erro": "Não foi possível extrair dados desta URL.",
        "nome": "", "data": "", "hora": "", "local": "",
        "cidade": "", "estado": "", "descricao": "", "atracoes": "",
    }
