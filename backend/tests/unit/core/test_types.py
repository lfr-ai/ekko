"""Unit tests for core type aliases and scalar wrappers."""

from __future__ import annotations

from typing import TypeAliasType

import pytest

from ekko.core.types import (
    BaseDict,
    Confidence,
    JSONDict,
    MaxTokens,
    ModelDeploymentName,
    Temperature,
)


@pytest.mark.unit
class TestTransparentAliases:
    """Test PEP 695 aliases used for transparent boundary types."""

    @pytest.mark.parametrize(
        "alias",
        [BaseDict, JSONDict, ModelDeploymentName],
    )
    def test_alias_is_type_alias_type(self, alias: TypeAliasType) -> None:
        """Expose transparent aliases as runtime TypeAliasType objects."""
        assert isinstance(alias, TypeAliasType)

    def test_model_deployment_name_is_transparent_string_alias(self) -> None:
        """Keep model deployment names interchangeable with strings."""
        assert ModelDeploymentName.__value__ is str

    def test_dictionary_aliases_have_distinct_value_contracts(self) -> None:
        """Distinguish open object metadata from recursively JSON-compatible data."""
        assert BaseDict.__value__ == dict[str, object]
        assert JSONDict.__value__ != BaseDict.__value__


@pytest.mark.unit
class TestMaxTokens:
    """Test MaxTokens scalar wrapper validation."""

    def test_value_within_bounds_is_accepted(self) -> None:
        """Accept positive integer within bounds."""
        assert MaxTokens(1024) == 1024

    def test_zero_raises_value_error(self) -> None:
        """Reject zero value."""
        with pytest.raises(ValueError, match="must be positive"):
            MaxTokens(0)

    def test_negative_raises_value_error(self) -> None:
        """Reject negative value."""
        with pytest.raises(ValueError, match="must be positive"):
            MaxTokens(-1)

    def test_exceeds_limit_raises(self) -> None:
        """Reject value exceeding upper limit."""
        with pytest.raises(ValueError, match="must not exceed"):
            MaxTokens(2_000_000)

    def test_bool_raises_type_error(self) -> None:
        """Reject boolean input."""
        invalid_value = True
        with pytest.raises(TypeError, match="must be an integer"):
            MaxTokens(invalid_value)

    def test_float_raises_type_error(self) -> None:
        """Reject float input."""
        with pytest.raises(TypeError, match="must be an integer"):
            MaxTokens(1.5)

    def test_minimum_value_is_accepted(self) -> None:
        """Accept minimum valid value."""
        assert MaxTokens(1) == 1

    def test_maximum_value_is_accepted(self) -> None:
        """Accept maximum valid value."""
        assert MaxTokens(1_000_000) == 1_000_000

    def test_is_int_subclass(self) -> None:
        """Integer-compatible scalar value."""
        val = MaxTokens(512)
        assert isinstance(val, int)
        assert val + 1 == 513


@pytest.mark.unit
class TestTemperature:
    """Test Temperature scalar wrapper validation."""

    def test_float_within_range_is_accepted(self) -> None:
        """Accept float within range."""
        assert Temperature(0.7) == pytest.approx(0.7)

    def test_zero_lower_bound_is_accepted(self) -> None:
        """Accept zero (lower bound)."""
        assert Temperature(0.0) == 0.0

    def test_upper_bound_is_accepted(self) -> None:
        """Accept 2.0 (upper bound)."""
        assert Temperature(2.0) == 2.0

    def test_int_is_coerced_to_float(self) -> None:
        """Accept integer input (coerced to float)."""
        assert Temperature(1) == 1.0

    def test_below_range_raises(self) -> None:
        """Reject value below 0.0."""
        with pytest.raises(ValueError, match="must be between"):
            Temperature(-0.1)

    def test_above_range_raises(self) -> None:
        """Reject value above 2.0."""
        with pytest.raises(ValueError, match="must be between"):
            Temperature(2.1)

    def test_bool_raises_type_error(self) -> None:
        """Reject boolean input."""
        invalid_value = True
        with pytest.raises(TypeError, match="must be a numeric value"):
            Temperature(invalid_value)

    def test_string_raises_type_error(self) -> None:
        """Reject string input."""
        with pytest.raises(TypeError, match="must be a numeric value"):
            Temperature("0.5")

    def test_is_float_subclass(self) -> None:
        """Float-compatible scalar value."""
        val = Temperature(1.0)
        assert isinstance(val, float)


@pytest.mark.unit
class TestConfidence:
    """Test Confidence scalar wrapper validation."""

    def test_value_within_range_is_accepted(self) -> None:
        """Accept float within [0.0, 1.0]."""
        assert Confidence(0.95) == pytest.approx(0.95)

    def test_zero_lower_bound_is_accepted(self) -> None:
        """Accept zero (lower bound)."""
        assert Confidence(0.0) == 0.0

    def test_one_upper_bound_is_accepted(self) -> None:
        """Accept 1.0 (upper bound)."""
        assert Confidence(1.0) == 1.0

    def test_below_range_raises(self) -> None:
        """Reject value below 0.0."""
        with pytest.raises(ValueError, match="must be between"):
            Confidence(-0.01)

    def test_above_range_raises(self) -> None:
        """Reject value above 1.0."""
        with pytest.raises(ValueError, match="must be between"):
            Confidence(1.01)

    def test_bool_raises_type_error(self) -> None:
        """Reject boolean input."""
        invalid_value = True
        with pytest.raises(TypeError, match="must be a numeric value"):
            Confidence(invalid_value)

    def test_int_bounds_are_accepted(self) -> None:
        """Accept integer 0 or 1."""
        assert Confidence(0) == 0.0
        assert Confidence(1) == 1.0

    def test_is_float_subclass(self) -> None:
        """Float-compatible scalar value."""
        val = Confidence(0.5)
        assert isinstance(val, float)
