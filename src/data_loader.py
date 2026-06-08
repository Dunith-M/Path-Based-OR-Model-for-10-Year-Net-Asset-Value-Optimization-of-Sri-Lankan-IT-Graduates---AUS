import json
from pathlib import Path
from typing import Any, Dict, List


class DatasetValidationError(Exception):
    """Custom error for dataset validation problems."""
    pass


REQUIRED_SECTIONS = [
    "metadata",
    "visa",
    "education",
    "income",
    "tax_and_retirement",
    "expenses",
    "car",
    "investment_and_economy",
    "loans_and_debt",
    "scenario_defaults"
]


REQUIRED_VALUE_PATHS = [
    "metadata.dataset_name",
    "metadata.country",
    "metadata.currency",
    "metadata.base_year",
    "metadata.time_horizon_years",

    "visa.student_visa.application_fee.value",
    "visa.student_visa.legal_work_hours_per_week.value",
    "visa.graduate_visa.application_fee.value",
    "visa.graduate_visa.duration_years.value",
    "visa.skilled_work_visa.application_fee.value",
    "visa.permanent_residency.application_fee.value",

    "education.masters_or_mba.annual_tuition_fee.value",
    "education.masters_or_mba.full_time_duration_years.value",
    "education.masters_or_mba.part_time_duration_years.value",

    "income.it_software_salary.graduate_annual_salary.value",
    "income.it_software_salary.mid_level_annual_salary.value",
    "income.it_software_salary.senior_annual_salary.value",
    "income.it_software_salary.annual_salary_growth_rate.value",
    "income.student_part_time_work.hourly_wage.value",
    "income.student_part_time_work.working_weeks_per_year.value",
    "income.spouse_income.annual_salary.value",

    "tax_and_retirement.effective_income_tax_rate.value",
    "tax_and_retirement.employer_superannuation_rate.value",

    "expenses.general_living_excluding_rent.single_monthly.value",
    "expenses.general_living_excluding_rent.couple_monthly.value",
    "expenses.general_living_excluding_rent.family_with_one_child_monthly.value",
    "expenses.rent.single_monthly.value",
    "expenses.rent.family_monthly.value",
    "expenses.childcare.monthly_cost_per_child.value",
    "expenses.childcare.applies_until_child_age.value",
    "expenses.transport.public_transport_monthly.value",
    "expenses.healthcare_or_insurance.monthly_cost.value",

    "car.used_car_purchase_price.value",
    "car.annual_insurance.value",
    "car.annual_fuel.value",
    "car.annual_maintenance.value",
    "car.annual_depreciation_rate.value",
    "car.car_loan_interest_rate.value",

    "investment_and_economy.inflation_rate.value",
    "investment_and_economy.savings_interest_rate.value",
    "investment_and_economy.investment_return_rate.value",
    "investment_and_economy.aud_to_lkr_exchange_rate.value",

    "loans_and_debt.education_loan_interest_rate.value",
    "loans_and_debt.migration_loan_interest_rate.value",
    "loans_and_debt.borrowing_allowed",
    "loans_and_debt.negative_cash_allowed",

    "scenario_defaults.student_visa_path.study_years",
    "scenario_defaults.student_visa_path.full_time_work_start_year",
    "scenario_defaults.student_visa_path.graduate_visa_start_year",
    "scenario_defaults.working_visa_path.full_time_work_start_year",
    "scenario_defaults.life_scenarios.single",
    "scenario_defaults.life_scenarios.married_no_child",
    "scenario_defaults.life_scenarios.married_one_child",
    "scenario_defaults.life_scenarios.married_two_children"
]


