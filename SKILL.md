---
name: tarifa-eletricidade-pt-omie
description: >-
  Use when comparing Portuguese electricity tariffs at 15-minute resolution against
  OMIE wholesale market prices (marginalpdbcpt), E-REDES smart-meter consumption data,
  and E-REDES compound network loss profiles (Perfis_Perdas_E-REDES). Covers fetching
  and aligning OMIE 15-minute Portugal prices across CET/CEST to WET/WEST, applying the
  EDP Comercial Indexed tariff formula (K1, K2, K3, compound losses, ERSE TAR),
  simulating Fixed Simples, Bi-Horária (Diária/Semanal), and Tri-Horária tariffs, and
  calculating Portuguese monthly tiered VAT (6% for 200/300 kWh and 23% under Lei n.º 38/2024).
---

# Comparação de Tarifas de Eletricidade em Portugal (OMIE 15 min vs. Fixa)

Este guia descreve o procedimento completo para descarregar preços quarto-horários (15 em 15 minutos) do mercado diário **OMIE Portugal**, cruzar com **consumos reais da E-REDES** e **perfis compostos de perdas**, aplicar a fórmula da **Tarifa Indexada da EDP Comercial** (ou de outro comercializador indexado), modelar **Tarifa Fixa (Simples, Bi-Horária Diária/Semanal e Tri-Horária)** e calcular a faturação mensal com **IVA escalonado português (6% / 23%)**.

> Consultar os detalhes técnicos completos em [omie_e_redes_formatos.md](./references/omie_e_redes_formatos.md) e [formulas_tarifas_iva_pt.md](./references/formulas_tarifas_iva_pt.md).

---

## 1. Recolha de Inputs Obrigatórios

