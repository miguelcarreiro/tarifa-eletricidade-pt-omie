# Formatos OMIE & E-REDES e Alinhamento Temporal (15 min)

## 1. Ficheiros OMIE Portugal (`marginalpdbcpt`)

* **Página de listagem oficial (Portugal):**
  `https://www.omie.es/pt/file-access-list?parents=/%20Mercado%20Di%C3%A1rio/1.%20Pre%C3%A7os&dir=%20Pre%C3%A7os%20por%20hora%20do%20mercado%20di%C3%A1rio%20em%20Portugal&realdir=marginalpdbcpt`
* **Endpoint direto de download diário:**
  `https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbcpt&filename=marginalpdbcpt_<YYYYMMDD>.1`
* **Endpoint de ZIP anual:**
  `https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbcpt&filename=marginalpdbcpt_<YYYY>.zip`
  *(Nota: para o ano em curso, o ZIP anual pode devolver `404`; usar o script `download_omie_pt.py`, que tenta o ZIP e faz fallback automático para pedidos diários em paralelo).*
* **Formato e codificação (`latin-1`):**
  ```text
  MARGINALPDBCPT;
  2026;01;01;1;112.01;112.01;
  2026;01;01;2;110.01;110.01;
  ...
  *
  ```
  * Colunas separadas por `;`: `Ano;Mês;Dia;Período;Preço_PT (€/MWh);Preço_ES (€/MWh);`.
  * Valores podem ser negativos ou zero (ex.: excesso solar/eólico/hídrico).
  * **Transição para 15 minutos (outubro de 2025):**
    * O Mercado Diário OMIE passou de resolução horária (`24` períodos/dia) para **resolução quarto-horária (`96` períodos/dia) em outubro de 2025**.
    * **A partir de outubro de 2025 (e ano completo de 2026 em diante):**
      * Dias normais: `96` períodos (`1..96`).
      * Mudança para hora de verão (último domingo de março): `92` períodos (`1..92`).
      * Mudança para hora de inverno (último domingo de outubro): `100` períodos (`1..100`).
    * **Antes de outubro de 2025:** Os ficheiros têm `24` períodos horários (`23` em março / `25` em outubro). Caso pretenda simular anos anteriores, repetir cada valor horário pelos respetivos 4 intervalos de 15 minutos após conversão para UTC.

---

## 2. Alinhamento Temporal CET/CEST → UTC → Portugal (WET/WEST)

O OMIE opera na hora oficial espanhola (**CET = UTC+1**, **CEST = UTC+2**), enquanto os contadores E-REDES operam na hora legal de Portugal Continental (**WET = UTC+0**, **WEST = UTC+1**).

### Algoritmo exato sem erros de mudança de hora (DST)
1. **OMIE para UTC:** Ordenar cronologicamente todos os registos `[Ano, Mês, Dia, Período, Preço_PT]` a partir de `YYYY-01-01`. Como `YYYY-01-01 00:00 CET` equivale a `(YYYY-1)-12-31 23:00 UTC`, iniciar um cursor `t_utc = datetime(YYYY - 1, 12, 31, 23, 0)` e incrementar `timedelta(minutes=15)` em cada registo.
2. **UTC para Hora Legal de Portugal (`dt_pt`):**
   * Hora de verão (WEST = `UTC+1`): desde o **último domingo de março às `01:00 UTC`** até ao **último domingo de outubro às `01:00 UTC`**.
   * Restante ano (WET = `UTC+0`): `dt_pt = dt_utc`.
   * *Nota:* Em `2026`, a mudança de hora ocorre em `2026-03-29 01:00 UTC` e `2026-10-25 01:00 UTC`.

---

## 3. Consumos E-REDES (`.xlsx` Quarto-Horários)

* **Como exportar:** No [Balcão Digital da E-REDES](https://balcaodigital.e-redes.pt/): *"Os meus locais"* → *"Produção, consumos e potências"* → *"Consultar histórico"* → selecionar o local → *"Exportar Excel"* → *"Exportação diagrama atual"* ou *"Escolher uma data até um ano"*.
* **Estrutura:** Ficheiros `.xlsx` (`Dados_<CPE>_*.xlsx`) com colunas:
  * `Data` (`YYYY/MM/DD`), `Hora` (`HH:MM` — **fim do intervalo** de 15 min!), `Consumo Registado, Ativa (kW)`.
* **Conversão para kWh e início do intervalo:**
  * `dt_start_local = datetime.strptime(f"{data} {hora}", "%Y/%m/%d %H:%M") - timedelta(minutes=15)`
  * `kwh_slot = kw_medio / 4.0`
* **Armadilha de leitura XML (sem `openpyxl`):**
  * Ler `xl/sharedStrings.xml` e `xl/worksheets/sheet*.xml` via `zipfile` + `xml.etree.ElementTree`.
  * A E-REDES usa frequentemente `t="inlineStr"` (`<is><t>...</t></is>`) para datas/horas em vez de `t="s"` (`sharedStrings`). Suportar sempre `t == "s"`, `t == "inlineStr"` e numérico `<v>`.
* **Armadilha da mudança de hora de outubro:**
  * Os 4 slots da `01:00` às `01:45` repetem-se duas vezes no mesmo dia (`dt_start_local` idêntico: primeiro em WEST, depois em WET).
  * **Nunca** usar um dicionário indexado por `dt_start_local` (sobrescreveria a 1.ª hora) nem deduplicar! Ordenar mantendo a ordem estável do ficheiro (`Python list.sort()` é estável) e atribuir o cursor `t_utc` sequencialmente a partir de `YYYY-01-01 00:00 UTC`.

---

## 4. Perfis de Perdas E-REDES (`Perfis_Perdas_E-REDES_YYYY.xlsx`)

* **Fonte oficial:** Descarregar o ficheiro `Perfis_Perdas_E-REDES_<ANO>.xlsx` na página oficial da E-REDES:
  `https://www.e-redes.pt/pt-pt/clientes-e-parceiros/comercializadores/perfis-de-consumo`
* **Estrutura típica da folha principal:**
  * Coluna `B`: Data (serial Excel); Coluna `C`: Dia da semana; Coluna `D`: Hora (`00:15` .. `00:00`, `35.040` linhas em ano não bissexto).
  * Coluna `E`: `BT` (Baixa Tensão)
  * Coluna `F`: `MT` (Média Tensão)
  * Coluna `G`: `AT` (Alta Tensão)
  * Coluna `H`: `AT/RNT 1` (Rede Nacional de Transporte)
  * Coluna `I`: `MAT 1` (Muito Alta Tensão — apenas para ligações aplicáveis em MAT)
* **Fator de ajustamento composto para Baixa Tensão Normal (BTN):**

  ```math
  \text{FatorPerdas}_{\text{BT}, i} = (1 + p_{\text{BT}, i}) \times (1 + p_{\text{MT}, i}) \times (1 + p_{\text{AT}, i}) \times (1 + p_{\text{AT/RNT}, i})
  ```

  * Em 2026, a média anual do fator composto BTN situa-se em **`1,1531`** (`15,31%`), variando tipicamente entre `~12,4%` na madrugada e `~18,7%` na ponta da noite (`20h`). Usar apenas a coluna `BT` (`~7–9%`) subestimaria substancialmente o custo indexado.
