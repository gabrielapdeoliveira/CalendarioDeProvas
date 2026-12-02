""" Gabriela e Mariana
Calendário de Provas como coloração de grafos com restrições reais

Modelo
  No        = disciplina
  Aresta    = disciplinas com alunos em comum (w = numero de alunos)
  Cor       = dia da prova
  
Restricoes duras: (1) vizinhos no mesmo dia
                  (2) prova em dia proibido (prof indisponivel)
                  (3) mais de C provas no mesmo dia 
Restricoes suaves: vizinhos em dias consecutivos (penalidade = numero de alunos em comum)

Custo = PESO_DURO * Violacoes_duras + penalidade_suaves

"""

import argparse
import csv
import math
import os
import random
import sys
import time

PESO_DURO = 1000

#------------ 1. Leitura ------------
def ler_grafo(caminho, max_vertices=None):
    """Le .col ou .mtx. Se max_vertices for dado, usa so o subgrafo induzido
    pelos primeiros max_vertices vertices (como no trabalho de referencia)."""
    arestas, n = set(), 0
    lim = max_vertices if max_vertices else float("inf")
    if caminho.endswith(".mtx"):
        with open(caminho) as f:
            cab = False
            for linha in f:
                if linha.startswith("%") or not linha.strip():
                    continue
                p = linha.split()
                if not cab:
                    n = min(max(int(p[0]), int(p[1])), lim)
                    cab = True
                    continue
                u, v = int(p[0])-1, int(p[1])-1
                if u != v and u < n and v < n:
                    arestas.add((min(u, v), max(u, v)))
    else:
        with open(caminho) as f:
            for linha in f:
                p = linha.split()
                if not p:
                    continue
                if p[0] == "p":
                    n = min(int(p[2]), lim)
                elif p[0] == "e":
                    u,v = int(p[1])-1, int(p[2])-1
                    if u != v and u < n and v < n:
                        arestas.add((min(u, v), max(u, v)))
    adj = [[] for _ in range(n)]
    for u,v in arestas:
        adj[u].append(v)
        adj[v].append(u)
    return n, adj

def grafo_teste(n=150, p=0.1, seed=0):
    rnd = random.Random(seed)
    adj = [[] for _ in range(n)]
    for u in range(n):
        for v in range(u+1, n):
            if rnd.random() < p:
                adj[u].append(v)
                adj[v].append(u)
    return n, adj

#------------ 2. Atributos (variavel real) ------------
class Instancia:
    def __init__(self, n, adj, D, pct_proibido, seed, folga_cap=1.2):
        rng = random.Random(seed)
        self.n, self.adj, self.D = n, adj, D
        self.C = math.ceil(n / D * folga_cap)       # capacidade por dia
        self.w = {}                                 # alunos em comum
        for u in range(n):
            for v in adj[u]:
                if u < v:
                    self.w[(u, v)] = self.w[(v, u)] = rng.randint(1, 30)
        self.proibido = [set() for _ in range(n)]   # dias proibidos
        for v in range(n):
            for d in range(D):
                if rng.random() < pct_proibido:
                    self.proibido[v].add(d)
                if len(self.proibido[v]) == D:     # garante >= 1 dia livre
                    self.proibido[v].remove(rng.randrange(D))
        self.permitidos = [[d for d in range(D) if d not in self.proibido[v]] for v in range(n)]

#------------ 3. Avaliacao ------------
def contagem(inst, cor):
    cont = [0] * inst.D
    for c in cor:
        cont[c] += 1
    return cont

def avaliar(inst, cor):
    conflitos = proib = mole = 0
    for u in range(inst.n):
        if cor[u] in inst.proibido[u]:
            proib += 1
        for v in inst.adj[u]:
            if u < v:
                if cor[u] == cor[v]:
                    conflitos += 1
                elif abs(cor[u] - cor[v]) == 1:
                    mole += inst.w[(u, v)]
    excesso = sum(max(0, x - inst.C) for x in contagem(inst, cor))
    duras = conflitos + proib + excesso
    return duras, mole, PESO_DURO * duras + mole

