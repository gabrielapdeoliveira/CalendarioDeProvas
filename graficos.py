"""Gera a tabela-resumo e os graficos a partir dos resultados.

Uso:  python3 graficos.py resultados.csv
      (precisa de: pip install pandas matplotlib)

Saidas:
  resumo.csv                  tabela com a media, o desvio e o melhor custo de cada configuracao
  grafico_resultados.png      violacoes duras e penalidade de dias seguidos x % de dias proibidos
  grafico_convergencia.png    melhor custo ao longo do tempo (tabu x genetico)
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

arq = sys.argv[1] if len(sys.argv) > 1 else "resultados.csv"
arq_conv = os.path.splitext(arq)[0] + "_convergencia.csv"
df = pd.read_csv(arq)
METODOS = ["DSATUR", "Tabu", "GA"]

# ---------- tabela-resumo ----------
resumo = (df.groupby(["instancia", "pct_proibido", "metodo"])
            .agg(duras_media=("duras", "mean"),
                 mole_media=("mole", "mean"),
                 custo_medio=("custo", "mean"),
                 custo_desvio=("custo", "std"),
                 custo_melhor=("custo", "min"),
                 tempo_medio=("tempo_s", "mean"))
            .round(2).reset_index())
resumo.to_csv("resumo.csv", index=False)
print(resumo.to_string(index=False))


def sufixo(inst, varias):
    """Se o CSV tiver mais de uma instancia, o nome dela entra no arquivo."""
    return f"_{inst}" if varias else ""


varias = df.instancia.nunique() > 1

# ---------- grafico 1: duras e penalidade x % proibido ----------
for inst, g in df.groupby("instancia"):
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for m in METODOS:
        s = g[g.metodo == m].groupby("pct_proibido")
        x = s.duras.mean().index * 100
        for eixo, col in ((ax[0], "duras"), (ax[1], "mole")):
            media, dp = s[col].mean(), s[col].std().fillna(0)
            baixo = pd.concat([dp, media], axis=1).min(axis=1)   # barra nao desce abaixo de 0
            eixo.errorbar(x, media, yerr=[baixo, dp], marker="o", capsize=3, label=m)
    ax[0].set(title="Regras quebradas", xlabel="% de dias proibidos", ylabel="média")
    ax[1].set(title="Penalidade por provas em dias seguidos", xlabel="% de dias proibidos")
    for a in ax:
        a.legend()
        a.grid(alpha=.3)
    fig.suptitle(inst)
    fig.tight_layout()
    fig.savefig(f"grafico_resultados{sufixo(inst, varias)}.png", dpi=150)
    plt.close(fig)

# ---------- grafico 2: convergencia ----------
if os.path.exists(arq_conv):
    h = pd.read_csv(arq_conv)
    for inst, g in h.groupby("instancia"):
        props = sorted(g.pct_proibido.unique())
        fig, axs = plt.subplots(1, len(props), figsize=(4 * len(props), 3.5), squeeze=False)
        for ax, p in zip(axs[0], props):
            for m in ["Tabu", "GA"]:
                x = g[(g.pct_proibido == p) & (g.metodo == m)].copy()
                x["t"] = x.tempo_s.round(0)
                y = x.groupby("t").custo.mean()
                ax.plot(y.index, y.values, label=m)
            ax.set(title=f"{int(p * 100)}% proibido", xlabel="tempo (s)", ylabel="melhor custo")
            ax.legend()
            ax.grid(alpha=.3)
        fig.suptitle(f"Convergência - {inst}")
        fig.tight_layout()
        fig.savefig(f"grafico_convergencia{sufixo(inst, varias)}.png", dpi=150)
        plt.close(fig)

print("Pronto: resumo.csv, grafico_resultados.png e grafico_convergencia.png")