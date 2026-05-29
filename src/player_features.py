"""
player_features.py
Calcula o perfil ofensivo de cada seleção com base nos artilheiros históricos,
e usa esses dados para ajustar o λ do modelo de Poisson.

Fonte: dataset público de artilheiros internacionais
  https://github.com/martj42/international_results (goalscorers.csv)
  Mesmo repositório dos dados históricos de partidas — sem API extra.

Métricas calculadas
-------------------
  gols_pond        : gols ponderados por tempo (meia-vida 1.5 anos)
  diversidade      : 1 - HHI, quão distribuídos estão os gols (0=1 jogador, 1=muito espalhado)
  tendencia        : gols últimos 12m / gols 12-24m atrás (> 1 = seleção em alta)
  fator_ataque     : ajuste multiplicativo no λ ofensivo (0.85 a 1.15)
  top3             : os 3 maiores artilheiros recentes da seleção
"""

import os
import io
import requests
import numpy as np
import pandas as pd

GOALSCORERS_URL = (
    "https://raw.githubusercontent.com/martj42/international_results/master/goalscorers.csv"
)
CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "goalscorers.csv")

# Meia-vida do peso temporal (anos)
MEIA_VIDA = 1.5

# Janela de análise (anos)
JANELA_ANOS = 3

# Amplitude do fator de ajuste: o modelo pode subir/descer o λ nesse %
# Ex: 0.12 → fator entre 0.88 e 1.12
AMPLITUDE = 0.12


def _carregar_goalscorers() -> pd.DataFrame:
    """Baixa ou carrega do cache o dataset de artilheiros."""
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)

    if os.path.exists(CACHE_PATH):
        df = pd.read_csv(CACHE_PATH, parse_dates=["date"])
        # Atualiza se o cache tiver mais de 7 dias
        idade_dias = (pd.Timestamp.now() - pd.Timestamp(os.path.getmtime(CACHE_PATH), unit="s")).days
        if idade_dias <= 7:
            return df
        print("[→] Atualizando cache de artilheiros...")

    print("[→] Baixando dataset de artilheiros internacionais...")
    r = requests.get(GOALSCORERS_URL, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), parse_dates=["date"])
    df.to_csv(CACHE_PATH, index=False)
    print(f"[✓] {len(df)} registros de gols baixados")
    return df


def calcular_perfil_artilheiros(janela_anos: int = JANELA_ANOS) -> dict:
    """
    Calcula o perfil ofensivo de cada seleção.

    Retorna
    -------
    dict: { seleção: { gols_pond, diversidade, tendencia, fator_ataque, top3 } }
    """
    df = _carregar_goalscorers()

    # Remove gols contra
    df = df[df["own_goal"] == False].copy()

    now = pd.Timestamp.now()
    df["anos_atras"] = (now - df["date"]).dt.days / 365.25
    df["peso"] = np.exp(-df["anos_atras"] / MEIA_VIDA)

    # Filtra janela de análise
    df = df[df["anos_atras"] <= janela_anos]

    perfis = {}
    todas_selecoes = df["team"].unique()

    for team in todas_selecoes:
        gols = df[df["team"] == team].copy()
        if len(gols) < 3:
            continue

        total_pond = gols["peso"].sum()

        # Diversidade de artilheiros (1 - HHI)
        share = gols.groupby("scorer")["peso"].sum() / total_pond
        hhi = float((share ** 2).sum())
        diversidade = round(1 - hhi, 3)

        # Tendência: últimos 12m vs 12-24m
        ultimos_12m = gols[gols["anos_atras"] <= 1]["peso"].sum()
        anteriores  = gols[(gols["anos_atras"] > 1) & (gols["anos_atras"] <= 2)]["peso"].sum()
        tendencia = round(float(ultimos_12m / (anteriores + 0.5)), 3)

        # Top 3 artilheiros recentes
        top3 = gols.groupby("scorer")["peso"].sum().nlargest(3).index.tolist()

        perfis[team] = {
            "gols_pond":   round(float(total_pond), 2),
            "diversidade": diversidade,
            "tendencia":   tendencia,
            "top3":        top3,
        }

    # Calcula fator_ataque normalizado
    _adicionar_fator_ataque(perfis)

    n = len(perfis)
    print(f"[✓] Perfil ofensivo calculado para {n} seleções")
    return perfis


def _adicionar_fator_ataque(perfis: dict) -> None:
    """
    Calcula fator_ataque para cada seleção e adiciona in-place.

    Lógica:
      score = log(gols_pond + 1) * tendencia * (0.5 + 0.5 * diversidade)

    Normalizado entre [1 - AMPLITUDE, 1 + AMPLITUDE] via percentil.
    Times na mediana ficam com fator 1.0. Times em boa forma ficam acima.
    """
    if not perfis:
        return

    scores = {}
    for team, p in perfis.items():
        score = (
            np.log(p["gols_pond"] + 1)
            * p["tendencia"]
            * (0.5 + 0.5 * p["diversidade"])
        )
        scores[team] = float(score)

    vals = np.array(list(scores.values()))
    p10, p90 = np.percentile(vals, 10), np.percentile(vals, 90)
    rng = p90 - p10 if p90 > p10 else 1.0

    for team in perfis:
        s = scores[team]
        # Normaliza para [-1, 1] usando p10–p90 como referência
        norm = np.clip((s - (p10 + p90) / 2) / (rng / 2), -1, 1)
        fator = round(float(1.0 + AMPLITUDE * norm), 4)
        perfis[team]["fator_ataque"] = fator


def fator_para_jogo(perfis: dict, mandante: str, visitante: str) -> tuple:
    """
    Retorna (fator_m, fator_v) para ajustar os lambdas de uma partida.

    Times não encontrados no perfil recebem fator 1.0 (neutro).
    """
    fm = perfis.get(mandante, {}).get("fator_ataque", 1.0)
    fv = perfis.get(visitante, {}).get("fator_ataque", 1.0)
    return fm, fv


def resumo_perfis(perfis: dict, selecoes: list = None) -> pd.DataFrame:
    """Retorna DataFrame com o perfil de cada seleção, ordenado por fator_ataque."""
    rows = []
    for team, p in perfis.items():
        if selecoes and team not in selecoes:
            continue
        rows.append({
            "Seleção":        team,
            "Gols pond.":     p["gols_pond"],
            "Diversidade":    p["diversidade"],
            "Tendência":      p["tendencia"],
            "Fator ataque":   p["fator_ataque"],
            "Top artilheiros": ", ".join(p["top3"][:2]),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values("Fator ataque", ascending=False).reset_index(drop=True)
