from unittest.mock import MagicMock, Mock

import pytest

from repository import HealthPostRepository
from services import AuthenticationService, DispensingService
from stock_strategy import ThresholdLowStockStrategy


def test_authentication_service_forwards_credentials():
    repository = Mock()
    repository.authenticate.return_value = True
    service = AuthenticationService(repository)

    assert service.authenticate("admin", "secret") is True

    repository.authenticate.assert_called_once_with("admin", "secret")


@pytest.mark.parametrize(("row", "expected"), [((1,), True), (None, False)])
def test_repository_authenticate(row, expected):
    connection_factory = Mock(return_value=MagicMock())
    db = connection_factory.return_value.__enter__.return_value
    db.execute.return_value.fetchone.return_value = row
    repository = HealthPostRepository(connection_factory)

    assert repository.authenticate("admin", "secret") is expected

    db.execute.assert_called_once_with(
        "SELECT 1 FROM users WHERE username=? AND password=?",
        ("admin", "secret"),
    )


def test_dispensing_service_rejects_non_positive_quantity():
    repository = Mock()
    service = DispensingService(repository)

    with pytest.raises(ValueError, match="Quantity must be positive."):
        service.dispense(1, 2, 0)

    repository.dispense.assert_not_called()


def test_repository_dispenses_when_stock_is_sufficient():
    connection_factory = Mock(return_value=MagicMock())
    db = connection_factory.return_value.__enter__.return_value
    db.execute.side_effect = [Mock(fetchone=Mock(return_value=(5,))), None, None]
    repository = HealthPostRepository(connection_factory)

    assert repository.dispense(1, 2, 3) is True

    assert db.execute.call_args_list[1].args == (
        "UPDATE medicines SET stock=stock-? WHERE id=?",
        (3, 2),
    )
    assert db.execute.call_args_list[2].args == (
        "INSERT INTO visits(patient_id,medicine_id,quantity) VALUES(?,?,?)",
        (1, 2, 3),
    )


def test_repository_does_not_dispense_when_stock_is_insufficient():
    connection_factory = Mock(return_value=MagicMock())
    db = connection_factory.return_value.__enter__.return_value
    db.execute.return_value.fetchone.return_value = (2,)
    repository = HealthPostRepository(connection_factory)

    assert repository.dispense(1, 2, 3) is False

    db.execute.assert_called_once_with(
        "SELECT stock FROM medicines WHERE id=?", (2,)
    )


@pytest.mark.parametrize(
    ("stock", "threshold", "expected"),
    [(5, 5, True), (6, 5, False)],
)
def test_threshold_strategy(stock, threshold, expected):
    assert ThresholdLowStockStrategy().is_low(stock, threshold) is expected
