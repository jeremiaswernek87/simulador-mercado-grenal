#!/usr/bin/env python3
"""Monta dados/alvos.csv a partir da coleta bruta do Transfermarkt.

Lê:  bruto/transfermarkt_elencos_2026.csv (Séries A, B e C e Argentina, coletado em 08/12/2026)
Gera: dados/alvos.csv

Quem entra na base de alvos (situação em 01/01/2027):
  livre              contrato com o clube dono termina até 31/12/2026
  fim_contrato_2027  contrato com o clube dono termina em 2027 (compra mais barata)
  emprestavel        estava emprestado e o empréstimo acaba até 31/12/2026: volta ao clube dono,
                     que pode emprestar de novo
  a_confirmar        Transfermarkt não informa o fim do contrato (quase toda a Série C e parte da B).
                     O simulador trata como livre provável, com aviso.

Jogadores de Grêmio e Inter ficam no elenco.csv. Só entram aqui os livres da dupla
(quem um clube não renovar pode ir para o rival).

Uso: python3 scripts/montar_alvos.py && python3 scripts/calcular.py
"""
import csv
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "bruto" / "transfermarkt_elencos_2026.csv"
DATA_COLETA = "08/12/2026"
FIM_2026 = date(2026, 12, 31)
FIM_2027 = date(2027, 12, 31)
DUPLA = {"Grêmio FBPA": "Grêmio", "SC Internacional": "Inter"}


def valor_mi(texto):
    t = texto.replace("€", "").strip()
    if not t or t == "-":
        return ""
    if t.endswith("mi"):
        return f"{float(t[:-2]):g}"
    if t.endswith("mil"):
        return f"{float(t[:-3]) / 1000:g}"
    return ""


def data_br(texto):
    try:
        d, m, a = texto.strip().split("/")
        return date(int(a), int(m), int(d))
    except ValueError:
        return None


saida = []
for r in csv.DictReader(open(BRUTO, encoding="utf-8-sig")):
    fim = data_br(r["contrato_ate"])
    emprestado = bool(r["emprestado_de"])
    dupla = r["clube"] in DUPLA
    clube = DUPLA.get(r["clube"], r["clube"])

    if dupla:
        if emprestado or not fim or fim > FIM_2026:
            continue
        rival = "Inter" if clube == "Grêmio" else "Grêmio"
        situacao, dono = "livre", clube
        obs = f"Fim de contrato no {clube}. Só disponível para o {rival} se o {clube} não renovar no simulador."
    elif emprestado:
        if not fim or fim > FIM_2026:
            continue  # empréstimo segue em 2027: não está disponível
        situacao, dono = "emprestavel", r["emprestado_de"]
        obs = f"Empréstimo ao {clube} acaba em {r['contrato_ate']}; volta ao {dono}."
    elif not fim:
        situacao, dono = "a_confirmar", clube
        obs = "Transfermarkt não informa o fim do contrato."
    elif fim <= FIM_2026:
        situacao, dono = "livre", clube
        obs = ""
    elif fim <= FIM_2027:
        situacao, dono = "fim_contrato_2027", clube
        obs = ""
    else:
        continue  # contrato longo: fora da base nesta versão

    saida.append({
        "jogador": r["jogador"], "posicao": r["posicao"], "nacionalidade": r["nacionalidade"],
        "nascimento": r["nascimento"], "clube_atual": clube, "clube_dono": dono, "liga": r["liga"],
        "contrato_ate": r["contrato_ate"] if fim else "", "situacao": situacao,
        "valor_mercado_eur_mi": valor_mi(r["valor"]), "tm_id": r["pid"],
        "fonte": "Transfermarkt", "data_coleta": DATA_COLETA, "obs": obs,
    })

with open(RAIZ / "dados" / "alvos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(saida[0].keys()))
    w.writeheader()
    w.writerows(saida)

from collections import Counter
print(f"{len(saida)} alvos")
for (liga, sit), n in sorted(Counter((s["liga"], s["situacao"]) for s in saida).items()):
    print(f"  {liga:10} {sit:18} {n}")
