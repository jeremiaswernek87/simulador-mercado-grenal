#!/usr/bin/env python3
"""Calcula salários estimados, preços e situação contratual do simulador de mercado.

Lê:  dados/elenco.csv, dados/alvos.csv, dados/clubes.csv, dados/pesos.json
Gera: data/simulador.json (o site lê este arquivo)
      csv/elenco_calculado.csv e csv/alvos_calculado.csv (para conferir no Excel)

Uso: python3 scripts/calcular.py
"""
import csv
import json
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"


def ler_csv(nome):
    with open(DADOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def data_br(texto):
    d, m, a = texto.strip().split("/")
    return date(int(a), int(m), int(d))


def meses_entre(inicio, fim):
    """Meses inteiros de contrato restantes (31/12/2027 a partir de 01/01/2027 = 12)."""
    if fim < inicio:
        return 0
    meses = (fim.year - inicio.year) * 12 + (fim.month - inicio.month)
    if fim.day >= 28 or fim.day >= inicio.day:
        meses += 1
    return max(meses, 0)


def idade_em(nascimento, ref):
    return ref.year - nascimento.year - ((ref.month, ref.day) < (nascimento.month, nascimento.day))


def setor(posicao):
    p = posicao.lower()
    if "goleiro" in p:
        return "GOL"
    if "zagueiro" in p:
        return "ZAG"
    if "lateral" in p:
        return "LAT"
    if "volante" in p or "meia central" in p:
        return "VOL"
    if "meia" in p:
        return "MEI"
    return "ATA"


def fator_faixa(faixas, meses):
    for faixa in faixas:
        if meses >= faixa["meses_min"]:
            return faixa["fator"]
    return 0.0


def peso_salarial(valor_eur, idade, cfg):
    v = max(valor_eur or 0.0, cfg["valor_minimo_eur_mi"])
    fator = next(f["fator"] for f in cfg["fator_idade"] if idade >= f["idade_min"])
    return (v ** cfg["expoente_valor"]) * fator


def estrangeiro(nacionalidade):
    return "Brasil" not in nacionalidade.split("/")


# ---------- parâmetros ----------
pesos = json.loads((DADOS / "pesos.json").read_text(encoding="utf-8"))
params = {}
for linha in ler_csv("clubes.csv"):
    params.setdefault(linha["clube"], {})[linha["parametro"]] = linha["valor"]

REF = data_br(params["Geral"]["data_referencia"])
CAMBIO = float(params["Geral"]["cambio_eur_brl"])
CLUBES = ["Grêmio", "Inter"]


def num(clube, chave, padrao=None):
    valor = params[clube].get(chave, "")
    return float(valor) if valor not in ("", None) else padrao


# ---------- elenco ----------
elenco = []
for j in ler_csv("elenco.csv"):
    nasc = data_br(j["nascimento"])
    fim = data_br(j["contrato_ate"])
    valor = float(j["valor_mercado_eur_mi"]) if j["valor_mercado_eur_mi"] else None
    meses = meses_entre(REF, fim)
    emprestado = bool(j["emprestado_de"])
    if emprestado and meses == 0:
        situacao = "fim_emprestimo"
    elif emprestado:
        situacao = "emprestado"
    elif meses == 0:
        situacao = "fim_contrato"
    else:
        situacao = "sob_contrato"
    elenco.append({
        "clube": j["clube"], "jogador": j["jogador"], "posicao": j["posicao"],
        "setor": setor(j["posicao"]), "nacionalidade": j["nacionalidade"],
        "estrangeiro": estrangeiro(j["nacionalidade"]), "idade": idade_em(nasc, REF),
        "contrato_ate": j["contrato_ate"], "meses_restantes": meses,
        "emprestado_de": j["emprestado_de"], "situacao": situacao,
        "valor_mercado_eur_mi": valor,
        "valor_mercado_brl_mi": round(valor * CAMBIO, 2) if valor else None,
        "fonte": j["fonte"], "data_coleta": j["data_coleta"],
    })

# Calibra o salário: a folha conhecida de cada clube é dividida pelos pesos.
k_clube = {}
for clube in CLUBES:
    jogadores = [j for j in elenco if j["clube"] == clube]
    for j in jogadores:
        j["_peso"] = peso_salarial(j["valor_mercado_eur_mi"], j["idade"], pesos["salario"])
    k_clube[clube] = num(clube, "folha_atual") / sum(j["_peso"] for j in jogadores)
k_medio = sum(k_clube.values()) / len(k_clube)

for j in elenco:
    j["salario_estimado_mi_mes"] = round(k_clube[j["clube"]] * j.pop("_peso"), 3)
    vbrl = j["valor_mercado_brl_mi"] or 0
    fator_clube = num(j["clube"], "fator_preco_venda", 1.0)
    if j["situacao"] == "sob_contrato":
        j["preco_venda_mi"] = round(vbrl * fator_faixa(pesos["fator_contrato_venda"]["faixas"], j["meses_restantes"]) * fator_clube, 2)
    else:
        j["preco_venda_mi"] = None  # não é dono dos direitos ou contrato acabou
    if j["situacao"] in ("emprestado", "fim_emprestimo"):
        j["preco_compra_definitiva_mi"] = round(vbrl * pesos["compra_definitiva_emprestado"]["fator"], 2)
    else:
        j["preco_compra_definitiva_mi"] = None
    if j["situacao"] == "fim_contrato":
        r = pesos["renovacao"]
        novo = j["salario_estimado_mi_mes"] * r["reajuste_salario"]
        j["renovacao_salario_mi_mes"] = round(novo, 3)
        j["renovacao_luvas_mi"] = round(novo * r["luvas_em_salarios"], 2)
    else:
        j["renovacao_salario_mi_mes"] = None
        j["renovacao_luvas_mi"] = None

# ---------- alvos ----------
def data_ou_none(texto):
    try:
        return data_br(texto)
    except (ValueError, AttributeError):
        return None


alvos = []
for a in ler_csv("alvos.csv"):
    nasc = data_ou_none(a["nascimento"])
    valor = float(a["valor_mercado_eur_mi"]) if a["valor_mercado_eur_mi"] else None
    idade = idade_em(nasc, REF) if nasc else 27  # idade desconhecida: média da Série A
    sit = a["situacao"]
    sem_taxa = sit in ("livre", "a_confirmar")
    meses = 0 if sem_taxa or sit == "emprestavel" else meses_entre(REF, data_br(a["contrato_ate"]))
    salario = k_medio * peso_salarial(valor, idade, pesos["salario"])
    vbrl = valor * CAMBIO if valor else 0
    if sem_taxa:
        taxa = 0.0
    elif sit == "emprestavel":
        taxa = vbrl * pesos["emprestimo"]["taxa_sobre_valor"]
    else:
        taxa = vbrl * fator_faixa(pesos["fator_contrato_compra"]["faixas"], meses)
    luvas = salario * pesos["livre"]["luvas_em_salarios"] if sem_taxa else 0.0
    alvos.append({
        **{k: a.get(k, "") for k in ("jogador", "posicao", "nacionalidade", "clube_atual", "clube_dono",
                                     "liga", "contrato_ate", "situacao", "tm_id", "fonte", "data_coleta", "obs")},
        "setor": setor(a["posicao"]), "estrangeiro": estrangeiro(a["nacionalidade"]),
        "idade": idade if nasc else None, "meses_restantes": meses, "valor_mercado_eur_mi": valor,
        "valor_mercado_brl_mi": round(vbrl, 2) if valor else None,
        "salario_estimado_mi_mes": round(salario, 3),
        "taxa_compra_mi": round(taxa, 2), "luvas_mi": round(luvas, 2),
        "custo_entrada_mi": round(taxa + luvas, 2),
    })

# ---------- crédito inicial ----------
clubes_out = {}
for clube in CLUBES:
    mp = params["Geral"]["mp_bets_mantida"] == "1"
    verba = num(clube, "verba_inicial", 0.0)
    desconto_mp = num(clube, "patrocinio_bet_em_risco", 0.0) if mp else 0.0
    clubes_out[clube] = {
        "parametros": params[clube],
        "credito_inicial_mi": round(verba - desconto_mp, 2),
        "desconto_mp_bets_mi": desconto_mp,
        "folha_atual_mi_mes": num(clube, "folha_atual"),
        "teto_folha_2027_mi_mes": num(clube, "teto_folha_2027"),
        "k_salarial": round(k_clube[clube], 4),
    }

saida = {
    "gerado_em": date.today().isoformat(),
    "data_referencia": params["Geral"]["data_referencia"],
    "cambio_eur_brl": CAMBIO,
    "pesos": pesos,
    "clubes": clubes_out,
    "elenco": elenco,
    "alvos": alvos,
}
(RAIZ / "data").mkdir(exist_ok=True)
(RAIZ / "data" / "simulador.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")

(RAIZ / "csv").mkdir(exist_ok=True)
for nome, linhas in (("elenco_calculado.csv", elenco), ("alvos_calculado.csv", alvos)):
    if not linhas:
        continue
    with open(RAIZ / "csv" / nome, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)

# ---------- resumo no terminal ----------
for clube in CLUBES:
    js = [j for j in elenco if j["clube"] == clube]
    folha = sum(j["salario_estimado_mi_mes"] for j in js)
    fica = [j for j in js if j["situacao"] in ("sob_contrato", "emprestado")]
    folha_fica = sum(j["salario_estimado_mi_mes"] for j in fica)
    est = sum(1 for j in fica if j["estrangeiro"])
    c = clubes_out[clube]
    print(f"{clube}: {len(js)} jogadores | folha estimada R$ {folha:.2f} mi/mês "
          f"| ficam {len(fica)} sob contrato (R$ {folha_fica:.2f} mi/mês, teto R$ {c['teto_folha_2027_mi_mes']} mi) "
          f"| estrangeiros que ficam: {est} | crédito inicial R$ {c['credito_inicial_mi']} mi")
print(f"Alvos: {len(alvos)}")
