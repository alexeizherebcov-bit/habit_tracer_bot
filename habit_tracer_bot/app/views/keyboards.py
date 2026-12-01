# inline-клавиатуры с цветами кнопок (style: success/primary/danger)
from telebot import types


def _btn(text, callback_data, style=None):
    if style is None:
        return types.InlineKeyboardButton(text=text, callback_data=callback_data)
    return types.InlineKeyboardButton(
        text=text,
        callback_data=callback_data,
        style=style,
    )


def kb_guest():
    # ещё не вошли
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(_btn("Регистрация", "auth_register", style="success"))
    keyboard.row(_btn("Вход", "auth_login", style="primary"))
    keyboard.row(_btn("Помощь", "help"))
    return keyboard


def kb_main():
    # главное меню после входа
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(_btn("Мои привычки", "menu_list", style="primary"))
    keyboard.row(_btn("Добавить привычку", "menu_add", style="success"))
    keyboard.row(_btn("Напоминание", "menu_reminder"))
    keyboard.row(_btn("Выйти", "auth_logout", style="danger"))
    keyboard.row(_btn("Помощь", "help"))
    return keyboard


def kb_list_actions():
    # экран списка
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        _btn("Выполнил", "menu_done", style="success"),
        _btn("Пропустил", "menu_skip", style="danger"),
    )
    keyboard.row(
        _btn("Изменить", "menu_edit"),
        _btn("Удалить", "menu_delete", style="danger"),
    )
    keyboard.row(_btn("В меню", "main_menu", style="primary"))
    return keyboard


def kb_habit_pick(action_name, habit_list):
    # выбор привычки из списка
    keyboard = types.InlineKeyboardMarkup()
    for item in habit_list:
        keyboard.row(
            _btn(
                item["title"],
                action_name + ":" + str(item["id"]),
                style="primary",
            )
        )
    keyboard.row(_btn("Назад", "menu_list"))
    return keyboard


def kb_back_main():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(_btn("В меню", "main_menu", style="primary"))
    return keyboard


def kb_cancel_input():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(_btn("Отмена", "main_menu", style="danger"))
    return keyboard


def kb_already_logged_in():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(_btn("В меню", "main_menu", style="primary"))
    keyboard.row(_btn("Выйти", "auth_logout", style="danger"))
    return keyboard


def kb_reminder_marks(habit_list):
    # напоминание с фиксацией прямо из сообщения
    keyboard = types.InlineKeyboardMarkup()
    for item in habit_list:
        title = item["title"]
        if len(title) > 28:
            title = title[:28] + "..."
        habit_id = str(item["id"])
        keyboard.row(
            _btn("Сделал: " + title, "remind_done:" + habit_id, style="success"),
            _btn("Пропуск", "remind_skip:" + habit_id, style="danger"),
        )
    keyboard.row(_btn("В меню", "main_menu", style="primary"))
    return keyboard


def setup_bot_commands(bot):
    # как в нормальном боте - мало команд, остальное меню
    commands = [
        types.BotCommand("start", "Главное меню"),
        types.BotCommand("help", "Помощь"),
    ]
    bot.set_my_commands(commands)
