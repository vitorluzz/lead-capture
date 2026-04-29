# PRD — Lead Scraper: Google Maps para Máquinas de Corte a Laser

**Versão:** 1.0  
**Data:** Abril de 2026  
**Status:** Pronto para desenvolvimento  
**Responsável:** A definir

---

## 1. Visão Geral

### 1.1 Problema
A prospecção de clientes para máquinas de corte a laser e máquinas industriais gráficas é feita hoje de forma 100% manual, pesquisa por pesquisa, o que limita o volume de leads capturados e consome tempo operacional que poderia ser investido em abordagem e fechamento.

### 1.2 Solução
Desenvolver um script Python automatizado que busca, extrai e organiza dados de empresas-alvo diretamente do Google Maps, gerando uma planilha estruturada e pronta para prospecção ativa — sem custo de ferramentas pagas.

### 1.3 Objetivo de negócio
Viabilizar o fechamento de **pelo menos 1 venda em 30 dias** através do aumento do volume e qualidade de leads prospectados, comprovando a eficácia da estratégia antes de qualquer investimento.

### 1.4 Métricas de sucesso
| Métrica | Meta |
|---|---|
| Leads extraídos por rodada de busca | ≥ 200 empresas |
| Campos preenchidos por lead | ≥ 4 de 6 |
| Tempo de execução por rodada | ≤ 30 minutos |
| Taxa de leads válidos (sem duplicatas/erros) | ≥ 85% |
| Custo de operação | R$ 0 |

---

## 2. Escopo

### 2.1 Dentro do escopo (v1.0)
- Busca automatizada no Google Maps por palavras-chave e localização
- Extração dos dados públicos de cada empresa encontrada
- Deduplicação automática de resultados
- Exportação em arquivo `.csv` e `.xlsx`
- Log de execução com status e erros
- Configuração via arquivo externo (sem alterar código)

### 2.2 Fora do escopo (versões futuras)
- Enriquecimento automático de e-mail (ex: Hunter.io API)
- Integração direta com CRM
- Interface gráfica (GUI)
- Deploy em servidor/nuvem
- Scraping de outros portais (GuiaIndustrial, Kompass etc.)
- Qualquer automação de abordagem ou envio de mensagens

---

## 3. Segmentos-Alvo

O script deve ser capaz de buscar empresas dos seguintes segmentos, pois são os principais compradores de máquinas de corte a laser e máquinas gráficas:

| Segmento | Palavras-chave sugeridas |
|---|---|
| Gráficas e impressão | `gráfica`, `impressão gráfica`, `gráfica digital`, `serigrafia` |
| Embalagens | `embalagem`, `fábrica de embalagem`, `caixas de papelão` |
| Sinalização e letreiros | `sinalização`, `comunicação visual`, `letreiro`, `placa` |
| Acrílico e plásticos | `acrilico`, `corte acrílico`, `plástico industrial` |
| Confecção e bordado | `confecção`, `bordado`, `uniforme`, `vestuário industrial` |
| Brindes e personalização | `brindes`, `personalização`, `gravação a laser` |
| Metalúrgicas | `metalúrgica`, `serralheria`, `corte de chapa` |

> **Nota:** As palavras-chave e segmentos devem ser configuráveis via arquivo de configuração externo, sem necessidade de alterar o código fonte.

---

## 4. Dados a Extrair

Para cada empresa encontrada, o script deve tentar capturar os seguintes campos:

| Campo | Obrigatoriedade | Descrição |
|---|---|---|
| `nome_empresa` | Obrigatório | Nome da empresa conforme Google Maps |
| `telefone` | Prioritário | Número de telefone ou WhatsApp |
| `endereco` | Prioritário | Endereço completo |
| `cidade` | Obrigatório | Cidade extraída do endereço |
| `estado` | Obrigatório | UF extraída do endereço |
| `site` | Desejável | URL do site oficial, se disponível |
| `avaliacao` | Desejável | Nota média (ex: 4.2) |
| `num_avaliacoes` | Desejável | Quantidade de avaliações |
| `categoria` | Desejável | Categoria do negócio definida pelo Maps |
| `palavra_chave_busca` | Obrigatório | Qual termo de busca gerou esse lead |
| `cidade_buscada` | Obrigatório | Qual cidade estava sendo pesquisada |
| `data_extracao` | Obrigatório | Data e hora da extração (timestamp) |

---

## 5. Requisitos Funcionais

### RF-01 — Configuração externa
O script deve ler todas as variáveis de busca de um arquivo `config.yaml` na raiz do projeto. O arquivo deve conter:
- Lista de palavras-chave
- Lista de cidades/regiões a pesquisar
- Número máximo de resultados por busca
- Caminho do arquivo de saída
- Delay entre requisições (em segundos)

