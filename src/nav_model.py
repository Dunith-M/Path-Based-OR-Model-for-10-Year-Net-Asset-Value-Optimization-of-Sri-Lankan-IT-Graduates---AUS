from typing import Any, Dict, List
import pandas as pd


def get_value(dataset: Dict[str, Any], path: str) -> Any:
    """
    Read a nested value from the dataset using dot notation.
    """

    current_value = dataset

    for key in path.split("."):
        current_value = current_value[key]

    return current_value


def calculate_nav_simulation(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    income_df: pd.DataFrame,
    expense_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Core NAV calculation engine.

    For each year:
    Cash Flow = Net Income - Total Expenses

    If cash flow is positive:
        Add to savings or investment

    If cash flow is negative:
        Add shortage to debt

    Assets:
        Cash savings
        Investment balance
        Superannuation balance
        Car value

    Liabilities:
        Negative cash debt

    NAV:
        Total Assets - Total Liabilities
    """

    savings_interest_rate = float(
        get_value(dataset, "investment_and_economy.savings_interest_rate.value")
    )

    investment_return_rate = float(
        scenario_config["adjustable_inputs"]["investment_return_rate"]
    )

    education_loan_interest_rate = float(
        get_value(dataset, "loans_and_debt.education_loan_interest_rate.value")
    )

    migration_loan_interest_rate = float(
        get_value(dataset, "loans_and_debt.migration_loan_interest_rate.value")
    )

    negative_cash_allowed = bool(
        get_value(dataset, "loans_and_debt.negative_cash_allowed")
    )

    investment_method = scenario_config["investment_settings"]["method"]

    # Use migration loan interest as the main debt rate.
    # It is slightly more realistic for shortage/debt caused by migration + living costs.
    debt_interest_rate = migration_loan_interest_rate

    cash_savings_balance = 0.0
    investment_balance = 0.0
    superannuation_balance = 0.0
    negative_cash_debt = 0.0

    records: List[Dict[str, Any]] = []

    for index in range(len(income_df)):
        income_row = income_df.iloc[index]
        expense_row = expense_df.iloc[index]

        year = int(income_row["Year"])

        net_income = float(income_row["Net Income"])
        yearly_superannuation = float(income_row["Superannuation"])
        total_expenses = float(expense_row["Total Expenses"])
        car_value = float(expense_row["Car Value"])

        # -----------------------------------------------------
        # Debt grows first at the start of each year.
        # -----------------------------------------------------

        if negative_cash_debt > 0:
            negative_cash_debt = negative_cash_debt * (1 + debt_interest_rate)

        # -----------------------------------------------------
        # Existing assets grow.
        # -----------------------------------------------------

        cash_savings_balance = cash_savings_balance * (1 + savings_interest_rate)
        investment_balance = investment_balance * (1 + investment_return_rate)

        # Superannuation is treated as accumulated retirement asset.
        # In this simple model, we add yearly superannuation directly.
        superannuation_balance += yearly_superannuation

        # -----------------------------------------------------
        # Yearly cash flow.
        # -----------------------------------------------------

        cash_flow = net_income - total_expenses

        positive_cash_flow = 0.0
        cash_shortage = 0.0

        if cash_flow >= 0:
            positive_cash_flow = cash_flow

            if investment_method == "invest_positive_cash_flow":
                investment_balance += positive_cash_flow
            else:
                cash_savings_balance += positive_cash_flow

        else:
            cash_shortage = abs(cash_flow)

            if negative_cash_allowed:
                cash_savings_balance -= cash_shortage
            else:
                negative_cash_debt += cash_shortage

        # -----------------------------------------------------
        # Assets, liabilities, NAV.
        # -----------------------------------------------------

        total_assets = (
            cash_savings_balance
            + investment_balance
            + superannuation_balance
            + car_value
        )

        total_liabilities = negative_cash_debt

        nav = total_assets - total_liabilities

        records.append(
            {
                "Year": year,
                "Net Income": round(net_income, 2),
                "Total Expenses": round(total_expenses, 2),
                "Cash Flow": round(cash_flow, 2),
                "Positive Cash Flow": round(positive_cash_flow, 2),
                "Cash Shortage": round(cash_shortage, 2),

                "Cash Savings Balance": round(cash_savings_balance, 2),
                "Investment Balance": round(investment_balance, 2),
                "Superannuation Balance": round(superannuation_balance, 2),
                "Car Value": round(car_value, 2),

                "Total Assets": round(total_assets, 2),
                "Negative Cash Debt": round(negative_cash_debt, 2),
                "Total Liabilities": round(total_liabilities, 2),
                "NAV": round(nav, 2),

                "Savings Interest Rate": round(savings_interest_rate, 4),
                "Investment Return Rate": round(investment_return_rate, 4),
                "Debt Interest Rate": round(debt_interest_rate, 4),
                "Education Loan Interest Rate": round(education_loan_interest_rate, 4),
                "Migration Loan Interest Rate": round(migration_loan_interest_rate, 4)
            }
        )

    nav_df = pd.DataFrame(records)
    return nav_df


def get_nav_summary(nav_df: pd.DataFrame) -> Dict[str, float]:
    """
    Create final NAV summary for dashboard metrics.
    """

    final_row = nav_df.iloc[-1]

    return {
        "year_10_nav": float(final_row["NAV"]),
        "year_10_total_assets": float(final_row["Total Assets"]),
        "year_10_total_liabilities": float(final_row["Total Liabilities"]),
        "year_10_cash_savings": float(final_row["Cash Savings Balance"]),
        "year_10_investment_balance": float(final_row["Investment Balance"]),
        "year_10_superannuation_balance": float(final_row["Superannuation Balance"]),
        "year_10_car_value": float(final_row["Car Value"]),
        "year_10_negative_cash_debt": float(final_row["Negative Cash Debt"]),
        "total_positive_cash_flow": float(nav_df["Positive Cash Flow"].sum()),
        "total_cash_shortage": float(nav_df["Cash Shortage"].sum())
    }


def create_final_simulation_table(
    income_df: pd.DataFrame,
    expense_df: pd.DataFrame,
    nav_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Create the final compact simulation table.

    Output:
    Year | Net Income | Expenses | Cash Flow | Assets | Liabilities | NAV
    """

    final_df = pd.DataFrame(
        {
            "Year": nav_df["Year"],
            "Gross Income": income_df["Gross Income"],
            "Net Income": nav_df["Net Income"],
            "Expenses": nav_df["Total Expenses"],
            "Cash Flow": nav_df["Cash Flow"],
            "Assets": nav_df["Total Assets"],
            "Liabilities": nav_df["Total Liabilities"],
            "NAV": nav_df["NAV"]
        }
    )

    return final_df