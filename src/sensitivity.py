import copy
from typing import Any, Dict, List

import pandas as pd

from src.scenario_builder import (
    build_scenario_config,
    MIGRATION_PATH_OPTIONS,
    LIFE_SCENARIO_OPTIONS
)

from src.income_model import calculate_yearly_income
from src.expense_model import calculate_yearly_expenses
from src.nav_model import calculate_nav_simulation, get_nav_summary


SENSITIVITY_LEVELS = [-0.20, -0.10, 0.00, 0.10, 0.20]


def get_value(dataset: Dict[str, Any], path: str) -> Any:
    current_value = dataset

    for key in path.split("."):
        current_value = current_value[key]

    return current_value


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def run_single_nav_simulation(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any]
) -> Dict[str, Any]:
    income_df = calculate_yearly_income(
        dataset=dataset,
        scenario_config=scenario_config
    )

    expense_df = calculate_yearly_expenses(
        dataset=dataset,
        scenario_config=scenario_config
    )

    nav_df = calculate_nav_simulation(
        dataset=dataset,
        scenario_config=scenario_config,
        income_df=income_df,
        expense_df=expense_df
    )

    nav_summary = get_nav_summary(nav_df)

    return {
        "income_df": income_df,
        "expense_df": expense_df,
        "nav_df": nav_df,
        "nav_summary": nav_summary
    }


def apply_sensitivity_change(
    base_scenario_config: Dict[str, Any],
    variable_name: str,
    change: float
) -> Dict[str, Any]:
    """
    Apply one sensitivity change to one variable only.

    change examples:
    -0.20, -0.10, 0.00, 0.10, 0.20
    """

    scenario_config = copy.deepcopy(base_scenario_config)

    adjustable_inputs = scenario_config["adjustable_inputs"]

    if variable_name == "Salary growth":
        base_value = adjustable_inputs["salary_growth_rate"]
        adjusted_value = base_value * (1 + change)
        adjustable_inputs["salary_growth_rate"] = clamp(adjusted_value, 0.0, 1.0)

    elif variable_name == "Rent":
        base_value = adjustable_inputs["rent_multiplier"]
        adjusted_value = base_value * (1 + change)
        adjustable_inputs["rent_multiplier"] = clamp(adjusted_value, 0.0, 10.0)

    elif variable_name == "Tuition":
        base_value = adjustable_inputs["tuition_multiplier"]
        adjusted_value = base_value * (1 + change)
        adjustable_inputs["tuition_multiplier"] = clamp(adjusted_value, 0.0, 10.0)

    elif variable_name == "Childcare":
        base_value = adjustable_inputs["childcare_multiplier"]
        adjusted_value = base_value * (1 + change)
        adjustable_inputs["childcare_multiplier"] = clamp(adjusted_value, 0.0, 10.0)

    elif variable_name == "Investment return":
        base_value = adjustable_inputs["investment_return_rate"]
        adjusted_value = base_value * (1 + change)
        adjustable_inputs["investment_return_rate"] = clamp(adjusted_value, 0.0, 1.0)

    elif variable_name == "Spouse income percentage":
        base_value = scenario_config["spouse_income_settings"]["income_percentage"]
        adjusted_value = base_value * (1 + change)
        scenario_config["spouse_income_settings"]["income_percentage"] = clamp(
            adjusted_value,
            0.0,
            1.0
        )

    elif variable_name == "Exchange rate":
        # Exchange rate does not affect AUD NAV.
        # It is handled separately in LKR conversion.
        pass

    else:
        raise ValueError(f"Unknown sensitivity variable: {variable_name}")

    return scenario_config


