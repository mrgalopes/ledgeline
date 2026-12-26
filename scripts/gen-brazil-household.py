#!/usr/bin/env python3
"""Generate a fictional Brazilian household fixture without reading financial files."""

from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


OUTPUT = Path(__file__).resolve().parents[1] / "fixtures/brazil-household/demo.journal"
REFERENCE_DATE = "2026-12-26"
ROOT_TYPES = {"Assets": "A", "Liabilities": "L", "Income": "R", "Expenses": "X", "Equity": "E"}


@dataclass(frozen=True)
class Posting:
    account: str
    quantity: Decimal
    commodity: str = "BRL"
    cost: Decimal | None = None
    assertion: Decimal | None = None


def money(value):
    return Decimal(str(value))


accounts = {}
transactions = []
cash_accounts = set()
closed_accounts = set()


def account(name, kind=None, tags=""):
    parts = name.split(":")
    for depth in range(1, len(parts) + 1):
        parent = ":".join(parts[:depth])
        accounts.setdefault(parent, f"type: {ROOT_TYPES[parts[0]]}")
    if kind is not None or tags:
        accounts[name] = f"type: {kind or ROOT_TYPES[parts[0]]}" + (f", {tags}" if tags else "")
    if kind == "C":
        cash_accounts.add(name)
    if "closed:" in tags:
        closed_accounts.add(name)
    return name


def posting(name, amount, commodity="BRL", cost=None, assertion=None):
    account(name)
    return Posting(name, money(amount), commodity, None if cost is None else money(cost),
                   None if assertion is None else money(assertion))


def transaction(date, description, *postings):
    transactions.append((date, len(transactions), description, postings))


def transfer(date, description, debit, credit, amount, commodity="BRL", assertion=None):
    transaction(date, description, posting(debit, amount, commodity, assertion=assertion),
                posting(credit, -money(amount), commodity))


personal = "Assets:Alex:Ativos Atuais:"
investments = "Assets:Alex:Investimentos:"
expenses = "Expenses:Alex:"
income = "Income:Alex:"
aurora = account(personal + "CC Aurora", "C")
horizonte = account(personal + "CC Horizonte", "C")
cedro = account(personal + "CC Cedro", "C")
wallet = account(personal + "Dinheiro na Carteira", "C")
usd = account(personal + "CC Travessia USD", "C")
eur = account(personal + "CC Travessia EUR", "C")
shared = account("Assets:Conjunto:Ativos Atuais:CC Violeta", "C")
company = account("Assets:Nimbo Software:Ativos Atuais:CC Horizonte Empresas", "C")
custody = account("Assets:Terceiros:Tia:Aurora:Cofrinho", "C", "bsgroup: Custódia de terceiros")
custody_due = account("Liabilities:Terceiros:Tia:Valores em Custódia", "L", "bsgroup: Custódia de terceiros")
opening = account("Equity:Saldos Iniciais")
cards = [account("Liabilities:Alex:Cartão de Crédito " + bank) for bank in ("Aurora", "Horizonte", "Cedro")]
shared_card = account("Liabilities:Conjunto:Cartão de Crédito Violeta")
benefits = {name: account(personal + "Mesa Benefícios:" + name, "C")
            for name in ("Alimentação + Refeição", "Livre", "Mobilidade", "Alimentação", "Refeição")}
fixed = [account(investments + name, "A", "bsterm: noncurrent, holdings: other") for name in (
    "Aurora:CDB - Liquidez Diária", "Aurora:Reserva - Liquidez Diária",
    "Horizonte:CDB - Liquidez Diária", "Cedro Investimentos:Renda Fixa:Título Pós-fixado 2028",
    "Cedro Investimentos:Renda Fixa:LCA Banco Orvalho 2029", "Cedro Investimentos:Previdência:Plano Horizonte Longo")]
settlement = account(investments + "Cedro Investimentos:Liquidações Pendentes")
receivables = [account("Assets:Alex:Recebíveis:" + name) for name in (
    "Estúdio Horizonte", "Tia:Tratamento Dental", "Tia:Reforma da Sala", "Tio:Viagem Serra Azul", "Lia")]
debts = [account("Liabilities:Alex:Dívidas:" + name) for name in ("Curso de Lia", "Viagem Costa Serena")]

