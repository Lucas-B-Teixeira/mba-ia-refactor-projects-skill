from config.constants import PERCENTAGE_DECIMALS


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, PERCENTAGE_DECIMALS)