def build_sensitivity_analysis(
    dataset: Dict[str, Any],
    base_scenario_config: Dict[str, Any]
) -> Dict[str, pd.DataFrame]:
    """
    Run sensitivity analysis for:
    - Salary growth
    - Rent
    - Tuition
    - Childcare
    - Investment return
    - Exchange rate
    - Spouse income percentage

    Output:
    - sensitivity_df
    - tornado_df
    """

    sensitivity_variables = [
        "Salary growth",
        "Rent",
        "Tuition",
        "Childcare",
        "Investment return",
        "Exchange rate",
        "Spouse income percentage"
    ]

    base_exchange_rate = float(
        get_value(dataset, "investment_and_economy.aud_to_lkr_exchange_rate.value")
    )

    base_result = run_single_nav_simulation(
        dataset=dataset,
        scenario_config=base_scenario_config
    )

    base_nav_aud = float(base_result["nav_summary"]["year_10_nav"])
    base_nav_lkr = base_nav_aud * base_exchange_rate

    records: List[Dict[str, Any]] = []

    for variable_name in sensitivity_variables:
        for change in SENSITIVITY_LEVELS:

            temp_exchange_rate = base_exchange_rate

            if variable_name == "Exchange rate":
                temp_exchange_rate = base_exchange_rate * (1 + change)
                temp_scenario_config = copy.deepcopy(base_scenario_config)
            else:
                temp_scenario_config = apply_sensitivity_change(
                    base_scenario_config=base_scenario_config,
                    variable_name=variable_name,
                    change=change
                )

            temp_result = run_single_nav_simulation(
                dataset=dataset,
                scenario_config=temp_scenario_config
            )

            temp_nav_aud = float(temp_result["nav_summary"]["year_10_nav"])
            temp_nav_lkr = temp_nav_aud * temp_exchange_rate

            delta_nav_aud = temp_nav_aud - base_nav_aud
            delta_nav_lkr = temp_nav_lkr - base_nav_lkr

            if base_nav_aud != 0:
                delta_percent_aud = delta_nav_aud / abs(base_nav_aud)
            else:
                delta_percent_aud = 0.0

            if base_nav_lkr != 0:
                delta_percent_lkr = delta_nav_lkr / abs(base_nav_lkr)
            else:
                delta_percent_lkr = 0.0

            records.append(
                {
                    "Variable": variable_name,
                    "Change": change,
                    "Change Label": "Base" if change == 0 else f"{change * 100:+.0f}%",
                    "Year-10 NAV AUD": round(temp_nav_aud, 2),
                    "Year-10 NAV LKR": round(temp_nav_lkr, 2),
                    "Base NAV AUD": round(base_nav_aud, 2),
                    "Base NAV LKR": round(base_nav_lkr, 2),
                    "Delta NAV AUD": round(delta_nav_aud, 2),
                    "Delta NAV LKR": round(delta_nav_lkr, 2),
                    "Delta % AUD": round(delta_percent_aud, 4),
                    "Delta % LKR": round(delta_percent_lkr, 4)
                }
            )

    sensitivity_df = pd.DataFrame(records)

    tornado_records = []

    for variable_name in sensitivity_variables:
        variable_rows = sensitivity_df[sensitivity_df["Variable"] == variable_name]

        max_impact_aud = float(variable_rows["Delta NAV AUD"].abs().max())
        max_impact_lkr = float(variable_rows["Delta NAV LKR"].abs().max())
        max_impact_percent = float(variable_rows["Delta % LKR"].abs().max())

        tornado_records.append(
            {
                "Variable": variable_name,
                "Max Impact AUD": round(max_impact_aud, 2),
                "Max Impact LKR": round(max_impact_lkr, 2),
                "Max Impact %": round(max_impact_percent, 4)
            }
        )

    tornado_df = pd.DataFrame(tornado_records)
    tornado_df = tornado_df.sort_values(
        by="Max Impact %",
        ascending=True
    ).reset_index(drop=True)

    return {
        "sensitivity_df": sensitivity_df,
        "tornado_df": tornado_df
    }