for name, balance in [(aurora, 24000), (horizonte, 8000), (cedro, 6000), (wallet, 250),
                      (shared, 5000), (company, 18000)]:
    transfer("2025-01-01", "Saldos iniciais fictícios", name, opening, balance, assertion=balance)
for name, balance in [(usd, 1100), (eur, 650)]:
    transfer("2025-01-01", "Reserva internacional fictícia", name, opening, balance,
             "USD" if name == usd else "EUR", assertion=balance)
for index, name in enumerate(fixed):
    transfer("2025-01-01", "Carteira inicial de renda fixa e previdência", name, opening, 4000 + index * 1300)
for index, name in enumerate(receivables):
    transfer("2025-01-01", "Valores a receber no início da simulação", name, opening, 500 + index * 200)
for name in debts:
    transfer("2025-01-01", "Compromisso parcelado fictício", opening, name, 600)
transfer("2025-01-01", "Reserva de terceiros sob custódia", custody, custody_due, 12500)

legacy = []
for index, name in enumerate(("CC Vale Digital", "CC Boreal EUR", "CC Ponte Pagamentos")):
    old = account(personal + name, "C", "closed: 2025-06-30")
    currency = "EUR" if "EUR" in name else "BRL"
    legacy.append(old)
    transfer("2025-01-01", "Saldo de conta antiga fictícia", old, opening, 1200, currency)
    transfer("2025-03-10", "Despesa histórica de conta antiga", expenses + "Prazeres:Diversão:Passeios", old, 90, currency)
    transfer("2025-06-30", "Encerramento e transferência de conta antiga", eur if currency == "EUR" else aurora,
             old, 1110, currency)
    transaction("2025-06-30", "Conferência de conta encerrada", posting(old, 0, currency, assertion=0), posting(opening, 0, currency))
for bucket in ("Alimentação/Refeição", "Mobilidade", "Bônus"):
    old = account(personal + "Faísca Benefícios:" + bucket, "C", "closed: 2025-03-31")
    transfer("2025-01-01", "Saldo antigo de benefícios fictícios", old, opening, 180)
    transfer("2025-03-20", "Uso final do benefício antigo", expenses + "Gastos Fixos:Alimentação:Refeições Fora", old, 180)
    transaction("2025-03-31", "Conferência de benefício encerrado", posting(old, 0, assertion=0), posting(opening, 0))

securities = []
for index, ticker in enumerate(("NMBR3", "AURA3", "HORIZ3", "CEDR4", "VILA3", "POMA3", "TRIL3", "MESA3", "LUME3", "VENT3", "FARO3", "BRIS4", "SERR3", "NASC3", "ORVA3", "CLAR3")):
    securities.append((ticker, investments + "Cedro Investimentos:Ações:" + ticker, money(12 + index * 3), money(30 + index * 2), "stock"))
for index, ticker in enumerate(("PRAC11", "JARD11", "GALP11", "LAGO11", "TORR11")):
    securities.append((ticker, investments + "Cedro Investimentos:FIIs:" + ticker, money(70 + index * 9), money(12 + index * 2), "stock"))
securities.append(("BTC", investments + "Nebulosa Cripto:Bitcoin", money(320000), money("0.025"), "stocks"))
for ticker, name, price, quantity, kind in securities:
    account(name, "A", f"holdings: {kind}, name: {ticker} fictício")
    transaction("2025-01-02", "Carteira inicial fictícia | " + ticker,
                posting(name, quantity, ticker, price), posting(opening, -(quantity * price)))

