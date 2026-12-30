def average_price(prices):
    return sum(prices) / len(prices)


def apply_discount(total, percent):
    return total - total * percent / 100


def parse_quantity(text):
    return int(text.strip())
