#!/usr/bin/env python3
"""
Auto-Sync GitHub Profile Generator — Modelo 2 Oficial (V9.25 · Quadros Web)
Fetches pinned repositories, language stack distribution, and public stats from
the GitHub API (GraphQL + REST using standard GITHUB_TOKEN), renders pure-vector
Light & Dark SVGs matching the Quadros Web + Sinete Caligráfico YH identity,
and updates README.md with clickable <picture> light/dark blocks.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import textwrap
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "briito-yuri")
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
README_PATH = REPO_ROOT / "README.md"
SINETE_PATH_FILE = ASSETS_DIR / "sinete-path.txt"

PORTFOLIO_URL = "https://briito-yuri.github.io/brito-yuri/"
LINKEDIN_URL = "https://www.linkedin.com/in/yuri-h-santos/"
EMAIL_URL = "mailto:yusakibr.profissional@gmail.com"

# Clean Portuguese fallbacks ONLY when a pinned repo has no description on GitHub
KNOWN_FALLBACK_DESCS = {
    "psc-port-yard": "Sistema em Java puro para gestão de pátio portuário, API REST nativa, OOXML e AES-GCM.",
    "dynamic--island-macbook": "Ilha nativa para macOS acompanhando sessões do Codex e Antigravity, Finder, áudio e agenda.",
    "brito-yuri": "Portfólio pessoal Quadros Web em HTML, CSS e JavaScript puro com suporte a PT, EN e DE.",
    "rhsystemcollegeproject": "Sistema de RH e folha de pagamento em Java puro (HttpServer) com interface web em HTML, CSS e JS.",
    "taskbarled": "Utilitário leve de monitoramento visual de sistema na barra de tarefas.",
}

# Theme palettes matching V9.25 (Quadros Web Light & GitHub Dark)
THEMES = {
    "light": {
        "bg": "#ffffff",
        "card_bg": "#fff9e7",
        "card_stroke": "#142b5b",
        "sand_bg": "#eee7d6",
        "sand_stroke": "#cec5b0",
        "olive_bg": "#dce4ab",
        "olive_ink": "#626521",
        "olive_stroke": "#626521",
        "navy": "#142b5b",
        "ink": "#22281e",
        "muted": "#596054",
        "line": "#d5cebe",
        "shadow": "#cfd4dc",
        "link": "#142b5b",
        "btn_bg": "#f7f2e3",
        "btn_stroke": "#142b5b",
        "btn_primary_bg": "#142b5b",
        "btn_primary_fg": "#fff9e7",
        "bar_bg": "#142b5b",
        "bar_fg": "#ffffff",
        "badge_bg": "#dce4ab",
        "badge_fg": "#626521",
        "badge_stroke": "#626521",
        "sync_bg": "#142b5b",
        "sync_fg": "#dce4ab",
        "sync_stroke": "#142b5b",
        "code_bg": "#14254c",
        "code_bar": "#142b5b",
        "code_stroke": "#142b5b",
        "code_num": "#7892b8",
        "code_gold": "#e5be57",
        "code_olive": "#dce4ab",
        "code_blue": "#94c7fa",
        "code_cream": "#fff9e7",
        "code_dim": "#a3b4cf",
        "footer_bg": "#142b5b",
        "footer_stroke": "#142b5b",
        "footer_fg": "#fff9e7",
        "footer_sub": "#dce4ab",
        "footer_badge_bg": "#1c366e",
        "footer_badge_stroke": "#e5be57",
        "footer_badge_fg": "#e5be57",
        "sinete_dark": False,
        "lang_colors": ["#142b5b", "#c49228", "#626521", "#b63e2d", "#3b8744"],
    },
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#161b22",
        "card_stroke": "#30363d",
        "sand_bg": "#1c2128",
        "sand_stroke": "#30363d",
        "olive_bg": "#1e2718",
        "olive_ink": "#b8cf72",
        "olive_stroke": "#4b592c",
        "navy": "#142b5b",
        "ink": "#e6edf3",
        "muted": "#8b949e",
        "line": "#30363d",
        "shadow": "#090c10",
        "link": "#79c0ff",
        "btn_bg": "#21262d",
        "btn_stroke": "#30363d",
        "btn_primary_bg": "#142b5b",
        "btn_primary_fg": "#fff9e7",
        "bar_bg": "#142b5b",
        "bar_fg": "#fff9e7",
        "badge_bg": "#1e2718",
        "badge_fg": "#b8cf72",
        "badge_stroke": "#4b592c",
        "sync_bg": "#142b5b",
        "sync_fg": "#e5be57",
        "sync_stroke": "#e5be57",
        "code_bg": "#111a2e",
        "code_bar": "#142b5b",
        "code_stroke": "#30363d",
        "code_num": "#6e85a8",
        "code_gold": "#e5be57",
        "code_olive": "#dce4ab",
        "code_blue": "#94c7fa",
        "code_cream": "#fff9e7",
        "code_dim": "#9cb0cc",
        "footer_bg": "#142b5b",
        "footer_stroke": "#e5be57",
        "footer_fg": "#fff9e7",
        "footer_sub": "#dce4ab",
        "footer_badge_bg": "#0f2046",
        "footer_badge_stroke": "#e5be57",
        "footer_badge_fg": "#e5be57",
        "sinete_dark": True,
        "lang_colors": ["#58a6ff", "#e5be57", "#98c379", "#f07167", "#3fb950"],
    },
}

FONT_SERIF = "Georgia, 'Times New Roman', serif"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"


def api_headers(token: str) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-autosync",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def http_get_json(url: str, token: str):
    req = urllib.request.Request(url, headers=api_headers(token))
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_pinned_graphql(token: str) -> list[dict]:
    if not token:
        return []
    query = """
    query($login: String!) {
      user(login: $login) {
        pinnedItems(first: 3, types: REPOSITORY) {
          nodes {
            ... on Repository {
              name
              description
              url
              isPrivate
              stargazerCount
              primaryLanguage { name }
              languages(first: 4, orderBy: {field: SIZE, direction: DESC}) {
                nodes { name }
              }
              repositoryTopics(first: 4) {
                nodes { topic { name } }
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={**api_headers(token), "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        nodes = body.get("data", {}).get("user", {}).get("pinnedItems", {}).get("nodes", [])
        results = []
        for n in nodes:
            if not n or n.get("isPrivate"):
                continue
            langs = [l["name"] for l in (n.get("languages", {}).get("nodes") or []) if l and l.get("name")]
            if not langs and n.get("primaryLanguage") and n["primaryLanguage"].get("name"):
                langs = [n["primaryLanguage"]["name"]]
            results.append({
                "name": n["name"],
                "description": (n.get("description") or "").strip(),
                "url": n["url"],
                "languages": langs[:4],
                "stars": int(n.get("stargazerCount") or 0),
                "badge": "PINNED",
            })
        return results[:3]
    except Exception as exc:
        print(f"[warn] GraphQL pinnedItems fallback triggered: {exc}")
        return []


def fetch_pinned_html_names() -> list[str]:
    try:
        req = urllib.request.Request(
            f"https://github.com/{USERNAME}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        names = re.findall(r'class="repo"[^>]*>\s*([^<\s]+)\s*<', html)
        if not names:
            names = re.findall(rf'pinned-item-list-item.*?href="/{re.escape(USERNAME)}/([^"]+)"', html, re.S)
        # Preserve order & deduplicate
        seen, out = set(), []
        for nm in names:
            if nm not in seen:
                seen.add(nm)
                out.append(nm)
        return out[:3]
    except Exception as exc:
        print(f"[warn] Public pinned HTML fallback failed: {exc}")
        return []


def fetch_portfolio_meta(repo_name: str, token: str) -> dict:
    """Optional .portfolio.json in a repo's root overrides summary/stack/badge cleanly without reading README.md."""
    url = f"https://api.github.com/repos/{USERNAME}/{repo_name}/contents/.portfolio.json"
    headers = {**api_headers(token), "Accept": "application/vnd.github.raw+json"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            print(f"[warn] .portfolio.json check failed for {repo_name}: HTTP {exc.code}")
        return {}
    except Exception as exc:
        print(f"[warn] .portfolio.json parse skipped for {repo_name}: {exc}")
        return {}


def normalize_description(name: str, raw_desc: str | None, langs: list[str]) -> str:
    desc = re.sub(r"\s+", " ", (raw_desc or "").strip())
    if desc:
        return desc
    fallback = KNOWN_FALLBACK_DESCS.get(name.lower())
    if fallback:
        return fallback
    if langs:
        return f"Repositório público desenvolvido em {' · '.join(langs[:2])} no GitHub."
    return "Projeto público disponível neste repositório no GitHub."


def fetch_github_snapshot() -> dict:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    user = http_get_json(f"https://api.github.com/users/{USERNAME}", token)
    repos = http_get_json(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed",
        token,
    )

    repo_by_name = {}
    repo_langs_map = {}
    weighted_langs: dict[str, float] = {}
    total_stars = 0

    for r in repos:
        if r.get("fork"):
            continue
        rname = r["name"]
        repo_by_name[rname] = r
        total_stars += int(r.get("stargazers_count") or 0)
        if rname.lower() == USERNAME.lower():
            continue
        try:
            lmap = http_get_json(r["languages_url"], token)
        except Exception:
            lmap = {r["language"]: 10000} if r.get("language") else {}
        repo_langs_map[rname] = lmap
        # Cap each repo at 300 KB so large static HTML study dumps don't erase Java/Swift/SQL code
        tot_r = sum(lmap.values()) or 1
        scale = min(1.0, 300_000.0 / tot_r)
        for lang, bcount in lmap.items():
            weighted_langs[lang] = weighted_langs.get(lang, 0.0) + bcount * scale

    # Merge HTML + CSS cleanly into HTML/CSS if both exist
    if "HTML" in weighted_langs and "CSS" in weighted_langs:
        weighted_langs["HTML/CSS"] = weighted_langs.pop("HTML") + weighted_langs.pop("CSS")

    # Top 5 languages summing cleanly to 100%
    sorted_langs = sorted(weighted_langs.items(), key=lambda kv: -kv[1])[:5]
    tot_top = sum(v for _, v in sorted_langs) or 1.0
    raw_pcts = [(k, v / tot_top * 100.0) for k, v in sorted_langs]
    int_pcts = [max(1, int(round(p))) for _, p in raw_pcts] if raw_pcts else []
    if int_pcts:
        diff = 100 - sum(int_pcts)
        int_pcts[0] = max(1, int_pcts[0] + diff)
    stack_dist = [(raw_pcts[i][0], int_pcts[i]) for i in range(len(raw_pcts))]

    # Resolve 3 Pinned Repos (GraphQL -> HTML pinned -> Recent public repos)
    pinned = fetch_pinned_graphql(token)
    if not pinned:
        html_names = fetch_pinned_html_names()
        for nm in html_names:
            r = repo_by_name.get(nm)
            if not r:
                continue
            lmap = repo_langs_map.get(nm) or {}
            langs = [k for k, _ in sorted(lmap.items(), key=lambda kv: -kv[1])[:4]]
            if not langs and r.get("language"):
                langs = [r["language"]]
            pinned.append({
                "name": nm,
                "description": (r.get("description") or "").strip(),
                "url": r["html_url"],
                "languages": langs,
                "stars": int(r.get("stargazers_count") or 0),
                "badge": "PINNED",
            })

    # Fill up to 3 if user has fewer than 3 pinned repos
    seen_names = {p["name"] for p in pinned}
    for r in repos:
        if len(pinned) >= 3:
            break
        if r.get("fork") or r["name"].lower() == USERNAME.lower() or r["name"] in seen_names:
            continue
        lmap = repo_langs_map.get(r["name"]) or {}
        langs = [k for k, _ in sorted(lmap.items(), key=lambda kv: -kv[1])[:4]]
        if not langs and r.get("language"):
            langs = [r["language"]]
        pinned.append({
            "name": r["name"],
            "description": (r.get("description") or "").strip(),
            "url": r["html_url"],
            "languages": langs,
            "stars": int(r.get("stargazers_count") or 0),
            "badge": "PUBLIC",
        })
        seen_names.add(r["name"])

    for p in pinned:
        meta = fetch_portfolio_meta(p["name"], token)
        custom_desc = meta.get("resumo") or meta.get("description")
        custom_stack = meta.get("stack") or meta.get("languages")
        custom_badge = meta.get("badge") or meta.get("tag")
        if isinstance(custom_stack, list) and custom_stack:
            p["languages"] = [str(s).strip() for s in custom_stack if str(s).strip()][:4]
        if isinstance(custom_badge, str) and custom_badge.strip():
            p["badge"] = custom_badge.strip().upper()[:10]
        p["description"] = normalize_description(
            p["name"],
            custom_desc if isinstance(custom_desc, str) and custom_desc.strip() else p.get("description"),
            p.get("languages", []),
        )
        if not p["languages"]:
            p["languages"] = ["GitHub"]

    now_brt = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    return {
        "public_repos": int(user.get("public_repos") or len(repo_by_name)),
        "total_stars": total_stars,
        "pinned": pinned[:3],
        "stack": stack_dist,
        "synced_at": now_brt.strftime("%d/%m/%Y"),
    }


def wrap_lines(text: str, width: int, max_lines: int) -> list[str]:
    lines = textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False)
    if not lines:
        return [""]
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = kept[-1]
    if len(last) > width - 1:
        last = last[: width - 1].rstrip(" ,.;:-")
    kept[-1] = last.rstrip(" ,.;:-") + "…"
    return kept


def sinete_svg_group(x: float, y: float, size: float, dark: bool, brush_d: str) -> str:
    scale = size / 100.0
    bg = "#142b5b" if dark else "#fff9e7"
    outer = "#fff9e7" if dark else "#142b5b"
    gold = "#e5be57" if dark else "#c49228"
    ink = "#fff9e7" if dark else "#142b5b"
    return (
        f'<g transform="translate({x:.2f} {y:.2f}) scale({scale:.5f})">'
        f'<polygon points="28,6 72,6 94,28 94,72 72,94 28,94 6,72 6,28" fill="{bg}" stroke="{outer}" stroke-width="5.0" stroke-linejoin="miter"/>'
        f'<polygon points="31.5,13.5 68.5,13.5 86.5,31.5 86.5,68.5 68.5,86.5 31.5,86.5 13.5,68.5 13.5,31.5" fill="none" stroke="{gold}" stroke-width="2.2" stroke-linejoin="miter"/>'
        f'<g transform="translate(19.126 19.677) scale(0.183775)">'
        f'<path fill="{ink}" fill-rule="evenodd" d="{brush_d}"/>'
        f"</g></g>"
    )


def xml_attr(s: str) -> str:
    return escape(s, {'"': "&quot;", "'": "&apos;"})


def svg_wrap(w: int, h: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{xml_attr(label)}">\n'
        f"<title>{escape(label)}</title>\n"
        f"{body}\n</svg>\n"
    )


def render_hero(theme_name: str, brush_d: str) -> str:
    t = THEMES[theme_name]
    W, H = 896, 396
    parts = [f'<rect width="{W}" height="{H}" fill="none"/>']

    # Left Card: Profile + Destaques Rápidos (x=0, w=388, h=388)
    lw, ch = 388, 388
    parts.append(f'<rect x="4" y="4" width="{lw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>')
    parts.append(f'<rect x="0" y="0" width="{lw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.3"/>')
    parts.append(sinete_svg_group(20, 20, 62, t["sinete_dark"], brush_d))
    parts.append(f'<text x="94" y="47" font-family="{FONT_SERIF}" font-size="27" font-weight="700" fill="{t["ink"]}">Yuri Henrique</text>')
    parts.append(f'<text x="94" y="66" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["olive_ink"]}">Desenvolvedor Back-end</text>')
    parts.append(f'<text x="94" y="81" font-family="{FONT_MONO}" font-size="10" fill="{t["muted"]}">@ Acelera Hub · Java &amp; SQL</text>')
    parts.append(f'<line x1="20" y1="98" x2="{lw-20}" y2="98" stroke="{t["line"]}" stroke-width="1"/>')

    bio_lines = [
        "Estudante de Sistemas de Informação (Cesmac).",
        "Uno vivência real em análise operacional e logística",
        "com engenharia back-end limpa, previsível e",
        "confiável em Java e SQL.",
    ]
    by = 120
    for bl in bio_lines:
        parts.append(f'<text x="20" y="{by}" font-family="{FONT_SANS}" font-size="13.2" fill="{t["ink"]}">{escape(bl)}</text>')
        by += 19

    # Destaques Rápidos box
    dx, dy, dw, dh = 20, 204, lw - 40, 164
    parts.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" rx="3" fill="{t["sand_bg"]}" stroke="{t["sand_stroke"]}" stroke-width="1"/>')
    parts.append(f'<text x="{dx+14}" y="{dy+22}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{t["olive_ink"]}" letter-spacing="0.4">DESTAQUES RÁPIDOS</text>')
    facts = [
        ("Local", "Maceió/AL · Remoto", True),
        ("Formação", "Sistemas de Informação · Cesmac", False),
        ("Idiomas", "PT Nativo · EN B2 · DE Pré-A1", False),
        ("Foco", "Java · APIs REST · SQL · Git", False),
    ]
    fy = dy + 48
    for idx, (fk, fv, bold_val) in enumerate(facts):
        if idx > 0:
            parts.append(f'<line x1="{dx+14}" y1="{fy-19}" x2="{dx+dw-14}" y2="{fy-19}" stroke="{t["line"]}" stroke-width="1"/>')
        parts.append(f'<text x="{dx+14}" y="{fy}" font-family="{FONT_MONO}" font-size="10.5" fill="{t["muted"]}">{escape(fk)}</text>')
        fw_attr = "700" if bold_val else "400"
        fcol = t["ink"] if bold_val else t["ink"]
        parts.append(f'<text x="{dx+88}" y="{fy}" font-family="{FONT_SANS}" font-size="12" font-weight="{fw_attr}" fill="{fcol}">{escape(fv)}</text>')
        fy += 32

    # Right Card: PerfilYuri.java (x=404, w=488, h=388)
    rx, rw = 404, 488
    parts.append(f'<rect x="{rx+4}" y="4" width="{rw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>')
    parts.append(f'<rect x="{rx}" y="0" width="{rw}" height="{ch}" rx="4" fill="{t["code_bg"]}" stroke="{t["code_stroke"]}" stroke-width="1.3"/>')
    parts.append(f'<rect x="{rx}" y="0" width="{rw}" height="32" rx="4" fill="{t["code_bar"]}"/>')
    parts.append(f'<rect x="{rx}" y="24" width="{rw}" height="8" fill="{t["code_bar"]}"/>')
    # Traffic light dots
    for di, dcol in enumerate(["#d77a2a", "#e5be57", "#6fb86e"]):
        parts.append(f'<circle cx="{rx+18+di*12}" cy="16" r="3.6" fill="{dcol}"/>')
    parts.append(f'<text x="{rx+58}" y="20" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t["code_gold"]}">PerfilYuri.java</text>')
    parts.append(f'<rect x="{rx+rw-112}" y="7" width="98" height="18" rx="2" fill="none" stroke="{t["code_gold"]}" stroke-width="1"/>')
    parts.append(f'<text x="{rx+rw-63}" y="19.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{t["code_gold"]}">JDK 21 · JAVA</text>')

    code_lines = [
        ("package dev.yuri.portfolio;", t["code_dim"], "400"),
        ("public final class PerfilYuri {", t["code_gold"], "700"),
        ('  String nome     = "Yuri Henrique";', t["code_cream"], "400"),
        ('  String cargo    = "Desenvolvedor Back-end @ Acelera Hub";', t["code_cream"], "400"),
        ('  String formacao = "Sistemas de Informação · Cesmac";', t["code_cream"], "400"),
        ('  List<String> core     = List.of("Java", "REST", "SQL", "Git");', t["code_blue"], "400"),
        ('  List<String> web      = List.of("HTML", "CSS", "JavaScript");', t["code_blue"], "400"),
        ('  List<String> emEstudo = List.of("Spring Boot", "Docker");', t["code_blue"], "400"),
        ('  List<String> fluxoIA  = List.of("Claude", "Codex", "Antigravity");', t["code_olive"], "400"),
        ("  Map<String, String> idiomas = Map.of(", t["code_gold"], "400"),
        ('    "PT", "Nativo", "EN", "B2", "DE", "Pré-A1"', t["code_cream"], "400"),
        ("  );", t["code_gold"], "400"),
        ("  List<String> projetosDestaque() {", t["code_gold"], "700"),
        ('    return List.of("psc-port-yard",', t["code_olive"], "400"),
        ('      "dynamic--island-macbook", "painel-atencao-primaria");', t["code_olive"], "400"),
        ("  }", t["code_gold"], "700"),
        ("  String filosofia() {", t["code_gold"], "700"),
        ('    return "Regras reais em sistemas claros.";', t["code_cream"], "400"),
        ("  }", t["code_gold"], "700"),
        ("}", t["code_gold"], "700"),
    ]
    cy = 52.0
    for idx, (line, col, weight) in enumerate(code_lines, start=1):
        parts.append(f'<text x="{rx+14}" y="{cy:.1f}" font-family="{FONT_MONO}" font-size="9.6" fill="{t["code_num"]}">{idx:02d}</text>')
        parts.append(f'<text x="{rx+34}" y="{cy:.1f}" font-family="{FONT_MONO}" font-size="9.8" font-weight="{weight}" xml:space="preserve" fill="{col}">{escape(line)}</text>')
        cy += 17.0

    return svg_wrap(W, H, "\n".join(parts), "Yuri Henrique — Perfil Back-end & PerfilYuri.java")


def render_action_button(theme_name: str, w: int, label: str, primary: bool, pad_right: int = 8) -> str:
    t = THEMES[theme_name]
    H = 44
    bw = w - pad_right
    bg = t["btn_primary_bg"] if primary else t["btn_bg"]
    fg = t["btn_primary_fg"] if primary else t["ink"]
    stroke = t["code_gold"] if (primary and theme_name == "dark") else (t["card_stroke"] if not primary else t["btn_primary_bg"])
    parts = [
        f'<rect width="{w}" height="{H}" fill="none"/>',
        f'<rect x="3" y="5" width="{bw-3}" height="34" rx="3" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="2" width="{bw-3}" height="34" rx="3" fill="{bg}" stroke="{stroke}" stroke-width="1.2"/>',
        f'<text x="{(bw-3)/2:.1f}" y="23.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="13" font-weight="700" fill="{fg}">{escape(label)}</text>',
    ]
    return svg_wrap(w, H, "\n".join(parts), label)


def render_bento_header(theme_name: str) -> str:
    t = THEMES[theme_name]
    W, H = 896, 36
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<text x="0" y="26" font-family="{FONT_SERIF}" font-size="19" font-weight="700" fill="{t["ink"] if theme_name == "dark" else t["navy"]}">Repositórios &amp; Projetos Pinados</text>',
        f'<text x="454" y="26" font-family="{FONT_SERIF}" font-size="19" font-weight="700" fill="{t["ink"] if theme_name == "dark" else t["navy"]}">Métricas &amp; Ecossistema</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), "Repositórios Pinados e Métricas")


def render_pinned_card(theme_name: str, repo: dict, h: int) -> str:
    t = THEMES[theme_name]
    W, H = 452, h
    cw, ch = 436, h - 10
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.2"/>',
    ]
    # Repo title + badge
    title = repo["name"]
    if len(title) > 28:
        title = title[:27] + "…"
    parts.append(f'<text x="16" y="25" font-family="{FONT_MONO}" font-size="13" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">▸ {escape(title)}</text>')
    badge_txt = repo.get("badge", "PINNED")
    bw = 66
    parts.append(f'<rect x="{cw - bw - 14}" y="11" width="{bw}" height="19" rx="2" fill="{t["badge_bg"]}" stroke="{t["badge_stroke"]}" stroke-width="1"/>')
    parts.append(f'<text x="{cw - bw/2 - 14:.1f}" y="24" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{t["badge_fg"]}">{escape(badge_txt)}</text>')

    # Wrapped 2-line description
    dlines = wrap_lines(repo["description"], width=58, max_lines=2)
    dy = 48
    for dl in dlines:
        parts.append(f'<text x="16" y="{dy}" font-family="{FONT_SANS}" font-size="12.5" fill="{t["ink"]}">{escape(dl)}</text>')
        dy += 18

    # Divider + bottom stack & CTA
    bot_y = ch - 14
    parts.append(f'<line x1="16" y1="{bot_y-16}" x2="{cw-16}" y2="{bot_y-16}" stroke="{t["line"]}" stroke-width="1"/>')
    stack_str = " · ".join(repo.get("languages", ["GitHub"])[:4])
    if len(stack_str) > 38:
        stack_str = stack_str[:37] + "…"
    parts.append(f'<text x="16" y="{bot_y}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["olive_ink"]}">{escape(stack_str)}</text>')
    parts.append(f'<text x="{cw-16}" y="{bot_y}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["link"]}">ver código ↗</text>')
    return svg_wrap(W, H, "\n".join(parts), f"{repo['name']} — {repo['description']}")


def render_stats_card(theme_name: str, snap: dict) -> str:
    t = THEMES[theme_name]
    W, H = 444, 134
    cw, ch = 440, 124
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="5" y="3" width="{cw-2}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.2"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="28" rx="4" fill="{t["bar_bg"]}"/>',
        f'<rect x="2" y="20" width="{cw-2}" height="8" fill="{t["bar_bg"]}"/>',
        f'<text x="16" y="18" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{t["bar_fg"]}">github-stats · quadros web ({theme_name})</text>',
        f'<text x="{cw-14}" y="18" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{t["code_gold"]}">AUTO-SYNC</text>',
    ]
    rows = [
        ("Repositórios públicos", f'{snap["public_repos"]:02d} publicados'),
        ("Foco principal", "Java Back-end & SQL"),
        ("Formação", "Sistemas de Informação · Cesmac"),
        ("Experiência", "TI + Ops + Back-end"),
    ]
    ry = 48
    for k, v in rows:
        parts.append(f'<text x="16" y="{ry}" font-family="{FONT_SANS}" font-size="12" fill="{t["muted"]}">{escape(k)}</text>')
        parts.append(f'<text x="182" y="{ry}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">{escape(v)}</text>')
        ry += 21
    return svg_wrap(W, H, "\n".join(parts), f"GitHub Stats — {snap['public_repos']} repositórios públicos")


def render_stack_card(theme_name: str, snap: dict) -> str:
    t = THEMES[theme_name]
    W, H = 444, 142
    cw, ch = 440, 132
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="5" y="3" width="{cw-2}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="{ch}" rx="4" fill="{t["sand_bg"]}" stroke="{t["sand_stroke"]}" stroke-width="1.2"/>',
        f'<text x="16" y="23" font-family="{FONT_SERIF}" font-size="14.5" font-weight="700" fill="{t["ink"] if theme_name == "dark" else t["navy"]}">Distribuição de Stack &amp; Estudo</text>',
        f'<rect x="{cw-148}" y="9" width="134" height="19" rx="2" fill="{t["sync_bg"]}" stroke="{t["sync_stroke"]}" stroke-width="1"/>',
        f'<text x="{cw-81}" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="700" fill="{t["sync_fg"]}">AUTO-SYNC · GITHUB API</text>',
    ]
    stack = snap["stack"] or [("Java", 40), ("SQL", 25), ("HTML/CSS", 20), ("JavaScript", 15)]
    bar_w = cw - 34
    bx = 16.0
    colors = t["lang_colors"]
    gap = 2.0
    usable = bar_w - gap * max(0, len(stack) - 1)
    for i, (lname, pct) in enumerate(stack):
        seg_w = max(8.0, usable * (pct / 100.0))
        if i == len(stack) - 1:
            seg_w = max(8.0, (16.0 + bar_w) - bx)
        parts.append(f'<rect x="{bx:.1f}" y="36" width="{seg_w:.1f}" height="12" rx="2" fill="{colors[i % len(colors)]}"/>')
        bx += seg_w + gap

    # Legend (up to 5 items across 2 clean rows)
    for i, (lname, pct) in enumerate(stack[:5]):
        col = i % 3
        row = i // 3
        lx = 16 + col * 136
        ly = 66 + row * 21
        parts.append(f'<rect x="{lx}" y="{ly-8}" width="9" height="9" rx="2" fill="{colors[i % len(colors)]}"/>')
        parts.append(f'<text x="{lx+14}" y="{ly}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["ink"]}">{escape(lname)} {pct}%</text>')

    parts.append(f'<line x1="16" y1="102" x2="{cw-16}" y2="102" stroke="{t["line"]}" stroke-width="1"/>')
    parts.append(f'<text x="16" y="119" font-family="{FONT_MONO}" font-size="9.5" fill="{t["muted"]}">↻ Atualizado via GitHub Actions ({snap["synced_at"]})</text>')
    return svg_wrap(W, H, "\n".join(parts), "Distribuição real de linguagens sincronizada via GitHub API")


def render_ia_card(theme_name: str) -> str:
    t = THEMES[theme_name]
    W, H = 444, 118
    cw, ch = 440, 108
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="5" y="3" width="{cw-2}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="{ch}" rx="4" fill="{t["olive_bg"]}" stroke="{t["olive_stroke"]}" stroke-width="1.2"/>',
        f'<text x="16" y="24" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t["olive_ink"]}">Fluxo com Agentes de IA</text>',
        f'<text x="16" y="45" font-family="{FONT_SANS}" font-size="12.2" fill="{t["ink"]}">Claude · Codex · Antigravity — apoio em front-end, design no</text>',
        f'<text x="16" y="62" font-family="{FONT_SANS}" font-size="12.2" fill="{t["ink"]}">FigCraft, animações 60fps e revisão de código.</text>',
        f'<line x1="16" y1="75" x2="{cw-16}" y2="75" stroke="{t["olive_stroke"]}" stroke-opacity="0.35" stroke-width="1"/>',
        f'<text x="16" y="93" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">Spring Boot &amp; Docker: em trilha contínua</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), "Fluxo com Agentes de IA — Claude, Codex e Antigravity")


def render_trajectory_strip(theme_name: str) -> str:
    t = THEMES[theme_name]
    W, H = 896, 86
    cw, ch = 892, 78
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.2"/>',
        f'<text x="18" y="26" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">TRAJETÓRIA:  Acelera Hub (Back-end · Atual)  →  Grupo VTF (Logística)  →  Fagundes (Fast2mine · 3a 5m)  →  SESI (TI)</text>',
        f'<line x1="18" y1="40" x2="{cw-18}" y2="40" stroke="{t["line"]}" stroke-width="1"/>',
        f'<text x="18" y="60" font-family="{FONT_MONO}" font-size="11" fill="{t["ink"]}">IDIOMAS:  BR Português (Nativo)   ·   UK Inglês (B2 / aprendendo)   ·   DE Alemão (Pré-A1 / aprendendo)</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), "Trajetória profissional e idiomas")


def render_footer(theme_name: str, brush_d: str) -> str:
    t = THEMES[theme_name]
    W, H = 896, 66
    cw, ch = 892, 60
    badge_lbl = "SINETE ESCURO · DARK" if theme_name == "dark" else "PORTFÓLIO · QUADROS WEB"
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["footer_bg"]}" stroke="{t["footer_stroke"]}" stroke-width="1.3"/>',
        sinete_svg_group(16, 9, 42, True, brush_d),
        f'<text x="72" y="27" font-family="{FONT_SERIF}" font-size="15.5" font-weight="700" fill="{t["footer_fg"]}">Yuri Henrique · Portfólio Quadros Web (PT / EN / DE)</text>',
        f'<text x="72" y="45" font-family="{FONT_MONO}" font-size="10.2" fill="{t["footer_sub"]}">briito-yuri.github.io/brito-yuri  ·  linkedin.com/in/yuri-h-santos  ·  yusakibr.profissional@gmail.com</text>',
        f'<rect x="{cw-182}" y="18" width="166" height="24" rx="2" fill="{t["footer_badge_bg"]}" stroke="{t["footer_badge_stroke"]}" stroke-width="1"/>',
        f'<text x="{cw-99}" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{t["footer_badge_fg"]}">{badge_lbl}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), "Yuri Henrique — Portfólio Quadros Web")


def picture_tag(name: str, alt: str, width: str = "100%") -> str:
    safe_alt = escape(alt, {'"': "&quot;"})
    return (
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
        f'<source media="(prefers-color-scheme: light)" srcset="assets/{name}-light.svg">'
        f'<img src="assets/{name}-light.svg" width="{width}" align="top" alt="{safe_alt}">'
        f'</picture>'
    )


def build_readme(snap: dict) -> str:
    p1, p2, p3 = snap["pinned"][0], snap["pinned"][1], snap["pinned"][2]
    alt1 = f'{p1["name"]} — {p1["description"]}'
    alt2 = f'{p2["name"]} — {p2["description"]}'
    alt3 = f'{p3["name"]} — {p3["description"]}'
    alt_stats = f'GitHub Stats — {snap["public_repos"]} repositórios públicos'
    lines = [
        f'<div>{picture_tag("hero", "Yuri Henrique — Desenvolvedor Back-end na Acelera Hub e PerfilYuri.java", "100%")}</div>',
        f'<div><a href="{PORTFOLIO_URL}">{picture_tag("btn-portfolio", "Abrir Portfólio Quadros Web", "33.3%")}</a><a href="{LINKEDIN_URL}">{picture_tag("btn-linkedin", "LinkedIn de Yuri Henrique", "33.3%")}</a><a href="{EMAIL_URL}">{picture_tag("btn-email", "Enviar e-mail para Yuri Henrique", "33.3%")}</a></div>',
        f'<div>{picture_tag("bento-header", "Repositórios Pinados e Métricas", "100%")}</div>',
        "<!-- PINNED:START -->",
        f'<div><a href="{p1["url"]}">{picture_tag("pinned-1", alt1, "50.4%")}</a>{picture_tag("stats", alt_stats, "49.6%")}</div>',
        f'<div><a href="{p2["url"]}">{picture_tag("pinned-2", alt2, "50.4%")}</a>{picture_tag("stack", "Distribuição de Stack atualizada via GitHub API", "49.6%")}</div>',
        f'<div><a href="{p3["url"]}">{picture_tag("pinned-3", alt3, "50.4%")}</a>{picture_tag("ia", "Fluxo com Agentes de IA — Claude, Codex e Antigravity", "49.6%")}</div>',
        "<!-- PINNED:END -->",
        f'<div>{picture_tag("trajectory", "Trajetória profissional e idiomas", "100%")}</div>',
        f'<div><a href="{PORTFOLIO_URL}">{picture_tag("footer", "Yuri Henrique — Portfólio Quadros Web (PT / EN / DE)", "100%")}</a></div>',
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    brush_d = SINETE_PATH_FILE.read_text(encoding="utf-8").strip()
    snap = fetch_github_snapshot()

    print(f"Synced @{USERNAME}: public_repos={snap['public_repos']}, synced_at={snap['synced_at']}")
    print("Pinned repos:", [(p["name"], p["languages"]) for p in snap["pinned"]])
    print("Stack distribution:", snap["stack"])

    p1, p2, p3 = snap["pinned"][0], snap["pinned"][1], snap["pinned"][2]

    for mode in ("light", "dark"):
        (ASSETS_DIR / f"hero-{mode}.svg").write_text(render_hero(mode, brush_d), encoding="utf-8")
        (ASSETS_DIR / f"btn-portfolio-{mode}.svg").write_text(
            render_action_button(mode, 298, "Portfólio Quadros Web ↗", primary=True, pad_right=8),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"btn-linkedin-{mode}.svg").write_text(
            render_action_button(mode, 299, "LinkedIn ↗", primary=False, pad_right=8),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"btn-email-{mode}.svg").write_text(
            render_action_button(mode, 299, "E-mail profissional ↗", primary=False, pad_right=0),
            encoding="utf-8",
        )
        (ASSETS_DIR / f"bento-header-{mode}.svg").write_text(render_bento_header(mode), encoding="utf-8")
        (ASSETS_DIR / f"pinned-1-{mode}.svg").write_text(render_pinned_card(mode, p1, 134), encoding="utf-8")
        (ASSETS_DIR / f"stats-{mode}.svg").write_text(render_stats_card(mode, snap), encoding="utf-8")
        (ASSETS_DIR / f"pinned-2-{mode}.svg").write_text(render_pinned_card(mode, p2, 142), encoding="utf-8")
        (ASSETS_DIR / f"stack-{mode}.svg").write_text(render_stack_card(mode, snap), encoding="utf-8")
        (ASSETS_DIR / f"pinned-3-{mode}.svg").write_text(render_pinned_card(mode, p3, 118), encoding="utf-8")
        (ASSETS_DIR / f"ia-{mode}.svg").write_text(render_ia_card(mode), encoding="utf-8")
        (ASSETS_DIR / f"trajectory-{mode}.svg").write_text(render_trajectory_strip(mode), encoding="utf-8")
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(render_footer(mode, brush_d), encoding="utf-8")

    README_PATH.write_text(build_readme(snap), encoding="utf-8")
    print("Generated 26 Light/Dark SVGs + updated README.md cleanly!")


if __name__ == "__main__":
    main()