**Exemplo de `config.yaml`:**
```yaml
palavras_chave:
  - "gráfica digital"
  - "serigrafia"
  - "embalagem"
  - "sinalização"
  - "corte acrílico"

cidades:
  - "São Paulo, SP"
  - "Campinas, SP"
  - "Santo André, SP"
  - "Guarulhos, SP"

max_resultados_por_busca: 60
delay_entre_requisicoes: 3
arquivo_saida: "leads_output"
```

---

### RF-02 — Motor de busca
- O script deve combinar cada palavra-chave com cada cidade da lista, gerando buscas no formato: `"{palavra_chave} em {cidade}"`
- Deve percorrer automaticamente todas as combinações configuradas
- Deve respeitar o delay configurado entre cada requisição para evitar bloqueio

---

### RF-03 — Extração de dados
- Para cada resultado da busca, o script deve acessar a listagem e extrair os campos descritos na seção 4
- Campos não disponíveis devem ser registrados como vazio (string vazia ou `null`), nunca gerar erro fatal
- O script não deve depender de campos opcionais para continuar funcionando

---

### RF-04 — Deduplicação
- Ao final de cada rodada, o script deve identificar e remover registros duplicados
- A deduplicação deve ser feita pela combinação de `nome_empresa` + `endereco`
- Registros duplicados devem ser descartados, mantendo sempre o primeiro encontrado
- O log deve informar quantos duplicados foram removidos

---

### RF-05 — Exportação
- O script deve exportar os dados em dois formatos simultâneos:
  - `.csv` com separador `;` e encoding `UTF-8-BOM` (compatível com Excel)
  - `.xlsx` com formatação básica (cabeçalho em negrito, colunas com largura ajustada)
- O nome do arquivo de saída deve incluir data e hora da geração: ex. `leads_output_2026-04-28_1430.csv`
- Se o arquivo já existir, o script deve **acrescentar** os novos dados (append), não sobrescrever

---

### RF-06 — Log de execução
- O script deve exibir no terminal e salvar em arquivo `execucao.log`:
  - Início e fim de cada busca
  - Quantidade de resultados encontrados por busca
  - Erros ocorridos (com descrição, sem interromper a execução)
  - Total de leads extraídos, duplicatas removidas e leads válidos ao final

**Exemplo de saída no terminal:**
```
[10:32:01] Iniciando busca: "gráfica digital em São Paulo, SP"
[10:32:04] → 58 resultados encontrados
[10:32:45] Iniciando busca: "gráfica digital em Campinas, SP"
[10:32:48] → 42 resultados encontrados
...
[10:47:22] ✔ Rodada concluída.
           Total extraído: 412 leads
           Duplicatas removidas: 37
           Leads válidos: 375
           Arquivo salvo: leads_output_2026-04-28_1047.csv
```

---

### RF-07 — Tratamento de erros
- O script não deve parar sua execução diante de erros em itens individuais
- Erros de timeout, elemento não encontrado ou bloqueio temporário devem ser registrados no log e a execução deve continuar com o próximo item
- Em caso de bloqueio detectado (CAPTCHA ou redirecionamento), o script deve pausar por 60 segundos e tentar novamente antes de pular o item

---

## 6. Requisitos Não Funcionais

| Requisito | Descrição |
|---|---|
| **Linguagem** | Python 3.10 ou superior |
| **Sistema operacional** | Windows 10/11, macOS e Linux |
| **Custo** | R$ 0 — apenas bibliotecas open source |
| **Instalação** | Via `pip install -r requirements.txt` |
| **Execução** | Via terminal: `python main.py` |
| **Manutenibilidade** | Código organizado em módulos separados por responsabilidade |
| **Performance** | Delay mínimo de 2–5 segundos entre requisições para evitar bloqueio |
| **Portabilidade** | Deve funcionar sem instalações adicionais além do Python e dos pacotes listados |

---

## 7. Stack Técnica

### 7.1 Bibliotecas principais

| Biblioteca | Versão recomendada | Função |
|---|---|---|
| `playwright` | ≥ 1.40 | Navegador headless para renderizar e interagir com o Google Maps |
| `pandas` | ≥ 2.0 | Manipulação, deduplicação e exportação dos dados |
| `openpyxl` | ≥ 3.1 | Geração do arquivo `.xlsx` |
| `pyyaml` | ≥ 6.0 | Leitura do arquivo de configuração `config.yaml` |
| `loguru` | ≥ 0.7 | Geração e formatação dos logs de execução |
| `tenacity` | ≥ 8.2 | Retry automático em caso de falha de extração |

### 7.2 Por que Playwright e não requests/BeautifulSoup?
O Google Maps é uma aplicação JavaScript — o conteúdo é renderizado dinamicamente e não está disponível no HTML inicial da página. Bibliotecas estáticas como `requests` + `BeautifulSoup` **não funcionam** para esse caso. O Playwright controla um navegador real (Chromium) em modo headless, capturando o conteúdo após renderização completa.

