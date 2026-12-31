""" Mock currency converter API """

from fastapi import HTTPException, status

# Multiplier to apply to an amount stored in INR to get the target currency.
_RATES = {"USD": 0.012, "EUR": 0.011, "INR": 1.0}


async def convert_currency(input_currency: str) -> float:
    rate = _RATES.get(input_currency.upper())
    if rate is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported currency '{input_currency}'. "
            f"Supported: {', '.join(_RATES)}",
        )
    return rate
