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


def get_inflation_factor(year: int, inflation_rate: float) -> float:
    """
    Inflation factor formula:
    (1 + inflation rate) ^ (year - 1)
    """

    return (1 + inflation_rate) ** (year - 1)


def is_married_or_family(life_scenario_defaults: Dict[str, Any], year: int) -> bool:
    """
    Returns True if the person is married or has children in the given year.
    """

    marriage_year = life_scenario_defaults.get("marriage_year")
    first_child_year = life_scenario_defaults.get("first_child_year")
    second_child_year = life_scenario_defaults.get("second_child_year")

    if marriage_year is not None and year >= marriage_year:
        return True

    if first_child_year is not None and year >= first_child_year:
        return True

    if second_child_year is not None and year >= second_child_year:
        return True

    return False


def has_child(life_scenario_defaults: Dict[str, Any], year: int) -> bool:
    """
    Returns True if at least one child exists in the given year.
    """

    first_child_year = life_scenario_defaults.get("first_child_year")

    if first_child_year is not None and year >= first_child_year:
        return True

    return False


def get_general_living_expense_type(
    life_scenario_key: str,
    life_scenario_defaults: Dict[str, Any],
    year: int
) -> str:
    """
    Select which general living expense category should be used.

    single:
        single_monthly

    married_no_child:
        couple_monthly after marriage year, otherwise single_monthly

    married_one_child / married_two_children:
        family_with_one_child_monthly after first child year,
        couple_monthly after marriage year before child,
        single_monthly before marriage.
    """

    marriage_year = life_scenario_defaults.get("marriage_year")
    first_child_year = life_scenario_defaults.get("first_child_year")

    if life_scenario_key == "single":
        return "single_monthly"

    if marriage_year is not None and year < marriage_year:
        return "single_monthly"

    if first_child_year is not None and year >= first_child_year:
        return "family_with_one_child_monthly"

    return "couple_monthly"


