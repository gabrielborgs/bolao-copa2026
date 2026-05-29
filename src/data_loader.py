"""
data_loader.py
Carrega e prepara dados históricos de partidas internacionais.

Fonte principal: dataset Kaggle "International football results"
  https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017
  → Baixe o arquivo results.csv e coloque em data/results.csv

Como alternativa, o módulo tenta baixar um espelho público do mesmo dataset.
"""

import os
import requests
import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
RESULTS_CSV = os.path.join(DATA_DIR, "results.csv")

# Seleções classificadas para a Copa do Mundo 2026 (48 seleções)
SELECOES_COPA_2026 = [
    # América do Sul (6)
    "Argentina", "Brazil", "Colombia", "Ecuador", "Uruguay", "Venezuela",
    # América do Norte/Central/Caribe (6 + 2 playoff)
    "United States", "Mexico", "Canada", "Panama", "Costa Rica", "Honduras",
    # Europa (16)
    "Germany", "France", "Spain", "England", "Portugal", "Netherlands",
    "Italy", "Belgium", "Croatia", "Serbia", "Switzerland", "Austria",
    "Denmark", "Scotland", "Turkey", "Czech Republic",
    # África (9)
    "Morocco", "Senegal", "Egypt", "Nigeria", "South Africa",
    "Cameroon", "Ghana", "Algeria", "Tunisia",
    # Ásia (8)
    "Japan", "South Korea", "Saudi Arabia", "Australia", "Iran",
    "Qatar", "Iraq", "Jordan",
    # Oceania (1)
    "New Zealand",
    # Playoff inter-confederações (2)
    "Ukraine", "Indonesia",
]


def garantir_dados():
    """Verifica se os dados existem; orienta o usuário caso contrário."""
    os.makedirs(DATA_DIR, exist_ok=True)

    if os.path.exists(RESULTS_CSV):
        print(f"[✓] Dados encontrados em {RESULTS_CSV}")
        return True

    print("[!] Arquivo data/results.csv não encontrado.")
    print("    Baixe o dataset em:")
    print("    https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017")
    print("    e salve como data/results.csv")
    print()
    print("    Tentando fonte alternativa (GitHub)...")

    # Espelho público com subset dos dados
    url = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            with open(RESULTS_CSV, "wb") as f:
                f.write(r.content)
            print(f"[✓] Dados baixados com sucesso ({len(r.content)//1024} KB)")
            return True
        else:
            print(f"[✗] Download falhou (status {r.status_code})")
    except Exception as e:
        print(f"[✗] Erro no download: {e}")

    return False


def carregar_partidas(anos_recentes=8, apenas_copa=False):
    """
    Carrega e filtra as partidas históricas.

    Parâmetros
    ----------
    anos_recentes : int
        Quantos anos para trás considerar (padrão: 8)
    apenas_copa : bool
        Se True, filtra apenas partidas de Copa do Mundo e Eliminatórias

    Retorna
    -------
    pd.DataFrame com colunas padronizadas
    """
    if not garantir_dados():
        raise FileNotFoundError(
            "Arquivo data/results.csv não encontrado. "
            "Baixe em: https://www.kaggle.com/datasets/martj42/"
            "international-football-results-from-1872-to-2017"
        )

    df = pd.read_csv(RESULTS_CSV, parse_dates=["date"])

    # Renomeia colunas para português
    df = df.rename(columns={
        "date": "data",
        "home_team": "mandante",
        "away_team": "visitante",
        "home_score": "gols_mandante",
        "away_score": "gols_visitante",
        "tournament": "torneio",
        "city": "cidade",
        "country": "pais",
        "neutral": "campo_neutro",
    })

    # Filtra por período recente
    data_corte = pd.Timestamp.now() - pd.DateOffset(years=anos_recentes)
    df = df[df["data"] >= data_corte].copy()

    # Filtra apenas torneios relevantes se solicitado
    if apenas_copa:
        torneios_relevantes = [
            "FIFA World Cup", "FIFA World Cup qualification",
            "UEFA Euro", "UEFA Euro qualification",
            "Copa América", "CONMEBOL World Cup qualification",
            "AFC Asian Cup", "CAF Africa Cup of Nations",
            "Friendly",
        ]
        df = df[df["torneio"].isin(torneios_relevantes)]

    # Remove partidas com dados faltando
    df = df.dropna(subset=["gols_mandante", "gols_visitante"])
    df["gols_mandante"] = df["gols_mandante"].astype(int)
    df["gols_visitante"] = df["gols_visitante"].astype(int)

    # Adiciona resultado
    df["resultado"] = np.where(
        df["gols_mandante"] > df["gols_visitante"], "mandante",
        np.where(df["gols_mandante"] < df["gols_visitante"], "visitante", "empate")
    )

    df = df.sort_values("data").reset_index(drop=True)
    print(f"[✓] {len(df)} partidas carregadas (últimos {anos_recentes} anos)")
    return df


def filtrar_selecoes_copa(df):
    """Filtra apenas partidas envolvendo seleções classificadas para 2026."""
    mask = (
        df["mandante"].isin(SELECOES_COPA_2026) &
        df["visitante"].isin(SELECOES_COPA_2026)
    )
    df_filtrado = df[mask].copy()
    print(f"[✓] {len(df_filtrado)} partidas entre seleções da Copa 2026")
    return df_filtrado


def historico_confronto(df, time_a, time_b, n=10):
    """
    Retorna os últimos N confrontos diretos entre duas seleções.

    Retorna
    -------
    dict com estatísticas do H2H
    """
    mask = (
        ((df["mandante"] == time_a) & (df["visitante"] == time_b)) |
        ((df["mandante"] == time_b) & (df["visitante"] == time_a))
    )
    h2h = df[mask].tail(n).copy()

    if len(h2h) == 0:
        return {"jogos": 0, "vitorias_a": 0, "empates": 0, "vitorias_b": 0,
                "gols_a": 0, "gols_b": 0}

    vitorias_a = 0
    vitorias_b = 0
    empates = 0
    gols_a = 0
    gols_b = 0

    for _, row in h2h.iterrows():
        if row["mandante"] == time_a:
            ga, gb = row["gols_mandante"], row["gols_visitante"]
        else:
            ga, gb = row["gols_visitante"], row["gols_mandante"]

        gols_a += ga
        gols_b += gb

        if ga > gb:
            vitorias_a += 1
        elif ga < gb:
            vitorias_b += 1
        else:
            empates += 1

    return {
        "jogos": len(h2h),
        "vitorias_a": vitorias_a,
        "empates": empates,
        "vitorias_b": vitorias_b,
        "gols_a": gols_a,
        "gols_b": gols_b,
        "media_gols_a": round(gols_a / len(h2h), 2),
        "media_gols_b": round(gols_b / len(h2h), 2),
    }
