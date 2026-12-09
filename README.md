# Simulador do Mercado Grenal 2027

Ferramenta do canal do Jeremias Wernek. Você assume o Grêmio ou o Inter na janela de 2027: decide quem renova, quem sai, quem vende e quem contrata, dentro do dinheiro que cada clube tem de verdade.

Versão 0.1 (regras e dados iniciais). Dados coletados em 08/12/2026. Data de referência do simulador: 01/01/2027.

## O ponto de partida

| | Grêmio | Inter |
|---|---|---|
| Divisão em 2027 | Série A | Série B |
| Competições | Série A, Libertadores (grupos), Copa do Brasil, Gauchão | Série B, Copa do Brasil, Gauchão |
| Receita prevista 2027 | R$ 607,5 mi | não divulgada (eleição em 12/12) |
| Meta de vendas 2027 | R$ 220 mi | não divulgada |
| Folha atual | ~R$ 18 mi/mês | ~R$ 13 mi/mês |
| Teto de folha 2027 | R$ 18 mi/mês | R$ 5 mi/mês |
| Patrocínio de bet em risco (MP) | R$ 40 mi/ano (Pitaco) | nenhum |
| Transfer ban | não | sim (4 sanções) |

Todos os números estão em `dados/clubes.csv`, com fonte e data. Cada parâmetro é marcado como **apurado** (veio de uma fonte) ou **editorial** (é uma escolha do modelo e pode mudar).

## As regras

### 1. Crédito (o caixa do simulador)

Crédito inicial = verba inicial − patrocínio de bet em risco (se a MP estiver valendo).

- Grêmio: R$ 15 mi − R$ 40 mi = **−R$ 25 mi**. O Grêmio começa devendo: precisa vender antes de gastar.
- Inter: **R$ 0**.

Cada venda devolve parte do dinheiro como crédito. O resto vai para fechar o orçamento e pagar dívida.

- Grêmio: 30% de cada venda até bater a meta de R$ 220 mi; 60% do que passar da meta.
- Inter: 20% de cada venda (sem meta divulgada).

O crédito paga taxas de transferência, luvas de jogador livre, luvas de renovação e compra definitiva de emprestado.

### 2. Teto de folha

A soma dos salários do elenco no fim da janela não pode passar do teto mensal do clube.

- Grêmio: R$ 18 mi/mês.
- Inter: R$ 5 mi/mês. **O Inter começa R$ 4,3 mi acima do teto** mesmo depois que todos os contratos e empréstimos vencidos vão embora. Vender é obrigatório.

### 3. Freios

1. **MP das bets.** Interruptor ligado por padrão: tira do crédito do Grêmio os R$ 40 mi/ano da Pitaco. Desligado, o crédito volta para R$ 15 mi.
2. **Transfer ban do Inter.** Ligado por padrão. Com ele, o Inter não registra nenhum reforço. Para liberar, o usuário "quita" as pendências: R$ 38 mi do crédito (teto estimado pela soma dos casos com clubes do exterior).
3. **Limite de estrangeiros (Série A).** Até 8 estrangeiros relacionados por jogo. O simulador avisa quando o elenco do Grêmio tem mais de 8 estrangeiros. Ele começa com exatamente 8 depois das saídas, então qualquer estrangeiro novo exige saída de outro.
4. **Tamanho do elenco.** Mínimo de 26, máximo de 32 jogadores, com pelo menos 3 goleiros.

### 4. O que fazer com cada jogador

O simulador classifica o elenco pela situação em 01/01/2027:

| Situação | Opções | Custo / receita |
|---|---|---|
| Sob contrato | manter · vender | venda = valor de mercado × fator de contrato × fator do clube |
| Fim de contrato (31/12/2026) | renovar · liberar | renovar = salário +10% e luvas de 3 salários |
| Emprestado (vínculo segue em 2027) | manter · devolver · comprar em definitivo | compra = valor de mercado |
| Fim de empréstimo | devolver · comprar em definitivo | compra = valor de mercado |

Quem o clube não renova vira **alvo livre para o rival**. O Amuzu que o Grêmio não renovar pode ir para o Inter, e vice-versa.

### 5. Preços

Valores de mercado do Transfermarkt, convertidos a R$ 6,17 por euro (PTAX de 04/12/2026).

**Fator de contrato**, pelos meses restantes em 01/01/2027:

| Meses restantes | Vender (clube dono) | Comprar (alvo) |
|---|---|---|
| 24 ou mais | 1,0 | 1,2 |
| 12 a 23 | 0,75 | 0,9 |
| 6 a 11 | 0,5 | 0,6 |
| 1 a 5 | 0,25 | 0,3 |
| Livre | não vende | taxa zero, luvas de 3 salários |

**Fator do clube na venda:** Grêmio 1,0; Inter 0,8 (rebaixado e pressionado por credores, negocia em desvantagem).

