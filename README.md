# Analysis Certificate

Robô de análise automática de atestados médicos. O bot acessa o portal, percorre as solicitações de abono do mês, baixa o documento de cada colaborador, analisa com IA e registra o resultado no Smartsheet.

---

## Fluxo geral

```
Cria o WebDriver (limpa cache/perfis de execuções anteriores em .runtime/)
      ↓
Login no portal
      ↓
Navega para a aba de apontamentos e aplica filtro do mês
      ↓
Carrega a planilha database/Registros.xlsx (linhas pendentes)
      ↓
Para cada linha pendente:
    ├─ Pula se já existe registro no Smartsheet (mesmo nome + JornadaData)
    ├─ Para cada colaborador correspondente na grade do portal:
    │     ├─ Abre modal "Detalhar" → enriquece dados do colaborador
    │     ├─ Busca CPF na base Excel pelo nome + CR
    │     ├─ Se motivo do abono está fora de escopo → reprova e registra
    │     ├─ Se não há documento anexado → reprova e registra
    │     ├─ Baixa o documento (JPG ou PDF) para storage/
    │     ├─ Envia imagem para o GPT-6 Luna com contexto do colaborador
    │     ├─ Verifica autenticidade do QR Code do documento
    │     ├─ Valida o documento extraído contra os dados do colaborador
    │     ├─ Aprova no portal ou apenas registra a reprovação
    │     ├─ Registra o resultado no Smartsheet
    │     └─ Limpa storage/ antes do próximo colaborador
      ↓
Repete o ciclo a cada 60s (loop contínuo em main.py)
```

---

## Arquitetura

```
analysis_certificate/
│
├── main.py                          # Ponto de entrada — orquestra todo o fluxo
│
├── core/
│   └── settings.py                  # Configurações centralizadas (Pydantic BaseSettings + .env)
│
├── domain/
│   ├── colaborador.py               # Entidade Colaborador (dados do portal + Excel)
│   ├── document.py                  # Entidade Document (dados extraídos pelo LLM)
│   └── validator.py                 # Regras de negócio: aprovação/recusa do atestado
│
├── Infrastructure/
│   ├── openai/
│   │   └── openai_client.py         # Integração com GPT-6 Luna (visão + structured output)
│   ├── qrcode/
│   │   └── qr_checker.py            # Leitura e validação do QR Code do atestado
│   ├── selenium/
│   │   └── scraper.py               # Scraping do portal GPSSA (AtestadoScraper)
│   └── smartsheet/
│       └── smartsheet_client.py     # Integração com Smartsheet (registro de resultados)
│
├── utils/
│   ├── driver_factory.py            # Criação do WebDriver Edge — limpa .runtime/ antes de cada execução
│   ├── selenium_utils.py            # Utilitários genéricos de Selenium (login, células, modal)
│   ├── excel_utils.py               # Busca de CPF na base Excel por nome + CR
│   └── file_utils.py                # Limpeza do diretório storage/ após cada colaborador
│
├── storage/                         # Documentos baixados temporariamente (limpos após uso)
└── .runtime/                        # Perfis temporários do Edge (recriado e limpo a cada execução)
```

### Separação de responsabilidades

| Camada | O que faz | O que NÃO faz |
|---|---|---|
| `domain/` | Regras de negócio puras | Não conhece Selenium, OpenAI ou Smartsheet |
| `Infrastructure/` | Integração com serviços externos | Não contém regras de negócio |
| `utils/` | Operações técnicas reutilizáveis | Não orquestra fluxo de negócio |
| `core/` | Configuração centralizada | Não executa lógica |
| `main.py` | Orquestração do fluxo | Não implementa detalhes de nenhuma camada |

---

## Entidades de domínio

### `Colaborador`
Dados coletados em duas etapas:

| Campo | Origem |
|---|---|
| `nome`, `cr`, `motivo_abono`, `data_base`, `dias_abonados`, `observacao` | Grade do portal |
| `matricula`, `filial`, `horas_abono` | Modal "Detalhar" |
| `cpf`, `email` | Base Excel (busca por nome + CR com similaridade ≥ 90%) |

### `Document`
Dados extraídos pelo GPT-6 Luna da imagem do atestado:

| Campo | Descrição |
|---|---|
| `nome` | Nome identificado no documento (aproximado ao colaborador via prompt) |
| `cpf` | CPF identificado no documento |
| `titulo_documento` | Tipo do documento (ex: "Atestado Médico") |
| `data_base` | Data da consulta ou emissão — normalizada automaticamente para `DD/MM/YYYY` |
| `dias_abonados` | Dias de afastamento mencionados (aceita por extenso: "DOIS" → 2) |
| `recusa_previa` | `True` somente se explicitamente for comparecimento ou acompanhamento |
| `recusa_edicao_visual` | `True` somente com sinal visual concreto de edição, como fonte, destaque ou alinhamento que destoa em nome, CPF, data ou dias |
| `motivo_recusa_edicao_visual` | Campo afetado e sinal visual encontrado (registrado como motivo da reprovação) |