Antes de iniciar qualquer simulação, confirmar com o utilizador ou no workspace:
1. **Consumos E-REDES (15 min):** Ficheiros `.xlsx` mensais/anuais do contador inteligente (valores em kW médios por quarto de hora — dividir por `4` para obter kWh). Caso o utilizador ainda não os tenha, orientar para o [Balcão Digital da E-REDES](https://balcaodigital.e-redes.pt/): *"Os meus locais"* → *"Produção, consumos e potências"* → *"Consultar histórico"* → escolher local → *"Exportar Excel"* → *"Exportação diagrama atual"* ou *"Escolher uma data até um ano"*.
2. **Potência contratada (kVA) e estatuto de família numerosa:** Ex.: `3,45`, `4,60`, `5,75` ou `6,90 kVA` (define o escalão das TAR, o IVA na potência — `6%` até `3,45 kVA` inclusive — e a elegibilidade para IVA a `6%` na energia até `6,90 kVA`). Confirmar também se o agregado tem **estatuto de família numerosa (`5+` elementos)**, que eleva o teto de IVA a `6%` de `200` para **`300 kWh / 30 dias`**.
3. **Tarifa Fixa e opção horária a comparar (s/ IVA):** Preço da energia (`€/kWh`, Simples, Bi-Horária Diária/Semanal ou Tri-Horária Ponta/Cheias/Vazio), termo de potência (`€/dia`) e eventuais descontos percentuais (`%`), confirmando sempre se o valor de potência já inclui TAR ou é apenas margem sobre a TAR.
4. **Ficha de Informação Normalizada (FIN) da tarifa indexada:** Parâmetros do comercializador para o ano em vigor (ex.: `K1`, `K2`, `K3` da EDP Comercial, consultados na FIN fornecida pelo utilizador ou no site/área de cliente do comercializador).
5. **Perfis de Perdas E-REDES:** Descarregar o ficheiro `Perfis_Perdas_E-REDES_<ANO>.xlsx` a partir da [página de Perfis de Consumo da E-REDES](https://www.e-redes.pt/pt-pt/clientes-e-parceiros/comercializadores/perfis-de-consumo) (colunas `BT`, `MT`, `AT`, `AT/RNT`).
6. **TAR ERSE do ano em análise:** Confirmar em [erse.pt](https://www.erse.pt/) (*Eletricidade* → *Tarifas e Preços* → *Tarifas de Acesso às Redes*) os valores de `TAR_Potência` (`€/dia`), `TAR_Energia Simples` (`€/kWh`) e, se aplicável, Bi-Horária / Tri-Horária.
7. **Contexto operacional:** Eventuais faturas reais para validação cruzada, avarias passadas a normalizar (ex.: bombas em falha contínua) ou novas cargas simuladas (termoacumuladores programados na madrugada vs. horário solar, carregamento de VE, etc.).

---

## 2. Obtenção e Validação dos Preços OMIE (15 min)

O OMIE publica ficheiros diários em formato texto (`marginalpdbcpt_YYYYMMDD.1`) com **`96` períodos de 15 minutos** por dia normal (`92`/`100` nos dias de mudança de hora), formato nativo desde **outubro de 2025**.

1. **Descarregar os ficheiros:**
   Executar o script reutilizável [download_omie_pt.py](./scripts/download_omie_pt.py):
   ```bash
   python3 ./scripts/download_omie_pt.py --start 2026-01-01 --end 2026-12-12 --out-dir ./omie_pt
   ```
   *(Nota: se a execução em sandbox bloquear o acesso à rede para `www.omie.es`, executar apenas este comando de download com acesso à rede autorizado e manter todo o processamento seguinte dentro da sandbox. O script tenta o ZIP anual e faz fallback automático para download paralelo diário caso o ZIP devolva 404 a meio do ano).*
2. **Validar e consolidar os registos:**
   Executar [parse_omie_pt.py](./scripts/parse_omie_pt.py):
   ```bash
   python3 ./scripts/parse_omie_pt.py --omie-dir ./omie_pt --out-json ./omie_pt_parsed.json
   ```
   Verificar que todos os dias normais têm `96` períodos, o último domingo de março tem `92` e o último domingo de outubro tem `100`, bem como a contagem de preços negativos/zero.
   *(Caso se analise um período anterior a outubro de 2025 com `24` períodos horários por dia, expandir cada preço horário para os respetivos 4 quartos de hora antes de cruzar com consumos de 15 min).*

---

## 3. Regra de Ouro: Alinhamento Temporal em UTC

Nunca alinhar OMIE, E-REDES e Perdas diretamente pela hora impressa sem converter para **UTC**:
* **OMIE (`marginalpdbcpt`):** Usa **hora espanhola (CET/CEST = UTC+1 / UTC+2)**. O período `1` de `1 de janeiro` começa às **`(ANO-1)-12-31 23:00 UTC`**. Avançar sequencialmente `+15 min` em UTC ao longo de todos os ficheiros garante alinhamento perfeito (92 períodos em março e 100 em outubro).
* **E-REDES Consumos (`.xlsx`):** Regista a **hora de fim** do intervalo de 15 min em hora legal de Portugal Continental (**WET/WEST = UTC / UTC+1**). Subtrair `15 min` para obter `dt_start_local`. Na madrugada da mudança de hora de outubro (ex.: `2026-10-25 01:00–01:45`), **preservar ambos os blocos duplicados pela ordem do ficheiro** antes de mapear para UTC.
* **Perfis de Perdas E-REDES (`.xlsx`):** Série contínua anual de `35.040` registos (`35.136` em anos bissextos) em hora legal/UTC sem buracos; confirmar `len(rows)` e mapear sequencialmente a partir de `YYYY-01-01 00:00 UTC`.

---

## 4. Cálculo Tarifário, Ciclos Horários e Fiscalidade (IVA)

1. **Perdas Compostas BT (não usar só a coluna BT!):**

```math
\text{FatorPerdas}_{\text{BT}, i} = (1 + p_{\text{BT}, i})(1 + p_{\text{MT}, i})(1 + p_{\text{AT}, i})(1 + p_{\text{AT/RNT}, i})
```

2. **Preço Indexado EDP Comercial por slot de 15 min (sem IVA):**

```math
P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}}
```

   * **Termo de potência (sem IVA):** $\text{TAR}_{\text{Potência}} + K_3$.
   * *(Para outros comercializadores indexados, adaptar esta expressão aos coeficientes da respetiva FIN).*

3. **Tarifa Fixa (Simples, Bi-Horária e Tri-Horária):**
   * Aplicar descontos comerciais diretamente sobre os preços base sem IVA (ou conforme estipulado nas condições particulares).
   * **Explicitar sempre o ciclo horário simulado:**
     * **Bi-Horária — Ciclo Diário:** Vazio `22h00–08h00` todos os dias; Fora de Vazio `08h00–22h00`.
     * **Bi-Horária — Ciclo Semanal:** Dias úteis com vazio `00h00–07h00`, sábados com vazio repartido (verão/inverno) e **domingos 24h em vazio** (`formulas_tarifas_iva_pt.md`).
     * **Tri-Horária:** Diferencia **Ponta**, **Cheias** e **Vazio** (Ciclo Diário ou Semanal) segundo os horários legais ERSE em vigor.
   * Na ausência de cotação Bi-Horária fechada, pode estimar-se com o *spread* oficial ERSE do ano entre Bi-Horária e Simples (em 2026: Vazio `0,1143 / 0,1711 = 66,80%` e Fora de Vazio `0,2045 / 0,1711 = 119,52%`), assinalando sempre que se trata de uma estimativa por *spread* ERSE.
   * **Aviso para simulações plurianuais (2027+):** A ERSE prevê **alterações faseadas dos períodos horários a partir de 2027** (reajustamento dos blocos de Ponta/Cheias/Vazio face à geração solar). Não assumir horários estáticos em projeções para 2027 e anos seguintes sem validar o calendário oficial da ERSE.

4. **IVA Escalonado Mensal (`Lei n.º 38/2024`):**
   * **Energia (`≤ 6,90 kVA`):** Aplicar **mês a mês** (nunca no agregado anual). O limiar a **6% IVA** é `200 × (dias do mês / 30)` kWh no regime normal (`186,7` kWh em fev 28d; `200,0` em 30d; `206,7` em 31d), ou **`300 × (dias do mês / 30)` kWh para famílias numerosas (`5+` elementos)** (`280,0` / `300,0` / `310,0` kWh). O consumo excedente paga **23% IVA**. Acima de `6,90 kVA` (ex.: `10,35 kVA`), **100% da energia paga 23% IVA**.
   * Em tarifas com preço variável (Indexada, Bi-Horária ou Tri-Horária), calcular primeiro o custo mensal sem IVA e a média ponderada do mês $\bar{p} = \text{Custo sem IVA}_{\text{mês}} / \text{kWh}_{\text{mês}}$ antes de aplicar `1,06` e `1,23` aos dois escalões.
   * **Termo fixo de potência:** A taxa reduzida de **6% IVA** na componente regulada de acesso aplica-se **especificamente até `3,45 kVA` inclusive**; para potências superiores (`4,60`, `5,75`, `6,90 kVA`, etc.), **100% do termo de potência paga 23% IVA**.
   * Encargos regulados constantes entre comercializadores (**IEC**, **taxa DGEG** e **CAV**) cancelam-se na diferença entre tarifas, mas devem ser referidos em nota caso se compare com o total de uma fatura.

---

## 5. Validação Obrigatória & Armadilhas Comuns

Antes de entregar resultados ao utilizador, executar sempre estas verificações:
* **Leitura XML de `.xlsx` sem `openpyxl`:** Em ficheiros E-REDES, muitas células de texto usam `t="inlineStr"` (`<is><t>`) em vez de `sharedStrings` (`t="s"`). Garantir que o parser trata `s`, `inlineStr` e numérico `<v>`.
* **Validação contra fatura real e subconjunto 100% real:** Se o utilizador fornecer o consumo de uma fatura real, confirmar que a soma E-REDES + limiar pro-rata de IVA a 6% bate com a fatura (~99,7%+). Se o ano estiver incompleto ou com avaria normalizada, reportar também a diferença num período **100% real sem projeções**.
* **Sensibilidade no termo de potência:** Quando o utilizador fornece um valor baixo para a potência fixa (ex.: `0,1192 €/dia`), testar a sensibilidade caso esse valor seja total vs. margem a somar à `TAR_Potência`.
* **Efeito "curva de pato" solar vs. madrugada no OMIE:** Em Portugal (2026), o vale de preços OMIE ocorre nas **horas solares (`10h–15h`)**, enquanto a **madrugada (`00h–07h`)** apresenta frequentemente preços grossistas mais altos do que o meio-dia. Testar sempre perfis de carga noturnos (termoacumuladores programados para a madrugada / aquecimento automático matinal ou carregamento noturno de VE) vs. diurnos (`13h–16h`) antes de concluir se uma tarifa indexada ou bi-horária compensa.

---

## 6. Formato Padrão da Resposta Final (Resumo Executivo)

Apresentar os resultados finais em português (PT-PT) seguindo esta estrutura consistente:

```markdown
### Pressupostos Validados & Enquadramento
* **Período analisado:** `<data início>` a `<data fim>` (`<N>` registos de 15 min reais + eventual normalização/projeção).
* **Potência e IVA:** `<X,XX> kVA` · Escalão IVA `6%` (`200` ou `300 kWh / 30d`, se `≤ 6,90 kVA`) e `23%` no excedente + potência (`6%` até `3,45 kVA` | `23%` acima).
* **Tarifas comparadas (s/ IVA):** Fixa (`<energia> €/kWh`, `<potência> €/dia`, descontos) vs. Indexada (`FIN + TAR <ano>`). *Nota sobre ciclo horário aplicado e eventual estimativa por spread ERSE.*

### Quadro Comparativo Anual (Só Energia c/ IVA | Total c/ Potência + IVA)

| Cenário | Consumo | % Vazio (Diário \| Semanal) | Fixa Simples | Fixa Bi-Hor. Diária *(est.)* | Fixa Bi-Hor. Semanal *(est.)* | Indexada Simples | Melhor Opção |
|---|---:|---:|---:|---:|---:|---:|---|
| **1. Perfil Atual** | `X.XXX,X kWh` | `XX,X% \| XX,X%` | `XXX,XX €` | `XXX,XX €` *(±XX,XX €)* | `XXX,XX €` *(±XX,XX €)* | `XXX,XX €` *(±XX,XX €)* | **...** |

*(Incluir linha ou nota equivalente com os **Totais Anuais c/ Potência + IVA**).*

### Validação & Conclusões Práticas
1. **Controlo de qualidade:** Validação em período 100% real sem projeções (`<kWh>`, diferença s/ IVA) e, se aplicável, comparação com fatura real + sensibilidade do termo de potência.
2. **Simples vs. Bi-Horária / Tri-Horária:** Indicar se o perfil está acima ou abaixo do ponto de equilíbrio em vazio (`~37,0%` no spread ERSE 2026) e qual a poupança anual líquida.
3. **Exposição ao OMIE & cargas flexíveis:** Destacar meses mais caros/baratos e se deslocar cargas para o bloco solar (`10h–15h`) ou contratar tarifa fixa reduz a fatura.
```
