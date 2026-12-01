# перенос привычек на следующий день (пункт из ТЗ)
from datetime import date

from app.config import HABIT_TARGET_DAYS
from app.models.habit import Habit, HabitMark
from app.models.user import User


def carry_over_habits_for_new_day(database_session, target_date=None):
    # Перенос списка из ТЗ:
    # - привычки после N выполнений (обычно 21) убираем из активного списка
    # - остальные дублируем на следующий день в habit_marks (копия списка дня)

    if target_date is None:
        target_date = date.today()

    if HABIT_TARGET_DAYS is None:
        raise ValueError("В .env нет HABIT_TARGET_DAYS")

    goal = HABIT_TARGET_DAYS
    removed = 0
    duplicated = 0

    all_active = database_session.query(Habit).filter(
        Habit.is_active == True  # noqa: E712
    ).all()

    # сначала вычищаем проработанные
    for habit in all_active:
        if habit.completed_count >= goal:
            habit.is_active = False
            removed = removed + 1

    database_session.commit()

    # потом копируем оставшихся на день
    left_active = database_session.query(Habit).filter(
        Habit.is_active == True  # noqa: E712
    ).all()

    for habit in left_active:
        found = database_session.query(HabitMark).filter(
            HabitMark.habit_id == habit.id,
            HabitMark.mark_date == target_date,
        ).first()

        if found is None:
            database_session.add(
                HabitMark(
                    habit_id=habit.id,
                    mark_date=target_date,
                    is_completed=None,
                )
            )
            duplicated = duplicated + 1

    database_session.commit()

    info = {}
    info["date"] = str(target_date)
    info["checked_habits"] = len(all_active)
    info["removed_habits"] = removed
    info["duplicated_to_day"] = duplicated
    info["target_days"] = goal
    return info


def find_users_without_marks_for_today(database_session):
    # notifier дергает это, чтобы понять кому слать напоминание
    today = date.today()
    all_users = database_session.query(User).all()
    pending = []

    for user in all_users:
        user_habits = database_session.query(Habit).filter(
            Habit.user_id == user.id,
            Habit.is_active == True,  # noqa: E712
        ).all()

        if len(user_habits) == 0:
            continue

        not_marked = []
        for habit in user_habits:
            day_mark = database_session.query(HabitMark).filter(
                HabitMark.habit_id == habit.id,
                HabitMark.mark_date == today,
            ).first()

            # либо строки на день ещё нет, либо есть но is_completed=NULL
            need_ping = False
            if day_mark is None:
                need_ping = True
            else:
                if day_mark.is_completed is None:
                    need_ping = True

            if need_ping:
                not_marked.append(habit)

        if len(not_marked) > 0:
            pending.append({"user": user, "habits": not_marked})

    return pending