spending = [
    ("Gastos Fixos:Casa:Aluguel", "Moradia Jardim do Sol", 1750, aurora),
    ("Gastos Fixos:Casa:Energia", "Energia residencial", 145, aurora),
    ("Gastos Fixos:Telefone", "Plano móvel Conecta", 55, aurora),
    ("Gastos Fixos:Mercado / Conveniência", "Mercado Pé de Fruta", 430, horizonte),
    ("Gastos Fixos:Transporte:Combustível", "Posto Estrada Clara", 180, cards[0]),
    ("Gastos Fixos:Transporte:Estacionamento", "Estacionamento do centro", 32, wallet),
    ("Gastos Fixos:Transporte:Transporte Público", "Recarga de transporte", 85, benefits["Mobilidade"]),
    ("Gastos Fixos:Transporte:Transporte Particular", "Corrida urbana", 48, cards[1]),
    ("Gastos Fixos:Seguro:Seguro de Vida", "Proteção familiar", 74, aurora),
    ("Gastos Fixos:Saúde e Beleza:Academia", "Academia Movimento", 115, cards[1]),
    ("Gastos Fixos:Saúde e Beleza:Farmácia", "Farmácia Jardim", 48, cards[0]),
    ("Gastos Fixos:Saúde e Beleza:Barbeiro / Cabeleireiro", "Salão Alameda", 65, horizonte),
    ("Gastos Fixos:Alimentação:Compras de Alimentos", "Feira da Praça", 400, benefits["Alimentação + Refeição"]),
    ("Gastos Fixos:Alimentação:Refeições Fora", "Restaurante Mesa da Vila", 180, benefits["Refeição"]),
    ("Gastos Fixos:Alimentação:Padaria", "Padaria Manhã Clara", 95, benefits["Alimentação"]),
    ("Gastos Fixos:Alimentação:Delivery Comida", "Jantar em casa", 85, benefits["Livre"]),
    ("Conhecimento:Livros", "Livraria Páginas", 55, cards[2]),
    ("Conhecimento:Cursos", "Curso Oficina Aberta", 95, cards[2]),
    ("Conforto:Aplicativos", "Nuvem de arquivos", 24, cards[2]),
    ("Conforto:Roupas", "Loja Tecidos da Vila", 80, cards[0]),
    ("Prazeres:Diversão:Assinaturas Streaming", "Tela Livre assinatura", 29, cards[1]),
    ("Prazeres:Diversão:Música / Cinema", "Cinema da Alameda", 48, cards[0]),
    ("Prazeres:Doações", "Associação Sementes", 35, aurora),
]

for month_index in range(24):
    year, month = 2025 + month_index // 12, month_index % 12 + 1
    date = lambda day: f"{year}-{month:02}-{day:02}"
    transfer(date(2), "Salário | Oficina Aurora", aurora, income + "Salário", 6800 + (400 if year == 2026 else 0))
    transfer(date(3), "Nota de serviços | Estúdio Girassol", company, "Income:Nimbo Software:Notas Emitidas", 9600 + month_index * 35)
    transfer(date(4), "Distribuição de resultados | Nimbo Software", aurora, company, 4300)
    transfer(date(4), "Reserva de despesas pessoais", horizonte, aurora, 1400)
    transfer(date(4), "Reserva do cartão e investimentos", cedro, aurora, 1800)
    transfer(date(4), "Saque para pequenas despesas", wallet, aurora, 80)
    for bucket, amount in (("Alimentação + Refeição", 600), ("Livre", 140), ("Mobilidade", 150), ("Alimentação", 180), ("Refeição", 260)):
        transfer(date(5), "Crédito de benefícios | Mesa", benefits[bucket], income + "Benefícios:" + bucket, amount)
    transfer(date(5), "Aporte pessoal ao orçamento conjunto", shared, aurora, 1600)
    transfer(date(5), "Contribuição de Lia ao orçamento conjunto", shared, "Income:Conjunto:Contribuição Lia", 1600)
    for offset, (category, description, base, source) in enumerate(spending):
        variation = (month_index * 7 + offset * 3) % 17 if "assinatura" not in description.lower() and "Aplicativos" not in category else 0
        transfer(date(6 + offset % 16), description, expenses + category, source, base + variation)
    transfer(date(8), "Mercado da casa | compras conjuntas", "Expenses:Conjunto:Mercado", shared_card, 1100 + month_index % 5 * 20)
    transfer(date(12), "Contas da casa compartilhada", "Expenses:Conjunto:Casa", shared, 850)
    transfer(date(16), "Passeio conjunto | Parque das Águas", "Expenses:Conjunto:Lazer", shared_card, 180)
    transfer(date(22), "Pagamento integral | Violeta", shared_card, shared, 1280 + month_index % 5 * 20)
    for card in cards:
        charges = sum(
            -p.quantity for d, _, _, ps in transactions if d.startswith(date(1)[:7]) for p in ps if p.account == card)
        transfer(date(25), "Pagamento integral | " + card.split(":")[-1], card, cedro if card == cards[2] else aurora, charges)
    transfer(date(10), "Honorários contábeis | Nimbo Software", "Expenses:Nimbo Software:Gastos Fixos:Contador", company, 420)
    transfer(date(20), "Tributos sobre serviços | Nimbo Software", "Expenses:Nimbo Software:Gastos Fixos:Impostos Simples Nacional", company, 630 + month_index * 2)
    transfer(date(20), "Taxa municipal | Nimbo Software", "Expenses:Nimbo Software:Gastos Fixos:Taxas Municipais", company, 75)
    transfer(date(24), "Aplicação na reserva diária", fixed[0], aurora, 500)
    transfer(date(24), "Aporte de previdência", fixed[-1], cedro, 250)
    for index, name in enumerate(fixed[:3]):
        transfer(date(26), "Rendimento de renda fixa", name, income + "Juros Recebidos:" + name.split(":")[3], 28 + index * 9 + month_index)
    for index, (ticker, name, price, quantity, kind) in enumerate(securities[:-1]):
        category = "Rendimentos FII" if ticker.endswith("11") else ("JSCP" if index % 3 == 0 else "Dividendos")
        transfer(date(18), f"{category} | {ticker}", cedro, income + category + ":" + ticker, 4 + index * 2 + month_index % 5)
    transfer(date(26), "Rendimento da reserva sob custódia", custody, custody_due, 65 + month_index)
    if month_index < 6:
        for debt in debts:
            transfer(date(15), "Parcela de compromisso antigo", debt, aurora, 100)
    if month_index < 5:
        for index, receivable in enumerate(receivables):
            transfer(date(14), "Recebimento de valor adiantado", aurora, receivable, 100 + index * 40)
    if month in (3, 9):
        transfer(date(13), "Manutenção preventiva", expenses + "Gastos Fixos:Transporte:Reparos e Manutenção", aurora, 380)
        transfer(date(17), "Consulta preventiva", expenses + "Gastos Fixos:Saúde e Beleza:Consultas / Exames / Sessões", horizonte, 240)
    if month == 7:
        transfer(date(12), "Hospedagem | viagem a Vila das Nuvens", expenses + "Prazeres:Diversão:Viagens", eur, 160, "EUR")
        transfer(date(14), "Oficina internacional de desenho", expenses + "Conhecimento:Certificação", usd, 95, "USD")
    if month == 11:
        transfer(date(11), "Equipamento para projetos pessoais", expenses + "Conforto:Computador / Eletrônicos", aurora, 1250)

