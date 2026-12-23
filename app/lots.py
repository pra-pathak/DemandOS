"""Synthetic-only FEFO replay. Expiry day is the first unusable day."""

from .data import require


def fefo(demand, lots, disposal_minor=0):
    require(type(disposal_minor) is int and disposal_minor >= 0)
    stock = []
    log = []
    for arrival, expiry, units in lots:
        require(
            all(type(x) is int for x in (arrival, expiry, units))
            and 0 <= arrival < expiry
            and units >= 0
        )
    for i, requested in enumerate(demand):
        require(type(requested) is int and requested >= 0)
        opening = sum(q for _, q in stock)
        waste = sum(q for expiry, q in stock if expiry <= i)
        stock = [(expiry, q) for expiry, q in stock if expiry > i]
        receipts = [(expiry, q) for arrival, expiry, q in lots if arrival == i]
        remaining = requested
        next_lots = []
        for expiry, q in sorted(stock + receipts):
            sold = min(q, remaining)
            remaining -= sold
            if q > sold:
                next_lots.append((expiry, q - sold))
        stock = next_lots
        closing = sum(q for _, q in stock)
        received = sum(q for _, q in receipts)
        require(opening + received - waste - requested + remaining == closing)
        log.append(
            {
                "received": received,
                "waste": waste,
                "filled": requested - remaining,
                "lost": remaining,
                "closing": closing,
                "disposal": waste * disposal_minor,
            }
        )
    return log
