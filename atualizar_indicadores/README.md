# Atualizar Indicadores

Script em **Python** que atualiza a aba **Indicadores** da planilha `Investimento.xlsx` com dados de ETFs internacionais e FIIs.

| Ativo | Dado | Fonte | Coluna |
|---|---|---|---|
| ETF | Preço (US$) | Yahoo Finance | C |
| ETF | Dividend yield (12 meses) | Calculado com dados do Yahoo Finance | D |
| FII | Preço (R$) | Yahoo Finance | C |
| FII | Valor patrimonial por cota (R$) | Investidor10 | D |
| FII | Dividend yield (12 meses) | Calculado com dados do Yahoo Finance | E |

O dividend yield é a soma dos dividendos dos últimos 12 meses dividida pelo preço atual.

## Requisitos

- Python 3.10 ou superior
- Conexão com a internet

## Instalação

Crie e ative um ambiente virtual:

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install .
```

Para desenvolvimento (Black, Flake8 e isort):

```bash
pip install ".[dev]"
```

## Preparação da planilha

Na aba `Indicadores`, liste os tickers na **coluna B**. Cada bloco começa com o título `ETF` ou `FII` e termina na primeira célula vazia:

| Coluna B |
|---|
| ETF |
| AGG |
| BND |
| *(vazia)* |
| FII |
| MXRF11 |
| XPML11 |

Formate as colunas de dividend yield como porcentagem (D nos ETFs, E nos FIIs).

## Uso

Na pasta da planilha, execute:

```bash
python investimento.py
```

- Se um ativo falhar, os valores anteriores são mantidos e o ticker é listado ao final.
- Se a planilha estiver aberta, feche-a e pressione ENTER para salvar.

## Desenvolvimento

```bash
isort .
black .
flake8 --max-line-length=120 --extend-ignore=E203 --exclude=.venv,venv,build,dist
```

## Limitações

- O Yahoo Finance é acessado pela biblioteca `yfinance`, que não é uma API oficial.
- O valor patrimonial é extraído do HTML do Investidor10 e pode deixar de funcionar se a página mudar.
- Os valores podem diferir dos exibidos em outras fontes. Confira-os antes de tomar decisões de investimento.