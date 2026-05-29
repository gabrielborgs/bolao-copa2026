"""
predictor.py
Gera palpites otimizados para o bolão e produz relatórios.

Uso
---
    from predictor import Predictor

    pred = Predictor()  # carrega dados e treina o modelo automaticamente
    pred.palpite("Brazil", "Argentina")
    pred.relatorio_rodada(jogos)
    pred.salvar_csv(jogos, "output/rodada_1.csv")
"""

import os
import sys
import pandas as pd
import numpy as np

# Adiciona src ao path para importações relativas
sys.path.insert(0, os.path.dirname(__file__))

from data_loader import carregar_partidas, filtrar_selecoes_copa, historico_confronto
from features import calcular_forcas, resumo_forcas
from model import ModeloPoisson


OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


class Predictor:
    """
    Interface principal para geração de palpites do bolão.

    Parâmetros
    ----------
    anos_recentes : int
        Quantos anos de histórico usar para treinar (padrão: 8)
    pts_mosca : float
        Pontos por acerto exato (padrão: 3)
    pts_resultado : float
        Pontos por acerto de resultado sem ser mosca (padrão: 1)
    """

    def __init__(self, anos_recentes=8, pts_mosca=3.0, pts_resultado=1.0):
        self.pts_mosca = pts_mosca
        self.pts_resultado = pts_resultado
        self._carregar(anos_recentes)

    def _carregar(self, anos_recentes):
        print("=" * 55)
        print("  BOLÃO COPA 2026 — Sistema Preditivo")
        print("=" * 55)
        print()
        print("[→] Carregando dados históricos...")
        self.df = carregar_partidas(anos_recentes=anos_recentes)
        self.df_copa = filtrar_selecoes_copa(self.df)

        print("[→] Calculando força das seleções...")
        self.stats, self.media_global = calcular_forcas(self.df_copa)

        self.modelo = ModeloPoisson(self.stats, self.media_global)

        print("[→] Carregando perfis de artilheiros (forma individual)...")
        self.modelo.carregar_perfis_jogadores()

        print("[✓] Sistema pronto!\n")

    def palpite(
        self,
        mandante: str,
        visitante: str,
        campo_neutro: bool = True,
        verbose: bool = True
    ) -> dict:
        """
        Gera palpite otimizado para um jogo.

        Parâmetros
        ----------
        mandante : str
            Nome da seleção (ex: "Brazil", "Argentina")
        visitante : str
            Nome da seleção visitante
        campo_neutro : bool
            Copa do Mundo é sempre campo neutro (True)
        verbose : bool
            Se True, imprime o relatório do jogo

        Retorna
        -------
        dict com toda a análise e o palpite recomendado
        """
        resultado = self.modelo.prever(mandante, visitante, campo_neutro)
        palpite = self.modelo.melhor_palpite(resultado, self.pts_mosca, self.pts_resultado)
        h2h = historico_confronto(self.df, mandante, visitante)

        analise = {
            **resultado,
            "palpite": palpite,
            "palpite_str": f"{palpite[0]}×{palpite[1]}",
            "h2h": h2h,
        }

        if verbose:
            self._imprimir_jogo(analise)

        return analise

    def _imprimir_jogo(self, a: dict):
        """Imprime análise formatada de um jogo."""
        m = a["mandante"]
        v = a["visitante"]
        pm, pv = a["palpite"]

        perfis = self.modelo.perfis_jogadores
        fm = perfis.get(m, {}).get("fator_ataque", 1.0)
        fv = perfis.get(v, {}).get("fator_ataque", 1.0)
        top_m = perfis.get(m, {}).get("top3", [])
        top_v = perfis.get(v, {}).get("top3", [])
        tend_m = perfis.get(m, {}).get("tendencia", None)
        tend_v = perfis.get(v, {}).get("tendencia", None)

        def seta(t):
            if t is None: return ""
            if t >= 1.3:  return " ↑"
            if t <= 0.7:  return " ↓"
            return " →"

        print(f"┌─ {m} × {v} " + "─" * max(0, 44 - len(m) - len(v)) + "┐")
        print(f"│  Gols esperados: {m} {a['lambda_mandante']:.2f}  ×  {v} {a['lambda_visitante']:.2f}")

        # Fator de jogadores
        if fm != 1.0 or fv != 1.0:
            print(f"│  Fator jogadores: {m[:14]} {fm:.3f}{seta(tend_m)}  |  {v[:14]} {fv:.3f}{seta(tend_v)}")

        print(f"│")
        print(f"│  Probabilidades de resultado:")
        print(f"│    Vitória {m[:15]:<15} {a['prob_mandante']*100:5.1f}%")
        print(f"│    Empate              {a['prob_empate']*100:5.1f}%")
        print(f"│    Vitória {v[:15]:<15} {a['prob_visitante']*100:5.1f}%")
        print(f"│")
        print(f"│  Top 5 placares mais prováveis:")
        for g_m, g_v, p in a["top_placares"][:5]:
            marker = " ◄ PALPITE" if (g_m, g_v) == a["palpite"] else ""
            print(f"│    {g_m}×{g_v}  ({p*100:4.1f}%){marker}")
        print(f"│")

        # Top artilheiros
        if top_m:
            print(f"│  Artilheiros {m[:10]}: {', '.join(top_m[:3])}")
        if top_v:
            print(f"│  Artilheiros {v[:10]}: {', '.join(top_v[:3])}")
        if top_m or top_v:
            print(f"│")

        h = a["h2h"]
        if h["jogos"] > 0:
            print(f"│  H2H (últimos {h['jogos']} jogos):")
            print(f"│    {m}: {h['vitorias_a']}V  Empates: {h['empates']}  {v}: {h['vitorias_b']}V")
            print(f"│    Média gols: {h['media_gols_a']:.1f} × {h['media_gols_b']:.1f}")
        else:
            print(f"│  H2H: Sem confrontos registrados")

        print(f"│")
        print(f"│  ★ PALPITE RECOMENDADO: {pm}×{pv}")
        print(f"└" + "─" * 50)
        print()

    def relatorio_rodada(self, jogos: list, campo_neutro: bool = True) -> pd.DataFrame:
        """
        Gera palpites para uma lista de jogos.

        Parâmetros
        ----------
        jogos : list of tuples
            [(mandante, visitante), ...] ou [(mandante, visitante, campo_neutro), ...]

        Retorna
        -------
        pd.DataFrame com todos os palpites
        """
        print("\n" + "=" * 55)
        print("  RELATÓRIO DE PALPITES")
        print("=" * 55 + "\n")

        rows = []
        for jogo in jogos:
            if len(jogo) == 3:
                m, v, neutro = jogo
            else:
                m, v = jogo
                neutro = campo_neutro

            a = self.palpite(m, v, campo_neutro=neutro, verbose=True)
            rows.append({
                "Mandante": m,
                "Visitante": v,
                "Palpite": a["palpite_str"],
                "P(mandante)%": round(a["prob_mandante"] * 100, 1),
                "P(empate)%": round(a["prob_empate"] * 100, 1),
                "P(visitante)%": round(a["prob_visitante"] * 100, 1),
                "λ_mandante": a["lambda_mandante"],
                "λ_visitante": a["lambda_visitante"],
                "Confiança": self._nivel_confianca(a),
            })

        df = pd.DataFrame(rows)
        return df

    def _nivel_confianca(self, analise: dict) -> str:
        """Classifica a confiança do palpite."""
        probs = [analise["prob_mandante"], analise["prob_empate"], analise["prob_visitante"]]
        max_p = max(probs)
        if max_p >= 0.55:
            return "Alta"
        elif max_p >= 0.40:
            return "Média"
        else:
            return "Baixa"

    def ranking_forcas(self, top=20) -> pd.DataFrame:
        """Mostra o ranking de força das seleções."""
        df = resumo_forcas(self.stats)
        return df.head(top)

    def salvar_csv(self, df: pd.DataFrame, nome_arquivo: str = None):
        """Salva o relatório de palpites em CSV."""
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        if nome_arquivo is None:
            nome_arquivo = os.path.join(OUTPUT_DIR, "palpites.csv")
        df.to_csv(nome_arquivo, index=False, encoding="utf-8-sig")
        print(f"[✓] Palpites salvos em: {nome_arquivo}")
        return nome_arquivo

    def simular_fase_grupos(self, grupos: dict) -> dict:
        """
        Simula a fase de grupos e projeta classificados.

        Parâmetros
        ----------
        grupos : dict
            {"A": ["Brazil", "Serbia", "Switzerland", "Cameroon"], ...}

        Retorna
        -------
        dict com classificação simulada por grupo
        """
        resultados = {}

        for grupo, selecoes in grupos.items():
            print(f"\n--- Grupo {grupo} ---")
            tabela = {s: {"pts": 0, "gf": 0, "gs": 0, "jogos": 0} for s in selecoes}

            # Gera todos os jogos do grupo (round-robin)
            for i, m in enumerate(selecoes):
                for v in selecoes[i+1:]:
                    a = self.palpite(m, v, campo_neutro=True, verbose=False)
                    gm, gv = a["palpite"]

                    tabela[m]["gf"] += gm
                    tabela[m]["gs"] += gv
                    tabela[m]["jogos"] += 1
                    tabela[v]["gf"] += gv
                    tabela[v]["gs"] += gm
                    tabela[v]["jogos"] += 1

                    if gm > gv:
                        tabela[m]["pts"] += 3
                    elif gm == gv:
                        tabela[m]["pts"] += 1
                        tabela[v]["pts"] += 1
                    else:
                        tabela[v]["pts"] += 3

            # Ordena por pontos → saldo → gols marcados
            classif = sorted(
                tabela.items(),
                key=lambda x: (x[1]["pts"], x[1]["gf"] - x[1]["gs"], x[1]["gf"]),
                reverse=True
            )

            print(f"{'Pos':<4} {'Seleção':<20} {'P':>3} {'GF':>4} {'GS':>4} {'SG':>4}")
            print("-" * 40)
            for pos, (sel, s) in enumerate(classif, 1):
                sg = s["gf"] - s["gs"]
                qualif = " ✓" if pos <= 2 else ""
                print(f"{pos:<4} {sel:<20} {s['pts']:>3} {s['gf']:>4} {s['gs']:>4} {sg:>4}{qualif}")

            resultados[grupo] = classif

        return resultados
