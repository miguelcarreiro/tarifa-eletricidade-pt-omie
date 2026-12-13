# `tarifa-eletricidade-pt-omie` — Skill de Comparação Tarifária em Portugal (OMIE 15 min vs. Tarifa Fixa)

Skill reutilizável para agentes de IA (Antigravity / formato padrão *Agent Skills*) com documentação técnica e *scripts* Python autónomos para **comparar tarifas de eletricidade em Portugal à resolução quarto-horária (15 em 15 minutos)**: **Tarifa Indexada** (fórmula oficial da **EDP Comercial**, extensível a outros comercializadores indexados) vs. **Tarifa Fixa (Simples e Bi-Horária Diária / Semanal)**.

---

## O que faz esta Skill?

Ao ativar esta skill, o agente fica equipado para executar de ponta a ponta uma auditoria tarifária rigorosa com dados reais portugueses:

1. **Obtenção de preços grossistas OMIE Portugal (15 min):** Descarrega e valida os ficheiros diários `marginalpdbcpt_YYYYMMDD.1` diretamente do OMIE (`96` períodos normais, `92` na mudança para hora de verão e `100` na mudança para hora de inverno), com suporte a preços zero/negativos.
2. **Alinhamento temporal exato em UTC (sem erros de mudança de hora):** Converte corretamente os ficheiros OMIE (**CET/CEST = UTC+1/UTC+2**) e os consumos E-REDES (hora de fim em **WET/WEST = UTC/UTC+1**, incluindo os 4 intervalos repetidos na madrugada da mudança de hora de outubro).
3. **Leitura de ficheiros E-REDES sem dependências externas:** Lê os `.xlsx` de consumos (15 min) e o ficheiro oficial `Perfis_Perdas_E-REDES_<ANO>.xlsx` apenas com a biblioteca padrão do Python (tratando corretamente células `inlineStr` usadas pela E-REDES).
4. **Cálculo de perdas compostas e fórmula da EDP Comercial Indexada:**
   $$P_{\text{idx}, i} = \left(\frac{\text{POMIE}_i}{1000}\right) \times \text{FatorPerdas}_{\text{BT}, i} \times K_1 + K_2 + \text{TAR}_{\text{Energia}}$$
   utilizando o fator composto $(1+p_{\text{BT}})(1+p_{\text{MT}})(1+p_{\text{AT}})(1+p_{\text{AT/RNT}})$ e o termo de potência $\text{TAR}_{\text{Potência}} + K_3$.
5. **Simulação de Tarifa Fixa Simples e Bi-Horária (Diária e Semanal):** Compara a tarifa fixa do utilizador (com descontos percentuais e sensibilidade no termo de potência) e estima opções Bi-Horárias (Ciclo Diário `22h–08h` e Ciclo Semanal) através do *spread* oficial ERSE quando ainda não há cotação fechada.
6. **Fiscalidade portuguesa (`Lei n.º 38/2024`):** Aplica o IVA escalonado **mês a mês** — **6%** nos primeiros $200 \times (\text{dias\_do\_mês}/30)$ kWh (para potência contratada `≤ 6,90 kVA`) e **23%** no excedente e na potência `> 3,45 kVA`.
7. **Diagnóstico de cargas ("curva de pato" solar vs. madrugada):** Avalia o impacto de deslocar cargas flexíveis (ex.: termoacumuladores ou carregamento de veículos elétricos) entre a madrugada e o bloco solar (`10h–15h`).

---

## Estrutura do Repositório

```text
tarifa-eletricidade-pt-omie/
├── README.md                              # Documentação de instalação e utilização
├── SKILL.md                               # Instruções e fluxo principal da skill
├── references/
│   ├── omie_e_redes_formatos.md           # Endpoints OMIE, alinhamento UTC/DST e leitura XML E-REDES
│   └── formulas_tarifas_iva_pt.md         # Fórmula EDP Indexada, ciclos Bi-Horários, ERSE e IVA PT
└── scripts/
    ├── download_omie_pt.py                # CLI para descarregar ficheiros OMIE PT (stdlib Python)
    └── parse_omie_pt.py                   # CLI para validar e exportar preços OMIE para JSON
```

---

## Pré-requisitos e Dados a Reunir

* **Python 3.8+** (os *scripts* não necessitam de `pip install` — usam apenas a biblioteca padrão).
* **Consumos E-REDES (15 min):** Ficheiros `.xlsx` exportados do [Balcão Digital da E-REDES](https://balcaodigital.e-redes.pt/).
* **Perfis de Perdas E-REDES:** Descarregar o ficheiro `"Perfis de Perdas <ano>"` (`Perfis_Perdas_E-REDES_<ANO>.xlsx`) na [página oficial de Perfis de Consumo da E-REDES](https://www.e-redes.pt/pt-pt/clientes-e-parceiros/comercializadores/perfis-de-consumo).
* **Parâmetros tarifários:**
  * Preços da **Tarifa Fixa** (energia `€/kWh`, potência `€/dia` e eventuais descontos `%`).
  * Ficha de Informação Normalizada (**FIN**) da tarifa indexada (ex.: `K1`, `K2`, `K3` da EDP Comercial) e valores **TAR ERSE** do respetivo ano e potência contratada (`kVA`).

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

### A. Através do Agente de IA (Prompt sugerido)

Coloca os teus ficheiros `.xlsx` da E-REDES e o `Perfis_Perdas_E-REDES_<ANO>.xlsx` na pasta do projeto e pede ao agente algo como:

> *"Compara a minha tarifa fixa atual (0,1420 €/kWh e 0,1192 €/dia s/ IVA, potência 5,75 kVA) com a tarifa indexada da EDP Comercial para os meus consumos de 2026 presentes nesta pasta. Descarrega os preços OMIE de 15 minutos desde o início do ano, aplica o IVA português de 6%/23% e simula também a Tarifa Fixa Bi-Horária (Diária e Semanal)."*

*(Nota: se o ambiente do agente correr numa sandbox sem acesso à rede, autoriza o acesso à rede apenas para o passo de download dos ficheiros do OMIE).*

### B. Utilização Direta dos Scripts (Linha de Comandos)

Também podes correr os *scripts* de forma independente para obter e validar a série OMIE de Portugal:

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
   O script verifica o total de dias, deteta automaticamente os dias de mudança de hora (`92` e `100` períodos), conta preços negativos/zero e imprime um resumo mensal com média, mínimo e máximo (`€/MWh`).

---

## Nota / Aviso

Os valores de referência incluídos nos documentos (`K1=1,08`, `K2=0,0185 €/kWh`, `K3=0,1171 €/dia`, TAR ERSE 2026 para `5,75 kVA` e limiar de IVA da `Lei n.º 38/2024`) correspondem às condições vigentes de 2026. Confirma sempre as tarifas de acesso (ERSE), a FIN atualizada do comercializador e a legislação fiscal em vigor para o período que estiveres a simular.
