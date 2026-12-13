---
name: tarifa-eletricidade-pt-omie
description: >-
  Use when comparing Portuguese electricity tariffs at 15-minute resolution against
  OMIE wholesale market prices (marginalpdbcpt), E-REDES smart-meter consumption data,
  and E-REDES compound network loss profiles (Perfis_Perdas_E-REDES). Covers fetching
  and aligning OMIE 15-minute Portugal prices across CET/CEST to WET/WEST, applying the
  EDP Comercial Indexed tariff formula (K1, K2, K3, compound losses, ERSE TAR),
  simulating Fixed Simples and Fixed Bi-Horária (Diária/Semanal) tariffs, and
  calculating Portuguese monthly tiered VAT (6% and 23% under Lei n.º 38/2024).
---

# Comparação de Tarifas de Eletricidade em Portugal (OMIE 15 min vs. Fixa)

Este guia descreve o procedimento completo para descarregar preços quarto-horários (15 em 15 minutos) do mercado diário **OMIE Portugal**, cruzar com **consumos reais da E-REDES** e **perfis compostos de perdas**, aplicar a fórmula da **Tarifa Indexada da EDP Comercial** (ou similar), modelar **Tarifa Fixa (Simples e Bi-Horária)** e calcular a faturação mensal com **IVA escalonado português (6% / 23%)**.

> Consultar os detalhes técnicos completos em [omie_e_redes_formatos.md](./references/omie_e_redes_formatos.md) e [formulas_tarifas_iva_pt.md](./references/formulas_tarifas_iva_pt.md).

---

## 1. Recolha de Inputs Obrigatórios

Antes de iniciar qualquer simulação, confirmar com o utilizador ou no workspace:
1. **Consumos E-REDES (15 min):** Ficheiros `.xlsx` mensais/anuais do contador inteligente (valores em kW médios por quarto de hora — dividir por `4` para obter kWh).
2. **Potência contratada (kVA):** Ex.: `3,45`, `4,60`, `5,75` ou `6,90 kVA` (define o escalão das TAR e a elegibilidade para IVA a 6%).
3. **Tarifa Fixa a comparar (s/ IVA):** Preço da energia (`€/kWh`, Simples e/ou Bi-Horária Vazio + Fora de Vazio), termo de potência (`€/dia`) e eventuais descontos percentuais (`%`), confirmando sempre se o valor de potência já inclui TAR ou é apenas margem sobre a TAR.
4. **Ficha de Informação Normalizada (FIN) da tarifa indexada:** Ex.: `fin-indexada.pdf` da EDP Comercial (`K1`, `K2`, `K3`), confirmando o ano em vigor.
5. **Perfis de Perdas E-REDES:** Descarregar `"Perfis de Perdas <ano>"` (`Perfis_Perdas_E-REDES_<ANO>.xlsx`) a partir da [página de Perfis de Consumo da E-REDES](https://www.e-redes.pt/pt-pt/clientes-e-parceiros/comercializadores/perfis-de-consumo) (colunas `BT`, `MT`, `AT`, `AT/RNT`).
6. **TAR ERSE do ano em análise:** `TAR_Potência` (`€/dia`), `TAR_Energia Simples` (`€/kWh`) e, se aplicável, `TAR_Energia Bi-Horária` (Vazio / Fora de Vazio).
7. **Contexto operacional:** Avarias passadas a normalizar (ex.: bombas em falha contínua) ou novas cargas simuladas (termoacumuladores em horário de madrugada vs. solar, VE, etc.).

---

## 2. Obtenção e Validação dos Preços OMIE (15 min)

O OMIE publica ficheiros diários em formato texto (`marginalpdbcpt_YYYYMMDD.1`) com os 96 períodos de 15 minutos do dia (ou 92/100 nos dias de mudança de hora).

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

---

## 3. Regra de Ouro: Alinhamento Temporal em UTC

Nunca alinhar OMIE, E-REDES e Perdas diretamente pela hora impressa sem converter para **UTC**:
* **OMIE (`marginalpdbcpt`):** Usa **hora espanhola (CET/CEST = UTC+1 / UTC+2)**. O período `1` de `1 de janeiro` começa às **`(ANO-1)-12-31 23:00 UTC`**. Avançar sequencialmente `+15 min` em UTC ao longo de todos os ficheiros garante alinhamento perfeito (92 períodos em março e 100 em outubro).
* **E-REDES Consumos (`.xlsx`):** Regista a **hora de fim** do intervalo de 15 min em hora legal de Portugal Continental (**WET/WEST = UTC / UTC+1**). Subtrair `15 min` para obter `dt_start_local`. Na madrugada da mudança de hora de outubro (ex.: `2026-10-25 01:00–01:45`), **preservar ambos os blocos duplicados pela ordem do ficheiro** antes de mapear para UTC.
* **Perfis de Perdas E-REDES (`.xlsx`):** Série contínua anual de `35.040` registos (ou `35.136` em anos bissextos) em UTC+0 / hora legal sem buracos; confirmar `len(rows)` e mapear sequencialmente a partir de `YYYY-01-01 00:00 UTC`.

---

## 4. Cálculo Tarifário e Fiscalidade (IVA)

1. **Perdas Compostas BT (não usar só a coluna BT!):**
   $$\text{FatorPerdas}_{\text{BT}, i} = (1 + p_{\text{BT}, i})(1 + p_{\text{MT}, i})(1 + p_{\text{AT}, i})(1 + p_{\text{AT/RNT}, i})$$
2. **Preço Indexado EDP Comercial por slot de 15 min (sem IVA):**
   $$P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}}$$
   * **Termo de potência (sem IVA):** $\text{TAR}_{\text{Potência}} + K_3$.