def delta_mover(inst, cor, cont, v, novo):
    velho = cor[v]
    if velho == novo:
        return 0
    d_duro = d_mole = 0
    for u in inst.adj[v]:
        cu = cor[u]
        w = inst.w[(v, u)]
        if cu == velho:
            d_duro -= 1
        elif abs(cu - velho) == 1:
            d_mole -= w
        if cu == novo:
            d_duro += 1
        elif abs(cu - novo) == 1:
            d_mole += w
    d_duro += (novo in inst.proibido[v]) - (velho in inst.proibido[v])
    C = inst.C
    d_duro += max(0, cont[novo] + 1 - C) - max(0, cont[novo] - C)
    d_duro += max(0, cont[velho] - 1 - C) - max(0, cont[velho] - C)
    return PESO_DURO * d_duro + d_mole

def nos_em_conflito(inst, cor, cont):
    return [u for u in range(inst.n)
            if cor[u] in inst.proibido[u]
            or cont[cor[u]] > inst.C
            or any(cor[x] == cor[u] for x in inst.adj[u])]
    
#------------ 4. Construcao ------------
def dsatur(inst, rng=None):
    n = inst.n
    cor = [-1] * n
    cont = [0] * inst.D
    sat = [set() for _ in range(n)]
    grau = [len(a) for a in inst.adj]
    ruido = [rng.random() if rng else 0 for _ in range(n)]
    for _ in range(n):
        v = max((x for x in range(n) if cor[x] == -1),
                key=lambda x: (len(sat[x]), grau[x], ruido[x]))
        viaveis = [d for d in inst.permitidos[v]
                   if d not in sat[v] and cont[d] < inst.C]
        if viaveis:
            def pen(d):
                return sum(inst.w[(v, u)] for u in inst.adj[v]
                           if cor[u] != -1 and abs(cor[u] - d) == 1)
            d = min(viaveis, key=pen)
        else:
            d = min(inst.permitidos[v],
                    key=lambda d: sum(1 for u in inst.adj[v] if cor[u] == d)
                    + cont[d] / n)
        cor[v] = d
        cont[d] += 1
        for u in inst.adj[v]:
            sat[u].add(d)
    return cor

#------------ 5. Busca Tabu ------------
def busca_tabu(inst, cor_inicial, tempo_max=30, seed=0, amostra=60):
    rng = random.Random(seed)
    cor = cor_inicial[:]
    cont = contagem(inst, cor)
    custo = avaliar(inst, cor)[2]
    melhor, melhor_custo = cor[:], custo
    tabu, hist = {}, []
    t0, it = time.time(), 0
    while time.time() - t0 < tempo_max and melhor_custo > 0:
        emconf = nos_em_conflito(inst, cor, cont)
        cand = rng.sample(emconf, min(len(emconf), amostra))
        cand += rng.sample(range(inst.n), min(inst.n, 15))
        mov, mdelta = None, float("inf")
        for v in cand:
            for d in inst.permitidos[v]:
                if d == cor[v]:
                    continue
                dl = delta_mover(inst, cor, cont, v, d)
                if tabu.get((v, d), -1) > it and custo + dl >= melhor_custo:
                    continue                      # tabu sem aspiracao
                if dl < mdelta:
                    mov, mdelta = (v, d), dl
        it += 1
        if mov is None:
            continue
        v, d = mov
        antigo = cor[v]
        tabu[(v, antigo)] = it + 10 + rng.randint(0, 9)
        cont[antigo] -= 1
        cont[d] += 1
        cor[v] = d
        custo += mdelta
        if custo < melhor_custo:
            melhor, melhor_custo = cor[:], custo
        if it % 50 == 0:
            hist.append((round(time.time() - t0, 2), melhor_custo))
    hist.append((round(time.time() - t0, 2), melhor_custo))
    return melhor, hist

