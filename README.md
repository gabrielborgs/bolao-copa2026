# ⚽ Bolão Copa 2026 — Sistema Preditivo

Sistema completo de análise preditiva para bolões da Copa do Mundo 2026,
com modelo de Poisson duplo, frontend interativo e acompanhamento de pontuação.

---

## Estrutura do projeto

```
bolao_copa2026/
│
├── index.html                ← FRONTEND — abre no navegador, sem instalar nada
│
├── main.py                   ← Gera palpites via terminal (Python)
├── resultados_rodada1.py     ← Registra resultados e calcula pontuação (terminal)
│
├── src/
│   ├── data_loader.py        ← Baixa e prepara dados históricos
│   ├── features.py           ← Calcula força de ataque/defesa das seleções
│   ├── model.py              ← Modelo de Poisson duplo
│   ├── predictor.py          ← Gera palpites otimizados e relatórios
│   └── pontuacao.py          ← Calcula pontuação do bolão
│
├── data/
│   └── results.csv           ← Dados históricos (baixado automaticamente)
│
├── output/
│   ├── palpites_rodada1.csv  ← Palpites gerados
│   └── ranking_forcas.csv    ← Ranking de força das seleções
│
└── requirements.txt
```

---

## Opção 1 — Frontend no navegador (mais fácil)

Abra o arquivo `index.html` direto no seu navegador.

Funcionalidades:
- Palpites da 1ª rodada com filtro por dia
- Clique em qualquer jogo para ver análise detalhada
- Registre os resultados reais conforme os jogos acontecem
- Pontuação (Pontos / Moscas / ARES) calculada automaticamente
- Ranking de força das 37 seleções
- Simulação completa dos 12 grupos

---

## Opção 2 — Terminal Python

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Gerar palpites completos

```bash
python main.py
```

Isso gera:
- Ranking de força de todas as seleções
- Palpites para os 24 jogos da 1ª rodada
- Simulação dos 12 grupos
- Arquivos CSV em output/

### 3. Acompanhar pontuação

Edite `resultados_rodada1.py` preenchendo `real=(gols_m, gols_v)` após cada jogo:

```python
# Antes do jogo
Placar("Brazil", "Morocco", palpite=(0,1), real=None),

# Após o jogo terminar
Placar("Brazil", "Morocco", palpite=(0,1), real=(2,1)),
```

Depois execute:

```bash
python resultados_rodada1.py
```

---

## Palpites — 1ª Rodada (11–17 Jun)

| Data  | Grupo | Mandante        | Visitante        | Palpite | Confiança |
|-------|-------|-----------------|------------------|---------|-----------|
| 11/Jun | A    | México          | África do Sul    | 1×0     | Média     |
| 11/Jun | A    | Coreia do Sul   | Rep. Tcheca      | 2×0     | Alta      |
| 12/Jun | B    | Canadá          | Bósnia           | 0×1     | Baixa     |
| 12/Jun | D    | EUA             | Paraguai         | 1×0     | Baixa     |
| 13/Jun | D    | Austrália       | Turquia          | 2×0     | Alta      |
| 13/Jun | B    | Catar           | Suíça            | 1×2     | Média     |
| 13/Jun | C    | Brasil          | Marrocos         | 0×1     | Média     |
| 13/Jun | C    | Haiti           | Escócia          | 1×0     | Média     |
| 14/Jun | E    | Alemanha        | Curaçao          | 2×1     | Média     |
| 14/Jun | F    | Países Baixos   | Japão            | 0×2     | Alta      |
| 14/Jun | E    | Costa do Marfim | Equador          | 0×0     | Baixa     |
| 14/Jun | F    | Suécia          | Tunísia          | 0×1     | Baixa     |
| 15/Jun | H    | Espanha         | Cabo Verde       | 2×0     | Alta      |
| 15/Jun | G    | Bélgica         | Egito            | 1×0     | Média     |
| 15/Jun | H    | Arábia Saudita  | Uruguai          | 0×1     | Média     |
| 15/Jun | G    | Irã             | Nova Zelândia    | 2×0     | Alta      |
| 16/Jun | J    | Áustria         | Jordânia         | 1×0     | Baixa     |
| 16/Jun | I    | França          | Senegal          | 2×0     | Alta      |
| 16/Jun | I    | Iraque          | Noruega          | 1×0     | Baixa     |
| 16/Jun | J    | Argentina       | Argélia          | 1×0     | Média     |
| 17/Jun | K    | Portugal        | Congo (RD)       | 1×0     | Alta      |
| 17/Jun | L    | Inglaterra      | Croácia          | 1×0     | Alta      |
| 17/Jun | L    | Gana            | Panamá           | 0×1     | Média     |
| 17/Jun | K    | Uzbequistão     | Colômbia         | 1×2     | Média     |

---

## Como o modelo funciona

O modelo usa **distribuição de Poisson dupla independente**:

```
λ_mandante = média_global × ataque_time_A × defesa_time_B
λ_visitante = média_global × ataque_time_B × defesa_time_A

P(placar a×b) = Poisson(a | λ_m) × Poisson(b | λ_v)
```

O palpite escolhido é o que **maximiza os pontos esperados** considerando
os pesos do seu bolão (MSC = 3 pts, ARES = 1 pt).

### Features usadas
- Média de gols marcados/sofridos nos últimos 8 anos
- Peso temporal: partidas recentes valem mais (decaimento exponencial)
- Peso por competição: Copa > Eliminatórias > Amistoso
- Confronto direto (H2H) dos últimos jogos

---

## Configuração de pontuação

Ajuste em `main.py` e `resultados_rodada1.py` conforme as regras do seu Web Bolão:

```python
PTS_MOSCA    = 3   # pontos por placar exato (MSC)
PTS_RESULTADO = 1  # pontos por acerto de resultado sem mosca (ARES)
```

---

## Dados

Fonte: dataset público de resultados internacionais (1872–2024)
- 7.761 partidas nos últimos 8 anos
- 1.086 partidas entre seleções classificadas para a Copa 2026
- 48 seleções com força calculada

O arquivo `data/results.csv` é baixado automaticamente na primeira execução.
