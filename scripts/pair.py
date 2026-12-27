"""What is left of buying both sides at once, after the fee.

    python3 scripts/pair.py SHARES UP DOWN [RATE]
    python3 scripts/pair.py 3430 0.43 0.53

One side pays 1 dollar and the other nothing, so a pair is worth 1. Without a
rate it shows the ones published since 2026: see docs/sources.md. It assumes
that both orders are taken at once and filled whole at that price.
"""

import sys
from decimal import ROUND_HALF_UP, Decimal

RATES = {"0.05": "Bitcoin of 5 and 15 minutes, since 2026-11-20 23:59 UTC", "0.07": "all crypto, before that"}
CENT = Decimal("0.01")


def fee(shares: Decimal, price: Decimal, rate: Decimal) -> Decimal:
    """For whoever takes an order. The platform rounds each one to 5 decimals."""
    return (shares * rate * price * (1 - price)).quantize(Decimal("0.00001"), ROUND_HALF_UP)


def pair(shares: Decimal, up: Decimal, down: Decimal, rate: Decimal) -> dict[str, Decimal]:
    before = shares * (1 - up - down)
    paid = fee(shares, up, rate) + fee(shares, down, rate)
    return {"before": before, "fee": paid, "left": before - paid}


def main(arguments: list[str]) -> int:
    if len(arguments) not in (3, 4):
        print(__doc__)
        return 2
    shares, up, down = map(Decimal, arguments[:3])
    for rate in arguments[3:] or RATES:
        r = pair(shares, up, down, Decimal(rate))
        print(f"rate {rate}: {r['before']:.2f} - {r['fee'].quantize(CENT, ROUND_HALF_UP)} of fee "
              f"= {r['left'].quantize(CENT, ROUND_HALF_UP)} USD  ({RATES.get(rate, 'given by hand')})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
