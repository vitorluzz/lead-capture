# Lead Capture

Aplicativo desktop em Python para capturar leads públicos do Google Maps, deduplicar por nome + endereço e exportar `.csv` e `.xlsx`.

## Rodar em desenvolvimento

No Linux/WSL, instale o Tkinter do sistema antes da venv:

```bash
sudo apt update
sudo apt install -y python3-tk
```

Se você interrompeu o `pip install` no meio, rode os comandos de instalação novamente dentro da venv.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python main.py
```

No Windows, ative a venv com:

```bat
.venv\Scripts\activate
```

## Uso

1. Abra o aplicativo.
2. Ajuste palavras-chave, cidades, limite por busca e delay se necessário.
3. Clique em `Iniciar busca`.
4. Acompanhe o log e o progresso.
5. Clique em `Abrir planilha` ao concluir.

O arquivo `config.yaml` fica ao lado do programa e é atualizado quando a busca começa. Os resultados são salvos na pasta definida em `output_dir`, por padrão `output/`.

## Gerar o executável Windows

Em uma máquina Windows com Python instalado:

```bat
build_windows.bat
```

O executável final será gerado em:

```text
dist\LeadCapture.exe
```

O build usa `--onefile` e `--windowed`, então o usuário final abre o programa com duplo clique, sem terminal. O Chromium do Playwright é instalado com `PLAYWRIGHT_BROWSERS_PATH=0` para ser coletado pelo PyInstaller.

## Configuração

Exemplo:

```yaml
palavras_chave:
  - "gráfica digital"
  - "serigrafia"

cidades:
  - "São Paulo, SP"
  - "Campinas, SP"

max_resultados_por_busca: 60
delay_entre_requisicoes: 3
arquivo_saida: "leads_output"
output_dir: "output"
navegador_headless: true
pausa_captcha_segundos: 60
timeout_ms: 15000
```

## Saídas

Cada rodada gera arquivos com data e hora:

```text
output/leads_output_YYYY-MM-DD_HHMM.csv
output/leads_output_YYYY-MM-DD_HHMM.xlsx
output/execucao.log
```

O CSV usa separador `;` e encoding `UTF-8-BOM`, compatível com Excel.

## Observações

O Google Maps pode mudar a interface ou exibir CAPTCHA/bloqueio temporário. O aplicativo registra o evento, pausa e tenta continuar, mas a coleta depende da disponibilidade pública da página no momento da execução.
