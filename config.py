import os


def parse_int_list(value: str) -> list[int]:
    result = []
    for part in value.split(','):
        part = part.strip()
        if part.isdigit():
            result.append(int(part))
    return result


def parse_text_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(',') if part.strip()]


TOKEN = os.getenv("OSONJOY_BOT_TOKEN", "8706508721:AAEn_P89hxX23Ng-ro1gOiru7m9yvXEtwdE")
ADMIN_IDS = parse_int_list(os.getenv("OSONJOY_ADMIN_IDS", "2016551289"))
CHANNELS = parse_text_list(os.getenv("OSONJOY_CHANNELS", "@osonjoy1"))
REQUIRED_CHANNELS = parse_text_list(os.getenv("OSONJOY_REQUIRED_CHANNELS", ",".join(CHANNELS)))

if TOKEN == "8706508721:AAEn_P89hxX23Ng-ro1gOiru7m9yvXEtwdE":
    raise RuntimeError(
        "Bot token topilmadi. Yangi tokenni OSONJOY_BOT_TOKEN environment variable ichiga yozing yoki bot_token.txt fayliga joylang."
    )