transaction("2026-12-23", "Compra com liquidação em dois dias | NMBR3",
            posting(securities[0][1], 10, "NMBR3", 15), posting(settlement, -150))
transfer("2026-12-25", "Liquidação de compra | NMBR3", settlement, cedro, 150)
transfer("2026-12-26", "Reembolso de material compartilhado", aurora, income + "Reembolsos", 87)
for description, category, card, amount in (
    ("Restaurante Mesa da Vila | fim de semana", expenses + "Gastos Fixos:Alimentação:Refeições Fora", cards[0], 87),
    ("Cinema da Alameda | sessão da tarde", expenses + "Prazeres:Diversão:Música / Cinema", cards[1], 42),
    ("Livraria Páginas | leitura de férias", expenses + "Conhecimento:Livros", cards[2], 120),
    ("Mercado da casa | compras de fim de semana", "Expenses:Conjunto:Mercado", shared_card, 160),
):
    transfer("2026-12-26", description, category, card, amount)

for card, close, due in ((cards[0], 20, 28), (cards[1], 25, 5), (cards[2], 10, 18), (shared_card, 15, 22)):
    transaction("2026-11-01", f"Configuração fictícia do cartão\n    ; card-close: {close}, card-due: {due}",
                posting(card, 0), posting(opening, 0))
for number in range(1, 7):
    month_index = 11 + number - 1
    year, month = 2026 + month_index // 12, month_index % 12 + 1
    transfer(f"{year}-{month:02}-12", f"Notebook Oficina Digital | {number:02}/06",
             expenses + "Conforto:Computador / Eletrônicos", cards[0], 450)
for number in range(1, 5):
    month_index = 11 + number - 1
    year, month = 2026 + month_index // 12, month_index % 12 + 1
    transaction(f"{year}-{month:02}-18", f"Hospedagem Serra Azul com Lia | {number:02}/04",
                posting(expenses + "Prazeres:Diversão:Viagens", 180),
                posting(receivables[-1], 120), posting(cards[0], -300))
