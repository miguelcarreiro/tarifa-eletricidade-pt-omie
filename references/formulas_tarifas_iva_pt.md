# Fórmulas Tarifárias, Ciclos Horários e IVA em Portugal

## 1. Fórmula da Tarifa Indexada EDP Comercial (`fin-indexada.pdf`)

### Energia quarto-horária (sem IVA)
$$P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}, i}$$

* **`POMIE_i`:** Preço do mercado diário em Portugal (`€/MWh`), dividido por `1000` para converter em `€/kWh`.
* **`FatorPerdas_BT, i`:** Produto composto $(1+p_{\text{BT}})(1+p_{\text{MT}})(1+p_{\text{AT}})(1+p_{\text{AT/RNT}})$ dos perfis oficiais E-REDES.
* **`K1` (fator variável ligado ao preço):** `1,08` na FIN de referência 2026 (`fin-indexada.pdf`).
* **`K2` (margem variável em `€/kWh`):** `0,0185 €/kWh` s/ IVA na FIN de referência 2026.
* **`TAR_Energia, i`:** Tarifa de Acesso às Redes publicada anualmente pela ERSE para o nível de tensão/opção horária.
  * Referência ERSE 2026 (`BTN 5,75 kVA` Simples): **`0,0607 €/kWh`** s/ IVA.
  * *(Se adaptar para outro comercializador indexado, confirmar na respetiva FIN se a fórmula usa multiplicador + margem fixa + perdas compostas ou cálculo equivalente).*

### Termo de Potência Contratada (sem IVA)
$$\text{Potência}_{\text{idx, dia}} = \text{TAR}_{\text{Potência}} + K_3$$
* **`K3` (custo fixo diário da retalhista):** `0,1171 €/dia` s/ IVA na FIN de referência 2026.
* **Referência ERSE 2026 (`BTN 5,75 kVA`):** `TAR_Potência = 0,2864 €/dia` $\Rightarrow$ **`0,4035 €/dia`** s/ IVA (`181,15 €/ano` c/ 23% IVA).

---

## 2. Tarifa Fixa (Simples & Bi-Horária Diária / Semanal)

### Preços Fixos & Sensibilidade na Potência
* Aplicar eventuais descontos comerciais em percentagem sobre os termos base sem IVA (`preço_base * (1 - desconto)`).
* Verificar sempre junto do cliente se o termo de potência indicado (`€/dia`) é:
  1. **Preço total faturado** (TAR + margem comercial, ex.: `0,1192 €/dia` em campanhas agressivas de potência), ou
  2. **Apenas margem/desconto** face à TAR (`TAR_Potência + margem`). Se houver dúvida, reportar ambos como análise de sensibilidade.

### Estimativa de Tarifa Fixa Bi-Horária por Spread Oficial ERSE
Quando o cliente já conhece a sua tarifa Fixa Simples mas ainda não tem cotação fechada para Fixa Bi-Horária, estimar os preços Bi-Horários multiplicando o preço Simples líquido (`P_simples`) pelo rácio oficial ERSE do ano entre Bi-Horária e Simples (referência ERSE 2026, revisão de outubro, BTN `5,75 kVA` s/ IVA: Simples `0,1711`, Vazio `0,1143`, Fora de Vazio `0,2045`):
* **Vazio:** $P_{\text{simples}} \times (0{,}1143 / 0{,}1711) \approx P_{\text{simples}} \times 0{,}6680$
* **Fora de Vazio:** $P_{\text{simples}} \times (0{,}2045 / 0{,}1711) \approx P_{\text{simples}} \times 1{,}1952$
* **Ponto de equilíbrio (*break-even*) em Vazio:**
  $$w_{\text{eq}} = \frac{1{,}1952 - 1{,}0000}{1{,}1952 - 0{,}6680} \approx \mathbf{37{,}0\%}$$
  Acima de `~37%` do consumo anual em horas de Vazio, a Bi-Horária tende a bater a Simples; abaixo disso, a Simples é mais barata.

