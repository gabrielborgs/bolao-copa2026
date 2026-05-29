"""
model.py
Modelo de Poisson duplo para previsão de placares em partidas de futebol.

Referência: Dixon & Coles (1997) "Modelling Association Football Scores
and Inefficiencies in the Football Betting Market"

O modelo estima dois lambdas independentes:
  λ_casa  = média_global × ataque_casa × defesa_fora × fator_casa
  λ_fora  = média_global × ataque_fora × defesa_casa

Com os lambdas, calcula P(X=k) via distribuição de Poisson para cada time,
gerando uma matriz de probabilidades P(placar = i×j).
"""

import numpy as np
from scipy.stats import poisson

from features import FATOR_CASA


# Máximo de gols considerados na matriz (0 a MAX_GOLS inclusive)
MAX_GOLS = 8


class ModeloPoisson:
    """
    Modelo de Poisson duplo para previsão de partidas de futebol.

    Incorpora opcionalmente um fator de forma individual dos jogadores
    (calculado por player_features.py) que ajusta o λ ofensivo de cada time.

    Uso
    ---
    >>> modelo = ModeloPoisson(stats, media_global)
    >>> modelo.carregar_perfis_jogadores()          # opcional, mas recomendado
    >>> resultado = modelo.prever("Brazil", "Argentina", campo_neutro=True)
    """

    def __init__(self, stats: dict, media_global: float):
        """
        Parâmetros
        ----------
        stats : dict
            Dicionário de forças das seleções (saída de features.calcular_forcas)
        media_global : float
            Média global de gols por jogo
        """
        self.stats = stats
        self.media_global = media_global
        self.perfis_jogadores = {}   # preenchido via carregar_perfis_jogadores()

    def carregar_perfis_jogadores(self, perfis: dict = None):
        """
        Carrega perfis de artilheiros para ajuste do λ.

        Se perfis=None, baixa automaticamente via player_features.
        """
        if perfis is not None:
            self.perfis_jogadores = perfis
            return

        try:
            from player_features import calcular_perfil_artilheiros
            self.perfis_jogadores = calcular_perfil_artilheiros()
            n_com_fator = sum(
                1 for p in self.perfis_jogadores.values()
                if p.get("fator_ataque", 1.0) != 1.0
            )
            print(f"[✓] Fator de jogadores ativo para {n_com_fator} seleções")
        except Exception as e:
            print(f"[!] Perfis de jogadores indisponíveis: {e}")
            self.perfis_jogadores = {}

    def _fator_jogadores(self, time: str) -> float:
        """Retorna o fator de ajuste ofensivo baseado nos artilheiros recentes."""
        return self.perfis_jogadores.get(time, {}).get("fator_ataque", 1.0)

    def _lambda(self, time_ataque: str, time_defesa: str, em_casa: bool) -> float:
        """Calcula o lambda (gols esperados) de um time, com ajuste de jogadores."""
        ataque = self.stats.get(time_ataque, {}).get("ataque", 1.0)
        defesa_adv = self.stats.get(time_defesa, {}).get("defesa_sofrida", 1.0)
        fator_casa = FATOR_CASA if em_casa else 1.0
        fator_jogadores = self._fator_jogadores(time_ataque)
        lam = self.media_global * ataque * defesa_adv * fator_casa * fator_jogadores
        # Limita para valores razoáveis
        return max(0.1, min(lam, 6.0))

    def prever(
        self,
        mandante: str,
        visitante: str,
        campo_neutro: bool = False
    ) -> dict:
        """
        Gera previsão completa para uma partida.

        Parâmetros
        ----------
        mandante : str
            Nome da seleção mandante (ou time A em campo neutro)
        visitante : str
            Nome da seleção visitante (ou time B em campo neutro)
        campo_neutro : bool
            Se True, remove o fator vantagem de casa

        Retorna
        -------
        dict com:
          - lambda_mandante, lambda_visitante : gols esperados
          - matriz : np.ndarray (MAX_GOLS+1 × MAX_GOLS+1) de probabilidades
          - prob_mandante, prob_empate, prob_visitante : probabilidades de resultado
          - placar_mais_provavel : (gols_m, gols_v)
          - top_placares : lista dos 5 placares mais prováveis [(gols_m, gols_v, prob), ...]
          - mandante, visitante : nomes
        """
        # Avisa se seleção não está na base
        for time in [mandante, visitante]:
            if time not in self.stats:
                print(f"[!] '{time}' não encontrado na base → usando força média (1.0)")

        em_casa = not campo_neutro

        lam_m = self._lambda(mandante, visitante, em_casa=em_casa)
        lam_v = self._lambda(visitante, mandante, em_casa=False)

        # Matriz de probabilidades P(gols_mandante=i, gols_visitante=j)
        prob_m = poisson.pmf(range(MAX_GOLS + 1), lam_m)
        prob_v = poisson.pmf(range(MAX_GOLS + 1), lam_v)
        matriz = np.outer(prob_m, prob_v)  # shape: (MAX_GOLS+1, MAX_GOLS+1)

        # Probabilidades de resultado
        p_mandante = float(np.sum(np.tril(matriz, -1)))   # i > j
        p_visitante = float(np.sum(np.triu(matriz, 1)))   # j > i
        p_empate = float(np.trace(matriz))                # i == j

        # Placar mais provável
        idx = np.unravel_index(np.argmax(matriz), matriz.shape)
        placar_mais_provavel = (int(idx[0]), int(idx[1]))

        # Top 5 placares
        flat = [(i, j, float(matriz[i, j]))
                for i in range(MAX_GOLS + 1)
                for j in range(MAX_GOLS + 1)]
        flat.sort(key=lambda x: x[2], reverse=True)
        top_placares = flat[:5]

        return {
            "mandante": mandante,
            "visitante": visitante,
            "campo_neutro": campo_neutro,
            "lambda_mandante": round(lam_m, 3),
            "lambda_visitante": round(lam_v, 3),
            "matriz": matriz,
            "prob_mandante": round(p_mandante, 4),
            "prob_empate": round(p_empate, 4),
            "prob_visitante": round(p_visitante, 4),
            "placar_mais_provavel": placar_mais_provavel,
            "top_placares": [(g_m, g_v, round(p, 4)) for g_m, g_v, p in top_placares],
        }

    def pontos_esperados(
        self,
        resultado: dict,
        pts_mosca: float = 3.0,
        pts_resultado: float = 1.0
    ) -> list:
        """
        Calcula o valor esperado de pontos para cada placar possível,
        considerando as regras do bolão (mosca + acerto de resultado).

        Parâmetros
        ----------
        resultado : dict
            Saída de self.prever()
        pts_mosca : float
            Pontos por acerto exato de placar
        pts_resultado : float
            Pontos por acerto de resultado (sem ser mosca)

        Retorna
        -------
        Lista de (gols_m, gols_v, e_pontos) ordenada por valor esperado decrescente
        """
        matriz = resultado["matriz"]
        valores = []

        for i in range(MAX_GOLS + 1):
            for j in range(MAX_GOLS + 1):
                p_exato = float(matriz[i, j])

                # Probabilidade de acertar o resultado mas não ser mosca
                if i > j:
                    # Mandante vence → toda a região i > j exceto [i,j]
                    p_result = resultado["prob_mandante"] - p_exato
                elif i < j:
                    p_result = resultado["prob_visitante"] - p_exato
                else:
                    p_result = resultado["prob_empate"] - p_exato

                e_pts = pts_mosca * p_exato + pts_resultado * p_result
                valores.append((i, j, round(e_pts, 5)))

        valores.sort(key=lambda x: x[2], reverse=True)
        return valores

    def melhor_palpite(
        self,
        resultado: dict,
        pts_mosca: float = 3.0,
        pts_resultado: float = 1.0
    ) -> tuple:
        """
        Retorna o palpite que maximiza os pontos esperados no bolão.

        Retorna
        -------
        (gols_mandante, gols_visitante)
        """
        ranking = self.pontos_esperados(resultado, pts_mosca, pts_resultado)
        return (ranking[0][0], ranking[0][1])
