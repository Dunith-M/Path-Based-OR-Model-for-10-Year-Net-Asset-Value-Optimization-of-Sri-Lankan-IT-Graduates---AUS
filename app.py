import json

import streamlit as st
import pandas as pd
import plotly.express as px

from src.data_loader import (
    load_dataset,
    get_dataset_summary,
    DatasetValidationError
)

from src.scenario_builder import (
    MIGRATION_PATH_OPTIONS,
    LIFE_SCENARIO_OPTIONS,
    CAR_OPTIONS,
    INVESTMENT_OPTIONS,
    SPOUSE_INCOME_OPTIONS,
    get_default_model_inputs,
    build_scenario_config,
    create_scenario_summary
)

from src.income_model import (
    calculate_yearly_income,
    get_income_summary
)

from src.expense_model import (
    calculate_yearly_expenses,
    get_expense_summary
)

from src.nav_model import (
    calculate_nav_simulation,
    get_nav_summary,
    create_final_simulation_table
)

from src.sensitivity import (
    build_sensitivity_analysis,
    build_final_testing_results
)


DATASET_PATH = "data/australia_dataset.json"


st.set_page_config(
    page_title="Australia 10-Year NAV Simulator",
    page_icon="🇦🇺",
    layout="wide"
)


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def format_aud(value: float) -> str:
    return f"AUD {value:,.0f}"


def format_lkr(value: float) -> str:
    return f"LKR {value:,.0f}"


def get_exchange_rate(dataset) -> float:
    return float(
        dataset["investment_and_economy"]["aud_to_lkr_exchange_rate"]["value"]
    )


def build_scenario_comparison(
    dataset,
    car_option_label,
    investment_option_label,
    spouse_income_case_label,
    salary_growth_rate,
    inflation_rate,
    investment_return_rate,
    rent_multiplier,
    tuition_multiplier,
    childcare_multiplier
) -> pd.DataFrame:
    comparison_records = []
    exchange_rate = get_exchange_rate(dataset)

    for migration_path_label in MIGRATION_PATH_OPTIONS.keys():
        for life_scenario_label in LIFE_SCENARIO_OPTIONS.keys():

            temp_scenario_config = build_scenario_config(
                dataset=dataset,
                migration_path_label=migration_path_label,
                life_scenario_label=life_scenario_label,
                car_option_label=car_option_label,
                investment_option_label=investment_option_label,
                spouse_income_case_label=spouse_income_case_label,
                salary_growth_rate=salary_growth_rate,
                inflation_rate=inflation_rate,
                investment_return_rate=investment_return_rate,
                rent_multiplier=rent_multiplier,
                tuition_multiplier=tuition_multiplier,
                childcare_multiplier=childcare_multiplier
            )

            temp_income_df = calculate_yearly_income(
                dataset=dataset,
                scenario_config=temp_scenario_config
            )

            temp_expense_df = calculate_yearly_expenses(
                dataset=dataset,
                scenario_config=temp_scenario_config
            )

            temp_nav_df = calculate_nav_simulation(
                dataset=dataset,
                scenario_config=temp_scenario_config,
                income_df=temp_income_df,
                expense_df=temp_expense_df
            )

            temp_nav_summary = get_nav_summary(temp_nav_df)
            nav_aud = temp_nav_summary["year_10_nav"]
            nav_lkr = nav_aud * exchange_rate

            comparison_records.append(
                {
                    "Scenario": f"{migration_path_label} | {life_scenario_label}",
                    "Migration Path": migration_path_label,
                    "Life Scenario": life_scenario_label,
                    "Year-10 NAV AUD": nav_aud,
                    "Year-10 NAV LKR": nav_lkr,
                    "Year-10 Assets": temp_nav_summary["year_10_total_assets"],
                    "Year-10 Liabilities": temp_nav_summary["year_10_total_liabilities"],
                    "Investment Balance": temp_nav_summary["year_10_investment_balance"],
                    "Superannuation Balance": temp_nav_summary["year_10_superannuation_balance"]
                }
            )

    comparison_df = pd.DataFrame(comparison_records)
    comparison_df = comparison_df.sort_values(
        by="Year-10 NAV AUD",
        ascending=False
    ).reset_index(drop=True)

    return comparison_df


