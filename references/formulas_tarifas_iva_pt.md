# Fórmulas Tarifárias, Ciclos Horários e IVA em Portugal

## 1. Fórmula da Tarifa Indexada EDP Comercial (FIN + ERSE)

### Energia quarto-horária (sem IVA)

```math
P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}, i}
```

* **`POMIE_i`:** Preço do mercado diário em Portugal (`€/MWh`), dividido por `1000` para converter em `€/kWh`.
* **`FatorPerdas_BT, i`:** Produto composto $(1+p_{\text{BT}})(1+p_{\text{MT}})(1+p_{\text{AT}})(1+p_{\text{AT/RNT}})$ dos perfis oficiais E-REDES.
* **`K1` (fator variável ligado ao preço):** `1,08` na FIN de referência 2026 da EDP Comercial.
* **`K2` (margem variável em `€/kWh`):** `0,0185 €/kWh` s/ IVA na FIN de referência 2026.
* **`TAR_Energia, i`:** Tarifa de Acesso às Redes publicada anualmente pela ERSE para o nível de tensão e opção horária (confirmar no [site da ERSE](https://www.erse.pt/) → *Eletricidade* → *Tarifas e Preços* → *Tarifas de Acesso às Redes*).
  * Referência ERSE 2026 (`BTN 5,75 kVA` Simples): **`0,0607 €/kWh`** s/ IVA.
* *(Adaptação a outros comercializadores indexados — ex.: Coopérnico, Luzboa, Plenitude, Repsol, etc.: consultar a FIN atualizada do respetivo comercializador no seu site ou área de cliente e ajustar `K1`, `K2`, `K3` ou a fórmula equivalente antes de simular).*

### Termo de Potência Contratada (sem IVA)

```math
\text{Potência}_{\text{idx, dia}} = \text{TAR}_{\text{Potência}} + K_3
```

* **`K3` (custo fixo diário da retalhista):** `0,1171 €/dia` s/ IVA na FIN de referência 2026.
* **Referência ERSE 2026 (`BTN 5,75 kVA`):** `TAR_Potência = 0,2864 €/dia` $\Rightarrow$ **`0,4035 €/dia`** s/ IVA (`181,15 €/ano` c/ 23% IVA).

---

## 2. Tarifa Fixa (Simples, Bi-Horária e Tri-Horária)

### Preços Fixos & Sensibilidade na Potência
* Aplicar eventuais descontos comerciais em percentagem sobre os termos base sem IVA (`preço base × (1 − desconto)`).
* Verificar sempre junto do cliente se o termo de potência indicado (`€/dia`) é:
  1. **Preço total faturado** (TAR + margem comercial, ex.: `0,1192 €/dia` em campanhas agressivas de potência), ou
  2. **Apenas margem/desconto** face à TAR (`TAR_Potência + margem`). Se houver dúvida, reportar ambos como análise de sensibilidade.

### Estimativa de Tarifa Fixa Bi-Horária por Spread Oficial ERSE
Quando o cliente já conhece a sua tarifa Fixa Simples mas ainda não tem cotação fechada para Fixa Bi-Horária, estimar os preços Bi-Horários multiplicando o preço Simples líquido ($P_{\text{simples}}$) pelo rácio oficial ERSE do ano entre Bi-Horária e Simples (referência ERSE 2026, revisão de outubro, BTN `5,75 kVA` s/ IVA: Simples `0,1711`, Vazio `0,1143`, Fora de Vazio `0,2045`):
* **Vazio:** $P_{\text{simples}} \times (0{,}1143 / 0{,}1711) \approx P_{\text{simples}} \times 0{,}6680$
* **Fora de Vazio:** $P_{\text{simples}} \times (0{,}2045 / 0{,}1711) \approx P_{\text{simples}} \times 1{,}1952$
* **Ponto de equilíbrio (*break-even*) em Vazio:**

```math
w_{\text{eq}} = \frac{1{,}1952 - 1{,}0000}{1{,}1952 - 0{,}6680} \approx 37{,}0\%
```

  Acima de `~37%` do consumo anual em horas de Vazio, a Bi-Horária tende a bater a Simples; abaixo disso, a Simples é mais barata.

### Horários Legais Bi-Horários e Tri-Horários em Portugal Continental (`dt_pt`)

* **Bi-Horária — Ciclo Diário (igual todo o ano):**
  * **Vazio:** `22h00–08h00` todos os dias (`hora >= 22 or hora < 8`).
  * **Fora de Vazio:** `08h00–22h00` todos os dias.
* **Bi-Horária — Ciclo Semanal (hora legal de Portugal):**
  * **Segunda a Sexta:** Vazio `00h00–07h00`; Fora de Vazio `07h00–24h00`.
  * **Sábado (Hora de Inverno — WET):** Vazio `00h00–09h30`, `13h00–18h30` e `22h00–24h00`.
  * **Sábado (Hora de Verão — WEST):** Vazio `00h00–09h00`, `14h00–20h00` e `22h00–24h00`.
  * **Domingo (todo o ano):** Vazio `00h00–24h00` (todo o fim de semana no domingo é vazio).
* **Tri-Horária (Ponta, Cheias e Vazio):**
  * Mantém os mesmos blocos de **Vazio** do ciclo respetivo (Diário ou Semanal) e subdivide o **Fora de Vazio** em **Cheias** e **Ponta** (ex.: referência histórica BTN em inverno: Ponta `09h00–10h30` e `18h00–20h30` nos dias úteis; verão: Ponta `10h30–13h00` e `19h30–21h00` no ciclo diário, ou blocos equivalentes no ciclo semanal). Ao simular uma tarifa tri-horária, aplicar os 3 preços distintos diretamente por quarto de hora.

> **Aviso importante para simulações plurianuais (2027+):** A **ERSE aprovou alterações faseadas dos períodos horários a partir de 2027** (deslocando blocos de ponta/cheias/vazio para acompanhar a geração solar diurna e reduzir picos). Em simulações que incluam **2027 ou anos posteriores**, não assumir horários estáticos de 2026 sem confirmar os novos períodos horários oficiais publicados pela ERSE para o ano e ciclo em causa.

---

## 3. Fiscalidade Portuguesa na Eletricidade (`Lei n.º 38/2024` e Taxas)

1. **IVA Escalonado na Energia (para potência contratada `≤ 6,90 kVA`):**
   * Calcular **por período de faturação mensal** (nunca no total anual!):

```math
\text{Limiar}_{6\%} = K_{\text{base}} \times \frac{\text{dias do mês}}{30}\text{ kWh}
```

   * **Regime normal (`K_base = 200 kWh / 30 dias`):** `186,7` kWh em fev (28d); `200,0` kWh em meses de 30d; `206,7` kWh em meses de 31d.
   * **Famílias numerosas (`K_base = 300 kWh / 30 dias`, agregados com 5 ou mais elementos e potência `≤ 6,90 kVA`):** `280,0` kWh em fev (28d); `300,0` kWh em meses de 30d; `310,0` kWh em meses de 31d.
   * Os primeiros $\min(\text{kWh mês}, \text{Limiar 6\%})$ pagam **6% IVA**; todo o consumo acima do limiar paga **23% IVA**.
   * Em tarifas com preço quarto-horário (Indexada, Bi-Horária ou Tri-Horária), calcular primeiro o custo mensal sem IVA e o preço médio ponderado mensal $\bar{p} = \text{Custo sem IVA mês} / \text{kWh mês}$, aplicando $\bar{p} \times (1{,}06 \cdot k_6 + 1{,}23 \cdot k_{23})$.
   * Para potências **`> 6,90 kVA`** (ex.: `10,35 kVA`), **100% da energia paga 23% IVA**, independentemente do agregado familiar.
2. **IVA no Termo de Potência Contratada:**
   * **Exclusivamente até `3,45 kVA` inclusive** (`1,15`, `2,30` e `3,45 kVA`): a componente regulada de acesso beneficia da taxa reduzida de **6% IVA**.
   * **Acima de `3,45 kVA`** (`4,60`, `5,75`, `6,90 kVA`, etc.): **100% do termo de potência paga 23% IVA**.
3. **Encargos regulados idênticos entre comercializadores (cancelam-se na comparação):**
   * **IEC** (`0,001 €/kWh` + 23% IVA), **Taxa DGEG** (`~0,07 €/mês` + 23% IVA) e **CAV** (`2,85 €/mês` + 6% IVA = `3,02 €/mês`).

---

## 4. Boas Práticas de Diagnóstico ("Curva de Pato" Solar vs. Madrugada)

* **Solar vs. Madrugada no OMIE PT:** Com a penetração solar ibérica (verificado em 2026), os preços OMIE mais baixos concentram-se entre as **`10h00` e as `15h00`** (média `~36–48 €/MWh` em 2026 $\Rightarrow$ `~0,125–0,139 €/kWh` s/ IVA final), enquanto a **madrugada (`00h–07h`)** manteve médias de `107–129 €/MWh` (`~0,209–0,236 €/kWh` s/ IVA final).
* **Implicação prática:** Agendar termoacumuladores para a madrugada (ou usar aquecimento automático matinal) e carregar veículos elétricos à noite **protege uma tarifa Fixa Bi-Horária**, mas **aumenta o custo numa tarifa Indexada** em anos com preços noturnos elevados no mercado grossista; só cargas flexíveis no bloco solar `10h–15h` (ou autoconsumo fotovoltaico) mitigam a exposição ao indexado.