def build_final_testing_results(
    dataset: Dict[str, Any],
    car_option_label: str,
    investment_option_label: str,
    spouse_income_case_label: str,
    salary_growth_rate: float,
    inflation_rate: float,
    investment_return_rate: float,
    rent_multiplier: float,
    tuition_multiplier: float,
    childcare_multiplier: float
) -> pd.DataFrame:
    """
    Run the final four testing cases required in Step 8.

    Test cases:
    1. Student visa + Single + No car
    2. Student visa + Married one child + Car
    3. Working visa + Single + Invest
    4. Working visa + Married two children + No car
    """

    test_cases = [
        {
            "Test Case": "Student visa + Single + No car",
            "Migration Path": "Student visa path",
            "Life Scenario": "Single",
            "Car Option": "No car",
            "Investment Option": investment_option_label
        },
        {
            "Test Case": "Student visa + Married one child + Car",
            "Migration Path": "Student visa path",
            "Life Scenario": "Married one child",
            "Car Option": "Buy car",
            "Investment Option": investment_option_label
        },
        {
            "Test Case": "Working visa + Single + Invest",
            "Migration Path": "Working visa path",
            "Life Scenario": "Single",
            "Car Option": "No car",
            "Investment Option": "Invest positive cash flow"
        },
        {
            "Test Case": "Working visa + Married two children + No car",
            "Migration Path": "Working visa path",
            "Life Scenario": "Married two children",
            "Car Option": "No car",
            "Investment Option": investment_option_label
        }
    ]

    records: List[Dict[str, Any]] = []

    for test_case in test_cases:
        scenario_config = build_scenario_config(
            dataset=dataset,
            migration_path_label=test_case["Migration Path"],
            life_scenario_label=test_case["Life Scenario"],
            car_option_label=test_case["Car Option"],
            investment_option_label=test_case["Investment Option"],
            spouse_income_case_label=spouse_income_case_label,
            salary_growth_rate=salary_growth_rate,
            inflation_rate=inflation_rate,
            investment_return_rate=investment_return_rate,
            rent_multiplier=rent_multiplier,
            tuition_multiplier=tuition_multiplier,
            childcare_multiplier=childcare_multiplier
        )

        result = run_single_nav_simulation(
            dataset=dataset,
            scenario_config=scenario_config
        )

        income_df = result["income_df"]
        expense_df = result["expense_df"]
        nav_df = result["nav_df"]
        nav_summary = result["nav_summary"]

        final_nav = nav_summary["year_10_nav"]

        # Check 1: NAV is not blank
        nav_not_blank = pd.notna(final_nav)

        # Check 2: rent grows with inflation
        rent_grows = expense_df.iloc[-1]["Rent"] >= expense_df.iloc[0]["Rent"]

        # Check 3: tuition applies only in study years for student path
        migration_path_key = scenario_config["selected_keys"]["migration_path"]
        study_years = scenario_config["migration_path_defaults"].get("study_years", [])

        if migration_path_key == "student_visa_path":
            tuition_ok = True

            for _, row in expense_df.iterrows():
                year = int(row["Year"])
                tuition = float(row["Tuition"])

                if year in study_years and tuition <= 0:
                    tuition_ok = False

                if year not in study_years and tuition != 0:
                    tuition_ok = False
        else:
            tuition_ok = expense_df["Tuition"].sum() == 0

        # Check 4: childcare applies only after child year
        first_child_year = scenario_config["life_scenario_defaults"].get("first_child_year")

        if first_child_year is None:
            childcare_ok = expense_df["Childcare"].sum() == 0
        else:
            childcare_before_child = expense_df[
                expense_df["Year"] < first_child_year
            ]["Childcare"].sum()

            childcare_after_child = expense_df[
                expense_df["Year"] >= first_child_year
            ]["Childcare"].sum()

            childcare_ok = childcare_before_child == 0 and childcare_after_child > 0

        # Check 5: car cost logic
        if test_case["Car Option"] == "No car":
            car_ok = expense_df["Car Cost"].sum() == 0
        else:
            car_purchase_year = scenario_config["migration_path_defaults"].get(
                "car_purchase_allowed_from_year",
                3
            )

            car_purchase_rows = expense_df[
                expense_df["Car Purchase Cost"] > 0
            ]

            car_running_after_purchase = expense_df[
                expense_df["Year"] >= car_purchase_year
            ]["Car Running Cost"].sum()

            car_ok = len(car_purchase_rows) == 1 and car_running_after_purchase > 0

        # Check 6: debt appears if cash flow is negative
        has_cash_shortage = nav_df["Cash Shortage"].sum() > 0

        if has_cash_shortage:
            debt_logic_ok = nav_df.iloc[-1]["Negative Cash Debt"] > 0
        else:
            debt_logic_ok = True

        # Check 7: final NAV looks realistic
        final_nav_realistic = pd.notna(final_nav) and abs(final_nav) < 100_000_000

        all_checks_passed = all(
            [
                nav_not_blank,
                rent_grows,
                tuition_ok,
                childcare_ok,
                car_ok,
                debt_logic_ok,
                final_nav_realistic
            ]
        )

        records.append(
            {
                "Test Case": test_case["Test Case"],
                "Final NAV AUD": round(float(final_nav), 2),
                "NAV Not Blank": nav_not_blank,
                "Rent Grows with Inflation": rent_grows,
                "Tuition Logic OK": tuition_ok,
                "Childcare Logic OK": childcare_ok,
                "Car Logic OK": car_ok,
                "Debt Logic OK": debt_logic_ok,
                "Final NAV Realistic": final_nav_realistic,
                "All Checks Passed": all_checks_passed
            }
        )

    testing_df = pd.DataFrame(records)
    return testing_df