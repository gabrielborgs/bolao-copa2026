"""
pontuacao.py
Registra resultados reais e calcula pontuação do bolão automaticamente.

Uso
---
    from pontuacao import Placar, calcular_pontos, relatorio_rodada

    resultados = [
        Placar("Mexico",       "South Africa", palpite=(1,0), real=(2,0)),
        Placar("South Korea",  "Czech Republic", palpite=(2,0), real=(1,0)),
        ...
    ]
    relatorio_rodada(resultados, pts_mosca=3, pts_resultado=1)
"""

from dataclasses import dataclass
from typing import Optional
import os


@dataclass
class Placar:
    mandante:  str
    visitante: str
    palpite:   tuple          # (gols_m, gols_v) que você apostou
    real:      Optional[tuple] = None   # (gols_m, gols_v) real — None = jogo ainda não jogado


def resultado(placar: tuple) -> str:
    """Retorna 'mandante', 'empate' ou 'visitante'."""
    m, v = placar
    if m > v:   return "mandante"
    if m < v:   return "visitante"
    return "empate"


def calcular_pontos(p: Placar, pts_mosca=3, pts_resultado=1) -> dict:
    """
    Calcula pontos de um jogo conforme regras do Web Bolão.

    Retorna
    -------
    dict com: mosca, acerto_resultado, pontos, status
    """
    if p.real is None:
        return {"mosca": False, "acerto_resultado": False,
                "pontos": 0, "status": "⏳ Aguardando"}

    mosca = (p.palpite == p.real)
    acerto_res = (resultado(p.palpite) == resultado(p.real))

    if mosca:
        pts = pts_mosca
        status = "🎯 MOSCA"
    elif acerto_res:
        pts = pts_resultado
        status = "✓ Resultado"
    else:
        pts = 0
        status = "✗ Errou"

    return {
        "mosca": mosca,
        "acerto_resultado": acerto_res,
        "pontos": pts,
        "status": status,
    }


def relatorio_rodada(
    jogos: list,
    pts_mosca: float = 3.0,
    pts_resultado: float = 1.0,
    nome_rodada: str = "1ª Rodada",
    salvar_csv: bool = True,
):
    """
    Imprime o relatório completo de pontuação de uma rodada.

    Parâmetros
    ----------
    jogos : list[Placar]
    pts_mosca : pontos por placar exato
    pts_resultado : pontos por resultado correto (sem mosca)
    nome_rodada : label para o relatório
    salvar_csv : se True, salva em output/pontuacao_<rodada>.csv
    """
    print()
    print("=" * 58)
    print(f"  PONTUAÇÃO — {nome_rodada.upper()}")
    print("=" * 58)
    print(f"  {'Jogo':<32} {'Palpite':>7}  {'Real':>7}  {'Pts':>4}  Status")
    print("-" * 58)

    total_pts = 0
    total_mosca = 0
    total_ares = 0
    total_jsa = 0
    rows = []

    for p in jogos:
        r = calcular_pontos(p, pts_mosca, pts_resultado)
        jogo_str = f"{p.mandante[:14]} × {p.visitante[:14]}"
        palpite_str = f"{p.palpite[0]}×{p.palpite[1]}"
        real_str = f"{p.real[0]}×{p.real[1]}" if p.real else "  —  "

        total_pts += r["pontos"]
        if r["mosca"]:          total_mosca += 1
        if r["acerto_resultado"]: total_ares += 1
        if p.real is None:      total_jsa += 1

        print(f"  {jogo_str:<32} {palpite_str:>7}  {real_str:>7}  {r['pontos']:>4}  {r['status']}")

        rows.append({
            "Mandante": p.mandante,
            "Visitante": p.visitante,
            "Palpite": palpite_str,
            "Real": real_str,
            "Pontos": r["pontos"],
            "Status": r["status"],
            "MSC": "Sim" if r["mosca"] else "",
            "ARES": "Sim" if r["acerto_resultado"] else "",
        })

    print("-" * 58)
    jogos_jogados = len([j for j in jogos if j.real is not None])
    print(f"  Jogos: {jogos_jogados}/{len(jogos)}  |  "
          f"Pontos: {total_pts}  |  "
          f"Moscas: {total_mosca}  |  "
          f"ARES: {total_ares}  |  "
          f"JSA: {total_jsa}")
    print("=" * 58)

    # Salva CSV
    if salvar_csv and rows:
        try:
            import pandas as pd
            os.makedirs("output", exist_ok=True)
            nome_arquivo = f"output/pontuacao_{nome_rodada.replace(' ', '_').lower()}.csv"
            pd.DataFrame(rows).to_csv(nome_arquivo, index=False, encoding="utf-8-sig")
            print(f"[✓] Pontuação salva em: {nome_arquivo}")
        except Exception as e:
            print(f"[!] Erro ao salvar CSV: {e}")

    return {
        "pontos": total_pts,
        "moscas": total_mosca,
        "ares": total_ares,
        "jsa": total_jsa,
        "jogos_jogados": jogos_jogados,
    }
