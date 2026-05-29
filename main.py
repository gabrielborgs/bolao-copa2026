"""
main.py
Ponto de entrada do sistema preditivo do bolão Copa do Mundo 2026.

Como usar:
  1. Instale as dependências:  pip install -r requirements.txt
  2. Execute: python main.py  (dados baixados automaticamente)

Personalize `MEUS_JOGOS` com os jogos que seu bolão pede palpite.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from predictor import Predictor


# ─────────────────────────────────────────────
# CONFIGURAÇÃO DO BOLÃO
# ─────────────────────────────────────────────
PTS_MOSCA    = 3.0   # Pontos por placar exato (MSC)
PTS_RESULTADO = 1.0  # Pontos por resultado correto sem ser mosca (ARES)


# ─────────────────────────────────────────────
# MAPEAMENTO DE NOMES
# Nomes do dataset → nomes usados na Copa 2026
# ─────────────────────────────────────────────
NOME_MAP = {
    # Seleções da Copa 2026 → nome exato no dataset
    "México":           "Mexico",
    "África do Sul":    "South Africa",
    "Coreia do Sul":    "South Korea",
    "República Tcheca": "Czech Republic",
    "Canadá":           "Canada",
    "Bósnia":           "Bosnia and Herzegovina",
    "Catar":            "Qatar",
    "Suíça":            "Switzerland",
    "Brasil":           "Brazil",
    "Marrocos":         "Morocco",
    "Haiti":            "Haiti",
    "Escócia":          "Scotland",
    "EUA":              "United States",
    "Paraguai":         "Paraguay",
    "Austrália":        "Australia",
    "Turquia":          "Turkey",
    "Alemanha":         "Germany",
    "Curaçao":          "Curaçao",
    "Costa do Marfim":  "Ivory Coast",
    "Equador":          "Ecuador",
    "Países Baixos":    "Netherlands",
    "Japão":            "Japan",
    "Suécia":           "Sweden",
    "Tunísia":          "Tunisia",
    "Bélgica":          "Belgium",
    "Egito":            "Egypt",
    "Irã":              "Iran",
    "Nova Zelândia":    "New Zealand",
    "Espanha":          "Spain",
    "Cabo Verde":       "Cape Verde",
    "Arábia Saudita":   "Saudi Arabia",
    "Uruguai":          "Uruguay",
    "França":           "France",
    "Senegal":          "Senegal",
    "Iraque":           "Iraq",
    "Noruega":          "Norway",
    "Argentina":        "Argentina",
    "Argélia":          "Algeria",
    "Áustria":          "Austria",
    "Jordânia":         "Jordan",
    "Portugal":         "Portugal",
    "Congo (RD)":       "DR Congo",
    "Uzbequistão":      "Uzbekistan",
    "Colômbia":         "Colombia",
    "Inglaterra":       "England",
    "Croácia":          "Croatia",
    "Gana":             "Ghana",
    "Panamá":           "Panama",
}


# ─────────────────────────────────────────────
# GRUPOS REAIS DA COPA DO MUNDO 2026
# Sorteio oficial da FIFA
# ─────────────────────────────────────────────
GRUPOS_COPA_2026 = {
    "A": ["Mexico",                  "South Africa",          "South Korea",    "Czech Republic"],
    "B": ["Canada",                  "Bosnia and Herzegovina","Qatar",          "Switzerland"],
    "C": ["Brazil",                  "Morocco",               "Haiti",          "Scotland"],
    "D": ["United States",           "Paraguay",              "Australia",      "Turkey"],
    "E": ["Germany",                 "Curaçao",               "Ivory Coast",    "Ecuador"],
    "F": ["Netherlands",             "Japan",                 "Sweden",         "Tunisia"],
    "G": ["Belgium",                 "Egypt",                 "Iran",           "New Zealand"],
    "H": ["Spain",                   "Cape Verde",            "Saudi Arabia",   "Uruguay"],
    "I": ["France",                  "Senegal",               "Iraq",           "Norway"],
    "J": ["Argentina",               "Algeria",               "Austria",        "Jordan"],
    "K": ["Portugal",                "DR Congo",              "Uzbekistan",     "Colombia"],
    "L": ["England",                 "Croatia",               "Ghana",          "Panama"],
}


# ─────────────────────────────────────────────
# 1ª RODADA — JOGOS REAIS DA COPA 2026
# Fonte: FIFA / calendário oficial
# Horários de Brasília
# ─────────────────────────────────────────────
PRIMEIRA_RODADA = [
    # Qui 11/Jun
    ("Mexico",                  "South Africa"),           # 16h00 - Grupo A - Cidade do México
    ("South Korea",             "Czech Republic"),         # 23h00 - Grupo A - Guadalajara

    # Sex 12/Jun
    ("Canada",                  "Bosnia and Herzegovina"), # 16h00 - Grupo B - Toronto
    ("United States",           "Paraguay"),               # 22h00 - Grupo D - Los Angeles

    # Sáb 13/Jun
    ("Australia",               "Turkey"),                 # 01h00 - Grupo D - Vancouver
    ("Qatar",                   "Switzerland"),            # 16h00 - Grupo B - San Francisco
    ("Brazil",                  "Morocco"),                # 19h00 - Grupo C - Nova York/NJ
    ("Haiti",                   "Scotland"),               # 22h00 - Grupo C - Boston

    # Dom 14/Jun
    ("Germany",                 "Curaçao"),                # 14h00 - Grupo E - Houston
    ("Netherlands",             "Japan"),                  # 17h00 - Grupo F - Dallas
    ("Ivory Coast",             "Ecuador"),                # 20h00 - Grupo E - Philadelphia
    ("Sweden",                  "Tunisia"),                # 23h00 - Grupo F - Monterrey

    # Seg 15/Jun
    ("Spain",                   "Cape Verde"),             # 13h00 - Grupo H - Atlanta
    ("Belgium",                 "Egypt"),                  # 16h00 - Grupo G - Seattle
    ("Saudi Arabia",            "Uruguay"),                # 19h00 - Grupo H - Miami
    ("Iran",                    "New Zealand"),            # 22h00 - Grupo G - Los Angeles

    # Ter 16/Jun
    ("Austria",                 "Jordan"),                 # 01h00 - Grupo J - San Francisco
    ("France",                  "Senegal"),                # 16h00 - Grupo I - Nova York/NJ
    ("Iraq",                    "Norway"),                 # 19h00 - Grupo I - Boston
    ("Argentina",               "Algeria"),                # 22h00 - Grupo J - Kansas City

    # Qua 17/Jun
    ("Portugal",                "DR Congo"),               # 14h00 - Grupo K - Houston
    ("England",                 "Croatia"),                # 17h00 - Grupo L - Dallas
    ("Ghana",                   "Panama"),                 # 20h00 - Grupo L - Toronto
    ("Uzbekistan",              "Colombia"),               # 23h00 - Grupo K - Cidade do México
]

# ─────────────────────────────────────────────
# MEUS JOGOS — edite aqui se seu bolão pede
# apenas um subconjunto dos jogos
# ─────────────────────────────────────────────
MEUS_JOGOS = PRIMEIRA_RODADA   # usar todos por padrão


def main():
    os.makedirs("output", exist_ok=True)

    pred = Predictor(
        anos_recentes=8,
        pts_mosca=PTS_MOSCA,
        pts_resultado=PTS_RESULTADO,
    )

    # ── Perfis de artilheiros ────────────────────
    perfis = pred.modelo.perfis_jogadores
    if perfis:
        from player_features import resumo_perfis
        from data_loader import SELECOES_COPA_2026
        print("\n" + "=" * 55)
        print("  PERFIL DE ARTILHEIROS — SELEÇÕES DA COPA 2026")
        print("=" * 55)
        df_perfis = resumo_perfis(perfis, selecoes=SELECOES_COPA_2026)
        if not df_perfis.empty:
            print(df_perfis.to_string(index=False))
            os.makedirs("output", exist_ok=True)
            df_perfis.to_csv("output/perfis_artilheiros.csv", index=False, encoding="utf-8-sig")
            print("\n  ↑ em alta (tendência > 1.3)  ↓ em baixa (< 0.7)  → estável")

    # ── Ranking de forças ────────────────────
    print("\n" + "=" * 55)
    print("  RANKING DE FORÇA (seleções da Copa 2026)")
    print("=" * 55)
    df_forcas = pred.ranking_forcas(top=48)
    print(df_forcas[["Seleção", "Jogos", "Ataque", "Defesa (sofrida)"]].to_string())
    os.makedirs("output", exist_ok=True)
    df_forcas.to_csv("output/ranking_forcas.csv", index=True, encoding="utf-8-sig")

    # ── Palpites 1ª rodada ───────────────────
    df_palpites = pred.relatorio_rodada(MEUS_JOGOS, campo_neutro=True)

    print("\n" + "=" * 55)
    print("  RESUMO — 1ª RODADA COPA 2026")
    print("=" * 55)
    print(df_palpites[["Mandante", "Visitante", "Palpite",
                        "P(mandante)%", "P(empate)%", "P(visitante)%",
                        "Confiança"]].to_string(index=False))

    pred.salvar_csv(df_palpites, "output/palpites_rodada1.csv")

    # ── Simulação de todos os grupos ─────────
    print("\n" + "=" * 55)
    print("  SIMULAÇÃO COMPLETA — FASE DE GRUPOS")
    print("=" * 55)
    pred.simular_fase_grupos(GRUPOS_COPA_2026)


if __name__ == "__main__":
    main()
