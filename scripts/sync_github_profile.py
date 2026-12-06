#!/usr/bin/env python3
"""
Auto-Sync Multilingual GitHub Profile Generator — Modelo 2 Oficial (V9.26 · Quadros Web)
Generates Light & Dark pure-vector SVGs + clickable <picture> READMEs in 4 languages:
  - README.md     (English — Official Default)
  - README.pt.md  (Português)
  - README.de.md  (Deutsch)
  - README.fr.md  (Français)

Uses GITHUB_TOKEN for the public profile and an optional PROFILE_STACK_TOKEN
to include private repository languages in the aggregate stack chart.
Caches assets/snapshot.json for offline previews and public-only syncs.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from itertools import count
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "briito-yuri")
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
SINETE_PATH_FILE = ASSETS_DIR / "sinete-path.txt"
SNAPSHOT_FILE = ASSETS_DIR / "snapshot.json"

PORTFOLIO_BASE = "https://briito-yuri.github.io/brito-yuri/"
LINKEDIN_URL = "https://www.linkedin.com/in/yuri-h-santos/"
EMAIL_URL = "mailto:yusakibr.profissional@gmail.com"

LANG_ORDER = ["en", "pt", "de", "fr"]
README_FILES = {
    "en": "README.md",
    "pt": "README.pt.md",
    "de": "README.de.md",
    "fr": "README.fr.md",
}

# Clean per-language fallbacks when a pinned repo has no .portfolio.json / description
KNOWN_FALLBACK_DESCS = {
    "psc-port-yard": {
        "en": "Pure Java port-yard management system with native REST API, OOXML reports, and AES-GCM persistence.",
        "pt": "Sistema em Java puro para gestão de pátio portuário, API REST nativa, OOXML e AES-GCM.",
        "de": "Reines Java-System zur Hafenterminal-Verwaltung mit nativer REST-API, OOXML und AES-GCM.",
        "fr": "Système en Java pur pour la gestion de terminal portuaire avec API REST native, OOXML et AES-GCM.",
    },
    "dynamic--island-macbook": {
        "en": "Native macOS panel tracking active Codex & Antigravity sessions, Finder drops, audio, and calendar.",
        "pt": "Ilha nativa para macOS acompanhando sessões do Codex e Antigravity, Finder, áudio e agenda.",
        "de": "Natives macOS-Panel für aktive Codex- & Antigravity-Sitzungen, Finder-Dateien, Audio und Kalender.",
        "fr": "Panneau natif macOS suivant les sessions Codex & Antigravity, fichiers Finder, audio et calendrier.",
    },
    "rhsystemcollegeproject": {
        "en": "Full-stack HR & payroll management system in pure Java (HttpServer) with a blueprint HTML/CSS/JS UI.",
        "pt": "Sistema de RH e folha de pagamento em Java puro (HttpServer) com interface em HTML, CSS e JS.",
        "de": "Full-Stack-HR- & Gehaltsabrechnungssystem in reinem Java (HttpServer) mit HTML/CSS/JS-Oberfläche.",
        "fr": "Système RH et paie en Java pur (HttpServer) avec interface web en HTML, CSS et JavaScript.",
    },
    "brito-yuri": {
        "en": "Personal portfolio in vanilla HTML, CSS, and JS with 60fps animations and PT/EN/DE support.",
        "pt": "Portfólio pessoal Quadros Web em HTML, CSS e JS puro com animações 60fps e suporte a PT, EN e DE.",
        "de": "Persönliches Portfolio in reinem HTML, CSS und JS mit 60fps-Animationen in PT, EN und DE.",
        "fr": "Portfolio personnel en HTML, CSS et JS pur avec animations 60fps en PT, EN et DE.",
    },
    "languagestudy": {
        "en": "Unified study hub for German (V10 with HD audio & exercises) and British English from Pre-A1 to C2.",
        "pt": "Central de estudo de Alemão (V10 com áudios HD e exercícios) e Inglês Britânico do Pré-A1 ao C2.",
        "de": "Zentrale Lernplattform für Deutsch (V10 mit HD-Audio & Übungen) und Britisches Englisch (Vor-A1–C2).",
        "fr": "Hub d'étude unifié pour l'allemand (V10 avec audio HD et exercices) et l'anglais britannique (Pré-A1 à C2).",
    },
    "dashboardrms-js": {
        "en": "Static primary-healthcare funding dashboard for all 102 Alagoas municipalities (31 periods) with Excel & A4 PDF export.",
        "pt": "Dashboard estático de financiamento da Atenção Primária (102 municípios de Alagoas, 31 competências) com Excel e PDF A4.",
        "de": "Statisches Gesundheitsfinanzierungs-Dashboard für alle 102 Gemeinden in Alagoas (31 Zeiträume) mit Excel- & A4-PDF-Export.",
        "fr": "Tableau de bord statique de financement de la santé primaire (102 communes d'Alagoas, 31 périodes) avec export Excel et PDF A4.",
    },
    "fnssystem": {
        "en": "Local Java 17 + SQLite platform reconciling 452,922 FNS health transfers (2004–2026) with REST API, IBGE map, and A4 PDFs.",
        "pt": "Plataforma em Java 17 + SQLite reconciliando 452.922 repasses do FNS (2004–2026) com API REST, mapa IBGE e PDFs A4.",
        "de": "Lokale Java-17- & SQLite-Plattform für 452.922 FNS-Transfers (2004–2026) mit REST-API, IBGE-Karte und A4-PDF-Dossiers.",
        "fr": "Plateforme locale Java 17 + SQLite réconciliant 452 922 transferts FNS (2004–2026) avec API REST, carte IBGE et PDF A4.",
    },
}

LOCALE = {
    "en": {
        "nav_pill": "EN · English",
        "nav_active": "EN · Active",
        "portfolio_url": f"{PORTFOLIO_BASE}?lang=en",
        "role": "Back-end Developer",
        "subrole": "@ Acelera Hub · Java & SQL",
        "bio": [
            "Information Systems undergraduate (Cesmac).",
            "Combining real-world operations & logistics",
            "experience with clean, predictable back-end",
            "engineering in Java and SQL.",
        ],
        "highlights_title": "QUICK HIGHLIGHTS",
        "facts": [
            ("Location", "Maceió, BR · Remote", True),
            ("Degree", "Information Systems · Cesmac", False),
            ("Languages", "PT Native · EN B2 · DE Pre-A1", False),
            ("Focus", "Java · REST APIs · SQL · Git", False),
        ],
        "code_file": "YuriProfile.java",
        "code_lines": [
            ("package dev.yuri.portfolio;", "dim", "400"),
            ("public final class YuriProfile {", "gold", "700"),
            ('  String name   = "Yuri Henrique";', "cream", "400"),
            ('  String role   = "Back-end Developer @ Acelera Hub";', "cream", "400"),
            ('  String degree = "Information Systems · Cesmac";', "cream", "400"),
            ('  List<String> core     = List.of("Java", "REST", "SQL", "Git");', "blue", "400"),
            ('  List<String> web      = List.of("HTML", "CSS", "JavaScript");', "blue", "400"),
            ('  List<String> studying = List.of("Spring Boot", "Docker");', "blue", "400"),
            ('  List<String> aiTools  = List.of("Claude", "Codex", "Antigravity");', "olive", "400"),
            ("  Map<String, String> languages = Map.of(", "gold", "400"),
            ('    "PT", "Native", "EN", "B2", "DE", "Pre-A1"', "cream", "400"),
            ("  );", "gold", "400"),
            ("  List<String> featuredProjects() {", "gold", "700"),
            ('    return List.of("FNSSystem", "psc-port-yard",', "olive", "400"),
            ('      "dynamic--island-macbook", "DashBoardRms-JS");', "olive", "400"),
            ("  }", "gold", "700"),
            ("  String philosophy() {", "gold", "700"),
            ('    return "Real-world rules in clear systems.";', "cream", "400"),
            ("  }", "gold", "700"),
            ("}", "gold", "700"),
        ],
        "btn_portfolio": "Quadros Web Portfolio ↗",
        "btn_linkedin": "LinkedIn ↗",
        "btn_email": "Work Email ↗",
        "bento_left": "Pinned Repositories",
        "bento_right": "Metrics & Ecosystem",
        "view_code": "view code ↗",
        "stats_rows": lambda n: [
            ("Public repositories", f"{n:02d} published"),
            ("Core focus", "Java Back-end & SQL"),
            ("Education", "Information Systems · Cesmac"),
            ("Background", "IT + Ops + Back-end"),
        ],
        "stack_title": "Stack & Study Distribution",
        "sync_note": lambda dt: f"↻ Stack updated on {dt}",
        "ia_title": "AI Agent Workflow",
        "ia_l1": "Claude · Codex · Antigravity — front-end support, FigCraft",
        "ia_l2": "design prototyping, 60fps animations, and code review.",
        "ia_foot": "Spring Boot & Docker: continuous study track",
        "traj_line": "CAREER:  Acelera Hub (Back-end · Current)  →  Grupo VTF (Logistics)  →  Fagundes (Fast2mine · 3y 5m)  →  SESI (IT)",
        "lang_line": "LANGUAGES:  BR Portuguese (Native)   ·   UK English (B2 / learning)   ·   DE German (Pre-A1 / learning)",
        "footer_title": "Yuri Henrique · Quadros Web Portfolio (PT / EN / DE)",
        "footer_badge_light": "PORTFOLIO · QUADROS WEB",
        "footer_badge_dark": "DARK SEAL · QUADROS WEB",
        "fallback_lang": lambda ls: f"Public repository built with {' · '.join(ls[:2])} on GitHub.",
        "fallback_empty": "Public project available in this GitHub repository.",
    },
    "pt": {
        "nav_pill": "PT · Português",
        "nav_active": "PT · Ativo",
        "portfolio_url": PORTFOLIO_BASE,
        "role": "Desenvolvedor Back-end",
        "subrole": "@ Acelera Hub · Java & SQL",
        "bio": [
            "Estudante de Sistemas de Informação (Cesmac).",
            "Uno vivência real em análise operacional e logística",
            "com engenharia back-end limpa, previsível e",
            "confiável em Java e SQL.",
        ],
        "highlights_title": "DESTAQUES RÁPIDOS",
        "facts": [
            ("Local", "Maceió/AL · Remoto", True),
            ("Formação", "Sistemas de Informação · Cesmac", False),
            ("Idiomas", "PT Nativo · EN B2 · DE Pré-A1", False),
            ("Foco", "Java · APIs REST · SQL · Git", False),
        ],
        "code_file": "PerfilYuri.java",
        "code_lines": [
            ("package dev.yuri.portfolio;", "dim", "400"),
            ("public final class PerfilYuri {", "gold", "700"),
            ('  String nome     = "Yuri Henrique";', "cream", "400"),
            ('  String cargo    = "Desenvolvedor Back-end @ Acelera Hub";', "cream", "400"),
            ('  String formacao = "Sistemas de Informação · Cesmac";', "cream", "400"),
            ('  List<String> core     = List.of("Java", "REST", "SQL", "Git");', "blue", "400"),
            ('  List<String> web      = List.of("HTML", "CSS", "JavaScript");', "blue", "400"),
            ('  List<String> emEstudo = List.of("Spring Boot", "Docker");', "blue", "400"),
            ('  List<String> fluxoIA  = List.of("Claude", "Codex", "Antigravity");', "olive", "400"),
            ("  Map<String, String> idiomas = Map.of(", "gold", "400"),
            ('    "PT", "Nativo", "EN", "B2", "DE", "Pré-A1"', "cream", "400"),
            ("  );", "gold", "400"),
            ("  List<String> projetosDestaque() {", "gold", "700"),
            ('    return List.of("FNSSystem", "psc-port-yard",', "olive", "400"),
            ('      "dynamic--island-macbook", "DashBoardRms-JS");', "olive", "400"),
            ("  }", "gold", "700"),
            ("  String filosofia() {", "gold", "700"),
            ('    return "Regras reais em sistemas claros.";', "cream", "400"),
            ("  }", "gold", "700"),
            ("}", "gold", "700"),
        ],
        "btn_portfolio": "Portfólio Quadros Web ↗",
        "btn_linkedin": "LinkedIn ↗",
        "btn_email": "E-mail profissional ↗",
        "bento_left": "Repositórios & Projetos Pinados",
        "bento_right": "Métricas & Ecossistema",
        "view_code": "ver código ↗",
        "stats_rows": lambda n: [
            ("Repositórios públicos", f"{n:02d} publicados"),
            ("Foco principal", "Java Back-end & SQL"),
            ("Formação", "Sistemas de Informação · Cesmac"),
            ("Experiência", "TI + Ops + Back-end"),
        ],
        "stack_title": "Distribuição de Stack & Estudo",
        "sync_note": lambda dt: f"↻ Stack atualizada em {dt}",
        "ia_title": "Fluxo com Agentes de IA",
        "ia_l1": "Claude · Codex · Antigravity — apoio em front-end, design no",
        "ia_l2": "FigCraft, animações 60fps e revisão de código.",
        "ia_foot": "Spring Boot & Docker: em trilha contínua",
        "traj_line": "TRAJETÓRIA:  Acelera Hub (Back-end · Atual)  →  Grupo VTF (Logística)  →  Fagundes (Fast2mine · 3a 5m)  →  SESI (TI)",
        "lang_line": "IDIOMAS:  BR Português (Nativo)   ·   UK Inglês (B2 / aprendendo)   ·   DE Alemão (Pré-A1 / aprendendo)",
        "footer_title": "Yuri Henrique · Portfólio Quadros Web (PT / EN / DE)",
        "footer_badge_light": "PORTFÓLIO · QUADROS WEB",
        "footer_badge_dark": "SINETE ESCURO · DARK",
        "fallback_lang": lambda ls: f"Repositório público desenvolvido em {' · '.join(ls[:2])} no GitHub.",
        "fallback_empty": "Projeto público disponível neste repositório no GitHub.",
    },
    "de": {
        "nav_pill": "DE · Deutsch",
        "nav_active": "DE · Aktiv",
        "portfolio_url": f"{PORTFOLIO_BASE}?lang=de",
        "role": "Back-end-Entwickler",
        "subrole": "@ Acelera Hub · Java & SQL",
        "bio": [
            "Student der Informationssysteme (Cesmac).",
            "Ich verbinde operative Praxis aus Datenanalyse und",
            "Logistik mit klarer, zuverlässiger Back-end-",
            "Entwicklung in Java und SQL.",
        ],
        "highlights_title": "KURZPROFIL",
        "facts": [
            ("Standort", "Maceió, BR · Remote", True),
            ("Studium", "Informationssysteme · Cesmac", False),
            ("Sprachen", "PT Mutter. · EN B2 · DE Vor-A1", False),
            ("Fokus", "Java · REST-APIs · SQL · Git", False),
        ],
        "code_file": "YuriProfil.java",
        "code_lines": [
            ("package dev.yuri.portfolio;", "dim", "400"),
            ("public final class YuriProfil {", "gold", "700"),
            ('  String name    = "Yuri Henrique";', "cream", "400"),
            ('  String rolle   = "Back-end-Entwickler @ Acelera Hub";', "cream", "400"),
            ('  String studium = "Informationssysteme · Cesmac";', "cream", "400"),
            ('  List<String> kern     = List.of("Java", "REST", "SQL", "Git");', "blue", "400"),
            ('  List<String> web      = List.of("HTML", "CSS", "JavaScript");', "blue", "400"),
            ('  List<String> lernpfad = List.of("Spring Boot", "Docker");', "blue", "400"),
            ('  List<String> kiTools  = List.of("Claude", "Codex", "Antigravity");', "olive", "400"),
            ("  Map<String, String> sprachen = Map.of(", "gold", "400"),
            ('    "PT", "Muttersprache", "EN", "B2", "DE", "Vor-A1"', "cream", "400"),
            ("  );", "gold", "400"),
            ("  List<String> topProjekte() {", "gold", "700"),
            ('    return List.of("FNSSystem", "psc-port-yard",', "olive", "400"),
            ('      "dynamic--island-macbook", "DashBoardRms-JS");', "olive", "400"),
            ("  }", "gold", "700"),
            ("  String leitsatz() {", "gold", "700"),
            ('    return "Reale Abläufe in klaren Systemen.";', "cream", "400"),
            ("  }", "gold", "700"),
            ("}", "gold", "700"),
        ],
        "btn_portfolio": "Portfolio Quadros Web ↗",
        "btn_linkedin": "LinkedIn ↗",
        "btn_email": "E-Mail senden ↗",
        "bento_left": "Angepinnte Repositories",
        "bento_right": "Metriken & Ökosystem",
        "view_code": "Code ansehen ↗",
        "stats_rows": lambda n: [
            ("Öffentliche Repos", f"{n:02d} veröffentlicht"),
            ("Hauptfokus", "Java Back-end & SQL"),
            ("Studium", "Informationssysteme · Cesmac"),
            ("Erfahrung", "IT + Ops + Back-end"),
        ],
        "stack_title": "Stack-Verteilung & Studium",
        "sync_note": lambda dt: f"↻ Stack aktualisiert am {dt}",
        "ia_title": "KI-Agenten-Workflow",
        "ia_l1": "Claude · Codex · Antigravity — Hilfe bei Front-end, FigCraft-",
        "ia_l2": "Design, 60fps-Animationen und Code-Reviews.",
        "ia_foot": "Spring Boot & Docker: laufender Lernpfad",
        "traj_line": "WERDEGANG:  Acelera Hub (Back-end · Aktuell)  →  Grupo VTF (Logistik)  →  Fagundes (Fast2mine · 3J 5M)  →  SESI (IT)",
        "lang_line": "SPRACHEN:  BR Portugiesisch (Muttersprache)   ·   UK Englisch (B2 / Ausbau)   ·   DE Deutsch (Vor-A1 / lernend)",
        "footer_title": "Yuri Henrique · Portfolio Quadros Web (PT / EN / DE)",
        "footer_badge_light": "PORTFOLIO · QUADROS WEB",
        "footer_badge_dark": "DUNKLES SIEGEL · DARK",
        "fallback_lang": lambda ls: f"Öffentliches Repository entwickelt mit {' · '.join(ls[:2])}.",
        "fallback_empty": "Öffentliches Projekt in diesem GitHub-Repository.",
    },
    "fr": {
        "nav_pill": "FR · Français",
        "nav_active": "FR · Actif",
        "portfolio_url": f"{PORTFOLIO_BASE}?lang=en",
        "role": "Développeur Back-end",
        "subrole": "@ Acelera Hub · Java & SQL",
        "bio": [
            "Étudiant en Systèmes d'Information (Cesmac).",
            "J'allie mon expérience terrain en analyse",
            "opérationnelle et logistique au développement",
            "back-end clair et fiable en Java et SQL.",
        ],
        "highlights_title": "EN BREF",
        "facts": [
            ("Lieu", "Maceió, BR · À distance", True),
            ("Diplôme", "Systèmes d'Information · Cesmac", False),
            ("Langues", "PT Natif · EN B2 · DE Pré-A1", False),
            ("Focus", "Java · APIs REST · SQL · Git", False),
        ],
        "code_file": "ProfilYuri.java",
        "code_lines": [
            ("package dev.yuri.portfolio;", "dim", "400"),
            ("public final class ProfilYuri {", "gold", "700"),
            ('  String nom     = "Yuri Henrique";', "cream", "400"),
            ('  String poste   = "Développeur Back-end @ Acelera Hub";', "cream", "400"),
            ('  String diplome = "Systèmes d\'Information · Cesmac";', "cream", "400"),
            ('  List<String> coeur   = List.of("Java", "REST", "SQL", "Git");', "blue", "400"),
            ('  List<String> web     = List.of("HTML", "CSS", "JavaScript");', "blue", "400"),
            ('  List<String> etude   = List.of("Spring Boot", "Docker");', "blue", "400"),
            ('  List<String> fluxIA  = List.of("Claude", "Codex", "Antigravity");', "olive", "400"),
            ("  Map<String, String> langues = Map.of(", "gold", "400"),
            ('    "PT", "Natif", "EN", "B2", "DE", "Pré-A1"', "cream", "400"),
            ("  );", "gold", "400"),
            ("  List<String> projetsCles() {", "gold", "700"),
            ('    return List.of("FNSSystem", "psc-port-yard",', "olive", "400"),
            ('      "dynamic--island-macbook", "DashBoardRms-JS");', "olive", "400"),
            ("  }", "gold", "700"),
            ("  String approche() {", "gold", "700"),
            ('    return "Des règles réelles en systèmes clairs.";', "cream", "400"),
            ("  }", "gold", "700"),
            ("}", "gold", "700"),
        ],
        "btn_portfolio": "Portfolio Quadros Web ↗",
        "btn_linkedin": "LinkedIn ↗",
        "btn_email": "E-mail pro ↗",
        "bento_left": "Dépôts Épinglés",
        "bento_right": "Métriques & Écosystème",
        "view_code": "voir le code ↗",
        "stats_rows": lambda n: [
            ("Dépôts publics", f"{n:02d} publiés"),
            ("Spécialité", "Java Back-end & SQL"),
            ("Formation", "Systèmes d'Information · Cesmac"),
            ("Parcours", "IT + Ops + Back-end"),
        ],
        "stack_title": "Répartition Stack & Études",
        "sync_note": lambda dt: f"↻ Stack mise à jour le {dt}",
        "ia_title": "Flux avec Agents IA",
        "ia_l1": "Claude · Codex · Antigravity — appui front-end, design sur",
        "ia_l2": "FigCraft, animations 60fps et revue de code.",
        "ia_foot": "Spring Boot & Docker : apprentissage continu",
        "traj_line": "PARCOURS:  Acelera Hub (Back-end · Actuel)  →  Grupo VTF (Logistique)  →  Fagundes (Fast2mine · 3a 5m)  →  SESI (IT)",
        "lang_line": "LANGUES:  BR Portugais (Natif)   ·   UK Anglais (B2 / en cours)   ·   DE Allemand (Pré-A1 / en cours)",
        "footer_title": "Yuri Henrique · Portfolio Quadros Web (PT / EN / DE)",
        "footer_badge_light": "PORTFOLIO · QUADROS WEB",
        "footer_badge_dark": "SCEAU SOMBRE · DARK",
        "fallback_lang": lambda ls: f"Dépôt public développé avec {' · '.join(ls[:2])} sur GitHub.",
        "fallback_empty": "Projet public disponible dans ce dépôt GitHub.",
    },
}

THEMES = {
    "light": {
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


def xml_attr(s: str) -> str:
    return escape(s, {'"': "&quot;", "'": "&apos;"})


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
        req = urllib.request.Request(f"https://github.com/{USERNAME}", headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        names = re.findall(r'class="repo"[^>]*>\s*([^<\s]+)\s*<', html)
        if not names:
            names = re.findall(rf'pinned-item-list-item.*?href="/{re.escape(USERNAME)}/([^"]+)"', html, re.S)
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
    except Exception:
        return {}


def default_snapshot() -> dict:
    now_brt = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    return {
        "public_repos": 11,
        "total_stars": 1,
        "pinned": [
            {
                "name": "RhSystemCollegeProject",
                "description": "Full-stack HR & Payroll Management System built with pure Java (HttpServer + TreeMap in-memory CRUD) and a custom Engineering Blueprint UI in HTML5, CSS3, and Vanilla JS.",
                "url": f"https://github.com/{USERNAME}/RhSystemCollegeProject",
                "languages": ["HTML", "Java", "JavaScript", "CSS"],
                "badge": "PINNED",
                "meta": {},
            },
            {
                "name": "dynamic--island-macbook",
                "description": "A native macOS island for active agent sessions, file sharing, per-app audio, calendar, and weather.",
                "url": f"https://github.com/{USERNAME}/dynamic--island-macbook",
                "languages": ["Swift", "Shell"],
                "badge": "PINNED",
                "meta": {},
            },
            {
                "name": "psc-port-yard",
                "description": "",
                "url": f"https://github.com/{USERNAME}/psc-port-yard",
                "languages": ["Java", "JavaScript", "CSS", "HTML"],
                "badge": "PINNED",
                "meta": {},
            },
        ],
        "stack": [["HTML/CSS", 45], ["JavaScript", 21], ["Java", 17], ["Swift", 16], ["Shell", 1]],
        "synced_at": now_brt.strftime("%d/%m/%Y"),
    }


def iter_repos(url: str, token: str):
    for page in count(1):
        repos = http_get_json(f"{url}&per_page=100&page={page}", token)
        if not isinstance(repos, list):
            raise ValueError("Unexpected repository list")
        yield from repos
        if len(repos) < 100:
            return


def add_repo_languages(weighted_langs: dict[str, float], languages: dict[str, int]) -> None:
    total = sum(languages.values())
    if not total:
        return
    scale = min(1.0, 300_000.0 / total)
    for language, size in languages.items():
        weighted_langs[language] = weighted_langs.get(language, 0.0) + size * scale


def fetch_private_language_totals(token: str) -> dict[str, float]:
    account = http_get_json("https://api.github.com/user", token)
    if account["login"].casefold() != USERNAME.casefold():
        raise ValueError("Stack token belongs to a different account")

    totals: dict[str, float] = {}
    url = "https://api.github.com/user/repos?visibility=private&affiliation=owner"
    owner = urllib.parse.quote(USERNAME, safe="")
    for repo in iter_repos(url, token):
        if not repo.get("private") or repo.get("fork") or repo["owner"]["login"].casefold() != USERNAME.casefold():
            continue
        name = urllib.parse.quote(repo["name"], safe="")
        languages = http_get_json(f"https://api.github.com/repos/{owner}/{name}/languages", token)
        add_repo_languages(totals, languages)
    return totals


def stack_distribution(weighted_langs: dict[str, float]) -> list[list]:
    weighted_langs = weighted_langs.copy()
    if "HTML" in weighted_langs and "CSS" in weighted_langs:
        weighted_langs["HTML/CSS"] = weighted_langs.pop("HTML") + weighted_langs.pop("CSS")

    sorted_langs = sorted(weighted_langs.items(), key=lambda kv: -kv[1])[:5]
    tot_top = sum(v for _, v in sorted_langs) or 1.0
    raw_pcts = [(k, v / tot_top * 100.0) for k, v in sorted_langs]
    int_pcts = [max(1, int(round(p))) for _, p in raw_pcts] if raw_pcts else []
    if int_pcts:
        diff = 100 - sum(int_pcts)
        int_pcts[0] = max(1, int_pcts[0] + diff)
    return [[name, pct] for (name, _), pct in zip(raw_pcts, int_pcts)]


def select_stack(public_totals: dict[str, float], cached: dict, stamp: str) -> tuple[list[list], str | None]:
    token = os.environ.get("PROFILE_STACK_TOKEN", "").strip()
    if token:
        try:
            private_totals = fetch_private_language_totals(token)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # Exceptions may include a private repository name or URL.
            print("[warn] Private language totals could not be refreshed. Using available data.")
        else:
            combined = public_totals.copy()
            for language, size in private_totals.items():
                combined[language] = combined.get(language, 0.0) + size
            print("Private language totals refreshed.")
            return stack_distribution(combined), stamp
    elif os.environ.get("GITHUB_ACTIONS") == "true":
        print("[warn] Private language credential unavailable. Using available data.")

    if cached.get("private_stack_synced_at") and cached.get("stack"):
        return cached["stack"], cached["private_stack_synced_at"]
    return stack_distribution(public_totals), None


def fetch_github_snapshot() -> dict:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    try:
        cached = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cached = {}
    if not isinstance(cached, dict):
        cached = {}
    try:
        user = http_get_json(f"https://api.github.com/users/{USERNAME}", token)
        url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=pushed"
        repos = [r for r in iter_repos(url, token) if not r.get("private")]
    except Exception as exc:
        print(f"[warn] GitHub API unavailable locally ({exc}); using cached snapshot.")
        return cached or default_snapshot()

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
        add_repo_languages(weighted_langs, lmap)

    pinned = fetch_pinned_graphql(token)
    if not pinned:
        for nm in fetch_pinned_html_names():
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
        p["meta"] = meta
        custom_stack = meta.get("stack") or meta.get("languages")
        custom_badge = meta.get("badge") or meta.get("tag")
        if isinstance(custom_stack, list) and custom_stack:
            p["languages"] = [str(s).strip() for s in custom_stack if str(s).strip()][:4]
        if isinstance(custom_badge, str) and custom_badge.strip():
            p["badge"] = custom_badge.strip().upper()[:10]
        if not p["languages"]:
            p["languages"] = ["GitHub"]

    now_brt = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    stamp = now_brt.strftime("%d/%m/%Y")
    stack_dist, private_stack_synced_at = select_stack(weighted_langs, cached, stamp)
    snap = {
        "public_repos": int(user.get("public_repos") or len(repo_by_name)),
        "total_stars": total_stars,
        "pinned": pinned[:3],
        "stack": stack_dist,
        "synced_at": stamp,
    }
    if private_stack_synced_at:
        snap["private_stack_synced_at"] = private_stack_synced_at
    SNAPSHOT_FILE.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
    return snap


def resolve_repo_description(repo: dict, lang: str) -> str:
    meta = repo.get("meta") or {}
    # Check language-specific key in .portfolio.json first (resumo_en, resumo_de, resumo_fr, resumo_pt)
    for k in (f"resumo_{lang}", f"description_{lang}", "resumo" if lang == "pt" else "description", "resumo", "description"):
        val = meta.get(k)
        if isinstance(val, str) and val.strip():
            return re.sub(r"\s+", " ", val.strip())
    # Clean localized known fallback when available (keeps DE/FR/PT/EN natural!)
    known = KNOWN_FALLBACK_DESCS.get(repo["name"].lower())
    if known and lang in known:
        # If English and GitHub already has an English description, prefer live GitHub description unless empty
        if lang == "en" and repo.get("description"):
            return re.sub(r"\s+", " ", repo["description"].strip())
        return known[lang]
    raw = re.sub(r"\s+", " ", (repo.get("description") or "").strip())
    if raw:
        return raw
    loc = LOCALE[lang]
    langs = repo.get("languages") or []
    return loc["fallback_lang"](langs) if langs else loc["fallback_empty"]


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


def svg_wrap(w: int, h: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{xml_attr(label)}">\n'
        f"<title>{escape(label)}</title>\n"
        f"{body}\n</svg>\n"
    )


def render_lang_nav_pill(theme_name: str, label: str, active: bool, is_last: bool) -> str:
    t = THEMES[theme_name]
    W, H = 224, 34
    bw = W - (0 if is_last else 8)
    bg = t["btn_primary_bg"] if active else t["card_bg"]
    fg = t["code_gold"] if active else t["muted"]
    stroke = t["code_gold"] if active else t["card_stroke"]
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="2" y="4" width="{bw-2}" height="24" rx="3" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="2" width="{bw-2}" height="24" rx="3" fill="{bg}" stroke="{stroke}" stroke-width="1.15"/>',
        f'<text x="{(bw-2)/2:.1f}" y="17.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{fg}">{escape(label)}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), label)


def render_hero(lang: str, theme_name: str, brush_d: str) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 896, 396
    parts = [f'<rect width="{W}" height="{H}" fill="none"/>']

    lw, ch = 388, 388
    parts.append(f'<rect x="4" y="4" width="{lw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>')
    parts.append(f'<rect x="0" y="0" width="{lw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.3"/>')
    parts.append(sinete_svg_group(20, 20, 62, t["sinete_dark"], brush_d))
    parts.append(f'<text x="94" y="47" font-family="{FONT_SERIF}" font-size="27" font-weight="700" fill="{t["ink"]}">Yuri Henrique</text>')
    parts.append(f'<text x="94" y="66" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["olive_ink"]}">{escape(loc["role"])}</text>')
    parts.append(f'<text x="94" y="81" font-family="{FONT_MONO}" font-size="10" fill="{t["muted"]}">{escape(loc["subrole"])}</text>')
    parts.append(f'<line x1="20" y1="98" x2="{lw-20}" y2="98" stroke="{t["line"]}" stroke-width="1"/>')

    by = 120
    for bl in loc["bio"]:
        parts.append(f'<text x="20" y="{by}" font-family="{FONT_SANS}" font-size="13.2" fill="{t["ink"]}">{escape(bl)}</text>')
        by += 19

    dx, dy, dw, dh = 20, 204, lw - 40, 164
    parts.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" rx="3" fill="{t["sand_bg"]}" stroke="{t["sand_stroke"]}" stroke-width="1"/>')
    parts.append(f'<text x="{dx+14}" y="{dy+22}" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{t["olive_ink"]}" letter-spacing="0.4">{escape(loc["highlights_title"])}</text>')
    fy = dy + 48
    for idx, (fk, fv, bold_val) in enumerate(loc["facts"]):
        if idx > 0:
            parts.append(f'<line x1="{dx+14}" y1="{fy-19}" x2="{dx+dw-14}" y2="{fy-19}" stroke="{t["line"]}" stroke-width="1"/>')
        parts.append(f'<text x="{dx+14}" y="{fy}" font-family="{FONT_MONO}" font-size="10.2" fill="{t["muted"]}">{escape(fk)}</text>')
        fw_attr = "700" if bold_val else "400"
        parts.append(f'<text x="{dx+92}" y="{fy}" font-family="{FONT_SANS}" font-size="11.8" font-weight="{fw_attr}" fill="{t["ink"]}">{escape(fv)}</text>')
        fy += 32

    rx, rw = 404, 488
    parts.append(f'<rect x="{rx+4}" y="4" width="{rw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>')
    parts.append(f'<rect x="{rx}" y="0" width="{rw}" height="{ch}" rx="4" fill="{t["code_bg"]}" stroke="{t["code_stroke"]}" stroke-width="1.3"/>')
    parts.append(f'<rect x="{rx}" y="0" width="{rw}" height="32" rx="4" fill="{t["code_bar"]}"/>')
    parts.append(f'<rect x="{rx}" y="24" width="{rw}" height="8" fill="{t["code_bar"]}"/>')
    for di, dcol in enumerate(["#d77a2a", "#e5be57", "#6fb86e"]):
        parts.append(f'<circle cx="{rx+18+di*12}" cy="16" r="3.6" fill="{dcol}"/>')
    parts.append(f'<text x="{rx+58}" y="20" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t["code_gold"]}">{escape(loc["code_file"])}</text>')
    parts.append(f'<rect x="{rx+rw-112}" y="7" width="98" height="18" rx="2" fill="none" stroke="{t["code_gold"]}" stroke-width="1"/>')
    parts.append(f'<text x="{rx+rw-63}" y="19.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{t["code_gold"]}">JDK 21 · JAVA</text>')

    cmap = {"dim": t["code_dim"], "gold": t["code_gold"], "cream": t["code_cream"], "blue": t["code_blue"], "olive": t["code_olive"]}
    cy = 52.0
    for idx, (line, ckey, weight) in enumerate(loc["code_lines"], start=1):
        parts.append(f'<text x="{rx+14}" y="{cy:.1f}" font-family="{FONT_MONO}" font-size="9.6" fill="{t["code_num"]}">{idx:02d}</text>')
        parts.append(f'<text x="{rx+34}" y="{cy:.1f}" font-family="{FONT_MONO}" font-size="9.8" font-weight="{weight}" xml:space="preserve" fill="{cmap[ckey]}">{escape(line)}</text>')
        cy += 17.0

    return svg_wrap(W, H, "\n".join(parts), f"Yuri Henrique — {loc['role']} & {loc['code_file']}")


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


def render_bento_header(lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 896, 36
    col = t["ink"] if theme_name == "dark" else t["navy"]
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<text x="0" y="26" font-family="{FONT_SERIF}" font-size="19" font-weight="700" fill="{col}">{escape(loc["bento_left"])}</text>',
        f'<text x="454" y="26" font-family="{FONT_SERIF}" font-size="19" font-weight="700" fill="{col}">{escape(loc["bento_right"])}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), f"{loc['bento_left']} | {loc['bento_right']}")


def render_pinned_card(lang: str, theme_name: str, repo: dict, h: int) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 452, h
    cw, ch = 436, h - 10
    desc = resolve_repo_description(repo, lang)
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.2"/>',
    ]
    title = repo["name"] if len(repo["name"]) <= 28 else repo["name"][:27] + "…"
    parts.append(f'<text x="16" y="25" font-family="{FONT_MONO}" font-size="13" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">▸ {escape(title)}</text>')
    badge_txt = repo.get("badge", "PINNED")
    bw = 66
    parts.append(f'<rect x="{cw - bw - 14}" y="11" width="{bw}" height="19" rx="2" fill="{t["badge_bg"]}" stroke="{t["badge_stroke"]}" stroke-width="1"/>')
    parts.append(f'<text x="{cw - bw/2 - 14:.1f}" y="24" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{t["badge_fg"]}">{escape(badge_txt)}</text>')

    dy = 48
    for dl in wrap_lines(desc, width=58, max_lines=2):
        parts.append(f'<text x="16" y="{dy}" font-family="{FONT_SANS}" font-size="12.5" fill="{t["ink"]}">{escape(dl)}</text>')
        dy += 18

    bot_y = ch - 14
    parts.append(f'<line x1="16" y1="{bot_y-16}" x2="{cw-16}" y2="{bot_y-16}" stroke="{t["line"]}" stroke-width="1"/>')
    stack_str = " · ".join(repo.get("languages", ["GitHub"])[:4])
    if len(stack_str) > 36:
        stack_str = stack_str[:35] + "…"
    parts.append(f'<text x="16" y="{bot_y}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["olive_ink"]}">{escape(stack_str)}</text>')
    parts.append(f'<text x="{cw-16}" y="{bot_y}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["link"]}">{escape(loc["view_code"])}</text>')
    return svg_wrap(W, H, "\n".join(parts), f"{repo['name']} — {desc}")


def render_stats_card(lang: str, theme_name: str, snap: dict) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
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
    ry = 48
    for k, v in loc["stats_rows"](snap["public_repos"]):
        parts.append(f'<text x="16" y="{ry}" font-family="{FONT_SANS}" font-size="12" fill="{t["muted"]}">{escape(k)}</text>')
        parts.append(f'<text x="180" y="{ry}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">{escape(v)}</text>')
        ry += 21
    return svg_wrap(W, H, "\n".join(parts), f"GitHub Stats — {snap['public_repos']}")


def render_stack_card(lang: str, theme_name: str, snap: dict) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 444, 142
    cw, ch = 440, 132
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="5" y="3" width="{cw-2}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="{ch}" rx="4" fill="{t["sand_bg"]}" stroke="{t["sand_stroke"]}" stroke-width="1.2"/>',
        f'<text x="16" y="23" font-family="{FONT_SERIF}" font-size="14.2" font-weight="700" fill="{t["ink"] if theme_name == "dark" else t["navy"]}">{escape(loc["stack_title"])}</text>',
        f'<rect x="{cw-148}" y="9" width="134" height="19" rx="2" fill="{t["sync_bg"]}" stroke="{t["sync_stroke"]}" stroke-width="1"/>',
        f'<text x="{cw-81}" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="700" fill="{t["sync_fg"]}">AUTO-SYNC · GITHUB API</text>',
    ]
    stack = snap["stack"] or [["Java", 40], ["SQL", 25], ["HTML/CSS", 20], ["JavaScript", 15]]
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

    for i, (lname, pct) in enumerate(stack[:5]):
        lx = 16 + (i % 3) * 136
        ly = 66 + (i // 3) * 21
        parts.append(f'<rect x="{lx}" y="{ly-8}" width="9" height="9" rx="2" fill="{colors[i % len(colors)]}"/>')
        parts.append(f'<text x="{lx+14}" y="{ly}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["ink"]}">{escape(lname)} {pct}%</text>')

    parts.append(f'<line x1="16" y1="102" x2="{cw-16}" y2="102" stroke="{t["line"]}" stroke-width="1"/>')
    stack_date = snap.get("private_stack_synced_at") or snap["synced_at"]
    parts.append(f'<text x="16" y="119" font-family="{FONT_MONO}" font-size="9.5" fill="{t["muted"]}">{escape(loc["sync_note"](stack_date))}</text>')
    return svg_wrap(W, H, "\n".join(parts), loc["stack_title"])


def render_ia_card(lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 444, 118
    cw, ch = 440, 108
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="5" y="3" width="{cw-2}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="2" y="0" width="{cw-2}" height="{ch}" rx="4" fill="{t["olive_bg"]}" stroke="{t["olive_stroke"]}" stroke-width="1.2"/>',
        f'<text x="16" y="24" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t["olive_ink"]}">{escape(loc["ia_title"])}</text>',
        f'<text x="16" y="45" font-family="{FONT_SANS}" font-size="12.2" fill="{t["ink"]}">{escape(loc["ia_l1"])}</text>',
        f'<text x="16" y="62" font-family="{FONT_SANS}" font-size="12.2" fill="{t["ink"]}">{escape(loc["ia_l2"])}</text>',
        f'<line x1="16" y1="75" x2="{cw-16}" y2="75" stroke="{t["olive_stroke"]}" stroke-opacity="0.35" stroke-width="1"/>',
        f'<text x="16" y="93" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">{escape(loc["ia_foot"])}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), loc["ia_title"])


def render_trajectory_strip(lang: str, theme_name: str) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 896, 86
    cw, ch = 892, 78
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["card_bg"]}" stroke="{t["card_stroke"]}" stroke-width="1.2"/>',
        f'<text x="18" y="26" font-family="{FONT_MONO}" font-size="10.4" font-weight="700" fill="{t["code_gold"] if theme_name == "dark" else t["navy"]}">{escape(loc["traj_line"])}</text>',
        f'<line x1="18" y1="40" x2="{cw-18}" y2="40" stroke="{t["line"]}" stroke-width="1"/>',
        f'<text x="18" y="60" font-family="{FONT_MONO}" font-size="10.6" fill="{t["ink"]}">{escape(loc["lang_line"])}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), "Career & Languages")


def render_footer(lang: str, theme_name: str, brush_d: str) -> str:
    t = THEMES[theme_name]
    loc = LOCALE[lang]
    W, H = 896, 66
    cw, ch = 892, 60
    badge_lbl = loc["footer_badge_dark"] if theme_name == "dark" else loc["footer_badge_light"]
    parts = [
        f'<rect width="{W}" height="{H}" fill="none"/>',
        f'<rect x="3" y="3" width="{cw}" height="{ch}" rx="4" fill="{t["shadow"]}"/>',
        f'<rect x="0" y="0" width="{cw}" height="{ch}" rx="4" fill="{t["footer_bg"]}" stroke="{t["footer_stroke"]}" stroke-width="1.3"/>',
        sinete_svg_group(16, 9, 42, True, brush_d),
        f'<text x="72" y="27" font-family="{FONT_SERIF}" font-size="15.5" font-weight="700" fill="{t["footer_fg"]}">{escape(loc["footer_title"])}</text>',
        f'<text x="72" y="45" font-family="{FONT_MONO}" font-size="10.2" fill="{t["footer_sub"]}">briito-yuri.github.io/brito-yuri  ·  linkedin.com/in/yuri-h-santos  ·  yusakibr.profissional@gmail.com</text>',
        f'<rect x="{cw-186}" y="18" width="170" height="24" rx="2" fill="{t["footer_badge_bg"]}" stroke="{t["footer_badge_stroke"]}" stroke-width="1"/>',
        f'<text x="{cw-101}" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" fill="{t["footer_badge_fg"]}">{escape(badge_lbl)}</text>',
    ]
    return svg_wrap(W, H, "\n".join(parts), loc["footer_title"])


def picture_tag(rel_prefix: str, alt: str, width: str = "100%") -> str:
    safe_alt = xml_attr(alt)
    return (
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{rel_prefix}-dark.svg">'
        f'<source media="(prefers-color-scheme: light)" srcset="{rel_prefix}-light.svg">'
        f'<img src="{rel_prefix}-light.svg" width="{width}" align="top" alt="{safe_alt}">'
        f'</picture>'
    )


def build_readme_for_lang(lang: str, snap: dict) -> str:
    loc = LOCALE[lang]
    p1, p2, p3 = snap["pinned"][0], snap["pinned"][1], snap["pinned"][2]
    d1 = resolve_repo_description(p1, lang)
    d2 = resolve_repo_description(p2, lang)
    d3 = resolve_repo_description(p3, lang)

    # Top 4-language clickable bar (EN | PT | DE | FR)
    nav_parts = []
    for code in LANG_ORDER:
        state = "active" if code == lang else "idle"
        lbl = LOCALE[code]["nav_active"] if code == lang else LOCALE[code]["nav_pill"]
        nav_parts.append(f'<a href="{README_FILES[code]}">{picture_tag(f"assets/nav/nav-{code}-{state}", lbl, "25%")}</a>')
    nav_row = f'<div>{"".join(nav_parts)}</div>'

    pfx = f"assets/{lang}"
    hero_alt = f'Yuri Henrique — {loc["role"]} & {loc["code_file"]}'
    bento_alt = f'{loc["bento_left"]} | {loc["bento_right"]}'
    alt_p1 = f'{p1["name"]} — {d1}'
    alt_p2 = f'{p2["name"]} — {d2}'
    alt_p3 = f'{p3["name"]} — {d3}'
    alt_st = f'GitHub Stats — {snap["public_repos"]}'
    lines = [
        nav_row,
        f'<div>{picture_tag(f"{pfx}/hero", hero_alt, "100%")}</div>',
        f'<div><a href="{loc["portfolio_url"]}">{picture_tag(f"{pfx}/btn-portfolio", loc["btn_portfolio"], "33.3%")}</a><a href="{LINKEDIN_URL}">{picture_tag(f"{pfx}/btn-linkedin", loc["btn_linkedin"], "33.3%")}</a><a href="{EMAIL_URL}">{picture_tag(f"{pfx}/btn-email", loc["btn_email"], "33.3%")}</a></div>',
        f'<div>{picture_tag(f"{pfx}/bento-header", bento_alt, "100%")}</div>',
        "<!-- PINNED:START -->",
        f'<div><a href="{p1["url"]}">{picture_tag(f"{pfx}/pinned-1", alt_p1, "50.4%")}</a>{picture_tag(f"{pfx}/stats", alt_st, "49.6%")}</div>',
        f'<div><a href="{p2["url"]}">{picture_tag(f"{pfx}/pinned-2", alt_p2, "50.4%")}</a>{picture_tag(f"{pfx}/stack", loc["stack_title"], "49.6%")}</div>',
        f'<div><a href="{p3["url"]}">{picture_tag(f"{pfx}/pinned-3", alt_p3, "50.4%")}</a>{picture_tag(f"{pfx}/ia", loc["ia_title"], "49.6%")}</div>',
        "<!-- PINNED:END -->",
        f'<div>{picture_tag(f"{pfx}/trajectory", "Career & Languages", "100%")}</div>',
        f'<div><a href="{loc["portfolio_url"]}">{picture_tag(f"{pfx}/footer", loc["footer_title"], "100%")}</a></div>',
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    nav_dir = ASSETS_DIR / "nav"
    nav_dir.mkdir(parents=True, exist_ok=True)
    brush_d = SINETE_PATH_FILE.read_text(encoding="utf-8").strip()
    snap = fetch_github_snapshot()

    print(f"Synced @{USERNAME}: public_repos={snap['public_repos']}, synced_at={snap['synced_at']}")
    print("Pinned repos:", [(p["name"], p["languages"]) for p in snap["pinned"]])
    print("Stack distribution:", snap["stack"])

    # 1. Shared 4-language switcher pills (Light + Dark)
    for idx, code in enumerate(LANG_ORDER):
        is_last = idx == len(LANG_ORDER) - 1
        for mode in ("light", "dark"):
            (nav_dir / f"nav-{code}-active-{mode}.svg").write_text(
                render_lang_nav_pill(mode, LOCALE[code]["nav_active"], active=True, is_last=is_last),
                encoding="utf-8",
            )
            (nav_dir / f"nav-{code}-idle-{mode}.svg").write_text(
                render_lang_nav_pill(mode, LOCALE[code]["nav_pill"], active=False, is_last=is_last),
                encoding="utf-8",
            )

    p1, p2, p3 = snap["pinned"][0], snap["pinned"][1], snap["pinned"][2]

    # 2. Full Light & Dark SVGs + README for all 4 languages (EN default + PT, DE, FR)
    total_svgs = 16
    for lang in LANG_ORDER:
        loc = LOCALE[lang]
        ldir = ASSETS_DIR / lang
        ldir.mkdir(parents=True, exist_ok=True)
        for mode in ("light", "dark"):
            (ldir / f"hero-{mode}.svg").write_text(render_hero(lang, mode, brush_d), encoding="utf-8")
            (ldir / f"btn-portfolio-{mode}.svg").write_text(
                render_action_button(mode, 298, loc["btn_portfolio"], primary=True, pad_right=8),
                encoding="utf-8",
            )
            (ldir / f"btn-linkedin-{mode}.svg").write_text(
                render_action_button(mode, 299, loc["btn_linkedin"], primary=False, pad_right=8),
                encoding="utf-8",
            )
            (ldir / f"btn-email-{mode}.svg").write_text(
                render_action_button(mode, 299, loc["btn_email"], primary=False, pad_right=0),
                encoding="utf-8",
            )
            (ldir / f"bento-header-{mode}.svg").write_text(render_bento_header(lang, mode), encoding="utf-8")
            (ldir / f"pinned-1-{mode}.svg").write_text(render_pinned_card(lang, mode, p1, 134), encoding="utf-8")
            (ldir / f"stats-{mode}.svg").write_text(render_stats_card(lang, mode, snap), encoding="utf-8")
            (ldir / f"pinned-2-{mode}.svg").write_text(render_pinned_card(lang, mode, p2, 142), encoding="utf-8")
            (ldir / f"stack-{mode}.svg").write_text(render_stack_card(lang, mode, snap), encoding="utf-8")
            (ldir / f"pinned-3-{mode}.svg").write_text(render_pinned_card(lang, mode, p3, 118), encoding="utf-8")
            (ldir / f"ia-{mode}.svg").write_text(render_ia_card(lang, mode), encoding="utf-8")
            (ldir / f"trajectory-{mode}.svg").write_text(render_trajectory_strip(lang, mode), encoding="utf-8")
            (ldir / f"footer-{mode}.svg").write_text(render_footer(lang, mode, brush_d), encoding="utf-8")
            total_svgs += 13

        (REPO_ROOT / README_FILES[lang]).write_text(build_readme_for_lang(lang, snap), encoding="utf-8")

    print(f"Generated {total_svgs} Light/Dark SVGs across EN/PT/DE/FR + updated README.md, README.pt.md, README.de.md, README.fr.md!")


if __name__ == "__main__":
    main()
