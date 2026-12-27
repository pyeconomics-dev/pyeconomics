# tests/web/test_plan.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The catalog plan, ``syllabi/plan.toml`` (ADR-0016 decisions 1 to 4, 6 and 15).

The committed plan loads, so it agrees with the registry, the syllabus files, the
golden cases and the batches; it holds what the roadmap promised (every item of the
2024 wishlist, of ROADMAP section 4 7.2's table and of the archived prototypes); and
the loader refuses each way it could come to say something untrue.
"""

from __future__ import annotations

import copy
import importlib.util
import re
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest

from pyeconomics import registry
from pyeconomics.core import DOMAINS
from pyeconomics.core.spec import Evidence

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import ModuleType

ROOT: Final = Path(__file__).resolve().parents[2]
SCRIPT: Final = ROOT / "scripts" / "web" / "syllabi.py"
PLAN: Final = ROOT / "syllabi" / "plan.toml"
ROADMAP: Final = ROOT / "docs" / "roadmap" / "ROADMAP.md"
PHASE: Final = ROOT / "docs" / "roadmap" / "phase07-roadmap.md"

#: Every item of the 2024 wishlist (``docs/roadmap*.rst`` on ``legacy/0.2.x``), by
#: page, with the entry that answers it.
WISHLIST: Final[dict[str, dict[str, str]]] = {
    "monetary policy": {
        "Taylor Rule": "macro.policy_rule",
        "Balanced Approach Rule": "macro.policy_rule",
        "First Difference Rule": "macro.policy_rule",
        "McCallum Rule": "macro.mccallum_rule",
        "Orphanides Rule": "macro.policy_rule",
        "Friedman Rule": "macro.friedman_rule",
        "Interest Rate Smoothing Models": "macro.policy_rule",
    },
    "quantity of money": {
        "Fisher Equation": "macro.quantity_theory",
        "Cambridge Equation": "macro.quantity_theory",
        "Velocity of Money Models": "macro.quantity_theory",
        "Quantity Theory of Money (QTM)": "macro.quantity_theory",
        "Money Demand Function (Md)": "macro.money_demand",
    },
    "exchange rates": {
        "Purchasing Power Parity (PPP)": "international.parity_conditions",
        "Interest Rate Parity (IRP)": "international.parity_conditions",
        "Monetary Models of Exchange Rates": "international.monetary_exchange_rate",
        "Portfolio Balance Models": "international.portfolio_balance",
        "Behavioral Equilibrium Exchange Rate (BEER)": (
            "international.behavioral_equilibrium_rate"
        ),
        "Fundamental Equilibrium Exchange Rate (FEER)": (
            "international.fundamental_equilibrium_rate"
        ),
    },
    "macroeconomic": {
        "IS-LM Model": "macro.is_lm",
        "AD-AS Model": "macro.aggregate_demand_supply",
        "Solow Growth Model": "macro.solow_growth",
        "New Keynesian Models": "macro.new_keynesian_model",
        "RBC (Real Business Cycle) Model": "macro.real_business_cycle",
        "DSGE (Dynamic Stochastic General Equilibrium) Models": (
            "macro.linear_dsge_solver"
        ),
    },
    "microeconomic": {
        "Supply and Demand Models": "micro.supply_demand",
        "Consumer Choice Theory": "micro.consumer_choice",
        "Production Theory": "micro.production_function",
        "Cost Functions": "micro.cost_curves",
        "Game Theory Models": "micro.nash_equilibrium",
        "Market Structure Models (Perfect Competition, Monopoly, Oligopoly)": (
            "micro.market_structure"
        ),
    },
    "discounted cash flow": {
        "Dividend Discount Model (DDM)": "equity.dividend_discount",
        "Free Cash Flow to Equity (FCFE)": "equity.free_cash_flow",
        "Free Cash Flow to Firm (FCFF)": "equity.free_cash_flow",
        "Net Present Value (NPV)": "corporate.capital_budgeting",
        "Internal Rate of Return (IRR)": "corporate.capital_budgeting",
        "Adjusted Present Value (APV)": "corporate.adjusted_present_value",
    },
    "financial": {
        "Capital Asset Pricing Model (CAPM)": "corporate.cost_of_capital",
        "Arbitrage Pricing Theory (APT)": "asset_pricing.arbitrage_pricing_theory",
        "Black-Scholes Option Pricing Model": "derivatives.black_scholes_merton",
        "Bond Valuation Models": "fixed_income.bond_pricing",
        "Credit Risk Models (e.g., Merton Model)": (
            "fixed_income.structural_credit_model"
        ),
        "Portfolio Optimization Models (e.g., Markowitz Model)": (
            "portfolio.mean_variance"
        ),
    },
    "fiscal policy": {
        "Taxation and Government Spending Models": "macro.fiscal_multiplier",
        "Budget Deficit Models": "macro.cyclical_balance",
        "Public Debt Models": "macro.debt_dynamics",
        "Fiscal Multiplier Models": "macro.fiscal_multiplier",
        "Laffer Curve": "macro.laffer_curve",
        "Ricardian Equivalence": "macro.ricardian_equivalence",
    },
    "other": {
        "Behavioral Economics Models": "micro.prospect_theory",
        "Agent-Based Models": "micro.agent_based_market",
        "Environmental Economics Models": "micro.pigouvian_tax",
        "International Trade Models (e.g., Heckscher-Ohlin Model)": (
            "international.factor_endowments"
        ),
        "Labor Market Models": "micro.labor_market_search",
        "Health Economics Models": "micro.health_demand",
    },
}

#: The archived prototypes (ROADMAP section 4 7.5; the ``archive/legacy-dev-0.2.6``
#: tag), with the entry each is reference material for.
PROTOTYPES: Final = {
    "quantity of money": "macro.quantity_theory",
    "discounted cash flow": "equity.forecast_valuation",
    "stock-to-flow and its regression variants": "alternatives.stock_to_flow",
    "Bitcoin factors": "alternatives.digital_asset_factors",
    "monetary-policy rules": "macro.policy_rule",
    "regression diagnostics": "econometrics.ols",
    "hypothesis tests": "foundations.hypothesis_tests",
    "normality tests": "foundations.normality_tests",
}

#: Each item of ROADMAP section 4 7.2's table, by the row it is in, with the entries
#: that answer it: in another domain where its batch builds it there.
TABLE: Final[dict[str, dict[str, tuple[str, ...]]]] = {
    "foundations": {
        "Day-count and compounding conventions": ("foundations.day_count_compounding",),
        "Ledoit-Wolf shrinkage": ("foundations.covariance_shrinkage",),
        "PCA": ("foundations.principal_components",),
        "root-finding and optimizers": (
            "foundations.root_finding",
            "foundations.minimization",
        ),
        "Sobol sequences": ("foundations.quasi_random",),
        "correlated paths": ("foundations.correlated_paths",),
        "bootstrap intervals": ("foundations.bootstrap_intervals",),
    },
    "econometrics": {
        "WLS/FGLS": ("econometrics.weighted_least_squares",),
        "IV/2SLS with weak-IV tests": ("econometrics.instrumental_variables",),
        "GMM": ("econometrics.generalized_moments",),
        "panel FE/RE with Hausman": ("econometrics.panel_regression",),
        "clustered and Driscoll-Kraay errors": ("econometrics.clustered_errors",),
        "DiD and event studies": (
            "econometrics.difference_in_differences",
            "econometrics.event_study",
        ),
        "RD": ("econometrics.regression_discontinuity",),
        "logit/probit": (
            "econometrics.logistic_regression",
            "econometrics.probit_model",
        ),
        "Poisson": ("econometrics.count_regression",),
        "Tobit/Heckman": (
            "econometrics.censored_regression",
            "econometrics.selection_model",
        ),
        "quantile regression": ("econometrics.quantile_regression",),
        "unit-root tests": ("econometrics.stationarity_tests",),
        "Granger": ("econometrics.granger_causality",),
        "SVAR": ("econometrics.structural_var",),
        "VECM": ("econometrics.vector_error_correction",),
        "local projections": ("econometrics.local_projections",),
        "Markov switching": ("econometrics.markov_switching",),
        "Kalman models": ("econometrics.state_space_model",),
        "dynamic-factor nowcasting": ("econometrics.dynamic_factor_nowcast",),
        "break tests": ("econometrics.structural_breaks",),
        "LASSO": ("econometrics.penalized_regression",),
        "double ML": ("econometrics.double_machine_learning",),
    },
    "macro": {
        "NK 3-equation simulator": ("macro.new_keynesian_model",),
        "IS-LM": ("macro.is_lm",),
        "AD-AS": ("macro.aggregate_demand_supply",),
        "Ramsey": ("macro.ramsey_growth",),
        "OLG": ("macro.overlapping_generations",),
        "RBC": ("macro.real_business_cycle",),
        "fiscal multipliers": (
            "macro.fiscal_multiplier",
            "macro.fiscal_multiplier_path",
        ),
        "Beveridge curve": ("macro.beveridge_curve",),
        "Sahm rule": ("macro.sahm_rule",),
        "quantity theory": ("macro.quantity_theory",),
        "breakeven inflation": (
            "fixed_income.inflation_breakeven",
            "macro.inflation_expectations",
        ),
        "Kalman NAIRU": ("macro.nairu_filter",),
        "term premia": ("macro.term_premium",),
        "McCallum / Orphanides / Friedman rules": (
            "macro.mccallum_rule",
            "macro.policy_rule",
            "macro.friedman_rule",
        ),
        "Laubach-Williams port": ("macro.natural_rate_filter",),
    },
    "international": {
        "Mundell-Fleming": ("international.mundell_fleming",),
        "Dornbusch overshooting": ("international.exchange_rate_overshooting",),
        "monetary and portfolio-balance FX models": (
            "international.monetary_exchange_rate",
            "international.portfolio_balance",
        ),
        "BEER/FEER": (
            "international.behavioral_equilibrium_rate",
            "international.fundamental_equilibrium_rate",
        ),
        "balance of payments and NIIP": (
            "international.balance_of_payments",
            "international.net_investment_position",
        ),
        "REER/NEER": ("international.effective_exchange_rate",),
        "carry trade": ("international.carry_trade",),
    },
    "micro": {
        "Elasticities and deadweight loss": ("micro.elasticity", "micro.surplus"),
        "Cobb-Douglas/CES": ("micro.production_function",),
        "Cournot/Bertrand/Stackelberg": ("micro.oligopoly",),
        "monopoly pricing": ("micro.monopoly_pricing",),
        "HHI and Lerner": ("micro.market_concentration",),
        "Nash solver": ("micro.nash_equilibrium",),
        "auctions": ("micro.auctions",),
        "Pigouvian tax": ("micro.pigouvian_tax",),
        "prospect theory": ("micro.prospect_theory",),
        "β-δ discounting": ("micro.quasi_hyperbolic_discounting",),
        "herding measures": ("micro.herding_measures",),
    },
    "accounting": {
        "Inventory conversions": ("accounting.inventory_valuation",),
        "depreciation": ("accounting.depreciation",),
        "deferred tax": ("accounting.deferred_tax",),
        "diluted EPS": ("accounting.earnings_per_share",),
        "leases": ("accounting.leases",),
        "pensions": ("accounting.pension",),
        "FX translation": ("accounting.currency_translation",),
        "consolidation": ("accounting.business_combination",),
        "accrual ratios": ("accounting.earnings_quality",),
        "bank capital": ("accounting.financial_institutions",),
    },
    "corporate": {
        "Modigliani-Miller I/II": ("corporate.modigliani_miller",),
        "APV": ("corporate.adjusted_present_value",),
        "trade-off optimum": ("corporate.tradeoff_capital_structure",),
        "cash conversion cycle": ("corporate.working_capital",),
        "payout effects": ("corporate.dividend_policy", "corporate.share_repurchase"),
        "M&A exchange ratios": ("corporate.merger_exchange_ratio",),
        "real options": ("corporate.real_options",),
        "EVA": ("corporate.economic_value_added",),
        "LBO math": ("alternatives.leveraged_buyout",),
    },
    "equity": {
        "Residual income": ("equity.residual_income",),
        "justified multiples": ("equity.justified_multiples",),
        "private-company discounts": ("equity.private_company_discounts",),
        "ERP build-ups (Grinold-Kroner, Singer-Terhaar)": (
            "equity.risk_premium_buildup",
            "portfolio.asset_class_returns",
            "portfolio.singer_terhaar",
        ),
        "index weighting": ("equity.index_construction",),
        "three-stage DDM": ("equity.multistage_dividend",),
    },
    "fixed_income": {
        "FRN discount margin": ("fixed_income.floating_rate_note",),
        "G/I/Z-spreads": ("fixed_income.yield_spreads",),
        "roll-down": ("fixed_income.horizon_return",),
        "immunization": ("fixed_income.immunization",),
        "futures hedging and CTD": (
            "derivatives.duration_futures_hedge",
            "fixed_income.bond_futures",
        ),
        "MBS prepayment": ("fixed_income.mortgage_prepayment",),
        "ABS waterfalls": ("fixed_income.tranche_waterfall",),
        "TIPS breakevens": ("fixed_income.inflation_breakeven",),
        "Vasicek/CIR/Ho-Lee/Hull-White/BDT trees": (
            "fixed_income.vasicek_model",
            "fixed_income.cox_ingersoll_ross",
            "fixed_income.ho_lee_model",
            "fixed_income.hull_white",
            "fixed_income.black_derman_toy",
        ),
        "convertibles": ("fixed_income.convertible_bond",),
        "Merton distance to default": ("fixed_income.structural_credit_model",),
        "CDS hazard bootstrapping": ("fixed_income.hazard_rate_bootstrap",),
        "CreditMetrics": ("fixed_income.credit_migration_loss",),
        "Basel IRB": ("fixed_income.internal_ratings_capital",),
        "CVA": (
            "fixed_income.credit_valuation_adjustment",
            "fixed_income.simulated_cva",
        ),
    },
    "derivatives": {
        "Bachelier": ("derivatives.bachelier_model",),
        "American approximations": ("derivatives.american_approximation",),
        "trinomial and Crank-Nicolson": (
            "derivatives.trinomial_tree",
            "derivatives.finite_difference",
        ),
        "Longstaff-Schwartz": ("derivatives.least_squares_monte_carlo",),
        "barrier/Asian/lookback/digital options": (
            "derivatives.barrier_option",
            "derivatives.asian_option",
            "derivatives.lookback_option",
            "derivatives.digital_option",
        ),
        "Heston": ("derivatives.heston_model",),
        "SABR": ("derivatives.sabr_model",),
        "Dupire": ("derivatives.local_volatility",),
        "jump-diffusion": ("derivatives.jump_diffusion",),
        "variance swaps and VIX replication": (
            "derivatives.variance_swap",
            "derivatives.volatility_index",
        ),
        "strategy payoffs": (
            "derivatives.covered_positions",
            "derivatives.option_spreads",
            "derivatives.straddles",
            "derivatives.calendar_spread",
        ),
        "caps/floors/swaptions": ("derivatives.caps_floors", "derivatives.swaption"),
    },
    "alternatives": {
        "IRR/TVPI/DPI/RVPI and J-curve": ("alternatives.fund_performance",),
        "Takahashi-Alexander pacing": ("alternatives.commitment_pacing",),
        "VC method": ("alternatives.venture_capital_method",),
        "fee waterfalls": (
            "alternatives.carried_interest_waterfall",
            "alternatives.hedge_fund_fees",
        ),
        "return unsmoothing": ("alternatives.return_unsmoothing",),
        "REIT NAV and FFO/AFFO": ("alternatives.reit_valuation",),
        "commodity return decomposition": ("alternatives.commodity_futures_return",),
        "NVT/MVRV": ("alternatives.network_value_ratios",),
        "AMM math": ("alternatives.automated_market_maker",),
        "stock-to-flow kept as `rejected`": ("alternatives.stock_to_flow",),
    },
    "portfolio": {
        "Resampled and robust MVO": (
            "portfolio.resampled_frontier",
            "portfolio.robust_mean_variance",
        ),
        "surplus/LDI optimization": ("portfolio.surplus_optimization",),
        "CVaR optimization": ("portfolio.cvar_optimization",),
        "maximum diversification": ("portfolio.maximum_diversification",),
        "rebalancing bands": ("portfolio.rebalancing_bands",),
        "CPPI": ("portfolio.constant_proportion_insurance",),
        "goals-based Monte Carlo": ("portfolio.goals_simulation",),
        "after-tax returns and asset location": (
            "portfolio.after_tax_return",
            "portfolio.asset_location",
        ),
        "human capital": ("portfolio.human_capital",),
        "execution cost models": ("portfolio.trading_costs",),
    },
    "asset_pricing": {
        "APT and macro factors": (
            "asset_pricing.arbitrage_pricing_theory",
            "asset_pricing.macro_factor_model",
        ),
        "q-factor": ("asset_pricing.q_factor_model",),
        "BAB/QMJ": (
            "asset_pricing.betting_against_beta",
            "asset_pricing.quality_minus_junk",
        ),
        "Hansen-Jagannathan bounds": ("asset_pricing.hansen_jagannathan_bounds",),
        "portfolio sorts": ("asset_pricing.portfolio_sorts",),
        "beta adjustments": ("asset_pricing.beta_adjustments",),
        "the Open Source Asset Pricing anomaly library": (
            "asset_pricing.anomaly_portfolios",
        ),
    },
    "risk": {
        "Filtered historical simulation": ("risk.filtered_historical_simulation",),
        "EVT": ("risk.peaks_over_threshold", "risk.block_maxima"),
        "component and incremental VaR": ("risk.component_value_at_risk",),
        "stress-scenario engine": ("risk.stress_scenarios",),
        "liquidity-adjusted VaR": ("risk.liquidity_adjusted_var",),
        "LCR/NSFR": ("risk.liquidity_coverage",),
        "operational-risk LDA": ("risk.operational_loss_distribution",),
        "FRTB ES": ("risk.liquidity_horizon_shortfall",),
        "DCC-GARCH": ("risk.dynamic_correlation",),
        "copulas": ("risk.copula_dependence",),
        "EE/PFE": ("risk.exposure_profile",),
        "EVE/NII": ("risk.economic_value_of_equity", "risk.net_interest_income"),
    },
    "performance": {
        "Attribution linking (Carino, Menchero, GRAP)": (
            "performance.brinson_attribution",
            "performance.attribution_linking",
        ),
        "fixed-income attribution": ("performance.fixed_income_attribution",),
        "returns-based style analysis": ("performance.style_analysis",),
        "Omega/Kappa": ("performance.downside_ratios",),
        "drawdown statistics": ("performance.drawdown_statistics",),
        "PME variants": ("performance.public_market_equivalent",),
        "composite dispersion": ("performance.composite_dispersion",),
    },
}


def _load() -> ModuleType:
    name = "syllabi_plan_test"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


loader = _load()


@pytest.fixture(scope="module")
def plan() -> Any:  # noqa: ANN401 - a syllabi.Plan, loaded by path
    return loader.load_plan()


@pytest.fixture(scope="module")
def facts() -> tuple[dict[str, Any], tuple[Any, ...]]:
    """The registry's side and the syllabus files, read once."""
    return loader.registered_models(), loader.load()


def document() -> dict[str, Any]:
    return tomllib.loads(PLAN.read_text(encoding="utf-8"))


def entry(document: dict[str, Any], name: str) -> dict[str, Any]:
    found: dict[str, Any] = next(e for e in document["entries"] if e["id"] == name)
    return found


def problems(
    document: dict[str, Any], facts: tuple[dict[str, Any], tuple[Any, ...]]
) -> list[str]:
    models, syllabi = facts
    found: list[str] = loader.check_plan(document, models=models, syllabi=syllabi)
    return found


# --- the committed plan ------------------------------------------------------------


def test_the_plan_loads_and_lists_every_registered_model(plan: Any) -> None:  # noqa: ANN401
    built = {e.id for e in plan.entries if e.status != "planned"}
    assert built == set(registry.ids())
    assert all(
        e.batch is None and e.deferred is None for e in plan.entries[: len(built)]
    )


def test_a_batch_holds_at_most_twenty_entries_of_its_domains(plan: Any) -> None:  # noqa: ANN401
    for step, domains in loader.BATCHES.items():
        entries = plan.batch(step)
        assert 0 < len(entries) <= loader.MAX_BATCH == 20, step
        assert {e.domain for e in entries} <= set(domains), step


def test_the_batches_are_the_roadmaps() -> None:
    headings = re.findall(
        r"^## Step (\d+) \S+ (7[CDE]) (.+)$", PHASE.read_text("utf-8"), re.MULTILINE
    )
    steps = {int(n) for n, _, title in headings if not title.startswith("Release")}
    assert steps == set(loader.BATCHES)
    releases = {int(n) for n, _, title in headings if title.startswith("Release")}
    assert releases == set(loader.RELEASES)
    assert {d for domains in loader.BATCHES.values() for d in domains} == set(DOMAINS)


def test_the_schemas_evidence_words_are_cores() -> None:
    import json  # noqa: PLC0415

    schema = json.loads(loader.PLAN_SCHEMA.read_bytes())
    words = schema["$defs"]["entry"]["properties"]["evidence"]["enum"]
    assert set(words) == {status.value for status in Evidence}


def test_every_target_is_planned_and_every_family_comes_before_its_release(
    plan: Any,  # noqa: ANN401
) -> None:
    for target in plan.targets:
        entries = plan.of(target.id)
        assert entries, target.id
        assert all(e.deferred is None for e in entries), target.id
        assert all(e.batch < target.release for e in entries if e.batch), target.id


def test_a_target_without_a_syllabus_file_is_an_uncleared_programs(plan: Any) -> None:  # noqa: ANN401
    files = {path.stem for path in loader.SYLLABI.glob("*.toml")}
    for target in plan.targets:
        if target.syllabus is None:
            assert target.id not in files | set(loader.CLEARED)


def test_every_wishlist_item_and_prototype_has_an_entry(plan: Any) -> None:  # noqa: ANN401
    known = {e.id for e in plan.entries}
    items = {
        f"{page}: {item}": e
        for page, row in WISHLIST.items()
        for item, e in row.items()
    }
    assert len(items) == 54
    assert {item for item, e in items.items() if e not in known} == set()
    assert {item for item, e in PROTOTYPES.items() if e not in known} == set()


def test_every_item_of_the_parents_domain_table_has_an_entry(plan: Any) -> None:  # noqa: ANN401
    known = {e.id for e in plan.entries}
    text = ROADMAP.read_text("utf-8").split("#### 7.2 Domain batches")[1]
    text = text.split("#### 7.3 ")[0]
    rows = re.findall(r"^\| `(\w+)` +\| (.+?) +\|$", text, re.MULTILINE)
    table = {domain: re.split(r"[,;] (?![^(]*\))", items) for domain, items in rows}
    assert list(table) == list(TABLE)
    assert set(table) == set(DOMAINS)
    for domain, items in table.items():
        assert items == list(TABLE[domain]), domain
    missing = {
        name for row in TABLE.values() for names in row.values() for name in names
    } - known
    assert missing == set()


def test_stock_to_flow_is_built_last_and_as_rejected(plan: Any) -> None:  # noqa: ANN401
    (found,) = [e for e in plan.entries if e.id == "alternatives.stock_to_flow"]
    assert (found.batch, found.evidence) == (44, "rejected")


def test_the_file_names_no_program_even_in_a_comment() -> None:
    assert loader._MARK.search(PLAN.read_text("utf-8")) is None  # noqa: SLF001


# --- what the loader refuses -------------------------------------------------------


def test_the_committed_document_has_no_problem(
    facts: tuple[dict[str, Any], tuple[Any, ...]],
) -> None:
    assert problems(document(), facts) == []


def _registered_as_planned(d: dict[str, Any]) -> None:
    found = entry(d, "macro.policy_rule")
    found.update(status="planned", batch=41)


def _planned_as_implemented(d: dict[str, Any]) -> None:
    found = entry(d, "macro.sahm_rule")
    found["status"] = "implemented"
    del found["batch"]


def _verified_with_a_gap(d: dict[str, Any]) -> None:
    entry(d, "fixed_income.duration")["status"] = "verified"


def _a_stale_check(d: dict[str, Any]) -> None:
    entry(d, "fixed_income.duration")["checks"][0]["model_version"] = 1


def _an_unknown_case(d: dict[str, Any]) -> None:
    entry(d, "fixed_income.duration")["checks"][0]["cases"] = ["no_such_case"]


def _twenty_one(d: dict[str, Any]) -> None:
    for i in range(20):
        d["entries"].append(
            {
                "id": f"macro.extra_{i}",
                "title": "Extra",
                "evidence": "standard",
                "status": "planned",
                "batch": 41,
            }
        )


REFUSED: Final[dict[str, tuple[Callable[[dict[str, Any]], object], str]]] = {
    "a registered model missing": (
        lambda d: d["entries"].remove(entry(d, "macro.policy_rule")),
        "macro.policy_rule is registered but not in the plan",
    ),
    "a registered model still planned": (
        _registered_as_planned,
        "macro.policy_rule is registered, so it is not planned",
    ),
    "a planned family called implemented": (
        _planned_as_implemented,
        "macro.sahm_rule is implemented but not registered",
    ),
    "verified with an unchecked case": (
        _verified_with_a_gap,
        "fixed_income.duration: verified, but no check covers three_year_bond",
    ),
    "a check of an older version": (_a_stale_check, "check it again"),
    "a case the model does not have": (
        _an_unknown_case,
        "'no_such_case' is not one of its golden cases",
    ),
    "another title than the model's": (
        lambda d: entry(d, "macro.policy_rule").update(title="Rules"),
        "macro.policy_rule: its model's title is 'Monetary-policy rules'",
    ),
    "another evidence than the model's": (
        lambda d: entry(d, "macro.policy_rule").update(evidence="contested"),
        "macro.policy_rule: its model's evidence is 'practitioner'",
    ),
    "topics the syllabus files do not map": (
        lambda d: entry(d, "macro.policy_rule")["topics"].pop(),
        "macro.policy_rule: its topics are not those the syllabus files map",
    ),
    "more than twenty in a batch": (_twenty_one, "over the 20 a batch may hold"),
    "a release step as a batch": (
        lambda d: entry(d, "macro.sahm_rule").update(batch=45),
        "macro.sahm_rule: Step 45 is no batch of macro",
    ),
    "another domain's batch": (
        lambda d: entry(d, "macro.sahm_rule").update(batch=44),
        "macro.sahm_rule: Step 44 is no batch of macro",
    ),
    "a batch after its target's release": (
        lambda d: entry(d, "fixed_income.repo").update(batch=37),
        "fixed_income.repo: target 'analyst-program-2027' needs it by Step 35",
    ),
    "an unknown topic": (
        lambda d: entry(d, "fixed_income.repo")["topics"].append(
            "analyst-program-2027:l9-none"
        ),
        "names topic 'analyst-program-2027:l9-none', not declared",
    ),
    "an unknown target": (
        lambda d: entry(d, "macro.sahm_rule").update(targets=["no-such-target"]),
        "macro.sahm_rule counts towards 'no-such-target', not declared",
    ),
    "a target's topic without the target": (
        lambda d: entry(d, "fixed_income.repo").update(targets=["risk-program-part-2"]),
        "fixed_income.repo: its topics and target 'analyst-program-2027' disagree",
    ),
    "a target's topic with no entry and no reason": (
        lambda d: d["unserved"].remove(
            next(u for u in d["unserved"] if u["topic"].endswith("2027:l1-ethics"))
        ),
        "topic 'analyst-program-2027:l1-ethics' has no entry and no reason",
    ),
    "a topic both served and unserved": (
        lambda d: d["unserved"].append(
            {"topic": "analyst-program-2027:l1-economics", "reason": "None."}
        ),
        "topic 'analyst-program-2027:l1-economics' is both served and unserved",
    ),
    "a target for a syllabus with no file": (
        lambda d: d["targets"][0].update(syllabus="no-such-file"),
        "names syllabus 'no-such-file', which has no file",
    ),
    "a target no release completes": (
        lambda d: d["targets"][0].update(release=34),
        "Step 34 releases no wave",
    ),
    "an entry twice": (
        lambda d: d["entries"].append(copy.deepcopy(entry(d, "macro.sahm_rule"))),
        "entry 'macro.sahm_rule' is listed twice",
    ),
    "a deferred family a target needs": (
        lambda d: entry(d, "micro.health_demand").update(
            targets=["risk-program-part-2"]
        ),
        "micro.health_demand: target 'risk-program-part-2' needs it by Step 45",
    ),
}


@pytest.mark.parametrize("change", REFUSED)
def test_the_loader_refuses(
    change: str, facts: tuple[dict[str, Any], tuple[Any, ...]]
) -> None:
    edit, message = REFUSED[change]
    broken = document()
    edit(broken)
    found = problems(broken, facts)
    assert any(message in problem for problem in found), found


def _an_oracle_without_a_library(d: dict[str, Any]) -> None:
    del entry(d, "fixed_income.duration")["checks"][0]["library"]


SHAPES: Final[dict[str, Callable[[dict[str, Any]], object]]] = {
    "an id of three parts": lambda d: entry(d, "macro.sahm_rule").update(
        id="macro.rules.sahm"
    ),
    "a title over eighty characters": lambda d: entry(d, "macro.sahm_rule").update(
        title="x" * 81
    ),
    "a reason over two hundred characters": lambda d: entry(
        d, "micro.health_demand"
    ).update(deferred="x" * 201),
    "a batch and a reason to wait": lambda d: entry(d, "macro.sahm_rule").update(
        deferred="Later."
    ),
    "a planned entry with neither": lambda d: entry(d, "macro.sahm_rule").pop("batch"),
    "a built entry with a batch": lambda d: entry(d, "macro.policy_rule").update(
        batch=41
    ),
    "a verified entry with no check": lambda d: entry(d, "macro.policy_rule").update(
        status="verified"
    ),
    "a planned entry with a check": lambda d: entry(d, "macro.sahm_rule").update(
        checks=entry(d, "fixed_income.duration")["checks"]
    ),
    "an oracle with no library": _an_oracle_without_a_library,
    "an unknown field": lambda d: entry(d, "macro.sahm_rule").update(note="x"),
}


@pytest.mark.parametrize("shape", SHAPES)
def test_the_schema_refuses(
    shape: str, facts: tuple[dict[str, Any], tuple[Any, ...]]
) -> None:
    broken = document()
    SHAPES[shape](broken)
    assert problems(broken, facts)


@pytest.mark.parametrize("mark", loader.MARKS)
def test_no_part_of_the_plan_carries_a_mark(
    mark: str, facts: tuple[dict[str, Any], tuple[Any, ...]]
) -> None:
    for change in (
        lambda d: entry(d, "macro.sahm_rule").update(title=f"For {mark.upper()}"),
        lambda d: entry(d, "macro.sahm_rule").update(id=f"macro.{mark}_rule"),
        lambda d: d["targets"][0].update(id=f"{mark}-program"),
        lambda d: entry(d, "micro.health_demand").update(deferred=f"{mark} first."),
    ):
        broken = document()
        change(broken)
        assert any("carries a mark" in p for p in problems(broken, facts))


def test_a_model_whose_every_case_is_checked_is_verified(
    facts: tuple[dict[str, Any], tuple[Any, ...]],
) -> None:
    models, _ = facts
    whole = document()
    found = entry(whole, "fixed_income.duration")
    found["checks"][0]["cases"] = list(models["fixed_income.duration"].cases)
    assert problems(whole, facts) == [
        "fixed_income.duration: every golden case is checked, so it is verified"
    ]
    found["status"] = "verified"
    assert problems(whole, facts) == []


def test_an_evaluator_covers_what_a_library_does_not(
    facts: tuple[dict[str, Any], tuple[Any, ...]],
) -> None:
    models, _ = facts
    whole = document()
    found = entry(whole, "fixed_income.duration")
    done = set(found["checks"][0]["cases"])
    model = models["fixed_income.duration"]
    found["checks"].append(
        {
            "kind": "evaluator",
            "evaluator": "another model",
            "date": "2026-12-27",
            "model_version": model.version,
            "cases": [case for case in model.cases if case not in done],
        }
    )
    found["status"] = "verified"
    assert problems(whole, facts) == []


def test_load_plan_names_the_file_and_lists_every_problem(
    facts: tuple[dict[str, Any], tuple[Any, ...]], tmp_path: Path
) -> None:
    models, syllabi = facts
    copied = tmp_path / "plan.toml"
    text = PLAN.read_text("utf-8").replace(
        'id = "macro.sahm_rule"', 'id = "macro.is_lm"'
    )
    copied.write_bytes(text.encode("utf-8"))
    with pytest.raises(loader.SyllabusError, match=r"plan\.toml: entry 'macro\.is_lm'"):
        loader.load_plan(copied, models=models, syllabi=syllabi)
