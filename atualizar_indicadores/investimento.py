"""Atualiza a planilha com indicadores de ETFs internacionais e FIIs."""

import re
import time

import openpyxl
import pandas as pd
import requests
import yfinance as yf
from bs4 import BeautifulSoup

ARQUIVO_EXCEL = "Investimento.xlsx"
ABA_EXCEL = "Indicadores"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def fmt_br(valor):
    """Formata o número com vírgula decimal."""
    return f"{valor:.2f}".replace(".", ",")


def calcular_dy_12m(ativo, preco):
    """Soma os dividendos dos últimos 12 meses e divide pelo preço."""
    dividendos = ativo.dividends
    if dividendos.empty:
        return 0.0
    limite = pd.Timestamp.now(tz=dividendos.index.tz) - pd.DateOffset(months=12)
    soma_12m = float(dividendos[dividendos.index >= limite].sum())
    return soma_12m / preco


def buscar_dados_etf(ticker):
    """Retorna preço e dividendo do ETF."""
    ativo = yf.Ticker(ticker)
    info = ativo.info
    preco = info.get("regularMarketPrice") or info.get("previousClose")
    if not preco or preco <= 0:
        raise ValueError("preço não encontrado no Yahoo")

    dy_decimal = calcular_dy_12m(ativo, float(preco))
    return round(float(preco), 2), round(dy_decimal, 4)


def buscar_dados_fii(ticker):
    """Retorna preço, valor patrimonial e dividendo do FII."""
    # 1. Preço e Dividendo (12M) via Yahoo Finance (.SA)
    ativo = yf.Ticker(f"{ticker}.SA")
    info = ativo.info
    preco = info.get("regularMarketPrice") or info.get("previousClose")
    if not preco or preco <= 0:
        raise ValueError("preço não encontrado no Yahoo")

    dy_decimal = calcular_dy_12m(ativo, float(preco))

    # 2. Valor Patrimonial (VP) via Investidor10
    url_fii = "/".join(["https://investidor10.com.br", "fiis", ticker.lower(), ""])
    resp = requests.get(url_fii, headers=HEADERS, timeout=15)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    texto = soup.get_text(" ", strip=True)
    m_vp = re.search(r"Valor\s+Patrimonial\s+por\s+Cota\s+R\$\s*([\d.,]+)", texto, re.IGNORECASE)
    if not m_vp:
        raise ValueError("VP não encontrado no HTML")

    vp = float(m_vp.group(1).replace(".", "").replace(",", "."))
    if vp <= 0:
        raise ValueError("VP inválido")

    time.sleep(0.5)
    return round(float(preco), 2), round(vp, 2), round(dy_decimal, 4)


def salvar_planilha(wb, caminho):
    """Salva a planilha, aguardando caso o arquivo esteja aberto."""
    while True:
        try:
            wb.save(caminho)
            print(f"\n\nPlanilha '{caminho}' salva.")
            break
        except PermissionError:
            input(f"\n[AVISO] Feche o arquivo '{caminho}' no Excel e pressione ENTER para salvar novamente...")


def ler_tickers(ws):
    """Separa as linhas de ETFs e FIIs pelos títulos da coluna B."""
    # Lê os tickers da Coluna B (coluna 2)
    etfs_linhas = []
    fiis_linhas = []
    secao_atual = None

    for row in range(1, ws.max_row + 1):
        val = ws.cell(row=row, column=2).value
        if not val:
            secao_atual = None
            continue
        texto = str(val).strip().upper()
        if texto == "ETF":
            secao_atual = "ETF"
        elif texto == "FII":
            secao_atual = "FII"
        elif secao_atual == "ETF":
            etfs_linhas.append((row, texto))
        elif secao_atual == "FII":
            fiis_linhas.append((row, texto))

    return etfs_linhas, fiis_linhas


def atualizar_etfs(ws, linhas):
    """Atualiza os ETFs e retorna os que falharam."""
    print("Atualizando ETFs...\n")
    print(f"{'ETF':<8} | {'Preço (US$)':>12} | {'Dividendo':>10}")
    print("-" * 36)
    falhas = []
    for row, ticker in linhas:
        try:
            preco, dy_dec = buscar_dados_etf(ticker)
        except Exception as e:
            print(f"{ticker:<8} | FALHOU: {e}")
            falhas.append(ticker)
            continue
        ws.cell(row=row, column=3, value=preco)
        ws.cell(row=row, column=4, value=dy_dec)
        print(f"{ticker:<8} | {fmt_br(preco):>12} | {fmt_br(dy_dec * 100) + '%':>10}")
    return falhas


def atualizar_fiis(ws, linhas):
    """Atualiza os FIIs e retorna os que falharam."""
    print("\n\nAtualizando FIIs...\n")
    print(f"{'FII':<8} | {'Preço (R$)':>12} | {'VP (R$)':>10} | {'Dividendo':>10}")
    print("-" * 49)
    falhas = []
    for row, ticker in linhas:
        try:
            preco, vp, dy_dec = buscar_dados_fii(ticker)
        except Exception as e:
            print(f"{ticker:<8} | FALHOU: {e}")
            falhas.append(ticker)
            continue
        ws.cell(row=row, column=3, value=preco)
        ws.cell(row=row, column=4, value=vp)
        ws.cell(row=row, column=5, value=dy_dec)
        print(f"{ticker:<8} | {fmt_br(preco):>12} | {fmt_br(vp):>10} | {fmt_br(dy_dec * 100) + '%':>10}")
    return falhas


def main():
    """Executa a atualização da planilha."""
    inicio = time.time()

    wb = None
    try:
        wb = openpyxl.load_workbook(ARQUIVO_EXCEL)
        if ABA_EXCEL not in wb.sheetnames:
            raise ValueError(f"Aba '{ABA_EXCEL}' não encontrada em '{ARQUIVO_EXCEL}'.")
        ws = wb[ABA_EXCEL]

        etfs_linhas, fiis_linhas = ler_tickers(ws)
        if not etfs_linhas and not fiis_linhas:
            raise RuntimeError("Nenhum ticker encontrado. Verifique se os títulos 'ETF' e 'FII' estão na coluna B.")

        falhas = atualizar_etfs(ws, etfs_linhas)
        falhas += atualizar_fiis(ws, fiis_linhas)

        salvar_planilha(wb, ARQUIVO_EXCEL)

        if falhas:
            print(f"Atenção, não foram atualizados: {', '.join(falhas)}")
        else:
            print("Todos os ativos foram atualizados com sucesso!")
    except Exception as e:
        print(f"\nErro inesperado: {e}")
    finally:
        if wb:
            wb.close()
        print(f"Tempo total: {time.time() - inicio:.2f} segundos")
        input("\nPressione ENTER para sair ...")


if __name__ == "__main__":
    main()
