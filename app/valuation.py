"""DCF, project appraisal, sensitivity and Monte Carlo valuation utilities."""
from __future__ import annotations

import math
import numpy as np
import numpy_financial as npf


def _finite_number(value: float, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number") from None

    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")

    return number


def _validate_cash_flows(values: list[float], name: str) -> list[float]:
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{name} must contain at least one value")

    return [_finite_number(value, f"{name}[{i}]") for i, value in enumerate(values)]


def dcf_valuation(
    ufcf: list[float],
    wacc: float,
    terminal_growth: float,
    debt: float = 0.0,
    cash: float = 0.0,
) -> dict:
    """Calculate enterprise and equity value using an FCFF DCF."""
    cash_flows = _validate_cash_flows(ufcf, "UFCF")
    wacc = _finite_number(wacc, "WACC")
    terminal_growth = _finite_number(terminal_growth, "Terminal growth")
    debt = _finite_number(debt, "Debt")
    cash = _finite_number(cash, "Cash")

    if wacc <= -1:
        raise ValueError("WACC must be greater than -100%")
    if terminal_growth <= -1:
        raise ValueError("Terminal growth must be greater than -100%")
    if wacc <= terminal_growth:
        raise ValueError("WACC must be greater than terminal growth")

    discount_factors = [(1 + wacc) ** (i + 1) for i in range(len(cash_flows))]
    if any(not math.isfinite(x) or x <= 0 for x in discount_factors):
        raise ValueError("WACC produces invalid discount factors")

    terminal_value = cash_flows[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_explicit = [
        cf / factor for cf, factor in zip(cash_flows, discount_factors)
    ]
    pv_terminal = terminal_value / discount_factors[-1]
    ev = sum(pv_explicit) + pv_terminal
    equity = ev - debt + cash

    if not all(math.isfinite(x) for x in (terminal_value, pv_terminal, ev, equity)):
        raise ValueError("DCF produced a non-finite valuation")

    return {
        "enterprise_value": ev,
        "equity_value": equity,
        "terminal_value": terminal_value,
        "pv_explicit_cash_flows": sum(pv_explicit),
        "pv_terminal_value": pv_terminal,
        "terminal_value_share_pct": (
            pv_terminal / ev * 100 if abs(ev) > 1e-12 else None
        ),
        "discounted_cash_flows": pv_explicit,
    }


def project_metrics(
    initial_investment: float,
    project_cash_flows: list[float],
    discount_rate: float,
) -> dict:
    """Calculate NPV, IRR, profitability index and simple payback."""
    initial_investment = _finite_number(initial_investment, "Initial investment")
    discount_rate = _finite_number(discount_rate, "Discount rate")
    cash_flows = _validate_cash_flows(project_cash_flows, "Project cash flows")

    if initial_investment <= 0:
        raise ValueError("Initial investment must be greater than zero")
    if discount_rate <= -1:
        raise ValueError("Discount rate must be greater than -100%")

    flows = [-initial_investment] + cash_flows
    npv = float(npf.npv(discount_rate, flows))
    irr_raw = npf.irr(flows)
    irr = (
        float(irr_raw)
        if irr_raw is not None and np.isfinite(irr_raw)
        else None
    )

    profitability_index = (npv + initial_investment) / initial_investment

    cumulative = 0.0
    payback = None
    for i, cf in enumerate(cash_flows, start=1):
        previous = cumulative
        cumulative += cf
        if cumulative >= initial_investment and cf > 0:
            payback = (i - 1) + (initial_investment - previous) / cf
            break

    return {
        "cash_flows_including_initial": flows,
        "npv": npv,
        "irr": irr,
        "profitability_index": profitability_index,
        "simple_payback_years": payback,
        "decision": "ACCEPT" if npv > 0 else "REJECT",
        "decision_basis": (
            "NPV at the supplied discount rate; review IRR for "
            "non-conventional cash flows."
        ),
    }


def sensitivity_grid(
    ufcf: list[float],
    base_wacc: float,
    base_growth: float,
) -> dict:
    """Calculate enterprise value across WACC and terminal-growth cases."""
    cash_flows = _validate_cash_flows(ufcf, "UFCF")
    base_wacc = _finite_number(base_wacc, "Base WACC")
    base_growth = _finite_number(base_growth, "Base terminal growth")

    if base_wacc <= -1 or base_growth <= -1:
        raise ValueError("WACC and terminal growth must be greater than -100%")
    if base_wacc <= base_growth:
        raise ValueError("Base WACC must be greater than base terminal growth")

    waccs = sorted(
        set(round(max(-0.5, base_wacc + d), 4)
            for d in (-0.02, -0.01, 0, 0.01, 0.02))
    )
    growths = sorted(
        set(round(base_growth + d, 4) for d in (-0.01, 0, 0.01))
    )

    rows = []
    for growth in growths:
        row = {"terminal_growth_pct": growth * 100, "values": []}
        for wacc in waccs:
            if wacc <= growth or growth <= -1 or wacc <= -1:
                row["values"].append(None)
            else:
                result = dcf_valuation(cash_flows, wacc, growth)
                row["values"].append(result["enterprise_value"])
        rows.append(row)

    return {
        "wacc_pct": [x * 100 for x in waccs],
        "rows": rows,
    }


def monte_carlo_dcf(
    ufcf: list[float],
    wacc: float,
    growth: float,
    simulations: int = 2000,
    seed: int = 42,
) -> dict:
    """
    Illustrative correlated Monte Carlo DCF.

    Shared business shocks affect every forecast year's FCFF and terminal
    growth. Annual shocks add year-specific variation.

    WACC is terminal growth plus a positive lognormal spread, ensuring
    valid rate combinations by construction. Distributions are illustrative,
    not empirically calibrated.
    """
    cash_flows = _validate_cash_flows(ufcf, "UFCF")
    wacc = _finite_number(wacc, "WACC")
    growth = _finite_number(growth, "Terminal growth")

    if wacc <= -1 or growth <= -1 or wacc <= growth:
        raise ValueError("Require WACC > terminal growth > -100%")

    if isinstance(simulations, bool) or not isinstance(simulations, int):
        raise ValueError("Simulations must be a positive integer")
    if simulations < 1:
        raise ValueError("Simulations must be a positive integer")

    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("Seed must be an integer")

    shared_sigma = 0.08
    annual_sigma = 0.04
    growth_sigma = 0.005
    spread_log_sigma = 0.20
    base_spread = wacc - growth

    # Draw shocks in batches and value all scenarios with NumPy. This avoids
    # thousands of Python-level calls to dcf_valuation while preserving the
    # same scenario assumptions and a deterministic seed.
    rng = np.random.default_rng(seed)
    business_shocks = rng.normal(size=simulations)
    spread_shocks = rng.normal(size=simulations)
    annual_shocks = rng.normal(size=(simulations, len(cash_flows)))

    simulated_growth = np.maximum(
        growth + growth_sigma * business_shocks,
        -0.95,
    )
    simulated_spread = base_spread * np.exp(
        spread_log_sigma * spread_shocks
        - 0.5 * spread_log_sigma ** 2
    )
    simulated_wacc = simulated_growth + simulated_spread

    shared_component = (
        shared_sigma * business_shocks
        - 0.5 * shared_sigma ** 2
    )
    cash_flow_array = np.asarray(cash_flows, dtype=float)
    simulated_flows = cash_flow_array[None, :] * np.exp(
        shared_component[:, None]
        + annual_sigma * annual_shocks
        - 0.5 * annual_sigma ** 2
    )

    periods = np.arange(1, len(cash_flows) + 1, dtype=float)
    discount_factors = np.power(1.0 + simulated_wacc[:, None], periods)
    pv_explicit = np.sum(simulated_flows / discount_factors, axis=1)
    terminal_values = (
        simulated_flows[:, -1] * (1.0 + simulated_growth)
        / (simulated_wacc - simulated_growth)
    )
    pv_terminal = terminal_values / discount_factors[:, -1]
    array = pv_explicit + pv_terminal

    if not np.all(np.isfinite(array)):
        raise ValueError("Monte Carlo produced non-finite valuations")

    return {
        "requested_simulations": simulations,
        "simulations_used": int(len(array)),
        "simulations_rejected": 0,
        "rejection_rate_pct": 0.0,
        "simulation_status": "Completed",
        "distribution_basis": "Correlated illustrative distributions",
        "assumptions": {
            "shared_cash_flow_volatility_pct": shared_sigma * 100,
            "annual_cash_flow_volatility_pct": annual_sigma * 100,
            "terminal_growth_volatility_pct": growth_sigma * 100,
            "wacc_growth_spread_log_volatility": spread_log_sigma,
            "base_wacc_growth_spread_pct": base_spread * 100,
            "growth_floor_pct": -95.0,
        },
        "methodology": (
            "Correlated illustrative simulation: shared business shocks "
            "affect annual FCFF and terminal growth; annual shocks add "
            "year-specific variation. WACC is terminal growth plus a "
            "positive lognormal spread. Assumptions are not empirically "
            "calibrated."
        ),
        "p10_enterprise_value": float(np.percentile(array, 10)),
        "median_enterprise_value": float(np.percentile(array, 50)),
        "p90_enterprise_value": float(np.percentile(array, 90)),
        "mean_enterprise_value": float(np.mean(array)),
    }
