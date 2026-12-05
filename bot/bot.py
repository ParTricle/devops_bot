import os
import re
import time
import logging
import telebot
import psycopg2

from telebot import apihelper
from collections import deque
from contextlib import closing

TOKEN = os.environ["BOT_TOKEN"]
OWNER_ID = os.environ.get("BOT_ALLOWED_USER_ID", "")


class SafeFormatter(logging.Formatter):
    def format(self, record):
        return super().format(record).replace(
            TOKEN, "[TOKEN_HIDDEN]"
        )


handler = logging.StreamHandler()
handler.setFormatter(SafeFormatter(
    "%(asctime)s | %(levelname)s | %(message)s"
))

logging.basicConfig(
    level=logging.INFO,
    handlers=[handler]
)

logger = logging.getLogger("bot")
telebot.logger.disabled = True

apihelper.CONNECT_TIMEOUT = 10
apihelper.READ_TIMEOUT = 30

bot = telebot.TeleBot(TOKEN, threaded=False)

DB_CONFIG = {
    "dbname": os.environ.get("DB_NAME", "practice_db"),
    "user": os.environ.get("DB_USER", "botuser"),
    "password": os.environ["DB_PASSWORD"],
    "host": os.environ.get("DB_HOST", "db"),
    "port": 5432,
    "connect_timeout": 5
}

EMAIL_PATTERN = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
PHONE_PATTERN = r'(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}'

FIELDS = {
    "email": ("emails", "email"),
    "phone": ("phones", "phone")
}

user_state = {}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def send_long(chat_id, text):
    for i in range(0, len(text), 3500):
        bot.send_message(chat_id, text[i:i + 3500])


def keyboard():
    markup = telebot.types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )
    markup.row("да", "нет")
    return markup


@bot.message_handler(
    content_types=["text"],
    func=lambda m: m.chat.type != "private" or (
        OWNER_ID and str(m.from_user.id) != OWNER_ID
    )
)
def deny_access(message):
    bot.reply_to(message, "Доступ ограничен.")


@bot.message_handler(commands=["start", "help"])
def send_help(message):
    user_state.pop(message.from_user.id, None)

    bot.reply_to(
        message,
        "Доступные команды:\n\n"
        "/ping - Проверка соединения\n"
        "/get_emails - Поиск и запись email\n"
        "/get_phone_numbers - Поиск и запись телефонов\n"
        "/show_emails - Вывод email из БД\n"
        "/show_phone_numbers - Вывод телефонов из БД\n"
        "/get_repl_logs - Логи репликации\n"
        "/help - Список команд"
    )


@bot.message_handler(commands=["ping"])
def ping(message):
    logger.info("Received /ping")
    bot.reply_to(message, "PONG! Бот работает.")


@bot.message_handler(commands=["get_repl_logs"])
def get_repl_logs(message):
    logger.info("Received /get_repl_logs")

    try:
        logs = deque(maxlen=10)

        if os.environ.get("REPL_LOG_SOURCE", "file") == "database":
            with closing(get_db_connection()) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT public.get_replication_logs()")
                    result = cur.fetchone()[0]
                    if result:
                        logs.append(result)
        else:
            with open("/pglogs/postgresql.log", encoding="utf-8") as f:
                for line in f:
                    if any(word in line.lower() for word in (
                        "replication", "base_backup", "identify_system", "walsender"
                    )):
                        logs.append(line)

        send_long(
            message.chat.id,
            "Логи репликации:\n\n" + (
                "".join(logs) or "Логи не найдены."
            )
        )

    except Exception:
        logger.exception("PostgreSQL log reading failed")
        bot.reply_to(message, "Ошибка чтения логов PostgreSQL.")


