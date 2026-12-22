"""Validate complete zero-based numbering before downloading a delivery."""


def validate_result_indices(results, expected_count):
    orders = [item.get("order_index") for item in results]
    if (any(type(index) is not int for index in orders)
            or sorted(orders) != list(range(expected_count))):
        raise ValueError("Result indices must be consecutive from zero")