def create_download_section(
    final_simulation_df,
    income_df,
    expense_df,
    nav_df,
    scenario_config,
    comparison_df,
    sensitivity_df,
    tornado_df,
    testing_df
) -> None:
    st.subheader("Export Results")

    col1, col2, col3 = st.columns(3)

    final_csv = final_simulation_df.to_csv(index=False).encode("utf-8")
    income_csv = income_df.to_csv(index=False).encode("utf-8")
    expense_csv = expense_df.to_csv(index=False).encode("utf-8")
    nav_csv = nav_df.to_csv(index=False).encode("utf-8")
    comparison_csv = comparison_df.to_csv(index=False).encode("utf-8")
    sensitivity_csv = sensitivity_df.to_csv(index=False).encode("utf-8")
    tornado_csv = tornado_df.to_csv(index=False).encode("utf-8")
    testing_csv = testing_df.to_csv(index=False).encode("utf-8")

    scenario_json = json.dumps(
        scenario_config,
        indent=4
    ).encode("utf-8")

    with col1:
        st.download_button(
            label="Download Final Results CSV",
            data=final_csv,
            file_name="final_simulation_results.csv",
            mime="text/csv"
        )

        st.download_button(
            label="Download Income CSV",
            data=income_csv,
            file_name="income_results.csv",
            mime="text/csv"
        )

        st.download_button(
            label="Download Testing CSV",
            data=testing_csv,
            file_name="final_testing_results.csv",
            mime="text/csv"
        )

    with col2:
        st.download_button(
            label="Download Expense CSV",
            data=expense_csv,
            file_name="expense_results.csv",
            mime="text/csv"
        )

        st.download_button(
            label="Download NAV CSV",
            data=nav_csv,
            file_name="nav_results.csv",
            mime="text/csv"
        )

        st.download_button(
            label="Download Tornado CSV",
            data=tornado_csv,
            file_name="tornado_impact_results.csv",
            mime="text/csv"
        )

    with col3:
        st.download_button(
            label="Download Scenario JSON",
            data=scenario_json,
            file_name="selected_scenario_config.json",
            mime="application/json"
        )

        st.download_button(
            label="Download Comparison CSV",
            data=comparison_csv,
            file_name="scenario_comparison.csv",
            mime="text/csv"
        )

        st.download_button(
            label="Download Sensitivity CSV",
            data=sensitivity_csv,
            file_name="sensitivity_analysis.csv",
            mime="text/csv"
        )


# ---------------------------------------------------------
# APP HEADER
# ---------------------------------------------------------

st.title("Australia 10-Year NAV Simulator")
st.caption("Step 8: Main simulation, scenario comparison, sensitivity analysis, testing, charts, and exports")


