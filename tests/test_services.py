"""Service layer tests.

Tests for the service layer including order builder, order manager,
and pricing calculations.
"""


def test_service_layer_imports():
    """Verify that service layer modules can be imported.

    Imports services.pricing first to load config_runtime →
    data.business_config fresh, avoiding the circular import through
    config_runtime → data.business_config → config.loader →
    config/__init__.
    """
    from services.pricing import calculate_total
    from services.order_manager import OrderManager  # noqa: F401
    from data.business_config import get_price_eur, get_price_pln

    # Basic import test - modules are available
    assert callable(calculate_total)
    assert callable(get_price_pln)
    assert callable(get_price_eur)
