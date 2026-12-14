# `tarifa-eletricidade-pt-omie` — Skill de Comparação Tarifária em Portugal (OMIE 15 min vs. Tarifa Fixa)

Skill reutilizável para agentes de IA (Antigravity / formato padrão *Agent Skills*) com documentação técnica e *scripts* Python autónomos para **comparar tarifas de eletricidade em Portugal à resolução quarto-horária (15 em 15 minutos)**: **Tarifa Indexada** (fórmula oficial da **EDP Comercial**, adaptável a outros comercializadores indexados) vs. **Tarifa Fixa (Simples, Bi-Horária Diária/Semanal e Tri-Horária)**.

---

## O que faz esta Skill?

Ao ativar esta skill num agente de IA, o agente fica equipado para executar de ponta a ponta uma auditoria tarifária rigorosa com dados reais portugueses:

1. **Obtenção de preços grossistas OMIE Portugal (15 min):** Descarrega e valida os ficheiros diários `marginalpdbcpt_YYYYMMDD.1` diretamente do OMIE (`96` períodos normais, `92` na mudança para hora de verão e `100` na mudança para hora de inverno — formato nativo desde outubro de 2025), com suporte a preços zero/negativos.
2. **Alinhamento temporal exato em UTC (sem erros de mudança de hora):** Converte corretamente os ficheiros OMIE (**CET/CEST = UTC+1/UTC+2**) e os consumos E-REDES (hora de fim em **WET/WEST = UTC/UTC+1**, incluindo os 4 intervalos repetidos na madrugada da mudança de hora de outubro).
3. **Leitura de ficheiros E-REDES sem dependências externas:** Lê os `.xlsx` de consumos (15 min) e o ficheiro oficial `Perfis_Perdas_E-REDES_<ANO>.xlsx` apenas com a biblioteca padrão do Python (tratando corretamente células `inlineStr` usadas pela E-REDES).
4. **Cálculo de perdas compostas e fórmula da EDP Comercial Indexada:** calcula o preço quarto-horário sem IVA através da fórmula oficial da FIN combinada com o fator composto das 4 redes até Baixa Tensão (`BT × MT × AT × AT/RNT`) e as TAR ERSE:

```math
P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}}
```

   com $\text{FatorPerdas}_{\text{BT}, i} = (1+p_{\text{BT}})(1+p_{\text{MT}})(1+p_{\text{AT}})(1+p_{\text{AT/RNT}})$ e termo fixo de potência $\text{TAR}_{\text{Potência}} + K_3$. *(Também pode ser adaptada a outros comercializadores indexados — ex.: Coopérnico, Luzboa, Plenitude ou Repsol — bastando fornecer a respetiva FIN ao agente).*
5. **Simulação de Tarifa Fixa Simples, Bi-Horária (Diária e Semanal) e Tri-Horária:** Compara a tarifa fixa do utilizador (com descontos percentuais e sensibilidade no termo de potência), distingue explicitamente o **Ciclo Diário** (`22h–08h`) do **Ciclo Semanal** (incluindo blocos de sábado e **domingo 24h em vazio**), suporta **Tri-Horária** (Ponta, Cheias e Vazio) e estima opções Bi-Horárias através do *spread* oficial ERSE quando ainda não existe cotação fechada — alertando para as **alterações faseadas dos períodos horários previstas pela ERSE a partir de 2027**.
6. **Fiscalidade portuguesa (`Lei n.º 38/2024`):** Aplica o IVA escalonado **mês a mês** para potências `≤ 6,90 kVA`: **6%** nos primeiros `200 × (dias do mês / 30)` kWh (ou **`300 × (dias do mês / 30)` kWh para famílias numerosas** com 5 ou mais elementos) e **23%** no excedente. Na componente fixa de potência, o escalão reduzido de **6% aplica-se especificamente até `3,45 kVA` inclusive** (a partir de `4,60 kVA`, paga 23% IVA na totalidade).
7. **Diagnóstico de cargas ("curva de pato" solar vs. madrugada):** Avalia o impacto de deslocar cargas flexíveis (ex.: termoacumuladores programados para a madrugada ou com aquecimento automático matinal, ou carregamento noturno de veículos elétricos) entre a madrugada e o bloco solar (`10h–15h`).

