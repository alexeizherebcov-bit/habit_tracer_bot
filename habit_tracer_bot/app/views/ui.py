# показ экранов меню + вводы текстом
from telebot.apihelper import ApiTelegramException


def show_screen(bot, chat_id, text, keyboard, message_id=None):
    # для меню: правим сообщение, если знаем id
    if message_id is not None:
        try:
            bot.edit_message_text(
                text,
                chat_id,
                message_id,
                reply_markup=keyboard,
            )
            return message_id
        except ApiTelegramException as err:
            err_text = str(err)
            if "message is not modified" in err_text:
                return message_id
        except Exception:
            pass

    sent = bot.send_message(chat_id, text, reply_markup=keyboard)
    return sent.message_id


def show_from_call(bot, call, text, keyboard):
    return show_screen(
        bot,
        call.message.chat.id,
        text,
        keyboard,
        message_id=call.message.message_id,
    )


def strip_keyboard(bot, chat_id, message_id):
    # оставляем текст, убираем кнопки
    if message_id is None:
        return
    try:
        bot.edit_message_reply_markup(
            chat_id,
            message_id,
            reply_markup=None,
        )
    except Exception:
        pass


def ask_input(bot, chat_id, text, keyboard, prev_message_id=None):
    sent = bot.send_message(chat_id, text, reply_markup=keyboard)
    strip_keyboard(bot, chat_id, prev_message_id)
    return sent.message_id


def finish_input(bot, chat_id, text, keyboard, prev_message_id=None):
    sent = bot.send_message(chat_id, text, reply_markup=keyboard)
    strip_keyboard(bot, chat_id, prev_message_id)
    return sent.message_id