def calculate_rent_expense(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Rent logic:

    If single:
        use single monthly rent × 12

    If married/family:
        use family monthly rent × 12
    """

    life_scenario_defaults = scenario_config["life_scenario_defaults"]
    rent_multiplier = float(scenario_config["adjustable_inputs"]["rent_multiplier"])

    if is_married_or_family(life_scenario_defaults, year):
        monthly_rent = float(
            get_value(dataset, "expenses.rent.family_monthly.value")
        )
    else:
        monthly_rent = float(
            get_value(dataset, "expenses.rent.single_monthly.value")
        )

    annual_rent = monthly_rent * 12
    return annual_rent * inflation_factor * rent_multiplier


def calculate_general_living_expense(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    General living expense logic based on life scenario.
    """

    life_scenario_key = scenario_config["selected_keys"]["life_scenario"]
    life_scenario_defaults = scenario_config["life_scenario_defaults"]

    expense_type = get_general_living_expense_type(
        life_scenario_key=life_scenario_key,
        life_scenario_defaults=life_scenario_defaults,
        year=year
    )

    monthly_living = float(
        get_value(
            dataset,
            f"expenses.general_living_excluding_rent.{expense_type}.value"
        )
    )

    annual_living = monthly_living * 12
    return annual_living * inflation_factor


def calculate_tuition_expense(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Tuition logic:

    Student visa path:
        tuition applies in study years.

    Working visa path:
        no tuition by default.
    """

    migration_path_key = scenario_config["selected_keys"]["migration_path"]
    migration_path_defaults = scenario_config["migration_path_defaults"]
    tuition_multiplier = float(
        scenario_config["adjustable_inputs"]["tuition_multiplier"]
    )

    if migration_path_key != "student_visa_path":
        return 0.0

    study_years = migration_path_defaults["study_years"]

    if year not in study_years:
        return 0.0

    annual_tuition = float(
        get_value(dataset, "education.masters_or_mba.annual_tuition_fee.value")
    )

    return annual_tuition * inflation_factor * tuition_multiplier


def calculate_visa_fee_expense(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Simplified visa fee logic for Version 1.

    Student path:
        Year 1: Student visa fee
        Graduate visa start year: Graduate visa fee
        Year 6: PR application fee

    Working path:
        Year 1: Skilled work visa fee
        Year 4: PR application fee

    This is a simplified timing assumption for demo purposes.
    """

    migration_path_key = scenario_config["selected_keys"]["migration_path"]
    migration_path_defaults = scenario_config["migration_path_defaults"]

    student_visa_fee = float(
        get_value(dataset, "visa.student_visa.application_fee.value")
    )
    graduate_visa_fee = float(
        get_value(dataset, "visa.graduate_visa.application_fee.value")
    )
    skilled_work_visa_fee = float(
        get_value(dataset, "visa.skilled_work_visa.application_fee.value")
    )
    pr_application_fee = float(
        get_value(dataset, "visa.permanent_residency.application_fee.value")
    )

    visa_fee = 0.0

    if migration_path_key == "student_visa_path":
        graduate_visa_start_year = migration_path_defaults["graduate_visa_start_year"]

        if year == 1:
            visa_fee += student_visa_fee

        if year == graduate_visa_start_year:
            visa_fee += graduate_visa_fee

        if year == 6:
            visa_fee += pr_application_fee

    elif migration_path_key == "working_visa_path":
        if year == 1:
            visa_fee += skilled_work_visa_fee

        if year == 4:
            visa_fee += pr_application_fee

    return visa_fee * inflation_factor


def calculate_healthcare_expense(
    dataset: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Healthcare / insurance expense.
    """

    monthly_healthcare = float(
        get_value(dataset, "expenses.healthcare_or_insurance.monthly_cost.value")
    )

    annual_healthcare = monthly_healthcare * 12
    return annual_healthcare * inflation_factor


def calculate_transport_expense(
    dataset: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Public transport expense.
    """

    monthly_transport = float(
        get_value(dataset, "expenses.transport.public_transport_monthly.value")
    )

    annual_transport = monthly_transport * 12
    return annual_transport * inflation_factor


def calculate_childcare_expense(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> float:
    """
    Childcare logic:

    If first child is born in Year 7 and childcare applies until child age 4,
    then childcare applies from Year 7 to Year 10.
    """

    life_scenario_defaults = scenario_config["life_scenario_defaults"]
    childcare_multiplier = float(
        scenario_config["adjustable_inputs"]["childcare_multiplier"]
    )

    first_child_year = life_scenario_defaults.get("first_child_year")

    if first_child_year is None:
        return 0.0

    childcare_until_age = int(
        get_value(dataset, "expenses.childcare.applies_until_child_age.value")
    )

    childcare_end_year = first_child_year + childcare_until_age - 1

    if year < first_child_year or year > childcare_end_year:
        return 0.0

    monthly_childcare = float(
        get_value(dataset, "expenses.childcare.monthly_cost_per_child.value")
    )

    annual_childcare = monthly_childcare * 12
    return annual_childcare * inflation_factor * childcare_multiplier


def calculate_car_expense_and_value(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any],
    year: int,
    inflation_factor: float
) -> Dict[str, float]:
    """
    Car logic:

    If user selects car:
        Car purchase cost applies once.
        Annual insurance applies every year after purchase.
        Annual fuel applies every year after purchase.
        Annual maintenance applies every year after purchase.
        Car value depreciates yearly.

    Car value is not an expense. It is calculated here for Step 6 asset model.
    """

    buy_car = bool(scenario_config["car_settings"]["buy_car"])

    if not buy_car:
        return {
            "car_purchase_cost": 0.0,
            "car_annual_running_cost": 0.0,
            "car_total_cost": 0.0,
            "car_value": 0.0
        }

    migration_path_defaults = scenario_config["migration_path_defaults"]
    car_purchase_year = int(
        migration_path_defaults.get("car_purchase_allowed_from_year", 3)
    )

    if year < car_purchase_year:
        return {
            "car_purchase_cost": 0.0,
            "car_annual_running_cost": 0.0,
            "car_total_cost": 0.0,
            "car_value": 0.0
        }

    base_car_purchase_price = float(
        get_value(dataset, "car.used_car_purchase_price.value")
    )
    annual_insurance = float(
        get_value(dataset, "car.annual_insurance.value")
    )
    annual_fuel = float(
        get_value(dataset, "car.annual_fuel.value")
    )
    annual_maintenance = float(
        get_value(dataset, "car.annual_maintenance.value")
    )
    depreciation_rate = float(
        get_value(dataset, "car.annual_depreciation_rate.value")
    )

    inflated_car_purchase_price = base_car_purchase_price * inflation_factor

    car_purchase_cost = 0.0

    if year == car_purchase_year:
        car_purchase_cost = inflated_car_purchase_price

    annual_running_cost = (
        annual_insurance + annual_fuel + annual_maintenance
    ) * inflation_factor

    years_since_purchase = year - car_purchase_year
    car_value = inflated_car_purchase_price * (
        (1 - depreciation_rate) ** years_since_purchase
    )

    car_total_cost = car_purchase_cost + annual_running_cost

    return {
        "car_purchase_cost": car_purchase_cost,
        "car_annual_running_cost": annual_running_cost,
        "car_total_cost": car_total_cost,
        "car_value": car_value
    }


def calculate_yearly_expenses(
    dataset: Dict[str, Any],
    scenario_config: Dict[str, Any]
) -> pd.DataFrame:
    """
    Calculate yearly expenses from Year 1 to Year 10.

    Output columns:
    - Year
    - Inflation Factor
    - Rent
    - General Living
    - Tuition
    - Visa Fees
    - Healthcare / Insurance
    - Transport
    - Childcare
    - Car Purchase Cost
    - Car Running Cost
    - Car Cost
    - Debt Cost
    - Total Expenses
    - Car Value
    """

    time_horizon_years = int(
        get_value(dataset, "metadata.time_horizon_years")
    )

    inflation_rate = float(
        scenario_config["adjustable_inputs"]["inflation_rate"]
    )

    records: List[Dict[str, Any]] = []

    for year in range(1, time_horizon_years + 1):
        inflation_factor = get_inflation_factor(
            year=year,
            inflation_rate=inflation_rate
        )

        rent = calculate_rent_expense(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        general_living = calculate_general_living_expense(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        tuition = calculate_tuition_expense(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        visa_fees = calculate_visa_fee_expense(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        healthcare = calculate_healthcare_expense(
            dataset=dataset,
            year=year,
            inflation_factor=inflation_factor
        )

        transport = calculate_transport_expense(
            dataset=dataset,
            year=year,
            inflation_factor=inflation_factor
        )

        childcare = calculate_childcare_expense(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        car_result = calculate_car_expense_and_value(
            dataset=dataset,
            scenario_config=scenario_config,
            year=year,
            inflation_factor=inflation_factor
        )

        # Step 6 will calculate real debt cost.
        debt_cost = 0.0

        total_expenses = (
            rent
            + general_living
            + tuition
            + visa_fees
            + healthcare
            + transport
            + childcare
            + car_result["car_total_cost"]
            + debt_cost
        )

        records.append(
            {
                "Year": year,
                "Inflation Factor": round(inflation_factor, 4),
                "Rent": round(rent, 2),
                "General Living": round(general_living, 2),
                "Tuition": round(tuition, 2),
                "Visa Fees": round(visa_fees, 2),
                "Healthcare / Insurance": round(healthcare, 2),
                "Transport": round(transport, 2),
                "Childcare": round(childcare, 2),
                "Car Purchase Cost": round(car_result["car_purchase_cost"], 2),
                "Car Running Cost": round(car_result["car_annual_running_cost"], 2),
                "Car Cost": round(car_result["car_total_cost"], 2),
                "Debt Cost": round(debt_cost, 2),
                "Total Expenses": round(total_expenses, 2),
                "Car Value": round(car_result["car_value"], 2)
            }
        )

    expense_df = pd.DataFrame(records)
    return expense_df


def get_expense_summary(expense_df: pd.DataFrame) -> Dict[str, float]:
    """
    Create expense summary for dashboard metrics.
    """

    return {
        "total_expenses": float(expense_df["Total Expenses"].sum()),
        "total_rent": float(expense_df["Rent"].sum()),
        "total_living": float(expense_df["General Living"].sum()),
        "total_tuition": float(expense_df["Tuition"].sum()),
        "total_visa_fees": float(expense_df["Visa Fees"].sum()),
        "total_childcare": float(expense_df["Childcare"].sum()),
        "total_car_cost": float(expense_df["Car Cost"].sum()),
        "year_10_expenses": float(expense_df.iloc[-1]["Total Expenses"]),
        "year_10_car_value": float(expense_df.iloc[-1]["Car Value"])
    }