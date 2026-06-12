from salento_search import pricing


def test_lecce_city_uses_fixed_price():
    assert pricing.expected_price_per_sqm("Lecce", distance_km=12) == pricing.LECCE_CITY_PRICE_SQM


def test_coastal_town_uses_baseline_at_zero_distance():
    expected = pricing.expected_price_per_sqm("Otranto", distance_km=0)
    assert expected == pricing.COASTAL_BASELINE_PRICE_SQM


def test_price_halves_per_10km_per_faustregel():
    near = pricing.expected_price_per_sqm("Irgendwo", distance_km=0)
    far = pricing.expected_price_per_sqm("Irgendwo", distance_km=10)
    assert far == near / 2


def test_price_floor_is_hinterland_average():
    far_away = pricing.expected_price_per_sqm("Irgendwo", distance_km=100)
    assert far_away == pricing.HINTERLAND_FLOOR_PRICE_SQM


def test_expected_price_none_without_distance():
    assert pricing.expected_price_per_sqm("Irgendwo", distance_km=None) is None


def test_evaluate_deal_flags_below_threshold():
    # 700 EUR/m^2 bei einem Erwartungswert von 1000 -> 30% unter Durchschnitt.
    pct_diff, flagged = pricing.evaluate_deal(700, 1000, threshold=0.20)
    assert pct_diff == -30.0
    assert flagged is True


def test_evaluate_deal_does_not_flag_above_threshold():
    pct_diff, flagged = pricing.evaluate_deal(900, 1000, threshold=0.20)
    assert pct_diff == -10.0
    assert flagged is False


def test_evaluate_deal_handles_missing_values():
    assert pricing.evaluate_deal(None, 1000, threshold=0.20) == (None, False)
    assert pricing.evaluate_deal(900, None, threshold=0.20) == (None, False)