def load_json_file(file_path: str) -> Dict[str, Any]:
    """
    Load the JSON dataset from the given path.
    Returns the dataset as a Python dictionary.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    if path.suffix.lower() != ".json":
        raise DatasetValidationError("Dataset file must be a .json file.")

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as error:
        raise DatasetValidationError(
            f"Invalid JSON format. Error: {error}"
        )

    if not isinstance(data, dict):
        raise DatasetValidationError("Dataset root must be a JSON object.")

    return data


def get_nested_value(data: Dict[str, Any], path: str) -> Any:
    """
    Read a nested value using dot notation.
    Example:
    income.it_software_salary.graduate_annual_salary.value
    """

    current_value = data

    for key in path.split("."):
        if not isinstance(current_value, dict):
            raise DatasetValidationError(
                f"Invalid structure at '{path}'. Expected dictionary before key '{key}'."
            )

        if key not in current_value:
            raise DatasetValidationError(f"Missing required field: {path}")

        current_value = current_value[key]

    return current_value


def validate_required_sections(data: Dict[str, Any]) -> None:
    """
    Check whether all main dataset sections exist.
    """

    missing_sections = []

    for section in REQUIRED_SECTIONS:
        if section not in data:
            missing_sections.append(section)

    if missing_sections:
        raise DatasetValidationError(
            "Missing required sections: " + ", ".join(missing_sections)
        )


def validate_required_values(data: Dict[str, Any]) -> None:
    """
    Check whether important nested values exist and are not empty.
    """

    missing_or_empty_fields = []

    for path in REQUIRED_VALUE_PATHS:
        try:
            value = get_nested_value(data, path)

            if value is None or value == "":
                missing_or_empty_fields.append(path)

        except DatasetValidationError:
            missing_or_empty_fields.append(path)

    if missing_or_empty_fields:
        raise DatasetValidationError(
            "Missing or empty required values: "
            + ", ".join(missing_or_empty_fields)
        )


def validate_dataset(data: Dict[str, Any]) -> None:
    """
    Run all validation checks.
    """

    validate_required_sections(data)
    validate_required_values(data)


def load_dataset(file_path: str) -> Dict[str, Any]:
    """
    Main function used by the Streamlit app.
    Loads and validates the dataset.
    """

    data = load_json_file(file_path)
    validate_dataset(data)
    return data


def get_dataset_summary(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract key values for display in the app.
    """

    summary = {
        "dataset_name": get_nested_value(data, "metadata.dataset_name"),
        "country": get_nested_value(data, "metadata.country"),
        "currency": get_nested_value(data, "metadata.currency"),
        "base_year": get_nested_value(data, "metadata.base_year"),
        "time_horizon_years": get_nested_value(data, "metadata.time_horizon_years"),

        "student_visa_fee": get_nested_value(
            data, "visa.student_visa.application_fee.value"
        ),
        "graduate_visa_fee": get_nested_value(
            data, "visa.graduate_visa.application_fee.value"
        ),
        "pr_application_fee": get_nested_value(
            data, "visa.permanent_residency.application_fee.value"
        ),

        "annual_tuition_fee": get_nested_value(
            data, "education.masters_or_mba.annual_tuition_fee.value"
        ),

        "graduate_salary": get_nested_value(
            data, "income.it_software_salary.graduate_annual_salary.value"
        ),
        "mid_level_salary": get_nested_value(
            data, "income.it_software_salary.mid_level_annual_salary.value"
        ),
        "senior_salary": get_nested_value(
            data, "income.it_software_salary.senior_annual_salary.value"
        ),

        "single_monthly_rent": get_nested_value(
            data, "expenses.rent.single_monthly.value"
        ),
        "family_monthly_rent": get_nested_value(
            data, "expenses.rent.family_monthly.value"
        ),

        "inflation_rate": get_nested_value(
            data, "investment_and_economy.inflation_rate.value"
        ),
        "investment_return_rate": get_nested_value(
            data, "investment_and_economy.investment_return_rate.value"
        ),
        "aud_to_lkr_exchange_rate": get_nested_value(
            data, "investment_and_economy.aud_to_lkr_exchange_rate.value"
        )
    }

    return summary