#------------ 6. Algoritmo genético ------------
def algoritmo_genetico(inst, cor_inicial, tempo_max=30, seed=0, pop_size=40,
                       p_mut=0.01, n_guiadas=3, elite=2):
    rng = random.Random(seed)
    n = inst.n

    def aleatorio():
        return [rng.choice(inst.permitidos[v]) for v in range(n)]

    def perturbado(base, frac):
        c = base[:]
        for v in range(n):
            if rng.random() < frac:
                c[v] = rng.choice(inst.permitidos[v])
        return c

    # populacao inicial: DSATUR, DSATUR com desempate aleatorio, perturbacoes
    pop = [cor_inicial[:]]
    while len(pop) < pop_size:
        r = len(pop) % 3
        if r == 0:
            pop.append(perturbado(cor_inicial, 0.02))
        elif r == 1:
            pop.append(perturbado(cor_inicial, 0.05))
        else:
            pop.append(aleatorio())
    custos = [avaliar(inst, c)[2] for c in pop]

    def torneio(k=3):
        return min(rng.sample(range(pop_size), k), key=lambda i: custos[i])

    def filho(a, b):
        c = [a[v] if rng.random() < 0.5 else b[v] for v in range(n)]
        for v in range(n):                         # mutacao aleatoria
            if rng.random() < p_mut:
                c[v] = rng.choice(inst.permitidos[v])
        cont = contagem(inst, c)                   # mutacao guiada (reparo)
        emconf = nos_em_conflito(inst, c, cont)
        for v in rng.sample(emconf, min(len(emconf), n_guiadas)):
            d = min(inst.permitidos[v], key=lambda d: delta_mover(inst, c, cont, v, d))
            cont[c[v]] -= 1
            cont[d] += 1
            c[v] = d
        return c

    t0, hist, ger = time.time(), [], 0
    melhor_custo = min(custos)
    while time.time() - t0 < tempo_max and melhor_custo > 0:
        ordem = sorted(range(pop_size), key=lambda i: custos[i])
        nova = [pop[i] for i in ordem[:elite]]
        ncustos = [custos[i] for i in ordem[:elite]]
        while len(nova) < pop_size:
            f = filho(pop[torneio()], pop[torneio()])
            nova.append(f)
            ncustos.append(avaliar(inst, f)[2])
        pop, custos = nova, ncustos
        melhor_custo = min(custos)
        ger += 1
        hist.append((round(time.time() - t0, 2), melhor_custo))
    i = min(range(pop_size), key=lambda i: custos[i])
    return pop[i], hist

#------------ 7. Validacao ------------
def autoteste():
    """Confere delta_mover contra avaliar() e roda as 3 heuristicas rapidamente."""
    n, adj = grafo_teste(80, 0.15)
    inst = Instancia(n, adj, D=10, pct_proibido=0.2, seed=1)
    rng = random.Random(0)
    cor = [rng.choice(inst.permitidos[v]) for v in range(n)]
    cont = contagem(inst, cor)
    for _ in range(300):
        v = rng.randrange(n)
        d = rng.randrange(inst.D)
        antes = avaliar(inst, cor)[2]
        dl = delta_mover(inst, cor, cont, v, d)
        cont[cor[v]] -= 1
        cont[d] += 1
        cor[v] = d
        depois = avaliar(inst, cor)[2]
        assert depois - antes == dl, f"delta errado: {depois - antes} != {dl}"
    print("OK: delta_mover bate com avaliar() em 300 movimentos")
    c0 = dsatur(inst)
    print("DSATUR :", avaliar(inst, c0))
    print("Tabu   :", avaliar(inst, busca_tabu(inst, c0, tempo_max=3)[0]))
    print("GA     :", avaliar(inst, algoritmo_genetico(inst, c0, tempo_max=3)[0]))


