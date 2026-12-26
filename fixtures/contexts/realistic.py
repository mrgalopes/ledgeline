"""Create an entirely invented year for the four overview demonstration contexts."""
from pathlib import Path

CONTEXTS = ["Gabriel", "Compartilhado", "PJ", "Terceiros"]


def generate(path: Path):
    lines = ["; SIMULATED DATA. Invented balances and transactions; no personal data.",
             "commodity 1.000,00 BRL", "commodity 1.000,00 USD",
             "P 2026-01-01 USD 5 BRL", "account Assets:Gabriel:Carteira", ""]

    def transaction(day, title, postings):
        lines.append(f"{day} {title}")
        lines.extend(f"    {account}  {value}" for account, value in postings)
        lines.append("")

    transaction("2026-01-01", "Saldos iniciais simulados - Gabriel", [
        ("Assets:Gabriel:Banco:Conta corrente", "12000 BRL"),
        ("Assets:Gabriel:Reserva de emergência", "30000 BRL"),
        ("Assets:Gabriel:Investimentos:CDB", "50000 BRL"),
        ("Assets:Gabriel:Conta internacional", "1500 USD @ 5 BRL"),
        ("Liabilities:Gabriel:Cartão de crédito", "-1800 BRL"),
        ("Equity:Gabriel:Saldos iniciais", "-97700 BRL"),
    ])
    transaction("2026-01-01", "Saldos iniciais simulados - Compartilhado", [
        ("Assets:Compartilhado:Conta da casa", "8000 BRL"),
        ("Assets:Compartilhado:Reserva da casa", "12000 BRL"),
        ("Liabilities:Compartilhado:Cartão da casa", "-1200 BRL"),
        ("Equity:Compartilhado:Saldos iniciais", "-18800 BRL"),
    ])
    transaction("2026-01-01", "Saldos iniciais simulados - PJ", [
        ("Assets:PJ:Banco:Conta empresarial", "40000 BRL"),
        ("Assets:PJ:Reserva para impostos", "15000 BRL"),
        ("Assets:PJ:Clientes a receber", "18000 BRL"),
        ("Liabilities:PJ:Cartão empresarial", "-3500 BRL"),
        ("Equity:PJ:Capital inicial", "-69500 BRL"),
    ])
    transaction("2026-01-01", "Recursos simulados de terceiros sob guarda", [
        ("Assets:Terceiros:Pai:Conta", "6500 BRL"),
        ("Assets:Terceiros:Mãe:Conta", "4500 BRL"),
        ("Liabilities:Terceiros:Pai:Recursos sob guarda", "-6500 BRL"),
        ("Liabilities:Terceiros:Mãe:Recursos sob guarda", "-4500 BRL"),
    ])
    for month in range(1, 13):
        day = f"2026-{month:02}-10"

        def move(title, debit, credit, amount):
            transaction(day, f"{title} - exemplo {month:02}/2026", [(debit, f"{amount} BRL"), (credit, f"-{amount} BRL")])

        bank = "Assets:Gabriel:Banco:Conta corrente"
        card = "Liabilities:Gabriel:Cartão de crédito"
        move("Salário", bank, "Income:Gabriel:Salário", 14500)
        move("Supermercado", "Expenses:Gabriel:Alimentação", bank, 1200)
        move("Plano de saúde", "Expenses:Gabriel:Saúde", bank, 650)
        move("Transporte", "Expenses:Gabriel:Transporte", card, 350)
        move("Lazer", "Expenses:Gabriel:Lazer", card, 450)
        move("Pagamento da fatura pessoal", card, bank, 800)
        move("Aplicação mensal", "Assets:Gabriel:Investimentos:CDB", bank, 1000)
        move("Transferência para a casa", "Assets:Compartilhado:Conta da casa", bank, 2500)
        shared = "Assets:Compartilhado:Conta da casa"
        shared_card = "Liabilities:Compartilhado:Cartão da casa"
        move("Contribuição para a casa", shared, "Income:Compartilhado:Contribuições", 2500)
        move("Aluguel", "Expenses:Compartilhado:Moradia:Aluguel", shared, 3200)
        move("Energia", "Expenses:Compartilhado:Moradia:Energia", shared, 240)
        move("Internet", "Expenses:Compartilhado:Moradia:Internet", shared, 120)
        move("Compras para a casa", "Expenses:Compartilhado:Compras", shared_card, 650)
        move("Pagamento da fatura da casa", shared_card, shared, 650)
        company = "Assets:PJ:Banco:Conta empresarial"
        company_card = "Liabilities:PJ:Cartão empresarial"
        move("Recebimento de consultoria", company, "Income:PJ:Consultoria", 28000)
        move("Pró-labore", "Expenses:PJ:Pró-labore", company, 9000)
        move("Impostos", "Expenses:PJ:Impostos", company, 2800)
        move("Software", "Expenses:PJ:Software e serviços", company_card, 1100)
        move("Escritório", "Expenses:PJ:Escritório", company, 800)
        move("Pagamento da fatura empresarial", company_card, company, 1100)
        move("Depósito sob guarda", "Assets:Terceiros:Pai:Conta", "Liabilities:Terceiros:Pai:Recursos sob guarda", 500)
        move("Devolução de recursos", "Liabilities:Terceiros:Mãe:Recursos sob guarda", "Assets:Terceiros:Mãe:Conta", 200)

    path.write_text("\n".join(lines), encoding="utf-8")
