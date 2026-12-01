# хендлеры бота: мало команд, почти всё через inline-меню
import telebot

from app.views.api_client import api_client
from app.views.keyboards import (
    kb_already_logged_in,
    kb_back_main,
    kb_cancel_input,
    kb_guest,
    kb_habit_pick,
    kb_list_actions,
    kb_main,
)
from app.views.ui import ask_input, finish_input, show_from_call, show_screen

# telegram_id -> состояние ввода (логин/пароль/название/время)
waiting_for_input = {}


def register_handlers(bot: telebot.TeleBot):

    @bot.message_handler(commands=["start"])
    def cmd_start(message):
        _open_home(bot, message.chat.id, message.from_user)

    @bot.message_handler(commands=["help"])
    def cmd_help(message):
        _open_help(bot, message.chat.id, message.from_user.id)

    @bot.message_handler(commands=["login"])
    def cmd_login(message):
        # если уже вошёл - не даём второй раз, просим выйти
        tg_id = message.from_user.id
        if api_client.is_logged_in(tg_id):
            show_screen(
                bot,
                message.chat.id,
                "Ты уже вошёл в аккаунт.\nСначала нажми Выйти, потом можно войти в другой.",
                kb_already_logged_in(),
            )
            return
        prompt_id = ask_input(
            bot,
            message.chat.id,
            "Вход\n\nНапиши логин аккаунта:",
            kb_cancel_input(),
        )
        waiting_for_input[tg_id] = {
            "action": "login_username",
            "prompt_message_id": prompt_id,
        }

    @bot.message_handler(commands=["register"])
    def cmd_register(message):
        tg_id = message.from_user.id
        if api_client.is_logged_in(tg_id):
            show_screen(
                bot,
                message.chat.id,
                "Ты уже вошёл.\nЧтобы создать другой аккаунт - сначала Выйти.",
                kb_already_logged_in(),
            )
            return
        prompt_id = ask_input(
            bot,
            message.chat.id,
            "Регистрация\n\nПридумай логин (от 3 символов):",
            kb_cancel_input(),
        )
        waiting_for_input[tg_id] = {
            "action": "register_username",
            "prompt_message_id": prompt_id,
        }

    @bot.message_handler(commands=["logout"])
    def cmd_logout(message):
        _do_logout(bot, message.chat.id, message.from_user.id)

    @bot.callback_query_handler(func=lambda call: True)
    def on_callback(call):
        tg_id = call.from_user.id
        chat_id = call.message.chat.id
        data = call.data or ""

        try:
            bot.answer_callback_query(call.id)
        except Exception:
            pass

        # ---- auth / меню ----
        if data == "main_menu":
            waiting_for_input.pop(tg_id, None)
            _open_home_call(bot, call)
            return

        if data == "help":
            _open_help_call(bot, call, tg_id)
            return

        if data == "auth_register":
            if api_client.is_logged_in(tg_id):
                show_from_call(
                    bot,
                    call,
                    "Ты уже вошёл.\nСначала Выйти, потом регистрация другого аккаунта.",
                    kb_already_logged_in(),
                )
                return
            prompt_id = show_from_call(
                bot,
                call,
                "Регистрация\n\nПридумай логин (от 3 символов):",
                kb_cancel_input(),
            )
            waiting_for_input[tg_id] = {
                "action": "register_username",
                "prompt_message_id": prompt_id,
            }
            return

        if data == "auth_login":
            if api_client.is_logged_in(tg_id):
                show_from_call(
                    bot,
                    call,
                    "Ты уже вошёл в аккаунт.\nСначала Выйти, потом можно войти в другой.",
                    kb_already_logged_in(),
                )
                return
            prompt_id = show_from_call(
                bot,
                call,
                "Вход\n\nНапиши логин аккаунта:",
                kb_cancel_input(),
            )
            waiting_for_input[tg_id] = {
                "action": "login_username",
                "prompt_message_id": prompt_id,
            }
            return

        if data == "auth_logout":
            waiting_for_input.pop(tg_id, None)
            api_client.clear_token(tg_id)
            show_from_call(
                bot,
                call,
                "Вышел из аккаунта.\nМожно войти в другой или зарегистрировать новый.",
                kb_guest(),
            )
            return

        # дальше только для залогиненных
        if api_client.is_logged_in(tg_id) == False:
            show_from_call(
                bot,
                call,
                "Сначала войди или зарегистрируйся",
                kb_guest(),
            )
            return

        if data == "menu_list":
            _show_list_call(bot, call, tg_id)
            return

        if data == "menu_add":
            prompt_id = show_from_call(
                bot,
                call,
                "Как назвать привычку?\nНапиши название сообщением.",
                kb_cancel_input(),
            )
            waiting_for_input[tg_id] = {
                "action": "add_habit_title",
                "prompt_message_id": prompt_id,
            }
            return

        if data == "menu_reminder":
            prompt_id = show_from_call(
                bot,
                call,
                "Одно время на все привычки.\nНапиши, например 21:00",
                kb_cancel_input(),
            )
            waiting_for_input[tg_id] = {
                "action": "set_reminder",
                "prompt_message_id": prompt_id,
            }
            return

        if data == "menu_done":
            _ask_habit_pick(bot, call, tg_id, "done")
            return

        if data == "menu_skip":
            _ask_habit_pick(bot, call, tg_id, "skip")
            return

        if data == "menu_edit":
            _ask_habit_pick(bot, call, tg_id, "edit")
            return

        if data == "menu_delete":
            _ask_habit_pick(bot, call, tg_id, "delete")
            return

        # выбор конкретной привычки: done:12 / skip:12 / ...
        if ":" in data:
            action_name, habit_id_raw = data.split(":", 1)
            if habit_id_raw.isdigit() == False:
                return
            habit_id = int(habit_id_raw)

            if action_name == "done" or action_name == "remind_done":
                _mark_and_refresh(bot, call, tg_id, habit_id, True)
            elif action_name == "skip" or action_name == "remind_skip":
                _mark_and_refresh(bot, call, tg_id, habit_id, False)
            elif action_name == "delete":
                answer = api_client.delete_habit(tg_id, habit_id)
                if answer.status_code == 200:
                    _show_list_call(bot, call, tg_id, prefix="Удалил.\n\n")
                else:
                    show_from_call(
                        bot,
                        call,
                        "Не удалил: " + _err(answer),
                        kb_back_main(),
                    )
            elif action_name == "edit":
                prompt_id = show_from_call(
                    bot,
                    call,
                    "Напиши новое название привычки:",
                    kb_cancel_input(),
                )
                waiting_for_input[tg_id] = {
                    "action": "edit_habit_title",
                    "habit_id": habit_id,
                    "prompt_message_id": prompt_id,
                }

    @bot.message_handler(func=lambda m: m.from_user.id in waiting_for_input)
    def on_text_input(message):
        tg_id = message.from_user.id
        state = waiting_for_input.get(tg_id)
        if state is None:
            return

        text = (message.text or "").strip()
        action = state.get("action")
        prompt_message_id = state.get("prompt_message_id")
        chat_id = message.chat.id

        if text == "":
            _retry_input(bot, tg_id, state, chat_id, "Пустое сообщение, напиши ещё раз")
            return

        # регистрация: логин -> пароль
        if action == "register_username":
            if len(text) < 3:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Логин слишком короткий (от 3), напиши ещё раз",
                )
                return
            state["username"] = text
            state["action"] = "register_password"
            new_prompt_id = ask_input(
                bot,
                chat_id,
                "Напиши пароль (от 4 символов):",
                kb_cancel_input(),
                prev_message_id=prompt_message_id,
            )
            state["prompt_message_id"] = new_prompt_id
            waiting_for_input[tg_id] = state
            return

        if action == "register_password":
            if len(text) < 4:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Пароль от 4 символов, напиши ещё раз",
                )
                return
            username = state.get("username")
            answer = api_client.register_user(tg_id, username, text)
            if answer.status_code == 200:
                waiting_for_input.pop(tg_id, None)
                body = answer.json()
                api_client.save_token(tg_id, body["access_token"])
                finish_input(
                    bot,
                    chat_id,
                    "Аккаунт «" + body["username"] + "» создан.\nМожно вести привычки.",
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            else:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Не зарегистрировало: " + _err(answer) + "\nНапиши пароль ещё раз",
                )
            return

        # вход: логин -> пароль
        if action == "login_username":
            state["username"] = text
            state["action"] = "login_password"
            new_prompt_id = ask_input(
                bot,
                chat_id,
                "Напиши пароль:",
                kb_cancel_input(),
                prev_message_id=prompt_message_id,
            )
            state["prompt_message_id"] = new_prompt_id
            waiting_for_input[tg_id] = state
            return

        if action == "login_password":
            username = state.get("username")
            answer = api_client.login_user(tg_id, username, text)
            if answer.status_code == 200:
                waiting_for_input.pop(tg_id, None)
                body = answer.json()
                api_client.save_token(tg_id, body["access_token"])
                finish_input(
                    bot,
                    chat_id,
                    "Вошёл как «" + body["username"] + "».",
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            else:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Не вошёл: " + _err(answer) + "\nНапиши пароль ещё раз",
                )
            return

        if action == "add_habit_title":
            if len(text) > 200:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Слишком длинное название, напиши короче",
                )
                return
            state["title"] = text
            state["action"] = "add_habit_description"
            new_prompt_id = ask_input(
                bot,
                chat_id,
                "Описание привычки?\nНапиши текст или - если без описания",
                kb_cancel_input(),
                prev_message_id=prompt_message_id,
            )
            state["prompt_message_id"] = new_prompt_id
            waiting_for_input[tg_id] = state
            return

        if action == "add_habit_description":
            title = state.get("title")
            description = None
            if text != "-":
                description = text
            waiting_for_input.pop(tg_id, None)
            answer = api_client.create_habit(tg_id, title, description=description)
            if answer.status_code == 200:
                created = answer.json()
                finish_input(
                    bot,
                    chat_id,
                    "Добавил «" + created["title"] + "».",
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            else:
                finish_input(
                    bot,
                    chat_id,
                    "Ошибка: " + _err(answer),
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            return

        if action == "edit_habit_title":
            if len(text) > 200:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Слишком длинное название, напиши короче",
                )
                return
            state["title"] = text
            state["action"] = "edit_habit_description"
            new_prompt_id = ask_input(
                bot,
                chat_id,
                "Новое описание?\nНапиши текст или - если без описания",
                kb_cancel_input(),
                prev_message_id=prompt_message_id,
            )
            state["prompt_message_id"] = new_prompt_id
            waiting_for_input[tg_id] = state
            return

        if action == "edit_habit_description":
            habit_id = state.get("habit_id")
            title = state.get("title")
            # "-" = очистить описание, иначе новый текст
            description = ""
            if text != "-":
                description = text
            answer = api_client.update_habit(
                tg_id,
                habit_id,
                title=title,
                description=description,
            )
            if answer.status_code == 200:
                waiting_for_input.pop(tg_id, None)
                finish_input(
                    bot,
                    chat_id,
                    "Привычку обновил (название и описание).",
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            else:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    "Не обновилось: " + _err(answer) + "\nНапиши описание ещё раз",
                )
            return

        if action == "set_reminder":
            ok, hour_value, minute_value, err_text = _parse_time(text)
            if ok == False:
                _retry_input(
                    bot,
                    tg_id,
                    state,
                    chat_id,
                    err_text + "\nНапиши ещё раз",
                )
                return
            waiting_for_input.pop(tg_id, None)
            answer = api_client.update_reminder(tg_id, hour_value, minute_value)
            if answer.status_code == 200:
                finish_input(
                    bot,
                    chat_id,
                    "Ок. Одно напоминание около "
                    + str(hour_value).zfill(2)
                    + ":"
                    + str(minute_value).zfill(2)
                    + "\nПридёт по всем неотмеченным привычкам.",
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            else:
                finish_input(
                    bot,
                    chat_id,
                    "Не поставил: " + _err(answer),
                    kb_main(),
                    prev_message_id=prompt_message_id,
                )
            return


def _retry_input(bot, tg_id, state, chat_id, text):
    # ошибка ввода: у прошлого промпта убираем кнопку, шлём новый с Отмена
    new_id = ask_input(
        bot,
        chat_id,
        text,
        kb_cancel_input(),
        prev_message_id=state.get("prompt_message_id"),
    )
    state["prompt_message_id"] = new_id
    waiting_for_input[tg_id] = state


def _open_home(bot, chat_id, from_user):
    name = from_user.first_name or "друг"
    tg_id = from_user.id
    if api_client.is_logged_in(tg_id):
        profile_name = _current_username(tg_id)
        text = (
            "Привет, "
            + name
            + "!\n"
            + "Аккаунт: "
            + profile_name
            + "\n\n"
            + "Выбери действие:"
        )
        show_screen(bot, chat_id, text, kb_main())
    else:
        text = (
            "Привет, "
            + name
            + "!\n\n"
            + "Бот для трекинга привычек.\n"
            + "Зарегистрируй аккаунт или войди в существующий."
        )
        show_screen(bot, chat_id, text, kb_guest())


def _open_home_call(bot, call):
    name = call.from_user.first_name or "друг"
    tg_id = call.from_user.id
    if api_client.is_logged_in(tg_id):
        profile_name = _current_username(tg_id)
        text = (
            "Привет, "
            + name
            + "!\n"
            + "Аккаунт: "
            + profile_name
            + "\n\n"
            + "Выбери действие:"
        )
        show_from_call(bot, call, text, kb_main())
    else:
        text = (
            "Привет, "
            + name
            + "!\n\n"
            + "Бот для трекинга привычек.\n"
            + "Зарегистрируй аккаунт или войди в существующий."
        )
        show_from_call(bot, call, text, kb_guest())


def _open_help(bot, chat_id, tg_id):
    text = (
        "Как пользоваться:\n\n"
        "1) Регистрация: логин + пароль\n"
        "2) Можно иметь несколько аккаунтов - просто Выйти и Войти в другой\n"
        "3) Добавляй привычки (название + описание) и отмечай выполнение\n"
        "4) После нужного числа дней привычка считается проработанной\n"
        "5) Одно напоминание на все; в нём кнопки фиксации\n\n"
        "Команды: /start /help"
    )
    if api_client.is_logged_in(tg_id):
        show_screen(bot, chat_id, text, kb_main())
    else:
        show_screen(bot, chat_id, text, kb_guest())


def _open_help_call(bot, call, tg_id):
    text = (
        "Как пользоваться:\n\n"
        "1) Регистрация: логин + пароль\n"
        "2) Несколько аккаунтов: Выйти -> Войти\n"
        "3) Привычки (название + описание) и отметки\n"
        "4) Одно напоминание на все, с кнопками фиксации\n\n"
        "Команды: /start /help"
    )
    if api_client.is_logged_in(tg_id):
        show_from_call(bot, call, text, kb_main())
    else:
        show_from_call(bot, call, text, kb_guest())


def _do_logout(bot, chat_id, tg_id):
    waiting_for_input.pop(tg_id, None)
    api_client.clear_token(tg_id)
    show_screen(
        bot,
        chat_id,
        "Вышел из аккаунта.\nМожно войти в другой или зарегистрировать новый.",
        kb_guest(),
    )


def _current_username(tg_id):
    answer = api_client.get_my_profile(tg_id)
    if answer.status_code == 200:
        return answer.json().get("username") or "аккаунт"
    return "аккаунт"


def _show_list_call(bot, call, tg_id, prefix=""):
    answer = api_client.list_habits(tg_id)
    if answer.status_code == 401:
        api_client.clear_token(tg_id)
        show_from_call(bot, call, "Сессия истекла. Войди снова.", kb_guest())
        return
    if answer.status_code != 200:
        show_from_call(bot, call, "Не открыл список: " + _err(answer), kb_main())
        return

    habit_list = answer.json()
    if len(habit_list) == 0:
        show_from_call(
            bot,
            call,
            prefix + "Список пустой.\nДобавь первую привычку.",
            kb_list_actions(),
        )
        return

    text = prefix + "Привычки на сегодня:\n\n"
    for item in habit_list:
        mark_value = item.get("today_mark")
        if mark_value is True:
            mark_label = "сделал"
        elif mark_value is False:
            mark_label = "не сделал"
        else:
            mark_label = "ещё не отмечал"

        text += "• " + item["title"] + "\n"
        description = item.get("description")
        if description:
            text += "  " + description + "\n"
        text += (
            "  "
            + str(item["completed_count"])
            + "/"
            + str(item["target_days"])
            + " | "
            + mark_label
            + "\n\n"
        )

    show_from_call(bot, call, text, kb_list_actions())


def _ask_habit_pick(bot, call, tg_id, action_name):
    answer = api_client.list_habits(tg_id)
    if answer.status_code != 200:
        show_from_call(bot, call, "Не открыл список: " + _err(answer), kb_main())
        return

    habit_list = answer.json()
    if len(habit_list) == 0:
        show_from_call(bot, call, "Нечего выбирать - список пуст.", kb_list_actions())
        return

    if action_name == "done":
        title = "Что выполнил?"
    elif action_name == "skip":
        title = "Что пропустил?"
    elif action_name == "edit":
        title = "Что изменить?"
    elif action_name == "delete":
        title = "Что удалить?"
    else:
        title = "Выбери привычку"

    show_from_call(bot, call, title, kb_habit_pick(action_name, habit_list))


def _mark_and_refresh(bot, call, tg_id, habit_id, is_completed):
    # если уже так же отмечено сегодня - просто скажем об этом
    list_answer = api_client.list_habits(tg_id)
    if list_answer.status_code == 200:
        for item in list_answer.json():
            if item.get("id") != habit_id:
                continue
            old_mark = item.get("today_mark")
            title = item.get("title", "привычка")
            if old_mark is True and is_completed is True:
                _show_list_call(
                    bot,
                    call,
                    tg_id,
                    prefix="«" + title + "» уже отмечена сегодня как сделана.\n\n",
                )
                return
            if old_mark is False and is_completed is False:
                _show_list_call(
                    bot,
                    call,
                    tg_id,
                    prefix="«" + title + "» уже отмечена сегодня как пропуск.\n\n",
                )
                return
            break

    answer = api_client.mark_habit(tg_id, habit_id, is_completed)
    if answer.status_code != 200:
        show_from_call(bot, call, "Не отметил: " + _err(answer), kb_back_main())
        return

    habit_data = answer.json()
    if is_completed:
        prefix = "Засчитал «" + habit_data["title"] + "».\n"
        if habit_data["is_active"] == False:
            prefix += "Привычка проработана и убрана из списка.\n"
        prefix += "\n"
    else:
        prefix = "«" + habit_data["title"] + "» сегодня не выполнена.\n\n"

    _show_list_call(bot, call, tg_id, prefix=prefix)


def _parse_time(time_raw):
    if ":" not in time_raw:
        return False, None, None, "Нужен формат ЧЧ:ММ, например 21:00"
    hour_part, minute_part = time_raw.split(":", 1)
    hour_part = hour_part.strip()
    minute_part = minute_part.strip()
    if hour_part.isdigit() == False or minute_part.isdigit() == False:
        return False, None, None, "Часы и минуты должны быть числами"
    hour_value = int(hour_part)
    minute_value = int(minute_part)
    if hour_value < 0 or hour_value > 23:
        return False, None, None, "Час от 0 до 23"
    if minute_value < 0 or minute_value > 59:
        return False, None, None, "Минуты от 0 до 59"
    return True, hour_value, minute_value, None


def _err(answer):
    try:
        body = answer.json()
        if type(body) is dict and "detail" in body:
            return str(body["detail"])
        return str(body)
    except Exception:
        return "http " + str(answer.status_code)