#------------ 8. Experimentos ------------
def experimentos(n, adj, nome, D, props, sementes, tempo, folga, saida):
    base = os.path.splitext(saida)[0]
    with open(saida, "w", newline="") as f, \
         open(base + "_convergencia.csv", "w", newline="") as fh:
        w, wh = csv.writer(f), csv.writer(fh)
        w.writerow(["instancia", "D", "pct_proibido", "semente", "metodo",
                    "duras", "mole", "custo", "tempo_s"])
        wh.writerow(["instancia", "pct_proibido", "semente", "metodo", "tempo_s", "custo"])
        for p in props:
            for s in range(sementes):
                inst = Instancia(n, adj, D, p, seed=s, folga_cap=folga)
                t = time.time()
                c0 = dsatur(inst)
                td = time.time() - t
                du, mo, cu = avaliar(inst, c0)
                w.writerow([nome, D, p, s, "DSATUR", du, mo, cu, round(td, 3)])
                for metodo, fn in (("Tabu", busca_tabu), ("GA", algoritmo_genetico)):
                    t = time.time()
                    c, hist = fn(inst, c0, tempo_max=tempo, seed=s)
                    tt = time.time() - t
                    du, mo, cu = avaliar(inst, c)
                    w.writerow([nome, D, p, s, metodo, du, mo, cu, round(tt, 2)])
                    for th, ch in hist:
                        wh.writerow([nome, p, s, metodo, th, ch])
                    print(f"{nome} prob={p} seed={s} {metodo:5s} duras={du} mole={mo}", flush=True)
                f.flush()
    print("Salvo em", saida, "e", base + "_convergencia.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Calendario de provas: DSATUR, Busca Tabu e Algoritmo Genetico")
    ap.add_argument("grafo", nargs="?", default="soc-douban.mtx",
                    help="arquivo .mtx ou .col (padrao: soc-douban.mtx)")
    ap.add_argument("--max-vertices", type=int, default=10000,
                    help="usa so os primeiros N vertices (padrao 10000; 0 = grafo inteiro, muito lento)")
    ap.add_argument("--D", type=int, default=12, help="numero de dias de prova (padrao 12)")
    ap.add_argument("--props", type=float, nargs="+", default=[0.0, 0.1, 0.2, 0.3],
                    help="chances de um dia ser proibido (padrao 0 0.1 0.2 0.3)")
    ap.add_argument("--sementes", type=int, default=5, help="repeticoes por configuracao (padrao 5)")
    ap.add_argument("--tempo", type=float, default=60, help="segundos por metodo (padrao 60)")
    ap.add_argument("--folga", type=float, default=1.2, help="folga da capacidade (padrao 1.2)")
    ap.add_argument("--saida", default="resultados.csv", help="arquivo de resultados")
    ap.add_argument("--rapido", action="store_true",
                    help="teste rapido: 1 semente, 5 s, proibicao 0 e 0.3")
    ap.add_argument("--teste", action="store_true", help="roda o autoteste e sai")
    a = ap.parse_args()

    if a.teste:
        autoteste()
        sys.exit()
    if a.rapido:
        a.sementes, a.tempo, a.props = 1, 5, [0.0, 0.3]
        if a.saida == "resultados.csv":
            a.saida = "teste_rapido.csv"
    if not os.path.exists(a.grafo):
        print(f"Arquivo '{a.grafo}' nao encontrado. Baixe o soc-douban.mtx do Network "
              "Repository e coloque na mesma pasta deste codigo.")
        sys.exit(1)

    n, adj = ler_grafo(a.grafo, a.max_vertices or None)
    nome = os.path.splitext(os.path.basename(a.grafo))[0] + f"_{n}"
    m = sum(len(x) for x in adj) // 2
    print(f"{nome}: {n} nos, {m} arestas, D={a.D}, C={math.ceil(n / a.D * a.folga)} provas/dia")
    if n > 20000:
        print("AVISO: grafo grande, o DSATUR e o genetico vao demorar muito. Use --max-vertices.")
    experimentos(n, adj, nome, a.D, a.props, a.sementes, a.tempo, a.folga, a.saida)