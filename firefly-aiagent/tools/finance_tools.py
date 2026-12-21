"""
Finance Tools for LangChain & LangGraph.

Wraps FireflyClient methods into LangChain BaseTool instances using
the @tool decorator, providing comprehensive capabilities for:
- Accounts (listing, details, creation)
- Transactions (listing, search, creation, deletion)
- Budgets (listing, limit & progress checking, creation)
- Piggy Banks (savings goals inquiry, creation, contributions)
- Bills (recurring bill obligations & reminders)
- Categories (inquiry and creation)
- Spending Reports
"""

import logging
from typing import Optional
from langchain_core.tools import tool, BaseTool
from api.firefly_client import FireflyClient

logger = logging.getLogger(__name__)


def create_finance_tools(client: FireflyClient) -> list[BaseTool]:
    """Create and return all LangChain finance tools bound to a FireflyClient."""

    def _format_tx_list(txs: list[dict], header: str) -> str:
        lines = [header]
        for tx in txs:
            cat = f" [{tx['category_name']}]" if tx.get("category_name") else ""
            lines.append(
                f"- [{tx['id']}] {tx['date']} | {tx['description']} | "
                f"{tx.get('currency_symbol', '')}{tx['amount']} {tx['currency_code']} ({tx['type']}){cat}"
            )
        return "\n".join(lines)

    # ── 1. Accounts Tools ─────────────────────────────────────────

    @tool
    def list_accounts(account_type: str = "all") -> str:
        """List all financial accounts and their current balances.
        
        Args:
            account_type: Filter by account type ('asset', 'expense', 'revenue', 'liability', or 'all').
        """
        try:
            accounts = client.get_accounts(account_type)
            if not accounts:
                return "No accounts found."
            lines = [f"Found {len(accounts)} account(s):"]
            for acc in accounts:
                status = "✓" if acc.get("active") else "✗"
                lines.append(
                    f"- [{acc['id']}] {acc['name']} ({acc['type']}): "
                    f"{acc.get('currency_symbol', '')}{acc['current_balance']} {acc['currency_code']} [{status}]"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error retrieving accounts: {e}"

    @tool
    def get_account_details(account_id: int) -> str:
        """Get detailed information about a specific account by its numeric ID.
        
        Args:
            account_id: Numeric ID of the account.
        """
        try:
            acc = client.get_account(account_id)
            return (
                f"Account Details:\n"
                f"  ID: {acc['id']}\n"
                f"  Name: {acc['name']}\n"
                f"  Type: {acc['type']}\n"
                f"  Balance: {acc.get('currency_symbol', '')}{acc['current_balance']} {acc['currency_code']}\n"
                f"  Active: {'Yes' if acc.get('active') else 'No'}\n"
                f"  Notes: {acc.get('notes', 'N/A')}"
            )
        except Exception as e:
            return f"Error retrieving account {account_id}: {e}"

    @tool
    def create_account(
        name: str,
        account_type: str = "asset",
        currency_code: str = "IDR",
        opening_balance: float = 0.0,
    ) -> str:
        """Create a new financial account (e.g. Bank Account, Cash Wallet, or Credit Card).
        
        Args:
            name: Name of the account (e.g. 'Bank Mandiri', 'GoPay', 'Dompet Tunai').
            account_type: Type of account ('asset' for bank/cash, 'liability' for loan/credit card).
            currency_code: Currency code, default 'IDR'.
            opening_balance: Initial balance amount (default 0.0).
        """
        try:
            acc = client.create_account(
                name=name,
                account_type=account_type,
                currency_code=currency_code,
                opening_balance=opening_balance,
            )
            return f"✓ Account '{acc.get('name')}' (ID: {acc.get('id')}) created with balance {acc.get('current_balance')} {currency_code}."
        except Exception as e:
            return f"Error creating account: {e}"

    @tool
    def update_account(
        account_id: int,
        name: Optional[str] = None,
        active: Optional[bool] = None,
        notes: Optional[str] = None,
        currency_code: Optional[str] = None,
    ) -> str:
        """Update an existing financial account's name, active status, notes, or currency.

        Args:
            account_id: Numeric ID of the account to update.
            name: New account name (optional; keeps current name if omitted).
            active: Set True to activate or False to deactivate the account.
            notes: Updated notes for the account.
            currency_code: Updated currency code (e.g. 'IDR', 'USD').
        """
        try:
            acc = client.update_account(
                account_id=account_id,
                name=name,
                active=active,
                notes=notes,
                currency_code=currency_code,
            )
            return f"✓ Account [{acc.get('id')}] '{acc.get('name')}' updated (Active: {'Yes' if acc.get('active') else 'No'})."
        except Exception as e:
            return f"Error updating account {account_id}: {e}"

    @tool
    def delete_account(account_id: int) -> str:
        """Delete a financial account by its numeric ID.

        Args:
            account_id: Numeric ID of the account to delete.
        """
        try:
            client.delete_account(account_id)
            return f"✓ Account {account_id} deleted."
        except Exception as e:
            return f"Error deleting account {account_id}: {e}"

    @tool
    def list_account_transactions(
        account_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        type: Optional[str] = None,
        limit: int = 25,
    ) -> str:
        """List transactions for a specific account ID.

        Args:
            account_id: Numeric ID of the account.
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            type: Filter by type ('withdrawal', 'deposit', 'transfer', or 'all').
            limit: Maximum number of transactions to return (default: 25).
        """
        try:
            txs = client.get_account_transactions(
                account_id=account_id,
                start=start_date,
                end=end_date,
                type=type,
                limit=limit,
            )
            if not txs:
                return f"No transactions found for account {account_id}."
            lines = [f"Found {len(txs)} transaction(s) for account {account_id}:"]
            for tx in txs:
                cat = f" [{tx['category_name']}]" if tx.get("category_name") else ""
                lines.append(
                    f"- [{tx['id']}] {tx['date']} | {tx['description']} | "
                    f"{tx.get('currency_symbol', '')}{tx['amount']} {tx['currency_code']} ({tx['type']}){cat}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error listing transactions for account {account_id}: {e}"

    # ── 2. Transactions Tools ─────────────────────────────────────

    @tool
    def list_transactions(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        type: Optional[str] = None,
        limit: int = 25,
        account_id: Optional[int] = None,
        category_id: Optional[int] = None,
        tag: Optional[str] = None,
        bill_id: Optional[int] = None,
    ) -> str:
        """List financial transactions with optional date, type, account, category, tag, or bill filters.

        Args:
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            type: Filter by type ('withdrawal', 'deposit', or 'transfer').
            limit: Maximum number of transactions to return (default: 25).
            account_id: Optional numeric account ID filter.
            category_id: Optional numeric category ID filter.
            tag: Optional tag name (without '#') filter.
            bill_id: Optional numeric bill ID filter.
        """
        try:
            if account_id is not None:
                txs = client.get_account_transactions(account_id=account_id, start=start_date, end=end_date, type=type, limit=limit)
            elif category_id is not None:
                txs = client.get_category_transactions(category_id=category_id, start=start_date, end=end_date, type=type, limit=limit)
            elif tag is not None:
                txs = client.get_tag_transactions(tag=tag, start=start_date, end=end_date, type=type, limit=limit)
            elif bill_id is not None:
                txs = client.get_bill_transactions(bill_id=bill_id, start=start_date, end=end_date, limit=limit)
            else:
                txs = client.get_transactions(start=start_date, end=end_date, type=type, limit=limit)
            if not txs:
                return "No transactions found matching criteria."
            return _format_tx_list(txs, f"Found {len(txs)} transaction(s):")
        except Exception as e:
            return f"Error listing transactions: {e}"

    @tool
    def search_transactions(query: str) -> str:
        """Search transactions by exact keyword in description, category, or notes.
        
        Args:
            query: Keyword to search for.
        """
        try:
            txs = client.search_transactions(query)
            if not txs:
                return f"No transactions found matching '{query}'."
            lines = [f"Found {len(txs)} matching transaction(s):"]
            for tx in txs:
                lines.append(
                    f"- [{tx['id']}] {tx['date']} | {tx['description']} | "
                    f"{tx.get('currency_symbol', '')}{tx['amount']} [{tx['type']}]"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error searching transactions: {e}"

    @tool
    def create_transaction(
        description: str,
        amount: float,
        type: str = "withdrawal",
        source_name: Optional[str] = None,
        destination_name: Optional[str] = None,
        category_name: Optional[str] = None,
        budget_name: Optional[str] = None,
        date: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Create a new financial transaction in Firefly III.
        
        Args:
            description: Description of the expense or income (e.g. 'Coffee at Starbucks', 'Makan Siang').
            amount: Positive numeric amount (e.g. 45000.0).
            type: Transaction type: 'withdrawal' (expense), 'deposit' (income), or 'transfer'.
            source_name: Optional name of source account. If omitted for withdrawals, automatically resolves to primary asset account.
            destination_name: Optional name of destination account. If omitted for withdrawals, defaults to description.
            category_name: Optional category name.
            budget_name: Optional budget name.
            date: Transaction date in YYYY-MM-DD format (defaults to today).
            notes: Optional additional notes.
        """
        try:
            tx = client.create_transaction(
                description=description,
                amount=amount,
                type=type,
                source_name=source_name,
                destination_name=destination_name,
                category_name=category_name,
                budget_name=budget_name,
                date=date,
                notes=notes,
            )
            return (
                f"✓ Transaction created successfully!\n"
                f"  ID: {tx.get('id')}\n"
                f"  Description: {tx.get('description')}\n"
                f"  Amount: {tx.get('currency_symbol', '')}{tx.get('amount')} {tx.get('currency_code', '')}\n"
                f"  Type: {tx.get('type')}\n"
                f"  Date: {tx.get('date')}\n"
                f"  Category: {tx.get('category_name', 'N/A')}"
            )
        except Exception as e:
            return f"Error creating transaction: {e}"

    @tool
    def delete_transaction(transaction_id: int) -> str:
        """Delete an erroneous or cancelled transaction by its numeric ID.
        
        Args:
            transaction_id: ID of the transaction to delete.
        """
        try:
            client.delete_transaction(transaction_id)
            return f"✓ Transaction [{transaction_id}] has been deleted."
        except Exception as e:
            return f"Error deleting transaction {transaction_id}: {e}"

    @tool
    def get_transaction_details(transaction_id: int) -> str:
        """Get full details of a specific transaction by its numeric ID.

        Args:
            transaction_id: Numeric ID of the transaction.
        """
        try:
            tx = client.get_transaction(transaction_id)
            return (
                f"Transaction Details:\n"
                f"  ID: {tx.get('id')}\n"
                f"  Type: {tx.get('type')}\n"
                f"  Description: {tx.get('description')}\n"
                f"  Amount: {tx.get('currency_symbol', '')}{tx.get('amount')} {tx.get('currency_code', '')}\n"
                f"  Date: {tx.get('date')}\n"
                f"  From: {tx.get('source_name', 'N/A')} -> To: {tx.get('destination_name', 'N/A')}\n"
                f"  Category: {tx.get('category_name') or 'N/A'}\n"
                f"  Budget: {tx.get('budget_name') or 'N/A'}\n"
                f"  Notes: {tx.get('notes') or 'N/A'}"
            )
        except Exception as e:
            return f"Error retrieving transaction {transaction_id}: {e}"

    @tool
    def update_transaction(
        transaction_id: int,
        description: Optional[str] = None,
        amount: Optional[float] = None,
        date: Optional[str] = None,
        category_name: Optional[str] = None,
        budget_name: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Update an existing transaction's description, amount, date, category, budget, or notes.

        Args:
            transaction_id: Numeric ID of the transaction to update.
            description: New description.
            amount: New amount.
            date: New date in YYYY-MM-DD format.
            category_name: New category name.
            budget_name: New budget name.
            notes: Updated notes.
        """
        try:
            tx = client.update_transaction(
                transaction_id=transaction_id,
                description=description,
                amount=amount,
                date=date,
                category_name=category_name,
                budget_name=budget_name,
                notes=notes,
            )
            return (
                f"✓ Transaction [{tx.get('id')}] updated: {tx.get('description')} | "
                f"{tx.get('currency_symbol', '')}{tx.get('amount')} {tx.get('currency_code', '')} "
                f"[{tx.get('category_name') or 'No Category'}]"
            )
        except Exception as e:
            return f"Error updating transaction {transaction_id}: {e}"

    # ── 3. Categories Tools ───────────────────────────────────────

    @tool
    def list_categories() -> str:
        """List all available transaction categories in Firefly III."""
        try:
            cats = client.get_categories()
            if not cats:
                return "No categories found."
            lines = [f"Found {len(cats)} categories:"]
            for c in cats:
                notes = f" ({c['notes']})" if c.get("notes") else ""
                lines.append(f"- [{c['id']}] {c['name']}{notes}")
            return "\n".join(lines)
        except Exception as e:
            return f"Error listing categories: {e}"

    @tool
    def create_category(name: str, notes: Optional[str] = "") -> str:
        """Create a new category for grouping expenses or incomes.
        
        Args:
            name: Category name (e.g. 'Pendidikan', 'Investasi', 'Kesehatan').
            notes: Optional notes or description.
        """
        try:
            cat = client.create_category(name=name, notes=notes or "")
            return f"✓ Category '{cat.get('name')}' (ID: {cat.get('id')}) created."
        except Exception as e:
            return f"Error creating category: {e}"

    @tool
    def update_category(category_id: int, name: Optional[str] = None, notes: Optional[str] = None) -> str:
        """Update an existing category's name or notes.

        Args:
            category_id: Numeric ID of the category.
            name: New category name (keeps current name if omitted).
            notes: Updated notes.
        """
        try:
            cat = client.update_category(category_id=category_id, name=name, notes=notes)
            return f"✓ Category [{cat.get('id')}] updated to '{cat.get('name')}'."
        except Exception as e:
            return f"Error updating category {category_id}: {e}"

    @tool
    def delete_category(category_id: int) -> str:
        """Delete a category by its numeric ID.

        Args:
            category_id: Numeric ID of the category to delete.
        """
        try:
            client.delete_category(category_id)
            return f"✓ Category [{category_id}] deleted."
        except Exception as e:
            return f"Error deleting category {category_id}: {e}"

    @tool
    def list_category_transactions(
        category_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        type: Optional[str] = None,
        limit: int = 25,
    ) -> str:
        """List transactions for a specific category ID.

        Args:
            category_id: Numeric ID of the category.
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            type: Filter by type ('withdrawal', 'deposit', 'transfer', or 'all').
            limit: Maximum number of transactions to return (default: 25).
        """
        try:
            txs = client.get_category_transactions(
                category_id=category_id, start=start_date, end=end_date, type=type, limit=limit
            )
            if not txs:
                return f"No transactions found for category {category_id}."
            return _format_tx_list(txs, f"Found {len(txs)} transaction(s) for category {category_id}:")
        except Exception as e:
            return f"Error listing transactions for category {category_id}: {e}"

    # ── 4. Budgets & Limits Tools ─────────────────────────────────

    @tool
    def list_budgets() -> str:
        """List all financial budgets with their spending limits and periods."""
        try:
            budgets = client.get_budgets()
            if not budgets:
                return "No budgets found."
            lines = [f"Found {len(budgets)} budget(s):"]
            for b in budgets:
                status = "Active" if b.get("active") else "Inactive"
                lines.append(
                    f"- [{b['id']}] {b['name']} ({status}) "
                    f"Limit: Rp{b.get('auto_budget_amount', '0')}/{b.get('auto_budget_period', 'monthly')} "
                    f"| Spent so far: Rp{b.get('spent', '0')}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error listing budgets: {e}"

    @tool
    def check_budget_spending_and_limit(budget_name_or_id: str) -> str:
        """Check the detailed allocated limit, spent amount, and remaining balance for a specific budget.
        
        Args:
            budget_name_or_id: The name of the budget (e.g. 'Jajan Bulanan') or its numeric ID.
        """
        try:
            budgets = client.get_budgets()
            target_budget = None
            for b in budgets:
                if str(b["id"]) == budget_name_or_id or b["name"].lower() == budget_name_or_id.lower():
                    target_budget = b
                    break

            if not target_budget:
                return f"Budget '{budget_name_or_id}' not found. Available budgets: {', '.join(b['name'] for b in budgets)}"

            b_id = int(target_budget["id"])
            limits = client.get_budget_limits(b_id)

            if limits:
                lim = limits[0]
                allocated = float(lim.get("amount", 0))
                spent = float(lim.get("spent", 0))
                remaining = max(0.0, allocated - spent)
                pct = (spent / allocated * 100) if allocated > 0 else 0
                return (
                    f"Budget Report for '{target_budget['name']}':\n"
                    f"  Period: {lim.get('start', 'N/A')} to {lim.get('end', 'N/A')}\n"
                    f"  Allocated Limit: Rp{allocated:,.2f}\n"
                    f"  Total Spent: Rp{spent:,.2f} ({pct:.1f}%)\n"
                    f"  Remaining Balance: Rp{remaining:,.2f}\n"
                    f"  Status: {'⚠️ OVER BUDGET!' if spent > allocated else '✓ Within budget'}"
                )
            else:
                # Fallback to general budget attributes
                allocated = float(target_budget.get("auto_budget_amount", 0))
                spent = float(target_budget.get("spent", 0))
                remaining = max(0.0, allocated - spent)
                return (
                    f"Budget Report for '{target_budget['name']}':\n"
                    f"  Allocated Limit: Rp{allocated:,.2f} ({target_budget.get('auto_budget_period', 'monthly')})\n"
                    f"  Total Spent: Rp{spent:,.2f}\n"
                    f"  Remaining Balance: Rp{remaining:,.2f}"
                )
        except Exception as e:
            return f"Error checking budget limits: {e}"

    @tool
    def create_budget(
        name: str,
        limit_amount: float,
        period: str = "monthly",
    ) -> str:
        """Create a new financial budget with an auto-budget limit.
        
        Args:
            name: Name of the budget (e.g. 'Jajan Bulanan', 'Bensin', 'Olahraga').
            limit_amount: Maximum spending limit amount (e.g. 1500000.0).
            period: Budget period ('daily', 'weekly', 'monthly', 'yearly').
        """
        try:
            b = client.create_budget(name=name, auto_budget_amount=limit_amount, auto_budget_period=period)
            return f"✓ Budget '{b.get('name')}' created with limit Rp{limit_amount:,.2f} per {period}."
        except Exception as e:
            return f"Error creating budget: {e}"

    @tool
    def update_budget(
        budget_id: int,
        name: Optional[str] = None,
        active: Optional[bool] = None,
        limit_amount: Optional[float] = None,
        period: Optional[str] = None,
    ) -> str:
        """Update an existing budget's name, active status, or auto-budget limit.

        Args:
            budget_id: Numeric ID of the budget.
            name: New budget name (keeps current name if omitted).
            active: Set True to activate or False to deactivate.
            limit_amount: New auto-budget limit amount.
            period: New period ('daily', 'weekly', 'monthly', 'yearly').
        """
        try:
            b = client.update_budget(
                budget_id=budget_id,
                name=name,
                active=active,
                auto_budget_amount=limit_amount,
                auto_budget_period=period,
            )
            return f"✓ Budget [{b.get('id')}] '{b.get('name')}' updated."
        except Exception as e:
            return f"Error updating budget {budget_id}: {e}"

    @tool
    def delete_budget(budget_id: int) -> str:
        """Delete a budget by its numeric ID.

        Args:
            budget_id: Numeric ID of the budget to delete.
        """
        try:
            client.delete_budget(budget_id)
            return f"✓ Budget [{budget_id}] deleted."
        except Exception as e:
            return f"Error deleting budget {budget_id}: {e}"

    @tool
    def set_budget_limit(
        budget_id: int,
        start_date: str,
        end_date: str,
        amount: float,
        currency_code: str = "IDR",
    ) -> str:
        """Set a spending limit for a budget within a specific date range.

        Args:
            budget_id: Numeric ID of the budget.
            start_date: Period start date in YYYY-MM-DD format.
            end_date: Period end date in YYYY-MM-DD format.
            amount: Allocated spending limit amount.
            currency_code: Currency code, default 'IDR'.
        """
        try:
            lim = client.set_budget_limit(
                budget_id=budget_id,
                start=start_date,
                end=end_date,
                amount=amount,
                currency_code=currency_code,
            )
            return (
                f"✓ Limit set for budget {budget_id}: {lim.get('amount')} {lim.get('currency_code')} "
                f"({lim.get('start')} to {lim.get('end')})."
            )
        except Exception as e:
            return f"Error setting budget limit: {e}"

    # ── 5. Piggy Banks (Savings Goals / Celengan) Tools ───────────

    @tool
    def list_piggy_banks() -> str:
        """List all piggy banks (savings goals) showing target amounts, saved amounts, and progress percentages."""
        try:
            piggies = client.get_piggy_banks()
            if not piggies:
                return "No piggy banks (savings goals) found."
            lines = [f"Found {len(piggies)} savings goal(s):"]
            for p in piggies:
                lines.append(
                    f"- [{p['id']}] {p['name']}: Saved Rp{p.get('current_amount', '0')} of Rp{p.get('target_amount', '0')} "
                    f"({p.get('percentage', 0)}%) | Left: Rp{p.get('left_to_save', '0')}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error listing piggy banks: {e}"

    @tool
    def create_piggy_bank(
        name: str,
        target_amount: float,
        target_date: Optional[str] = None,
        account_name: Optional[str] = None,
    ) -> str:
        """Create a new piggy bank savings goal in Firefly III.
        
        Args:
            name: Goal title (e.g. 'Beli Laptop Baru', 'Dana Darurat 2026', 'Liburan Bali').
            target_amount: Total money needed (e.g. 15000000.0).
            target_date: Optional completion target date in YYYY-MM-DD format.
            account_name: Optional asset account where savings are allocated (e.g. 'BCA', 'Dompet Tunai'). If omitted, primary asset account is automatically used.
        """
        try:
            p = client.create_piggy_bank(
                name=name,
                target_amount=target_amount,
                account_name=account_name,
                target_date=target_date,
            )
            return f"✓ Target tabungan (piggy bank) '{p.get('name')}' berhasil dibuat dengan target Rp{target_amount:,.2f}."
        except Exception as e:
            return f"Error creating piggy bank: {e}"

    @tool
    def add_to_piggy_bank(
        piggy_bank_id: int,
        amount: float,
        source_account_name: Optional[str] = None,
    ) -> str:
        """Deposit or save money into a piggy bank (savings goal).
        
        Args:
            piggy_bank_id: The ID of the piggy bank.
            amount: Amount of money to add (e.g. 500000.0).
            source_account_name: Optional source account where money comes from (e.g. 'Rekening Utama BCA').
        """
        try:
            # First, check piggy bank
            piggies = client.get_piggy_banks()
            target_pb = next((p for p in piggies if str(p["id"]) == str(piggy_bank_id)), None)
            if not target_pb:
                return f"Piggy bank ID {piggy_bank_id} not found."

            current = float(target_pb.get("current_amount", 0))
            new_amount = current + amount
            res = client.update_piggy_bank_amount(piggy_bank_id, new_amount)

            # If source account provided, record a withdrawal/transfer transaction
            if source_account_name:
                client.create_transaction(
                    description=f"Tabungan Celengan: {target_pb['name']}",
                    amount=amount,
                    type="withdrawal",
                    source_name=source_account_name,
                    notes=f"Alokasi ke piggy bank {target_pb['name']}",
                    piggy_bank_id=piggy_bank_id,
                )

            return (
                f"✓ Successfully added Rp{amount:,.2f} to '{target_pb['name']}'!\n"
                f"  New Saved Amount: Rp{res.get('current_amount')}\n"
                f"  Progress: {res.get('percentage')}%\n"
                f"  Remaining: Rp{res.get('left_to_save')}"
            )
        except Exception as e:
            return f"Error adding to piggy bank: {e}"

    @tool
    def withdraw_from_piggy_bank(piggy_bank_id: int, amount: float) -> str:
        """Withdraw/reduce saved money from a piggy bank (savings goal).

        Args:
            piggy_bank_id: Numeric ID of the piggy bank.
            amount: Amount to withdraw (must be > 0).
        """
        try:
            if amount <= 0:
                return "Withdrawal amount must be greater than 0."
            pb = client.get_piggy_bank(piggy_bank_id)
            current = float(pb.get("current_amount", 0))
            if amount > current:
                return f"Insufficient balance in '{pb.get('name')}': saved Rp{current:,.2f}, requested Rp{amount:,.2f}."
            res = client.update_piggy_bank_amount(piggy_bank_id, current - amount)
            return (
                f"✓ Withdrew Rp{amount:,.2f} from '{res.get('name')}'. "
                f"New saved amount: Rp{res.get('current_amount')} ({res.get('percentage')}%)."
            )
        except Exception as e:
            return f"Error withdrawing from piggy bank {piggy_bank_id}: {e}"

    @tool
    def update_piggy_bank(
        piggy_bank_id: int,
        name: Optional[str] = None,
        target_amount: Optional[float] = None,
        target_date: Optional[str] = None,
    ) -> str:
        """Update a piggy bank's name, target amount, or target date.

        Args:
            piggy_bank_id: Numeric ID of the piggy bank.
            name: New goal name (keeps current name if omitted).
            target_amount: New target amount.
            target_date: New target date in YYYY-MM-DD format.
        """
        try:
            pb = client.update_piggy_bank(
                piggy_bank_id=piggy_bank_id,
                name=name,
                target_amount=target_amount,
                target_date=target_date,
            )
            return f"✓ Piggy bank [{pb.get('id')}] '{pb.get('name')}' updated (Target: Rp{pb.get('target_amount')})."
        except Exception as e:
            return f"Error updating piggy bank {piggy_bank_id}: {e}"

    @tool
    def delete_piggy_bank(piggy_bank_id: int) -> str:
        """Delete a piggy bank by its numeric ID.

        Args:
            piggy_bank_id: Numeric ID of the piggy bank to delete.
        """
        try:
            client.delete_piggy_bank(piggy_bank_id)
            return f"✓ Piggy bank [{piggy_bank_id}] deleted."
        except Exception as e:
            return f"Error deleting piggy bank {piggy_bank_id}: {e}"

    # ── 6. Bills Tools ────────────────────────────────────────────

    @tool
    def list_bills() -> str:
        """List all registered recurring bills (e.g. WiFi, Electricity, Subscriptions) and their payment schedule."""
        try:
            bills = client.get_bills()
            if not bills:
                return "No recurring bills found."
            lines = [f"Found {len(bills)} bill(s):"]
            for b in bills:
                status = "Active" if b.get("active") else "Inactive"
                lines.append(
                    f"- [{b['id']}] {b['name']} ({status}): Rp{b.get('amount_min', '0')} - Rp{b.get('amount_max', '0')} "
                    f"({b.get('repeat_freq', 'monthly')}) | Next: {b.get('next_expected_match', 'N/A')}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error listing bills: {e}"

    @tool
    def create_bill(
        name: str,
        amount_min: float,
        amount_max: Optional[float] = None,
        due_date: Optional[str] = None,
        repeat_frequency: str = "monthly",
    ) -> str:
        """Create a new recurring bill reminder (e.g. Indihome, Spotify, Kos/Sewa).
        
        Args:
            name: Bill title (e.g. 'WiFi Indihome Rumah', 'Listrik PLN').
            amount_min: Minimum expected amount (e.g. 350000.0).
            amount_max: Maximum expected amount. If omitted, defaults to amount_min.
            due_date: First expected due date (YYYY-MM-DD).
            repeat_frequency: Frequency ('weekly', 'monthly', 'quarterly', 'yearly').
        """
        try:
            actual_max = amount_max if amount_max is not None else amount_min
            b = client.create_bill(
                name=name,
                amount_min=amount_min,
                amount_max=actual_max,
                date=due_date,
                repeat_freq=repeat_frequency,
            )
            return f"✓ Bill '{b.get('name')}' created (Rp{amount_min:,.2f} - Rp{actual_max:,.2f}, {repeat_frequency})."
        except Exception as e:
            return f"Error creating bill: {e}"

    @tool
    def update_bill(
        bill_id: int,
        name: Optional[str] = None,
        amount_min: Optional[float] = None,
        amount_max: Optional[float] = None,
        due_date: Optional[str] = None,
        repeat_frequency: Optional[str] = None,
        active: Optional[bool] = None,
    ) -> str:
        """Update an existing recurring bill's name, amount range, due date, frequency, or active status.

        Args:
            bill_id: Numeric ID of the bill.
            name: New bill name.
            amount_min: New minimum amount.
            amount_max: New maximum amount.
            due_date: New due date in YYYY-MM-DD format.
            repeat_frequency: New frequency ('weekly', 'monthly', 'quarterly', 'yearly').
            active: Set True to activate or False to deactivate.
        """
        try:
            b = client.update_bill(
                bill_id=bill_id,
                name=name,
                amount_min=amount_min,
                amount_max=amount_max,
                date=due_date,
                repeat_freq=repeat_frequency,
                active=active,
            )
            return (
                f"✓ Bill [{b.get('id')}] '{b.get('name')}' updated: "
                f"Rp{b.get('amount_min')} - Rp{b.get('amount_max')} ({b.get('repeat_freq')})."
            )
        except Exception as e:
            return f"Error updating bill {bill_id}: {e}"

    @tool
    def delete_bill(bill_id: int) -> str:
        """Delete a recurring bill by its numeric ID.

        Args:
            bill_id: Numeric ID of the bill to delete.
        """
        try:
            client.delete_bill(bill_id)
            return f"✓ Bill [{bill_id}] deleted."
        except Exception as e:
            return f"Error deleting bill {bill_id}: {e}"

    @tool
    def list_bill_transactions(
        bill_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 25,
    ) -> str:
        """List transactions matched to a specific recurring bill ID.

        Args:
            bill_id: Numeric ID of the bill.
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            limit: Maximum number of transactions to return (default: 25).
        """
        try:
            txs = client.get_bill_transactions(bill_id=bill_id, start=start_date, end=end_date, limit=limit)
            if not txs:
                return f"No transactions found for bill {bill_id}."
            return _format_tx_list(txs, f"Found {len(txs)} transaction(s) for bill {bill_id}:")
        except Exception as e:
            return f"Error listing transactions for bill {bill_id}: {e}"

    # ── 7. Spending Reports & Summary Tools ────────────────────────

    @tool
    def get_spending_report(start_date: str, end_date: str) -> str:
        """Get an aggregate financial summary report (total spent, earned, net) for a date range.
        
        Args:
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
        """
        try:
            summary = client.get_summary(start_date, end_date)
            if not summary:
                return f"No financial summary data available for {start_date} to {end_date}."
            lines = [f"Financial Summary ({start_date} to {end_date}):"]
            for key, val in summary.items():
                if isinstance(val, dict):
                    label = val.get("label", key)
                    amount = val.get("value_parsed", val.get("monetary_value", "N/A"))
                    lines.append(f"- {label}: {amount}")
                else:
                    lines.append(f"- {key}: {val}")
            return "\n".join(lines)
        except Exception as e:
            return f"Error retrieving summary: {e}"

    # ── 8. User Profile Tool ──────────────────────────────────────
    @tool
    def get_user_profile() -> str:
        """Get the profile details of the currently authenticated / logged-in Firefly III user (email, role, ID)."""
        try:
            u = client.get_current_user()
            return (
                f"Currently Logged-in User Information:\n"
                f"  Email: {u.get('email', 'N/A')}\n"
                f"  Role: {u.get('role', 'N/A')}\n"
                f"  User ID: {u.get('id', 'N/A')}"
            )
        except Exception as e:
            return f"Error retrieving user profile: {e}"

    # ── 9. Transfers & Deposits Tools ────────────────────────────
    @tool
    def create_transfer(
        source_account: str,
        destination_account: str,
        amount: float,
        description: str,
        date: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Transfer money between two of your own asset accounts (e.g. from Bank BCA to Dompet Tunai or GoPay).

        Args:
            source_account: The account money is taken from (e.g. 'Rekening Utama BCA').
            destination_account: The account receiving the money (e.g. 'Dompet Tunai').
            amount: Positive numeric amount to transfer.
            description: Description/purpose of transfer (e.g. 'Tarik tunai ATM', 'Top up GoPay').
            date: Optional date in YYYY-MM-DD format (defaults to today).
            notes: Optional additional notes.
        """
        try:
            tx = client.create_transfer(
                source_name=source_account,
                destination_name=destination_account,
                amount=amount,
                description=description,
                date=date,
                notes=notes,
            )
            return (
                f"✓ Transfer of Rp{amount:,.2f} completed successfully!\n"
                f"  From: {source_account} -> To: {destination_account}\n"
                f"  Description: {tx.get('description', description)}\n"
                f"  ID: {tx.get('id')}"
            )
        except Exception as e:
            return f"Error executing transfer: {e}"

    @tool
    def create_deposit(
        amount: float,
        description: str,
        destination_account: Optional[str] = None,
        source_name: Optional[str] = None,
        category_name: Optional[str] = None,
        date: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Record income or deposit into an asset account (e.g. salary, freelance, gift, cashback).

        Args:
            amount: Positive numeric amount of income.
            description: Description of income (e.g. 'Gaji Bulanan Oktober', 'Hasil Proyek Web').
            destination_account: Optional asset account receiving the income (e.g. 'Rekening BCA'). If omitted, primary asset account is automatically used.
            source_name: Name of revenue source (e.g. 'PT Maju Bersama', 'Klien Freelance').
            category_name: Optional category (e.g. 'Gaji & Pemasukan').
            date: Optional date in YYYY-MM-DD format.
            notes: Optional notes.
        """
        try:
            tx = client.create_deposit(
                destination_name=destination_account,
                amount=amount,
                description=description,
                source_name=source_name,
                category_name=category_name,
                date=date,
                notes=notes,
            )
            target_acc = tx.get("destination_name") or destination_account or "Kas / Rekening Utama"
            return (
                f"✓ Deposit of Rp{amount:,.2f} recorded successfully!\n"
                f"  Account: {target_acc}\n"
                f"  Description: {tx.get('description')}\n"
                f"  Source: {tx.get('source_name', 'N/A')}\n"
                f"  ID: {tx.get('id')}"
            )
        except Exception as e:
            return f"Error recording deposit: {e}"

    # ── 10. Tags Tools ───────────────────────────────────────────
    @tool
    def list_tags() -> str:
        """List all transaction tags in Firefly III (used for labeling specific events, e.g. #liburan, #reimburse)."""
        try:
            tags = client.get_tags()
            if not tags:
                return "No tags found in Firefly III."
            lines = [f"Found {len(tags)} tag(s):"]
            for t in tags:
                desc = f" ({t['description']})" if t.get("description") else ""
                lines.append(f"- #{t['tag']}{desc}")
            return "\n".join(lines)
        except Exception as e:
            return f"Error retrieving tags: {e}"

    @tool
    def create_tag(tag: str, description: Optional[str] = "") -> str:
        """Create a new tag in Firefly III.

        Args:
            tag: Tag name without hash symbol (e.g. 'liburan-bali', 'reimburse-kantor').
            description: Optional explanation of the tag.
        """
        try:
            t = client.create_tag(tag=tag, description=description or "")
            return f"✓ Tag '#{t.get('tag')}' created successfully."
        except Exception as e:
            return f"Error creating tag: {e}"

    @tool
    def update_tag(tag: str, new_tag: Optional[str] = None, description: Optional[str] = None) -> str:
        """Update an existing tag's name or description.

        Args:
            tag: Current tag name (without '#') or numeric ID.
            new_tag: New tag name (optional).
            description: Updated description (optional).
        """
        try:
            t = client.update_tag(tag=tag, new_tag=new_tag, description=description)
            return f"✓ Tag '#{t.get('tag')}' updated."
        except Exception as e:
            return f"Error updating tag '{tag}': {e}"

    @tool
    def delete_tag(tag: str) -> str:
        """Delete a tag by name or numeric ID.

        Args:
            tag: Tag name (without '#') or numeric ID to delete.
        """
        try:
            client.delete_tag(tag)
            return f"✓ Tag '{tag}' deleted."
        except Exception as e:
            return f"Error deleting tag '{tag}': {e}"

    @tool
    def list_tag_transactions(
        tag: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        type: Optional[str] = None,
        limit: int = 25,
    ) -> str:
        """List transactions associated with a specific tag.

        Args:
            tag: Tag name (without '#') or numeric ID.
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            type: Filter by type ('withdrawal', 'deposit', 'transfer', or 'all').
            limit: Maximum number of transactions to return (default: 25).
        """
        try:
            txs = client.get_tag_transactions(
                tag=tag, start=start_date, end=end_date, type=type, limit=limit
            )
            if not txs:
                return f"No transactions found for tag '{tag}'."
            return _format_tx_list(txs, f"Found {len(txs)} transaction(s) for tag '#{tag}':")
        except Exception as e:
            return f"Error listing transactions for tag '{tag}': {e}"

    # ── 11. Recurrences & Rules Tools ────────────────────────────
    @tool
    def list_recurrences() -> str:
        """List all automatic recurring transaction schedules (e.g. auto monthly salary, recurring rent)."""
        try:
            recs = client.get_recurrences()
            if not recs:
                return "No recurring transaction schedules found."
            lines = [f"Found {len(recs)} recurrence schedule(s):"]
            for r in recs:
                status = "Active" if r.get("active") else "Inactive"
                lines.append(
                    f"- [{r['id']}] {r['title']} ({r.get('type')}, {r.get('repeat_freq')}) [{status}] | Next: {r.get('latest_date', 'N/A')}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Error retrieving recurrences: {e}"

    @tool
    def list_rules() -> str:
        """List all automated transaction rules and rule groups in Firefly III."""
        try:
            rules = client.get_rules()
            if not rules:
                return "No automation rules defined in Firefly III."
            lines = [f"Found {len(rules)} automation rule(s):"]
            for r in rules:
                status = "Active" if r.get("active") else "Inactive"
                lines.append(f"- [{r['id']}] {r['title']} [{status}] (Trigger: {r.get('trigger', 'transaction')})")
            return "\n".join(lines)
        except Exception as e:
            return f"Error retrieving rules: {e}"

    return [
        # Accounts
        list_accounts,
        create_account,
        # Transactions & Transfers
        list_transactions,
        get_transaction_details,
        search_transactions,
        create_transaction,
        update_transaction,
        delete_transaction,
        # Categories & Tags
        list_categories,
        create_category,
        list_tags,
        create_tag,
        # Budgets
        list_budgets,
        check_budget_spending_and_limit,
        create_budget,
        set_budget_limit,
        # Piggy Banks
        list_piggy_banks,
        create_piggy_bank,
        add_to_piggy_bank,
        withdraw_from_piggy_bank,
        # Bills
        list_bills,
        create_bill,
        # Reports
        get_spending_report,
    ]