### Horários Oficiais dos Ciclos Bi-Horários em Portugal Continental (`dt_pt`)
* **Ciclo Diário (igual todo o ano):**
  * **Vazio:** `22h00–08h00` todos os dias (`hora >= 22 or hora < 8`).
  * **Fora de Vazio:** `08h00–22h00` todos os dias.
* **Ciclo Semanal (hora legal de Portugal):**
  * **Segunda a Sexta:** Vazio `00h00–07h00`; Fora de Vazio `07h00–24h00`.
  * **Sábado (Hora de Inverno — WET):** Vazio `00h00–09h30`, `13h00–18h30` e `22h00–24h00`.
  * **Sábado (Hora de Verão — WEST):** Vazio `00h00–09h00`, `14h00–20h00` e `22h00–24h00`.
  * **Domingo (todo o ano):** Vazio `00h00–24h00` (24 horas).

---

## 3. Fiscalidade Portuguesa na Eletricidade (`Lei n.º 38/2024` e Taxas)

1. **IVA Escalonado na Energia (para potência contratada `≤ 6,90 kVA`):**
   * Calcular **por período de faturação mensal** (nunca no total anual!):
     $$\text{Limiar}_{6\%} = 200 \times \frac{\text{dias\_do\_mês}}{30}\text{ kWh}$$
     (`186,7` kWh em fev 28d; `200,0` kWh em meses de 30d; `206,7` kWh em meses de 31d).
   * Os primeiros $\min(\text{kWh}_{\text{mês}}, \text{Limiar}_{6\%})$ pagam **6% IVA**; o excedente paga **23% IVA**.
   * Em tarifas com preço quarto-horário (Indexada ou Bi-Horária), calcular primeiro o custo mensal sem IVA e o preço médio ponderado mensal $\bar{p} = \text{Custo\_sem\_IVA}_{\text{mês}} / \text{kWh}_{\text{mês}}$, aplicando $\bar{p} \times (1{,}06 \cdot k_6 + 1{,}23 \cdot k_{23})$.
   * Para potências **`> 6,90 kVA`** (ex.: `10,35 kVA`), **100% da energia paga 23% IVA**.
2. **IVA no Termo de Potência Contratada:**
   * Até `3,45 kVA`: 6% IVA na componente regulada (verificar regras vigentes).
   * Acima de `3,45 kVA` (`4,60`, `5,75`, `6,90 kVA`, etc.): **23% IVA** na totalidade do termo de potência.
3. **Encargos regulados idênticos entre comercializadores (cancelam-se na comparação):**
   * **IEC** (`0,001 €/kWh` + 23% IVA), **Taxa DGEG** (`~0,07 €/mês` + 23% IVA) e **CAV** (`2,85 €/mês` + 6% IVA = `3,02 €/mês`).

---

## 4. Boas Práticas de Diagnóstico ("Curva de Pato" Solar vs. Madrugada)

* **Solar vs. Madrugada no OMIE PT:** Com a penetração solar ibérica (verificado em 2026), os preços OMIE mais baixos concentram-se entre as **`10h00` e as `15h00`** (média `~36–48 €/MWh` em 2026 $\Rightarrow$ `~0,125–0,139 €/kWh` s/ IVA final), enquanto a **madrugada (`00h–07h`)** manteve médias de `107–129 €/MWh` (`~0,209–0,236 €/kWh` s/ IVA final).
* **Implicação prática:** Agendar termoacumuladores ou carregamento de VE para a madrugada **protege a tarifa Fixa Bi-Horária**, mas **aumenta o custo numa tarifa Indexada** em anos com preços noturnos elevados no mercado grossista; só cargas flexíveis no bloco solar `10h–15h` (ou autoconsumo fotovoltaico) mitigam a exposição ao indexado.
