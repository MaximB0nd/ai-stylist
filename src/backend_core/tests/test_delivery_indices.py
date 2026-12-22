import pytest

from app.services.delivery_validation import validate_result_indices


@pytest.mark.parametrize("indices", [[0, 1], [1, 0], [0]])
def test_complete_numbering(indices):
    validate_result_indices([{"order_index": i} for i in indices], len(indices))


@pytest.mark.parametrize("indices", [[1, 2], [0, 2], [0, 0], [False, 1], [-1, 0], [0, None]])
def test_invalid_numbering(indices):
    with pytest.raises(ValueError):
        validate_result_indices([{"order_index": i} for i in indices], len(indices))
