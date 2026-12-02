"""Exact integer moments for one case, target, attempt and timing policy."""
from __future__ import annotations

import math


def measurement_statistics(n: int, total: int, squares: int) -> dict:
    """Compute sample SD without combining separate cases or rounding moments."""
    if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in (n, total, squares)):
        raise ValueError('Timing moments must be nonnegative integers')
    if n == 0:
        if total or squares:
            raise ValueError('Empty timing samples cannot contain nonzero moments')
        return {'sample_count': 0, 'mean_cycles': None, 'sample_sd_cycles': None}
    numerator = n * squares - total * total
    if numerator < 0 or (n == 1 and numerator != 0):
        raise ValueError('Inconsistent timing moments')
    return {'sample_count': n, 'mean_cycles': total / n,
            'sample_sd_cycles': math.sqrt(numerator / (n * (n - 1))) if n > 1 else None}