---

## Regras de validação (`Validator`)

A validação segue uma cascata com rejeição imediata em cada etapa:

```
0. recusa_edicao_visual = True
   → REPROVADO: motivo informado pela análise visual

1. recusa_previa = True OU CID = Z76.3 (consulta para emissão de atestado)
   → REPROVADO: "Documento de comparecimento ou acompanhamento não é aceito"

2. Verificação de identidade (CPF ou nome):
   ├─ CPF do documento ≥ 85% similar ao CPF do colaborador (Levenshtein)
   │   → identidade confirmada
   └─ Caso contrário, nome do documento ≥ 80% similar ao nome do colaborador (WRatio)
       ├─ → identidade confirmada
       └─ → REPROVADO: "Nome não confere (X%)"

3. Com identidade confirmada, verifica data e dias:
   ├─ data_base ausente no documento → REPROVADO
   ├─ dias_abonados ausente no documento → REPROVADO
   ├─ data_base diverge do colaborador → REPROVADO
   ├─ dias_abonados diverge do colaborador → REPROVADO
   └─ Tudo confere → APROVADO
```

**Algoritmos de similaridade:**
- CPF: `fuzz.ratio` — comparação direta, threshold 85%
- Nome: `fuzz.WRatio` — testa múltiplos algoritmos e retorna o melhor, tolerante a variações de OCR e abreviações, threshold 80%

---

## Integração OpenAI

- Modelo: `gpt-6-luna` (configurável via `OPENAI_MODEL`)
- Esforço de raciocínio: `medium` (configurável via `OPENAI_REASONING_EFFORT`; os tokens de raciocínio são cobrados como saída)
- Verificação de adulteração: consulta separada com `gpt-6.1-terra` e esforço `low` (configuráveis via `OPENAI_MODEL_EDICAO` e `OPENAI_REASONING_EFFORT_EDICAO`), pois o Luna não detectou de forma confiável a troca de fonte nos testes
- Método: `beta.chat.completions.parse` com **Structured Output** — a resposta é parseada diretamente no objeto `Document`
- A imagem é enviada como base64 com `detail: high`
- O prompt inclui o nome e CPF do colaborador como contexto, orientando o modelo a buscar no documento o valor mais próximo desses dados

---

## Smartsheet

Ao final de cada colaborador, uma linha é adicionada na planilha (`BASE_SHEET_ID`) com:

| Coluna | Valor |
|---|---|
| Nome colaborador | `colaborador.nome` |
| Resultado analise | `Aprovado` ou `Reprovado` |
| Motivo recusa | Motivo detalhado (vazio se aprovado) |
| Data base | `colaborador.data_base` |

---

## Configuração

Todas as variáveis ficam em `.env` e são carregadas via `Settings` (`core/settings.py`), com `python-dotenv`:

```env
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-6-luna
OPENAI_REASONING_EFFORT=medium
OPENAI_MODEL_EDICAO=gpt-6.1-terra
OPENAI_REASONING_EFFORT_EDICAO=low
USERNAME_PORTAL=...
PASSWORD_PORTAL=...
PORTAL_URL=...
APONTAMENTO_URL=...
CAMPO_BUSCA=...
NOME_FUNCIONARIO=...
SMARTSHEET_TOKEN=...
BASE_SHEET_ID=...
EDGE_DRIVER_PATH=          # vazio = Selenium Manager automático
CAMINHO_EXCEL=...
FORCE_HEADLESS=false       # true = sem janela | false ou vazio = navegador visível
HEADLESS_WINDOW_WIDTH=1920
HEADLESS_WINDOW_HEIGHT=1080
MASK_TIMEOUT=30
SHORT_WAIT_TIMEOUT=5
POST_ACTION_SLEEP=2
GRID_RELOAD_WAIT=5
```

---

## Cache do WebDriver

A cada chamada de `DriverFactory.get_driver()`, o diretório `.runtime/` (perfis temporários do Edge) é completamente removido antes de criar um novo perfil isolado. Isso evita acúmulo de pastas de perfil e garante que cada execução comece com cache, cookies e sessão limpos — importante para rodar via Task Scheduler sem deixar lixo em disco entre execuções.

---

## Execução

```bash
uv run python main.py
```

O `main.py` roda em loop contínuo: executa o fluxo completo, aguarda 60s e repete. Qualquer exceção é capturada por execução para não interromper o ciclo seguinte.