### 6. Salários (estimativa)

Os clubes não divulgam salário por jogador. O modelo distribui a folha conhecida de cada clube entre os jogadores:

peso = (valor de mercado em € mi, mínimo 0,3) ^ 0,6 × fator de idade (1,5 a partir de 30 anos; 1,8 a partir de 33)

salário = folha do clube × peso ÷ soma dos pesos do elenco

Os veteranos ganham mais do que o valor de mercado indica, por isso o fator de idade. Quando a apuração trouxer o salário real de um jogador, ele substitui a estimativa.

## Base de alvos

`dados/alvos.csv` tem 2.293 jogadores das Séries A, B e C e do Campeonato Argentino (88 clubes), montados a partir dos elencos no Transfermarkt em 08/12/2026. Fonte primária, coleta própria.

Entram quatro situações, contadas em 01/01/2027:

| Situação | O que é | Custo no simulador |
|---|---|---|
| livre | contrato termina até 31/12/2026 | sem taxa; luvas de 3 salários |
| fim_contrato_2027 | contrato termina em 2027 | taxa = valor × fator de contrato de compra |
| emprestavel | empréstimo acaba até 31/12/2026 e o jogador volta ao clube dono | taxa de empréstimo = 10% do valor; salário integral |
| a_confirmar | Transfermarkt não informa o fim do contrato | tratado como livre provável, com aviso |

| Liga | livre | fim_contrato_2027 | emprestavel | a_confirmar |
|---|---|---|---|---|
| Série A | 109 | 137 | 59 | 12 |
| Série B | 75 | 138 | 93 | 247 |
| Série C | 1 | 4 | 0 | 879 |
| Argentina | 186 | 200 | 120 | 33 |

Contratos que vão além de 2027 ficam fora nesta versão. Os 11 livres de Grêmio e Inter estão incluídos: quem um clube não renovar pode ir para o rival.

**Limites conhecidos**

- **Série C:** o Transfermarkt quase não tem contrato nem valor de mercado. Por isso 879 jogadores estão como a_confirmar e entram com o salário mínimo do modelo.
- **Renovações recentes:** podem ainda não aparecer como renovadas. Conferir os nomes mais caros antes de publicar.
- **Salário de craques veteranos:** a estimativa fica muito abaixo do real. Exemplo: Neymar (livre no Santos) sai com R$ 1,7 mi/mês. Para os nomes de destaque, use o salário apurado.
- **1.011 alvos sem valor de mercado,** quase todos da Série C.

Antes da coleta própria, duas bases prontas foram avaliadas e descartadas para não republicar trabalho de terceiros: Planejador de Elencos (Simonetti Stats) e Reconstruindo (The Fenomeno). Servem só para conferência.

## Arquivos

```
dados/clubes.csv               parâmetros de cada clube (apurado x editorial, com fonte)
dados/elenco.csv               elenco de Grêmio e Inter (Transfermarkt, 08/12/2026)
dados/alvos.csv                base de alvos (gerada por scripts/montar_alvos.py)
dados/pesos.json               curva de salário, fatores de contrato, empréstimo, renovação e elenco
bruto/transfermarkt_elencos_2026.csv   coleta bruta: 3.047 jogadores de 88 clubes
scripts/montar_alvos.py        monta dados/alvos.csv a partir da coleta bruta
scripts/calcular.py            gera data/simulador.json (o site lê) e csv/*_calculado.csv (para conferir)
```

## Como atualizar

1. Edite o CSV (um jogador novo, um valor de mercado, um parâmetro do clube). Para refazer a base de alvos, troque o arquivo em `bruto/`.
2. Rode `python3 scripts/montar_alvos.py && python3 scripts/calcular.py`.
3. Faça commit e push. O GitHub Pages publica sozinho.

## O que falta (próximas versões)

- **Orçamento do Inter.** Atualizar receita, meta de vendas e teto de folha depois da eleição de 12/12 e da votação do orçamento 2027.
- **Folha do Grêmio em dezembro.** Confirmar se a folha chegou aos R$ 18 mi/mês e qual teto o orçamento 2027 aprovou.
- **Valor dos transfer bans.** Trocar a estimativa de R$ 38 mi pelo valor das quatro sanções em vigor.
- **Salários apurados** dos principais alvos livres (Neymar, Everton, Coutinho, Arthur e outros).
- **Contratos da Série C** pelo ogol ou pelos sites dos clubes.
- **Fora do elenco.** Jogadores emprestados a outros clubes (Bruno Tabata, Ramon e outros) e garotos da base que não aparecem no Transfermarkt. Forneck e Zortea, do Grêmio, ficaram de fora.
- **Site.** As páginas `index.html` (Grêmio) e `inter.html`, com botão de baixar imagem em formato feed e story e link que guarda as escolhas.

Os escudos pertencem aos respectivos clubes.