try:
    dataset = load_dataset(DATASET_PATH)
    summary = get_dataset_summary(dataset)
    default_inputs = get_default_model_inputs(dataset)
    exchange_rate = get_exchange_rate(dataset)

    # ---------------------------------------------------------
    # SIDEBAR: SCENARIO INPUTS
    # ---------------------------------------------------------

    st.sidebar.header("Scenario Inputs")

    migration_path_label = st.sidebar.selectbox(
        "Migration path",
        options=list(MIGRATION_PATH_OPTIONS.keys())
    )

    life_scenario_label = st.sidebar.selectbox(
        "Life scenario",
        options=list(LIFE_SCENARIO_OPTIONS.keys())
    )

    car_option_label = st.sidebar.selectbox(
        "Car option",
        options=list(CAR_OPTIONS.keys())
    )

    investment_option_label = st.sidebar.selectbox(
        "Investment option",
        options=list(INVESTMENT_OPTIONS.keys())
    )

    spouse_income_case_label = st.sidebar.selectbox(
        "Spouse income case",
        options=list(SPOUSE_INCOME_OPTIONS.keys()),
        index=1
    )

    st.sidebar.divider()

    st.sidebar.header("Adjustable Inputs")

    salary_growth_rate = st.sidebar.slider(
        "Salary growth rate",
        min_value=0.00,
        max_value=0.10,
        value=float(default_inputs["salary_growth_rate"]),
        step=0.01,
        format="%.2f"
    )

    inflation_rate = st.sidebar.slider(
        "Inflation rate",
        min_value=0.00,
        max_value=0.10,
        value=float(default_inputs["inflation_rate"]),
        step=0.01,
        format="%.2f"
    )

    investment_return_rate = st.sidebar.slider(
        "Investment return rate",
        min_value=0.00,
        max_value=0.15,
        value=float(default_inputs["investment_return_rate"]),
        step=0.01,
        format="%.2f"
    )

    rent_multiplier = st.sidebar.slider(
        "Rent multiplier",
        min_value=0.50,
        max_value=1.50,
        value=float(default_inputs["rent_multiplier"]),
        step=0.05,
        format="%.2f"
    )

    tuition_multiplier = st.sidebar.slider(
        "Tuition multiplier",
        min_value=0.50,
        max_value=1.50,
        value=float(default_inputs["tuition_multiplier"]),
        step=0.05,
        format="%.2f"
    )

    childcare_multiplier = st.sidebar.slider(
        "Childcare multiplier",
        min_value=0.50,
        max_value=1.50,
        value=float(default_inputs["childcare_multiplier"]),
        step=0.05,
        format="%.2f"
    )

    run_simulation = st.sidebar.button("Run Simulation", type="primary")

    # ---------------------------------------------------------
    # SECTION 1: DATASET SUMMARY
    # ---------------------------------------------------------

    st.header("1. Dataset Summary")

    dataset_col1, dataset_col2, dataset_col3, dataset_col4 = st.columns(4)

    dataset_col1.metric("Country", summary["country"])
    dataset_col2.metric("Currency", summary["currency"])
    dataset_col3.metric("Base Year", summary["base_year"])
    dataset_col4.metric("Time Horizon", f"{summary['time_horizon_years']} years")

    with st.expander("View key dataset values"):
        key_values = {
            "Dataset Name": summary["dataset_name"],
            "Student Visa Fee": format_aud(summary["student_visa_fee"]),
            "Graduate Visa Fee": format_aud(summary["graduate_visa_fee"]),
            "PR Application Fee": format_aud(summary["pr_application_fee"]),
            "Annual Tuition Fee": format_aud(summary["annual_tuition_fee"]),
            "Graduate Salary": format_aud(summary["graduate_salary"]),
            "Mid-Level Salary": format_aud(summary["mid_level_salary"]),
            "Senior Salary": format_aud(summary["senior_salary"]),
            "Single Monthly Rent": format_aud(summary["single_monthly_rent"]),
            "Family Monthly Rent": format_aud(summary["family_monthly_rent"]),
            "Inflation Rate": f"{summary['inflation_rate'] * 100:.2f}%",
            "Investment Return Rate": f"{summary['investment_return_rate'] * 100:.2f}%",
            "AUD to LKR Exchange Rate": summary["aud_to_lkr_exchange_rate"]
        }

        key_values_df = pd.DataFrame(
            list(key_values.items()),
            columns=["Field", "Value"]
        )

        st.dataframe(key_values_df, use_container_width=True)

    # ---------------------------------------------------------
    # SECTION 2: SCENARIO INPUTS
    # ---------------------------------------------------------

    st.header("2. Scenario Inputs")

    scenario_config = build_scenario_config(
        dataset=dataset,
        migration_path_label=migration_path_label,
        life_scenario_label=life_scenario_label,
        car_option_label=car_option_label,
        investment_option_label=investment_option_label,
        spouse_income_case_label=spouse_income_case_label,
        salary_growth_rate=salary_growth_rate,
        inflation_rate=inflation_rate,
        investment_return_rate=investment_return_rate,
        rent_multiplier=rent_multiplier,
        tuition_multiplier=tuition_multiplier,
        childcare_multiplier=childcare_multiplier
    )

    scenario_summary = create_scenario_summary(scenario_config)

    scenario_summary_df = pd.DataFrame(
        list(scenario_summary.items()),
        columns=["Input", "Selected Value"]
    )

    st.dataframe(scenario_summary_df, use_container_width=True)

    if not run_simulation:
        st.warning("Choose scenario inputs from the sidebar, then click Run Simulation.")

    # ---------------------------------------------------------
    # RUN SIMULATION
    # ---------------------------------------------------------

    if run_simulation:
        st.success("Simulation completed successfully.")

        selected_labels = scenario_config["selected_labels"]

        selected_col1, selected_col2, selected_col3, selected_col4 = st.columns(4)

        selected_col1.metric("Migration Path", selected_labels["migration_path"])
        selected_col2.metric("Life Scenario", selected_labels["life_scenario"])
        selected_col3.metric("Car Option", selected_labels["car_option"])
        selected_col4.metric("Investment", selected_labels["investment_option"])

        # -----------------------------------------------------
        # MAIN CALCULATION ENGINE
        # -----------------------------------------------------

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

        final_simulation_df = create_final_simulation_table(
            income_df=income_df,
            expense_df=expense_df,
            nav_df=nav_df
        )

        income_summary = get_income_summary(income_df)
        expense_summary = get_expense_summary(expense_df)
        nav_summary = get_nav_summary(nav_df)

        year_10_nav_lkr = nav_summary["year_10_nav"] * exchange_rate

        comparison_df = build_scenario_comparison(
            dataset=dataset,
            car_option_label=car_option_label,
            investment_option_label=investment_option_label,
            spouse_income_case_label=spouse_income_case_label,
            salary_growth_rate=salary_growth_rate,
            inflation_rate=inflation_rate,
            investment_return_rate=investment_return_rate,
            rent_multiplier=rent_multiplier,
            tuition_multiplier=tuition_multiplier,
            childcare_multiplier=childcare_multiplier
        )

        sensitivity_result = build_sensitivity_analysis(
            dataset=dataset,
            base_scenario_config=scenario_config
        )

        sensitivity_df = sensitivity_result["sensitivity_df"]
        tornado_df = sensitivity_result["tornado_df"]

        testing_df = build_final_testing_results(
            dataset=dataset,
            car_option_label=car_option_label,
            investment_option_label=investment_option_label,
            spouse_income_case_label=spouse_income_case_label,
            salary_growth_rate=salary_growth_rate,
            inflation_rate=inflation_rate,
            investment_return_rate=investment_return_rate,
            rent_multiplier=rent_multiplier,
            tuition_multiplier=tuition_multiplier,
            childcare_multiplier=childcare_multiplier
        )

        # -----------------------------------------------------
        # KEY METRICS
        # -----------------------------------------------------

        st.header("Key Results")

        metric_col1, metric_col2, metric_col3 = st.columns(3)

        metric_col1.metric(
            "Final Year-10 NAV",
            format_aud(nav_summary["year_10_nav"])
        )

        metric_col2.metric(
            "Year-10 NAV in LKR",
            format_lkr(year_10_nav_lkr)
        )

        metric_col3.metric(
            "Total Income",
            format_aud(income_summary["total_net_income"])
        )

        metric_col4, metric_col5, metric_col6 = st.columns(3)

        metric_col4.metric(
            "Total Expenses",
            format_aud(expense_summary["total_expenses"])
        )

        metric_col5.metric(
            "Total Debt",
            format_aud(nav_summary["year_10_total_liabilities"])
        )

        metric_col6.metric(
            "Final Investment Balance",
            format_aud(nav_summary["year_10_investment_balance"])
        )

        metric_col7, metric_col8, metric_col9 = st.columns(3)

        metric_col7.metric(
            "Final Superannuation Balance",
            format_aud(nav_summary["year_10_superannuation_balance"])
        )

        metric_col8.metric(
            "Cash Savings",
            format_aud(nav_summary["year_10_cash_savings"])
        )

        metric_col9.metric(
            "Car Value",
            format_aud(nav_summary["year_10_car_value"])
        )

        # -----------------------------------------------------
        # SECTION 3: YEARLY SIMULATION RESULTS
        # -----------------------------------------------------

        st.header("3. Yearly Simulation Results")

        st.subheader("Final Simulation Table")

        st.dataframe(
            final_simulation_df,
            use_container_width=True
        )

        with st.expander("View detailed income table"):
            st.dataframe(income_df, use_container_width=True)

        with st.expander("View detailed expense table"):
            st.dataframe(expense_df, use_container_width=True)

        with st.expander("View detailed NAV table"):
            st.dataframe(nav_df, use_container_width=True)

        # -----------------------------------------------------
        # CHART 1: NAV OVER 10 YEARS
        # -----------------------------------------------------

        st.subheader("Chart 1: NAV over 10 years")

        nav_over_time_fig = px.line(
            nav_df,
            x="Year",
            y="NAV",
            markers=True,
            title="NAV over 10 years"
        )

        nav_over_time_fig.update_layout(
            xaxis_title="Year",
            yaxis_title="NAV (AUD)"
        )

        st.plotly_chart(nav_over_time_fig, use_container_width=True)

        # -----------------------------------------------------
        # CHART 2: INCOME VS EXPENSES
        # -----------------------------------------------------

        st.subheader("Chart 2: Income vs Expenses")

        income_expense_chart_df = final_simulation_df[
            [
                "Year",
                "Gross Income",
                "Net Income",
                "Expenses"
            ]
        ]

        income_expense_fig = px.line(
            income_expense_chart_df,
            x="Year",
            y=[
                "Gross Income",
                "Net Income",
                "Expenses"
            ],
            markers=True,
            title="Income vs Expenses"
        )

        income_expense_fig.update_layout(
            xaxis_title="Year",
            yaxis_title="AUD",
            legend_title="Metric"
        )

        st.plotly_chart(income_expense_fig, use_container_width=True)

        # -----------------------------------------------------
        # CHART 3: ASSETS VS LIABILITIES
        # -----------------------------------------------------

        st.subheader("Chart 3: Assets vs Liabilities")

        assets_liabilities_chart_df = nav_df[
            [
                "Year",
                "Total Assets",
                "Total Liabilities",
                "NAV"
            ]
        ]

        assets_liabilities_fig = px.line(
            assets_liabilities_chart_df,
            x="Year",
            y=[
                "Total Assets",
                "Total Liabilities",
                "NAV"
            ],
            markers=True,
            title="Assets vs Liabilities"
        )

        assets_liabilities_fig.update_layout(
            xaxis_title="Year",
            yaxis_title="AUD",
            legend_title="Metric"
        )

        st.plotly_chart(assets_liabilities_fig, use_container_width=True)

        # -----------------------------------------------------
        # SECTION 4: FINAL NAV COMPARISON
        # -----------------------------------------------------

        st.header("4. Final NAV Comparison")

        st.subheader("Scenario Ranking by Year-10 NAV")

        st.dataframe(
            comparison_df,
            use_container_width=True
        )

        st.subheader("Chart 4: Final NAV by Scenario")

        comparison_fig = px.bar(
            comparison_df,
            x="Scenario",
            y="Year-10 NAV AUD",
            title="Final Year-10 NAV by Scenario",
            text_auto=".2s"
        )

        comparison_fig.update_layout(
            xaxis_title="Scenario",
            yaxis_title="Year-10 NAV (AUD)",
            xaxis_tickangle=-30
        )

        st.plotly_chart(comparison_fig, use_container_width=True)

        best_scenario = comparison_df.iloc[0]

        st.success(
            f"Best scenario in this run: {best_scenario['Scenario']} "
            f"with Year-10 NAV of {format_aud(best_scenario['Year-10 NAV AUD'])}."
        )

        # -----------------------------------------------------
        # SECTION 5: SENSITIVITY ANALYSIS
        # -----------------------------------------------------

        st.header("5. Sensitivity Analysis")

        st.write(
            "Sensitivity analysis changes one variable at a time by -20%, -10%, Base, +10%, and +20%, then recalculates Year-10 NAV."
        )

        st.subheader("Sensitivity Table")

        st.dataframe(
            sensitivity_df,
            use_container_width=True
        )

        st.subheader("Sensitivity Line Chart")

        sensitivity_line_fig = px.line(
            sensitivity_df,
            x="Change Label",
            y="Year-10 NAV AUD",
            color="Variable",
            markers=True,
            title="Year-10 NAV Sensitivity by Variable"
        )

        sensitivity_line_fig.update_layout(
            xaxis_title="Sensitivity Level",
            yaxis_title="Year-10 NAV (AUD)",
            legend_title="Variable"
        )

        st.plotly_chart(sensitivity_line_fig, use_container_width=True)

        st.subheader("Tornado-Style Impact Chart")

        tornado_fig = px.bar(
            tornado_df,
            x="Max Impact %",
            y="Variable",
            orientation="h",
            title="Tornado-Style Chart: Maximum NAV Impact by Variable",
            text="Max Impact %"
        )

        tornado_fig.update_layout(
            xaxis_title="Maximum NAV Impact (%)",
            yaxis_title="Variable"
        )

        st.plotly_chart(tornado_fig, use_container_width=True)

        st.subheader("Tornado Impact Table")

        st.dataframe(
            tornado_df.sort_values(by="Max Impact %", ascending=False),
            use_container_width=True
        )

        st.info(
            "Exchange-rate sensitivity affects LKR-converted NAV, not AUD NAV. That is why the sensitivity table includes both AUD and LKR NAV."
        )

        # -----------------------------------------------------
        # SECTION 6: FINAL TESTING
        # -----------------------------------------------------

        st.header("6. Final Testing Checklist")

        st.write(
            "The app automatically runs four required test scenarios and checks the main model rules."
        )

        st.dataframe(
            testing_df,
            use_container_width=True
        )

        if testing_df["All Checks Passed"].all():
            st.success("All final testing cases passed.")
        else:
            st.error("Some final testing cases failed. Review the testing table before using the app for demo.")

        # -----------------------------------------------------
        # EXPORTS
        # -----------------------------------------------------

        create_download_section(
            final_simulation_df=final_simulation_df,
            income_df=income_df,
            expense_df=expense_df,
            nav_df=nav_df,
            scenario_config=scenario_config,
            comparison_df=comparison_df,
            sensitivity_df=sensitivity_df,
            tornado_df=tornado_df,
            testing_df=testing_df
        )

        with st.expander("View selected scenario JSON"):
            st.json(scenario_config)

    # ---------------------------------------------------------
    # OPTIONAL RAW DATASET VIEW
    # ---------------------------------------------------------

    with st.expander("View raw dataset"):
        st.json(dataset)


except FileNotFoundError as error:
    st.error("Dataset file was not found.")
    st.code(str(error))

except DatasetValidationError as error:
    st.error("Dataset validation failed.")
    st.code(str(error))

except Exception as error:
    st.error("Unexpected error occurred.")
    st.code(str(error))