"""
resultados_rodada1.py
Registre aqui os resultados reais dos jogos da 1ª rodada.

Como usar:
  1. Após cada jogo, preencha o campo `real=(gols_mandante, gols_visitante)`
  2. Execute: python resultados_rodada1.py
  3. Veja sua pontuação atualizada no terminal e em output/

Enquanto o jogo não aconteceu, deixe `real=None`.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pontuacao import Placar, relatorio_rodada

# ─────────────────────────────────────────────────────────────────
# PALPITES DO MODELO + RESULTADOS REAIS
#
# Preencha o campo real=(X, Y) após cada jogo.
# Enquanto o jogo não aconteceu → real=None
#
# Formato: Placar("Mandante", "Visitante", palpite=(m,v), real=(m,v))
# ─────────────────────────────────────────────────────────────────

RODADA_1 = [
    # ── Qui 11/Jun ─────────────────────────────────────────
    Placar("Mexico",       "South Africa",          palpite=(1,0), real=None),
    Placar("South Korea",  "Czech Republic",         palpite=(2,0), real=None),

    # ── Sex 12/Jun ─────────────────────────────────────────
    Placar("Canada",       "Bosnia and Herzegovina", palpite=(0,1), real=None),
    Placar("United States","Paraguay",               palpite=(1,0), real=None),

    # ── Sáb 13/Jun ─────────────────────────────────────────
    Placar("Australia",    "Turkey",                 palpite=(2,0), real=None),
    Placar("Qatar",        "Switzerland",            palpite=(1,2), real=None),
    Placar("Brazil",       "Morocco",                palpite=(0,1), real=None),
    Placar("Haiti",        "Scotland",               palpite=(1,0), real=None),

    # ── Dom 14/Jun ─────────────────────────────────────────
    Placar("Germany",      "Curaçao",                palpite=(2,1), real=None),
    Placar("Netherlands",  "Japan",                  palpite=(0,2), real=None),
    Placar("Ivory Coast",  "Ecuador",                palpite=(0,0), real=None),
    Placar("Sweden",       "Tunisia",                palpite=(0,1), real=None),

    # ── Seg 15/Jun ─────────────────────────────────────────
    Placar("Spain",        "Cape Verde",             palpite=(2,0), real=None),
    Placar("Belgium",      "Egypt",                  palpite=(1,0), real=None),
    Placar("Saudi Arabia", "Uruguay",                palpite=(0,1), real=None),
    Placar("Iran",         "New Zealand",            palpite=(2,0), real=None),

    # ── Ter 16/Jun ─────────────────────────────────────────
    Placar("Austria",      "Jordan",                 palpite=(1,0), real=None),
    Placar("France",       "Senegal",                palpite=(2,0), real=None),
    Placar("Iraq",         "Norway",                 palpite=(1,0), real=None),
    Placar("Argentina",    "Algeria",                palpite=(1,0), real=None),

    # ── Qua 17/Jun ─────────────────────────────────────────
    Placar("Portugal",     "DR Congo",               palpite=(1,0), real=None),
    Placar("England",      "Croatia",                palpite=(1,0), real=None),
    Placar("Ghana",        "Panama",                 palpite=(0,1), real=None),
    Placar("Uzbekistan",   "Colombia",               palpite=(1,2), real=None),
]

# ─────────────────────────────────────────────────────────────────
# CONFIGURAÇÃO DE PONTUAÇÃO (mesma do seu Web Bolão)
# ─────────────────────────────────────────────────────────────────
PTS_MOSCA    = 3   # pontos por placar exato
PTS_RESULTADO = 1  # pontos por acerto de resultado sem mosca


if __name__ == "__main__":
    relatorio_rodada(
        RODADA_1,
        pts_mosca=PTS_MOSCA,
        pts_resultado=PTS_RESULTADO,
        nome_rodada="1ª Rodada",
        salvar_csv=True,
    )
