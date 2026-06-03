def get_source_emoji(source_name):
    emojis = {
        'FXStreet': '📊',
        'ForexFactory': '🏭',
        'Investing.com': '📈',
        'CNBC': '📺',
        'Reuters': '🌐',
        'TGJU': '🇮🇷',
        'فارس‌نیوز': '📰',
        'تسنیم': '📰',
        'دنیای اقتصاد': '💼',
        'اقتصادنیوز': '💹',
    }
    return emojis.get(source_name, '📌')


def generate_hashtags(text):
    text_lower = text.lower()
    hashtags = []

    keyword_map = {
        'gold': '#طلا #gold',
        'طلا': '#طلا #gold',
        'سکه': '#سکه #coin',
        'dollar': '#دلار #dollar',
        'دلار': '#دلار #dollar',
        'inflation': '#تورم #inflation',
        'تورم': '#تورم #inflation',
        'interest rate': '#نرخ_بهره #interestrate',
        'نرخ بهره': '#نرخ_بهره #interestrate',
        'bitcoin': '#بیت‌کوین #bitcoin #btc',
        'oil': '#نفت #oil',
        'نفت': '#نفت #oil',
        'forex': '#فارکس #forex',
        'فارکس': '#فارکس #forex',
        'fed': '#فدرال_رزرو #fed',
        'فدرال': '#فدرال_رزرو #fed',
        'euro': '#یورو #euro',
        'یورو': '#یورو #euro',
    }

    for keyword, tag in keyword_map.items():
        if keyword in text_lower and tag not in hashtags:
            hashtags.append(tag)

    hashtags.append('#KFX #تحلیل_بازار')

    return ' '.join(hashtags[:4])
