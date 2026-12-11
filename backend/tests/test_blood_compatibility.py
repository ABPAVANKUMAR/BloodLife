import pytest

from app.services.compatibility_service import (
    compatible_red_blood_cell_donor_groups,
    is_red_blood_cell_compatible,
    is_valid_blood_group,
)


@pytest.mark.parametrize("blood_group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
def test_supported_blood_group(blood_group):
    assert is_valid_blood_group(blood_group)


@pytest.mark.parametrize("blood_group", ["", "A", "O", "A++", "a+", "AB", None])
def test_invalid_blood_groups(blood_group):
    assert not is_valid_blood_group(blood_group)
    assert not is_red_blood_cell_compatible(blood_group, "O+")


def test_universal_red_cell_donor():
    assert compatible_red_blood_cell_donor_groups("AB+") == frozenset({"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"})
    assert is_red_blood_cell_compatible("O-", "AB+")


def test_o_negative_recipient_rejects_positive_donor():
    assert is_red_blood_cell_compatible("O-", "O-")
    assert not is_red_blood_cell_compatible("O+", "O-")
    assert compatible_red_blood_cell_donor_groups("O-") == frozenset({"O-"})


def test_rh_and_abo_rules():
    assert is_red_blood_cell_compatible("A-", "A+")
    assert not is_red_blood_cell_compatible("B-", "A+")
    assert is_red_blood_cell_compatible("AB-", "AB-")


def test_invalid_requested_group_raises_value_error():
    with pytest.raises(ValueError, match="Invalid blood group"):
        compatible_red_blood_cell_donor_groups("A++")