transfer("2026-12-19", "Consulta adiantada para Lia", receivables[-1], cards[0], 240)
transfer("2026-12-20", "Farmácia Jardim | no fechamento", expenses + "Gastos Fixos:Saúde e Beleza:Farmácia", cards[0], 63)
transfer("2026-12-21", "Loja Tecidos | após fechamento", expenses + "Conforto:Roupas", cards[0], 95)
transfer("2026-12-22", "Estorno parcial | Loja Tecidos", cards[0], expenses + "Conforto:Roupas", 25)
for number in range(1, 4):
    month_index = 11 + number - 1
    year, month = 2026 + month_index // 12, month_index % 12 + 1
    transfer(f"{year}-{month:02}-27", f"Bicicleta Trilhas | {number:02}/03", expenses + "Prazeres:Diversão:Passeios", cards[1], 280)

balances = defaultdict(Decimal)
for date, _, description, ps in sorted(transactions):
    transaction_totals = defaultdict(Decimal)
    for p in ps:
        balances[p.account, p.commodity] += p.quantity
        transaction_totals["BRL" if p.cost is not None else p.commodity] += p.quantity * (p.cost if p.cost is not None else 1)
        if p.account in cash_accounts and balances[p.account, p.commodity] < 0:
            raise ValueError(f"Negative cash in {date}: {p.account}")
        if p.account.startswith("Liabilities:") and balances[p.account, p.commodity] > 0:
            raise ValueError(f"Positive liability in {date}: {p.account}")
    if any(transaction_totals.values()):
        raise ValueError(f"Unbalanced transaction: {date} {description}")
for name in closed_accounts:
    if any(value for (acct, _), value in balances.items() if acct == name):
        raise ValueError(f"Closed account has a balance: {name}")
assert balances[custody, "BRL"] + balances[custody_due, "BRL"] == 0

lines = ["; FICTIONAL DEMO. Names, institutions, transactions and prices are invented.",
         "; Generated by scripts/gen-brazil-household.py. No private financial input.",
         f"; Reference date: {REFERENCE_DATE}. BRL is the reporting currency.", ""]
for name, metadata in sorted(accounts.items()):
    lines.append(f"account {name}  ; {metadata}")
lines += ["", "commodity 1,000.00 BRL", "commodity 1,000.00 USD", "commodity 1,000.00 EUR"]
for ticker, *_ in securities:
    lines.append(f'commodity 1.00000000 "{ticker}"')
lines.append("")
lines += ["P 2025-01-01 USD 5.10 BRL", "P 2025-01-01 EUR 5.65 BRL"]
for month_index in range(24):
    year, month = 2025 + month_index // 12, month_index % 12 + 1
    day = min(monthrange(year, month)[1], 26 if month_index == 23 else 31)
    date = f"{year}-{month:02}-{day:02}"
    lines += [f"P {date} USD {money('5.10') + money(month_index % 7) / 100} BRL",
              f"P {date} EUR {money('5.65') + money(month_index % 9) / 100} BRL"]
    for index, (ticker, name, price, quantity, kind) in enumerate(securities):
        value = (price * (1 + money(month_index) / 180 + money(index % 5) / 100)).quantize(money('0.01'))
        lines.append(f'P {date} "{ticker}" {value} BRL')
lines.append("")
for date, _, description, ps in sorted(transactions):
    lines.append(f"{date} * {description}")
    for p in ps:
        amount = f'{p.quantity:f} "{p.commodity}"'
        if p.cost is not None:
            amount += f" @ {p.cost:f} BRL"
        if p.assertion is not None:
            amount += f" = {p.assertion:f} {p.commodity}"
        lines.append(f"    {p.account}  {amount}")
    lines.append("")
lines += ["~ monthly", f"    {expenses}Gastos Fixos:Mercado / Conveniência  500 BRL",
          f"    {expenses}Gastos Fixos:Alimentação  1000 BRL",
          f"    {expenses}Prazeres  300 BRL", f"    {aurora}  -1800 BRL", ""]
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text("\n".join(lines), encoding="utf-8")
print(f"Generated {OUTPUT.relative_to(OUTPUT.parents[2])}")
