"""Unit tests for FX pip-value mechanics and quote-currency conversion."""

from __future__ import annotations

# pylint: disable=missing-function-docstring

import pytest

from bh_ftmo.backtest.pip_value import pip_value_in_account_ccy, quote_to_account_rate
from bh_ftmo.backtest.types import PairSpec

def test_pip_value_in_account_currency_uses_quote_conversion():
    pair = PairSpec(symbol="EUR_GBP", pip_size=0.0001, contract_size=100_000)
    assert pip_value_in_account_ccy(pair, "USD", quote_to_account_rate=1.25) == pytest.approx(12.5)



def test_quote_to_account_rate_direct_quote_currency_match():
    assert quote_to_account_rate("EUR_USD", "USD", {"EUR_USD": 1.10}) == pytest.approx(1.0)


def test_quote_to_account_rate_supports_configured_usd_commodity():
    assert quote_to_account_rate("XAU_USD", "USD", {"XAU_USD": 2350.0}) == pytest.approx(1.0)


def test_pip_value_uses_explicit_commodity_dollars_per_pip():
    pair = PairSpec(
        symbol="XAU_USD",
        pip_size=0.01,
        contract_size=100,
        instrument_type="commodity",
        dollar_per_pip_per_lot=1.0,
    )
    assert pip_value_in_account_ccy(pair, "USD", quote_to_account_rate=1.0) == pytest.approx(1.0)



def test_quote_to_account_rate_inverts_usd_base_pair():
    rate = quote_to_account_rate("USD_JPY", "USD", {"USD_JPY": 150.0})
    assert rate == pytest.approx(1.0 / 150.0)



def test_quote_to_account_rate_resolves_cross_via_graph():
    rate = quote_to_account_rate(
        "AUD_NZD",
        "USD",
        {
            "AUD_NZD": 1.0800,
            "NZD_USD": 0.6000,
        },
    )
    assert rate == pytest.approx(0.6000)



def test_quote_to_account_rate_raises_without_path():
    with pytest.raises(ValueError, match="no quote-to-account conversion path"):
        quote_to_account_rate("EUR_GBP", "USD", {"EUR_CHF": 0.95})



def test_pip_value_round_trips_through_the_implied_spot_rate():
    """A $/pip/lot figure and the spot rate it implies give back the same pip value."""
    spec = PairSpec(symbol="USD_CAD", pip_size=0.0001, contract_size=100_000)
    dollars_per_pip = 7.21
    implied_spot = 0.0001 * 100_000 / dollars_per_pip
    rate = quote_to_account_rate("USD_CAD", "USD", {"USD_CAD": implied_spot})
    assert pip_value_in_account_ccy(spec, "USD", rate) == pytest.approx(dollars_per_pip, rel=1e-6)