---

## Estrutura do Repositório

```text
tarifa-eletricidade-pt-omie/
├── README.md                              # Documentação de instalação e utilização
├── SKILL.md                               # Instruções, fluxo completo e formato padrão de saída
├── references/
│   ├── omie_e_redes_formatos.md           # Endpoints OMIE, alinhamento UTC/DST e leitura XML E-REDES
│   └── formulas_tarifas_iva_pt.md         # Fórmula EDP Indexada, ciclos horários, ERSE e IVA PT
└── scripts/
    ├── download_omie_pt.py                # CLI para descarregar ficheiros OMIE PT (stdlib Python)
    └── parse_omie_pt.py                   # CLI para validar e exportar preços OMIE para JSON
```

---

## Pré-requisitos e Dados a Reunir

* **Python 3.8+** (os *scripts* não necessitam de `pip install` — usam apenas a biblioteca padrão).
* **Consumos E-REDES (15 em 15 minutos, `.xlsx`):** Exportar diretamente a partir do [Balcão Digital da E-REDES](https://balcaodigital.e-redes.pt/):
  1. Selecionar **"Os meus locais"** → **"Produção, consumos e potências"** → **"Consultar histórico"**;
  2. Selecionar o local de consumo desejado;
  3. Clicar em **"Exportar Excel"** e escolher **"Exportação diagrama atual"** ou **"Escolher uma data até um ano"** para obter o ficheiro `.xlsx` (intervalos de 15 minutos).
* **Perfis de Perdas E-REDES:** Descarregar o ficheiro `Perfis_Perdas_E-REDES_<ANO>.xlsx` na [página oficial de Perfis de Consumo da E-REDES](https://www.e-redes.pt/pt-pt/clientes-e-parceiros/comercializadores/perfis-de-consumo).
* **Parâmetros tarifários e fiscais:**
  * **Tarifa Fixa a comparar:** preço da energia (`€/kWh`), termo de potência (`€/dia`), eventuais descontos (`%`), potência contratada (`kVA`) e se beneficia de escalão de **família numerosa** (5 ou mais elementos, até `6,90 kVA`).
  * **Tarifa Indexada (FIN):** consultar a **Ficha de Informação Normalizada (FIN)** atualizada no site ou área de cliente do comercializador (ex.: coeficientes `K1`, `K2`, `K3` da EDP Comercial, ou os parâmetros equivalentes de outro comercializador indexado).
  * **Tarifas de Acesso às Redes (TAR ERSE):** confirmar os valores anuais vigentes para Baixa Tensão Normal (BTN) e para a tua potência contratada no [site da ERSE](https://www.erse.pt/) (*Eletricidade* → *Tarifas e Preços* → *Tarifas de Acesso às Redes*).

---

## Como Instalar a Skill

### 1. Antigravity — Instalação Global (disponível em todos os projetos)

Clonar diretamente para a pasta global de *skills*:

```bash
git clone <URL_DO_REPOSITORIO> ~/.gemini/config/skills/tarifa-eletricidade-pt-omie
```

### 2. Antigravity — Apenas num Projeto (Workspace)

Na raiz da pasta do teu projeto de análise energética:

```bash
git clone <URL_DO_REPOSITORIO> .agents/skills/tarifa-eletricidade-pt-omie
```

### 3. Outros Agentes compatíveis com *Agent Skills*

Copia ou clona este diretório para a pasta de *skills* reconhecida pelo teu agente (ex.: `.agents/skills/tarifa-eletricidade-pt-omie` ou equivalente) mantendo `SKILL.md` na raiz da skill.

---

## Como Utilizar

> **Nota importante:** Os *scripts* incluídos na pasta `scripts/` tratam apenas da recolha e validação da série de preços do OMIE. Quem lê os ficheiros `.xlsx` da E-REDES, cruza tudo em UTC, aplica a fórmula tarifária + IVA e produz o comparativo final é o **agente de IA** guiado pela `SKILL.md`.

### A. Análise Completa via Agente de IA (Fluxo Recomendado)

1. Prepara uma pasta de trabalho limpa para a tua casa:
   ```text
   minha-casa-eletricidade/
   ├── Dados_<CPE>_..._jan.xlsx           # Consumos 15 min exportados do Balcão Digital E-REDES
   ├── ...
   └── Perfis_Perdas_E-REDES_<ANO>.xlsx   # Descarregado da E-REDES
   ```
   *(Privacidade: este repositório já inclui `.gitignore` para `.xlsx`, `.csv`, `.json` e pastas `omie_*/`; se trabalhares dentro de um clone do repo, os teus dados reais permanecem locais e nunca são incluídos em commits).*

2. Abre essa pasta no teu agente e pede explicitamente para usar a skill `tarifa-eletricidade-pt-omie` (opcionalmente indica os kWh de uma fatura real recente para validação cruzada):

   > *"Usa a skill `tarifa-eletricidade-pt-omie` para comparar a minha tarifa fixa atual (0,1420 €/kWh e 0,1192 €/dia s/ IVA, potência 5,75 kVA, escalão normal 200 kWh) com a tarifa indexada da EDP Comercial para os meus consumos de 2026 presentes nesta pasta. Descarrega os preços OMIE de 15 minutos desde o início do ano, aplica o IVA português de 6%/23% e simula também a Tarifa Fixa Bi-Horária (Diária e Semanal)."*

   *(Nota: se o ambiente do agente correr numa sandbox sem acesso à rede, autoriza o acesso à rede apenas para o passo de download dos ficheiros do OMIE).*

### B. Utilização Direta dos Scripts OMIE (Linha de Comandos)

Se quiseres apenas descarregar e validar os preços quarto-horários do OMIE Portugal de forma independente (período nativo de 15 minutos em vigor desde **outubro de 2025**):

1. **Descarregar preços quarto-horários do OMIE PT:**
   ```bash
   python3 scripts/download_omie_pt.py \
     --start 2026-01-01 \
     --end 2026-12-12 \
     --out-dir ./omie_2026
   ```
   *Opções adicionais:* `--workers 8` (threads paralelas) e `--skip-zip` (forçar download diário direto).

2. **Validar períodos e exportar JSON consolidado:**
   ```bash
   python3 scripts/parse_omie_pt.py \
     --omie-dir ./omie_2026 \
     --out-json ./omie_2026_parsed.json
   ```
   O script verifica o total de dias, deteta automaticamente os dias de mudança de hora (`92` e `100` períodos), conta preços negativos/zero e imprime um resumo mensal com média, mínimo e máximo (`€/MWh`). *(Para anos anteriores a outubro de 2025, os ficheiros OMIE têm `24` períodos horários por dia, devendo cada hora ser expandida para os respetivos 4 quartos de hora antes de cruzar com consumos de 15 min).*

---

## Nota / Aviso

Os valores de referência incluídos nos documentos (`K1=1,08`, `K2=0,0185 €/kWh`, `K3=0,1171 €/dia`, TAR ERSE 2026 para `5,75 kVA` e limiares de IVA da `Lei n.º 38/2024`) correspondem às condições vigentes de 2026. Confirma sempre as tarifas de acesso (ERSE), os períodos horários aplicáveis (especialmente em simulações a partir de 2027), a FIN atualizada do comercializador e a legislação fiscal em vigor para o período que estiveres a simular.
