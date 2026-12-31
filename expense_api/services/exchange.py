""" Mock currency converter API """

async def convert_currency(input_currency: str) -> float:
    rates = {"USD": 0.012, "EUR": 0.011, "INR": 1.0}
    return rates[input_currency.upper()]