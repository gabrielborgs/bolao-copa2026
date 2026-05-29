"""
features.py
Calcula a força de ataque e defesa de cada seleção para o modelo de Poisson.

Metodologia Dixon-Coles simplificada:
  - Força de ataque  = média de gols marcados / média global
  - Força de defesa  = média de gols sofridos / média global (invertida)
  - Pesos temporais: partidas mais recentes têm peso maior
"""

import numpy as np
import pandas as pd


# Fator de vantagem de jogar em casa (partidas em campo neutro = 1.0)
FATOR_CASA = 1.25

# Peso das partidas por tipo de competição
PESO_TORNEIO = {
    "FIFA World Cup": 4.0,
    "FIFA World Cup qualification": 2.5,
    "CONMEBOL World Cup qualification": 2.5,
    "UEFA Euro": 3.5,
    "UEFA Euro qualification": 2.0,
    "Copa América": 3.0,
    "AFC Asian Cup": 3.0,
    "CAF Africa Cup of Nations": 3.0,
    "CONCACAF Gold Cup": 2.5,
    "Friendly": 0.5,
}


def peso_temporal(data_partida, meia_vida_anos=2.0):
    """
    Retorna o peso exponencial baseado na data da partida.
    Partidas mais recentes têm peso maior.
    """
    hoje = pd.Timestamp.now()
    anos_passados = (hoje - data_partida).days / 365.25
    return np.exp(-anos_passados / meia_vida_anos)


def peso_torneio(nome_torneio):
    """Retorna o peso do torneio. Padrão = 1.0 para torneios desconhecidos."""
    for chave, peso in PESO_TORNEIO.items():
        if chave.lower() in str(nome_torneio).lower():
            return peso
    return 1.0


def calcular_forcas(df, n_minimo=3):
    """
    Calcula força de ataque e defesa de cada seleção.

    Parâmetros
    ----------
    df : pd.DataFrame
        Partidas históricas (saída de data_loader.carregar_partidas)
    n_minimo : int
        Mínimo de partidas para incluir a seleção no modelo

    Retorna
    -------
    dict com {seleção: {ataque, defesa, jogos, media_gols_marcados, media_gols_sofridos}}
    """
    # Calcula pesos para cada partida
    df = df.copy()
    df["peso_temp"] = df["data"].apply(peso_temporal)
    df["peso_torneio"] = df["torneio"].apply(peso_torneio)
    df["peso"] = df["peso_temp"] * df["peso_torneio"]

    # Constrói dicionário de stats por seleção
    stats = {}

    todas_selecoes = set(df["mandante"]) | set(df["visitante"])

    for selecao in todas_selecoes:
        # Partidas como mandante
        casa = df[df["mandante"] == selecao].copy()
        casa_marcados = (casa["gols_mandante"] * casa["peso"]).sum()
        casa_sofridos = (casa["gols_visitante"] * casa["peso"]).sum()
        casa_peso_total = casa["peso"].sum()

        # Partidas como visitante
        fora = df[df["visitante"] == selecao].copy()
        fora_marcados = (fora["gols_visitante"] * fora["peso"]).sum()
        fora_sofridos = (fora["gols_mandante"] * fora["peso"]).sum()
        fora_peso_total = fora["peso"].sum()

        total_jogos = len(casa) + len(fora)

        if total_jogos < n_minimo:
            continue

        peso_total = casa_peso_total + fora_peso_total
        if peso_total == 0:
            continue

        total_marcados = casa_marcados + fora_marcados
        total_sofridos = casa_sofridos + fora_sofridos

        media_marcados = total_marcados / peso_total
        media_sofridos = total_sofridos / peso_total

        stats[selecao] = {
            "jogos": total_jogos,
            "media_gols_marcados": round(media_marcados, 4),
            "media_gols_sofridos": round(media_sofridos, 4),
            "_marcados_ponderados": total_marcados,
            "_sofridos_ponderados": total_sofridos,
            "_peso_total": peso_total,
        }

    # Calcula média global (base de referência)
    todos_marcados = sum(v["_marcados_ponderados"] for v in stats.values())
    todos_sofridos = sum(v["_sofridos_ponderados"] for v in stats.values())
    todos_pesos = sum(v["_peso_total"] for v in stats.values())

    if todos_pesos == 0:
        raise ValueError("Nenhum dado encontrado para calcular força das seleções")

    media_global_marcados = todos_marcados / todos_pesos
    media_global_sofridos = todos_sofridos / todos_pesos

    if media_global_marcados == 0:
        raise ValueError("Média global de gols é zero — verifique os dados")

    # Calcula índices de força normalizados
    for selecao in stats:
        ataque = stats[selecao]["media_gols_marcados"] / media_global_marcados
        defesa = stats[selecao]["media_gols_sofridos"] / media_global_sofridos

        # Força defensiva: menor é melhor → invertemos para que > 1 = defesa forte
        forcas_defesa_invertida = 1 / defesa if defesa > 0 else 1.0

        stats[selecao]["ataque"] = round(ataque, 4)
        stats[selecao]["defesa_sofrida"] = round(defesa, 4)   # > 1 = sofre mais
        stats[selecao]["defesa_eficiencia"] = round(forcas_defesa_invertida, 4)

        # Limpa campos internos
        del stats[selecao]["_marcados_ponderados"]
        del stats[selecao]["_sofridos_ponderados"]
        del stats[selecao]["_peso_total"]

    print(f"[✓] Força calculada para {len(stats)} seleções")
    print(f"    Média global: {media_global_marcados:.3f} gols/jogo")
    return stats, media_global_marcados


def top_selecoes(stats, n=10, criterio="ataque"):
    """Retorna as N seleções mais fortes segundo o critério escolhido."""
    ordenado = sorted(stats.items(), key=lambda x: x[1].get(criterio, 0), reverse=True)
    return ordenado[:n]


def resumo_forcas(stats):
    """Retorna um DataFrame com o resumo das forças de todas as seleções."""
    rows = []
    for selecao, dados in stats.items():
        rows.append({
            "Seleção": selecao,
            "Jogos": dados["jogos"],
            "Ataque": dados["ataque"],
            "Defesa (sofrida)": dados["defesa_sofrida"],
            "Média marcados": dados["media_gols_marcados"],
            "Média sofridos": dados["media_gols_sofridos"],
        })
    df = pd.DataFrame(rows)
    df = df.sort_values("Ataque", ascending=False).reset_index(drop=True)
    df.index += 1
    return df