---

## 8. Arquitetura do Projeto

```
lead-scraper/
│
├── main.py                  # Ponto de entrada — orquestra a execução
├── config.yaml              # Configurações editáveis (palavras-chave, cidades etc.)
├── requirements.txt         # Dependências do projeto
│
├── scraper/
│   ├── __init__.py
│   ├── browser.py           # Inicialização e configuração do Playwright
│   ├── maps_search.py       # Lógica de busca e scroll no Google Maps
│   └── extractor.py         # Extração dos campos de cada resultado
│
├── processing/
│   ├── __init__.py
│   ├── deduplication.py     # Remoção de duplicatas
│   └── exporter.py          # Geração dos arquivos CSV e XLSX
│
├── utils/
│   ├── __init__.py
│   └── logger.py            # Configuração do Loguru
│
└── output/                  # Pasta criada automaticamente para os arquivos gerados
    ├── leads_output_YYYY-MM-DD_HHMM.csv
    ├── leads_output_YYYY-MM-DD_HHMM.xlsx
    └── execucao.log
```

---

## 9. Fluxo de Execução

```
Início
  │
  ▼
Lê config.yaml
  │
  ▼
Para cada combinação (palavra-chave × cidade):
  │
  ├── Abre o Google Maps no navegador headless
  ├── Digita o termo de busca
  ├── Aguarda carregamento dos resultados
  ├── Faz scroll até o fim da lista (ou atingir max_resultados)
  ├── Para cada item na lista:
  │     ├── Clica para abrir o painel de detalhes
  │     ├── Extrai os campos disponíveis
  │     ├── Adiciona à lista de resultados com metadados
  │     └── Fecha o painel
  └── Aguarda delay configurado antes da próxima busca
  │
  ▼
Remove duplicatas da lista consolidada
  │
  ▼
Exporta CSV e XLSX com timestamp no nome
  │
  ▼
Exibe e salva resumo no log
  │
  ▼
Fim
```

---

## 10. Instalação e Execução

### 10.1 Pré-requisitos
- Python 3.10 ou superior instalado
- pip atualizado
- Conexão com a internet

### 10.2 Passos de instalação
```bash
# 1. Clonar ou baixar o projeto
cd lead-scraper

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Instalar o navegador do Playwright
playwright install chromium

# 4. Editar o arquivo de configuração
# Abrir config.yaml e ajustar palavras-chave e cidades

# 5. Executar
python main.py
```

### 10.3 Resultado esperado
Ao final da execução, a pasta `output/` conterá:
- `leads_output_YYYY-MM-DD_HHMM.csv` — abrível diretamente no Excel
- `leads_output_YYYY-MM-DD_HHMM.xlsx` — com formatação básica aplicada
- `execucao.log` — histórico completo da rodada

---

## 11. Limitações Conhecidas e Mitigações

| Limitação | Impacto | Mitigação |
|---|---|---|
| Google Maps pode exibir CAPTCHA após muitas requisições | Script pausado | Delay configurável + pausa de 60s ao detectar CAPTCHA |
| Nem todos os resultados exibem telefone | Campo vazio | Campo não obrigatório; lead ainda é registrado |
| Resultados variam conforme localização do IP | Dados regionais imprecisos | Pesquisar pela cidade explicitamente no termo de busca |
| Máximo de ~120 resultados por busca no Maps | Volume limitado por query | Usar múltiplas palavras-chave para o mesmo segmento |
| Site pode mudar estrutura HTML sem aviso | Extração pode falhar | Seletores documentados para fácil atualização |

---

## 12. Entregáveis Esperados do Desenvolvimento

- [ ] Código fonte completo organizado conforme arquitetura da seção 8
- [ ] `requirements.txt` com versões fixadas
- [ ] `config.yaml` com exemplos pré-preenchidos para o nicho de máquinas gráficas
- [ ] `README.md` com instruções de instalação e uso
- [ ] Teste manual documentado com print das saídas (terminal + planilha gerada)
- [ ] Script funcionando em Windows 10/11 sem erros

---

## 13. Critério de Aceite

O script será considerado **aprovado** se:

1. Executar sem erros fatais em uma rodada com ao menos 5 combinações (palavra-chave × cidade)
2. Gerar arquivo `.csv` abrível corretamente no Excel com acentos preservados
3. Retornar ao menos 100 leads válidos em uma rodada padrão
4. Remover duplicatas automaticamente antes da exportação
5. Exibir log legível no terminal com início, progresso e resumo final

---

*Documento gerado para uso interno de prospecção comercial. Nenhuma automação de abordagem está contemplada neste escopo.*