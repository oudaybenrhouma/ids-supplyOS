from enum import StrEnum


class Currency(StrEnum):
    TND = "TND"   # Tunisian Dinar (primary)
    EUR = "EUR"
    USD = "USD"


class Language(StrEnum):
    FR = "fr"    # French (primary)
    AR = "ar"    # Arabic
    EN = "en"    # English


class NotificationChannel(StrEnum):
    EMAIL = "email"
    IN_APP = "in_app"
    SMS = "sms"