def show_data(message, search_type):
    table, column = FIELDS[search_type]

    try:
        with closing(get_db_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT id, {column} FROM {table} "
                    "ORDER BY id LIMIT 30"
                )
                rows = cur.fetchall()

        result = "\n".join(
            f"{row[0]}. {row[1]}" for row in rows
        )

        send_long(
            message.chat.id,
            f"Данные из таблицы {table}:\n\n"
            + (result or "Таблица пуста.")
        )

        logger.info("Database read successful: %s", table)

    except Exception:
        logger.exception("Database read failed")
        bot.reply_to(message, "Ошибка чтения БД.")


@bot.message_handler(commands=["show_emails"])
def show_emails(message):
    show_data(message, "email")


@bot.message_handler(commands=["show_phone_numbers"])
def show_phones(message):
    show_data(message, "phone")


@bot.message_handler(commands=["get_emails"])
def get_emails(message):
    user_state[message.from_user.id] = "email"
    bot.reply_to(message, "Отправьте текст для поиска email:")


@bot.message_handler(commands=["get_phone_numbers"])
def get_phones(message):
    user_state[message.from_user.id] = "phone"
    bot.reply_to(message, "Отправьте текст для поиска телефонов:")


@bot.message_handler(content_types=["text"])
def process_text(message):
    uid = message.from_user.id
    state = user_state.get(uid)

    if state is None:
        return

    if isinstance(state, dict):
        answer = message.text.lower().strip()
        remove = telebot.types.ReplyKeyboardRemove()

        if answer == "да":
            try:
                table, column = FIELDS[state["type"]]

                with closing(get_db_connection()) as conn:
                    with conn:
                        with conn.cursor() as cur:
                            for item in state["data"]:
                                cur.execute(
                                    f"INSERT INTO {table} "
                                    f"({column}) VALUES (%s)",
                                    (item,)
                                )

                logger.info(
                    "Inserted %s records into %s",
                    len(state["data"]), table
                )

                bot.reply_to(
                    message,
                    "Данные успешно записаны в БД.",
                    reply_markup=remove
                )

            except Exception:
                logger.exception("Database write failed")

                bot.reply_to(
                    message,
                    "Ошибка записи в БД.",
                    reply_markup=remove
                )

            finally:
                user_state.pop(uid, None)

        elif answer == "нет":
            user_state.pop(uid, None)
            bot.reply_to(
                message,
                "Запись отменена.",
                reply_markup=remove
            )

        else:
            bot.reply_to(
                message,
                "Выберите да или нет.",
                reply_markup=keyboard()
            )

        return

    pattern = EMAIL_PATTERN if state == "email" else PHONE_PATTERN

    found = list(dict.fromkeys(
        item.strip() for item in re.findall(pattern, message.text)
    ))

    if state == "phone":
        found = [
            item for item in found
            if 10 <= len(re.sub(r"\D", "", item)) <= 15
        ]

    if not found:
        user_state.pop(uid, None)
        bot.reply_to(message, "Корректные данные не найдены.")
        return

    user_state[uid] = {
        "type": state,
        "data": found
    }

    send_long(
        message.chat.id,
        "Найдено:\n" + "\n".join(found)
    )

    bot.send_message(
        message.chat.id,
        "Записать данные в БД?",
        reply_markup=keyboard()
    )


if __name__ == "__main__":
    try:
        logger.info("Starting Telegram bot")

        info = bot.get_me()
        logger.info("Telegram authorization OK: @%s", info.username)

        if bot.get_webhook_info().url:
            raise RuntimeError("Webhook is configured")

        with closing(get_db_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                logger.info("PostgreSQL connection OK")

        logger.info("Starting long polling")

        offset = None

        while True:
            try:
                updates = bot.get_updates(
                    offset=offset,
                    timeout=30,
                    long_polling_timeout=20,
                    allowed_updates=["message"]
                )

                if updates:
                    bot.process_new_updates(updates)
                    offset = updates[-1].update_id + 1

                    logger.info(
                        "Processed %s updates", len(updates)
                    )

            except Exception:
                logger.exception("Polling error")
                time.sleep(5)

    except KeyboardInterrupt:
        logger.info("Bot stopped")

    except Exception:
        logger.exception("Bot startup failed")
        raise SystemExit(1)