3. **Tarifa Fixa (Simples vs. Bi-Horária):**
   * Aplicar descontos comerciais diretamente sobre os preços base sem IVA (ou conforme estipulado nas condições particulares).
   * Para simular **Fixa Bi-Horária Diária** (`22h–08h`) ou **Semanal** na ausência de cotação específica, pode usar-se como estimativa indicativa o *spread* oficial ERSE do ano entre Bi-Horária e Simples (ex.: em 2026, Vazio `0,1143 / 0,1711 = 66,80%` e Fora de Vazio `0,2045 / 0,1711 = 119,52%`), assinalando sempre que é uma estimativa por *spread* ERSE.
4. **IVA Escalonado Mensal (`Lei n.º 38/2024`):**
   * Para potência `≤ 6,90 kVA`, aplicar **mês a mês** (nunca no agregado anual): os primeiros $200 \times (\text{dias\_do\_mês} / 30)$ kWh pagam **6% IVA** (`186,7` kWh em fev 28d; `200,0` em 30d; `206,7` em 31d) e o excedente paga **23% IVA**.
   * Em tarifas com preço variável (Indexada ou Fixa Bi-Horária), calcular a média ponderada do mês $\bar{p} = \text{Custo\_sem\_IVA}_{\text{mês}} / \text{kWh}_{\text{mês}}$ antes de aplicar os escalões de 6% e 23% (a menos que o comercializador detalhe alocação proporcional explícita).
   * Potência `> 3,45 kVA` paga **23% IVA** na totalidade do termo fixo.
   * Encargos regulados constantes entre comercializadores (**IEC**, **taxa DGEG** e **CAV**) cancelam-se na diferença entre tarifas, mas devem ser referidos em nota caso se compare com o total de uma fatura.

---

## 5. Validação Obrigatória & Armadilhas Comuns

Antes de entregar resultados ao utilizador, executar sempre estas verificações:
* **Leitura XML de `.xlsx` sem `openpyxl`:** Em ficheiros E-REDES, muitas células de texto usam `t="inlineStr"` (`<is><t>`) em vez de `sharedStrings` (`t="s"`). Garantir que o parser trata `s`, `inlineStr` e numérico `<v>`.
* **Validação contra fatura real e subconjunto 100% real:** Se o utilizador fornecer o consumo de uma fatura real, confirmar que a soma E-REDES + limiar pro-rata de IVA a 6% bate com a fatura (~99,7%+). Se o ano estiver incompleto ou com avaria normalizada, reportar também a diferença num período **100% real sem projeções**.
* **Sensibilidade no termo de potência:** Quando o utilizador fornece um valor baixo para a potência fixa (ex.: `0,1192 €/dia`), testar a sensibilidade caso esse valor seja total vs. margem a somar à `TAR_Potência`.
* **Efeito "curva de pato" solar vs. madrugada no OMIE:** Em Portugal (2026), o vale de preços OMIE ocorre nas **horas solares (`10h–15h`)**, enquanto a **madrugada (`00h–07h`)** apresenta frequentemente preços grossistas mais altos do que o meio-dia. Testar sempre perfis de carga noturnos (termoacumuladores de madrugada / `ECO EVO`) vs. diurnos (`13h–16h`) antes de concluir se uma tarifa indexada ou bi-horária compensa.
