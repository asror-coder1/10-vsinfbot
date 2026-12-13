from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton


def student_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎯 Viktorina boshlash"), KeyboardButton(text="📅 Kunlik viktorina")],
            [KeyboardButton(text="🏆 Reyting") , KeyboardButton(text="👥 Jamoalar")],
            [KeyboardButton(text="⚔️ Duel"), KeyboardButton(text="🪙 Coin do‘koni")],
            [KeyboardButton(text="👤 Mening profilim"), KeyboardButton(text="📊 Statistikam")],
            [KeyboardButton(text="❓ Yordam")],
        ],
        resize_keyboard=True,
        persistent=True,
    )


def admin_menu() -> InlineKeyboardMarkup:
    labels = [
        ("📊 Dashboard", "admin:dashboard"),
        ("🎯 Viktorinalar", "admin:quizzes"),
        ("❓ Savollar", "admin:questions"),
        ("📚 Kategoriyalar", "admin:categories"),
        ("👥 Ishtirokchilar", "admin:users"),
        ("🏆 Reytinglar", "admin:leaderboards"),
        ("🔴🔵 Jamoalar", "admin:teams"),
        ("⚔️ Duellar", "admin:duels"),
        ("🪙 Coin va mukofotlar", "admin:rewards"),
        ("📢 Bildirishnoma", "admin:broadcast"),
        ("📈 Statistika", "admin:statistics"),
        ("⚙️ Sozlamalar", "admin:settings"),
        ("📝 Audit log", "admin:audit"),
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=data)]
            for text, data in labels
        ]
    )


def back_button(destination: str = "admin:menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Orqaga", callback_data=destination)]])
