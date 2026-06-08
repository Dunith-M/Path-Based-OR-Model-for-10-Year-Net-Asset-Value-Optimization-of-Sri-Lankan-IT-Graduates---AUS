from typing import Any, Dict


MIGRATION_PATH_OPTIONS = {
    "Student visa path": "student_visa_path",
    "Working visa path": "working_visa_path"
}


LIFE_SCENARIO_OPTIONS = {
    "Single": "single",
    "Married no child": "married_no_child",
    "Married one child": "married_one_child",
    "Married two children": "married_two_children"
}


CAR_OPTIONS = {
    "No car": False,
    "Buy car": True
}


INVESTMENT_OPTIONS = {
    "Save only": "save_only",
    "Invest positive cash flow": "invest_positive_cash_flow"
}


SPOUSE_INCOME_OPTIONS = {
    "Conservative": "conservative",
    "Moderate": "moderate",
    "Optimistic": "optimistic"
}


def get_value(dataset: Dict[str, Any], path: str) -> Any:
    """
    Get a nested value from the dataset using dot notation.

    Example:
    get_value(dataset, "income.it_software_salary.annual_salary_growth_rate.value")
    """

    current_value = dataset

    for key in path.split("."):
        current_value = current_value[key]

    return current_value


def get_default_model_inputs(dataset: Dict[str, Any]) -> Dict[str, float]:
    """
    Extract default adjustable inputs from the JSON dataset.
    These become default values in the Streamlit sidebar.
    """

    return {
        "salary_growth_rate": get_value(
            dataset,
            "income.it_software_salary.annual_salary_growth_rate.value"
        ),
        "inflation_rate": get_value(
            dataset,
            "investment_and_economy.inflation_rate.value"
        ),
        "investment_return_rate": get_value(
            dataset,
            "investment_and_economy.investment_return_rate.value"
        ),
        "rent_multiplier": 1.0,
        "tuition_multiplier": 1.0,
        "childcare_multiplier": 1.0
    }


def build_scenario_config(
    dataset: Dict[str, Any],
    migration_path_label: str,
    life_scenario_label: str,
    car_option_label: str,
    investment_option_label: str,
    spouse_income_case_label: str,
    salary_growth_rate: float,
    inflation_rate: float,
    investment_return_rate: float,
    rent_multiplier: float,
    tuition_multiplier: float,
    childcare_multiplier: float
) -> Dict[str, Any]:
    """
    Build one clean scenario configuration object.

    This object will later be passed into:
    - income_model.py
    - expense_model.py
    - nav_model.py

    For Step 3, we only build and display this object.
    """

    migration_path_key = MIGRATION_PATH_OPTIONS[migration_path_label]
    life_scenario_key = LIFE_SCENARIO_OPTIONS[life_scenario_label]
    spouse_income_case_key = SPOUSE_INCOME_OPTIONS[spouse_income_case_label]

    migration_path_defaults = dataset["scenario_defaults"][migration_path_key]
    life_scenario_defaults = dataset["scenario_defaults"]["life_scenarios"][life_scenario_key]

    spouse_income_percentage = dataset["income"]["spouse_income"]["income_cases"][
        spouse_income_case_key
    ]

    scenario_config = {
        "selected_labels": {
            "migration_path": migration_path_label,
            "life_scenario": life_scenario_label,
            "car_option": car_option_label,
            "investment_option": investment_option_label,
            "spouse_income_case": spouse_income_case_label
        },

        "selected_keys": {
            "migration_path": migration_path_key,
            "life_scenario": life_scenario_key,
            "investment_option": INVESTMENT_OPTIONS[investment_option_label],
            "spouse_income_case": spouse_income_case_key
        },

        "migration_path_defaults": migration_path_defaults,

        "life_scenario_defaults": life_scenario_defaults,

        "car_settings": {
            "buy_car": CAR_OPTIONS[car_option_label]
        },

        "investment_settings": {
            "method": INVESTMENT_OPTIONS[investment_option_label]
        },

        "spouse_income_settings": {
            "case": spouse_income_case_key,
            "income_percentage": spouse_income_percentage
        },

        "adjustable_inputs": {
            "salary_growth_rate": salary_growth_rate,
            "inflation_rate": inflation_rate,
            "investment_return_rate": investment_return_rate,
            "rent_multiplier": rent_multiplier,
            "tuition_multiplier": tuition_multiplier,
            "childcare_multiplier": childcare_multiplier
        }
    }

    return scenario_config


def create_scenario_summary(scenario_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a simple flat summary for displaying in Streamlit.
    """

    labels = scenario_config["selected_labels"]
    adjustable_inputs = scenario_config["adjustable_inputs"]
    spouse_income_settings = scenario_config["spouse_income_settings"]
    car_settings = scenario_config["car_settings"]

    return {
        "Migration Path": labels["migration_path"],
        "Life Scenario": labels["life_scenario"],
        "Car Option": labels["car_option"],
        "Buy Car": car_settings["buy_car"],
        "Investment Option": labels["investment_option"],
        "Spouse Income Case": labels["spouse_income_case"],
        "Spouse Income Percentage": spouse_income_settings["income_percentage"],
        "Salary Growth Rate": adjustable_inputs["salary_growth_rate"],
        "Inflation Rate": adjustable_inputs["inflation_rate"],
        "Investment Return Rate": adjustable_inputs["investment_return_rate"],
        "Rent Multiplier": adjustable_inputs["rent_multiplier"],
        "Tuition Multiplier": adjustable_inputs["tuition_multiplier"],
        "Childcare Multiplier": adjustable_inputs["childcare_multiplier"]
    }