from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler,
    ConversationHandler, ContextTypes, filters
)
import datetime
import logging
import asyncio

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ===================== ВАЖНЫЕ НАСТРОЙКИ =====================
API_TOKEN = "8278416810:AAH513dcoJmn9uDaLOElZo8JYTtGynZy1u4"  # ОБЯЗАТЕЛЬНО ЗАМЕНИТЕ!
ADMIN_PASSWORD = "oleg198745"
ADMIN_ID = 7174645604  # ОБЯЗАТЕЛЬНО ЗАМЕНИТЕ НА ВАШ TELEGRAM ID!

# Константы для робуксов
MIN_ROBUX = 500
ROBUX_RATE = 0.85  # 1 робукс = 0.85 рублей

# Состояния ConversationHandler
LANGUAGE, MAIN_MENU, WAITING_ROBUX, WAITING_ROBUX_NAME, WAITING_ROBUX_TELEGRAM, WAITING_ROBUX_ROBLOX, WAITING_ROBUX_CONFIRM, WAITING_WB_CODE, WAITING_WB_ADDRESS, WAITING_WB_ITEM, ADMIN_PASSWORD_INPUT = range(
    11)

# Хранилища данных
wb_requests = []
admins_online = set()
lang_dict = {}
wb_temp_data = {}
robux_temp_data = {}
user_stats = {}

# Эмодзи
EMOJIS = {
    'welcome': '🎮', 'robux': '💰', 'wb': '📦', 'success': '✅', 'error': '❌',
    'support': '💬', 'admin': '👑', 'star': '⭐', 'rocket': '🚀',
    'diamond': '💎', 'celebration': '🎉', 'gift': '🎁',
    'home': '🏠', 'phone': '📞', 'clock': '⏰', 'warning': '⚠️', 'info': 'ℹ️',
    'question': '❓', 'key': '🔑', 'check': '✔️'
}


# ===================== УТИЛИТЫ =====================

def escape_markdown(text):
    """✅ НОВАЯ ФУНКЦИЯ: Экранирует специальные символы Markdown"""
    if not text:
        return ""

    escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    escaped_text = str(text)
    for char in escape_chars:
        escaped_text = escaped_text.replace(char, f'\\{char}')

    return escaped_text


def calculate_robux_price(amount):
    """Расчет цены робуксов"""
    return round(amount * ROBUX_RATE, 2)


def format_price(price):
    """Правильное отображение цены"""
    if price == int(price):
        return f"{int(price)} руб"
    else:
        return f"{price:.2f} руб"


async def safe_send_to_admin(context, message, parse_mode="Markdown"):
    """✅ ИСПРАВЛЕННАЯ: Гарантированная отправка сообщения админу"""
    try:
        if ADMIN_ID == 123456789:
            logger.error("❌ ADMIN_ID не настроен! Установите ваш реальный Telegram ID")
            return False

        await context.bot.send_message(ADMIN_ID, message, parse_mode=parse_mode)
        logger.info(f"✅ Сообщение отправлено админу {ADMIN_ID}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка отправки админу: {e}")

        # Попробуем отправить без Markdown разметки
        try:
            clean_message = message.replace("**", "").replace("*", "").replace("`", "").replace("_", "")
            await context.bot.send_message(ADMIN_ID, clean_message)
            logger.info(f"✅ Сообщение отправлено админу без разметки")
            return True
        except Exception as e2:
            logger.error(f"❌ Критическая ошибка отправки админу: {e2}")
            return False


# ===================== КЛАВИАТУРЫ =====================

def get_main_menu(lang="ru"):
    """Главное меню"""
    if lang == "en":
        buttons = [
            [f"{EMOJIS['robux']} Buy Robux", f"{EMOJIS['wb']} WB Delivery"],
            [f"{EMOJIS['gift']} Certificate", f"{EMOJIS['info']} Instructions"],
            [f"{EMOJIS['clock']} Order Status", f"{EMOJIS['support']} Support"]
        ]
    else:
        buttons = [
            [f"{EMOJIS['robux']} Купить Robux", f"{EMOJIS['wb']} Доставка WB"],
            [f"{EMOJIS['gift']} Сертификат", f"{EMOJIS['info']} Инструкции"],
            [f"{EMOJIS['clock']} Статус заказа", f"{EMOJIS['support']} Поддержка"]
        ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)


def get_cancel_menu(lang="ru"):
    if lang == "en":
        return ReplyKeyboardMarkup([["🔙 Back to Menu"]], resize_keyboard=True)
    else:
        return ReplyKeyboardMarkup([["🔙 Назад в меню"]], resize_keyboard=True)


def get_confirm_menu(lang="ru"):
    if lang == "en":
        return ReplyKeyboardMarkup([["✅ Confirm", "❌ Cancel"]], resize_keyboard=True)
    else:
        return ReplyKeyboardMarkup([["✅ Подтвердить", "❌ Отмена"]], resize_keyboard=True)


# ===================== ОСНОВНЫЕ ФУНКЦИИ =====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Старт бота"""
    user_id = update.effective_user.id
    username = update.effective_user.username or "Unknown"

    logger.info(f"🆕 Пользователь {username} ({user_id}) запустил бота")

    if user_id not in user_stats:
        user_stats[user_id] = {
            'username': username,
            'start_time': datetime.datetime.now(),
            'requests_count': 0,
            'last_activity': datetime.datetime.now()
        }

    example_500 = format_price(calculate_robux_price(500))
    example_1000 = format_price(calculate_robux_price(1000))

    welcome_text = (
        f"{EMOJIS['welcome']} **Добро пожаловать в G&L Dream!**\n\n"
        f"{EMOJIS['star']} **Что мы предлагаем:**\n"
        f"• {EMOJIS['robux']} Robux от {MIN_ROBUX} штук\n"
        f"• {EMOJIS['diamond']} Курс: **1 Robux = 0.85 руб**\n"
        f"• {EMOJIS['rocket']} Быстрая доставка 5-15 мин\n\n"
        f"💡 **Примеры цен:**\n"
        f"• {MIN_ROBUX} Robux = {example_500}\n"
        f"• 1000 Robux = {example_1000}\n\n"
        f"────────────────────────\n"
        f"{EMOJIS['welcome']} **Welcome to G&L Dream!**\n\n"
        f"{EMOJIS['star']} **What we offer:**\n"
        f"• {EMOJIS['robux']} Robux from {MIN_ROBUX} pieces\n"
        f"• {EMOJIS['diamond']} Rate: **1 Robux = 0.85 RUB**\n"
        f"• {EMOJIS['rocket']} Fast delivery 5-15 min\n\n"
        f"{EMOJIS['question']} **Выберите язык / Choose language:**"
    )

    keyboard = ReplyKeyboardMarkup([
        ["🇷🇺 Русский", "🇺🇸 English"]
    ], resize_keyboard=True)

    await update.message.reply_text(welcome_text, reply_markup=keyboard, parse_mode="Markdown")
    return LANGUAGE


async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Выбор языка"""
    text = update.message.text
    user_id = update.effective_user.id
    lang = "ru" if "Рус" in text else "en"
    lang_dict[user_id] = lang

    logger.info(f"🌐 Пользователь {user_id} выбрал язык: {lang}")

    welcome_menu_text = (
        f"{EMOJIS['celebration']} **Добро пожаловать!**\n\n"
        f"{EMOJIS['rocket']} Выберите нужное действие из меню:"
        if lang == "ru" else
        f"{EMOJIS['celebration']} **Welcome!**\n\n"
        f"{EMOJIS['rocket']} Choose action from menu:"
    )

    await update.message.reply_text(
        welcome_menu_text,
        reply_markup=get_main_menu(lang),
        parse_mode="Markdown"
    )
    return MAIN_MENU


async def handle_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка главного меню"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    text = update.message.text

    logger.info(f"📋 Пользователь {user_id} выбрал: {text}")

    if user_id in user_stats:
        user_stats[user_id]['last_activity'] = datetime.datetime.now()

    if text in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        await update.message.reply_text(
            f"{EMOJIS['home']} Главное меню" if lang == "ru" else f"{EMOJIS['home']} Main menu",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    # ПОКУПКА ROBUX
    elif f"{EMOJIS['robux']} Купить Robux" in text or f"{EMOJIS['robux']} Buy Robux" in text:
        example_min = format_price(calculate_robux_price(MIN_ROBUX))
        example_1000 = format_price(calculate_robux_price(1000))

        instruction_text = (
            f"{EMOJIS['robux']} **Покупка Robux**\n\n"
            f"{EMOJIS['info']} **Информация о заказе:**\n"
            f"• Минимальный заказ: **{MIN_ROBUX} Robux**\n"
            f"• Курс: **1 Robux = 0.85 руб**\n\n"
            f"💡 **Примеры:**\n"
            f"• {MIN_ROBUX} Robux = {example_min}\n"
            f"• 1000 Robux = {example_1000}\n\n"
            f"{EMOJIS['diamond']} **Введите количество Robux:**"
            if lang == "ru" else
            f"{EMOJIS['robux']} **Buy Robux**\n\n"
            f"{EMOJIS['info']} **Order information:**\n"
            f"• Minimum order: **{MIN_ROBUX} Robux**\n"
            f"• Rate: **1 Robux = 0.85 RUB**\n\n"
            f"💡 **Examples:**\n"
            f"• {MIN_ROBUX} Robux = {example_min}\n"
            f"• 1000 Robux = {example_1000}\n\n"
            f"{EMOJIS['diamond']} **Enter Robux amount:**"
        )
        await update.message.reply_text(
            instruction_text,
            reply_markup=get_cancel_menu(lang),
            parse_mode="Markdown"
        )
        return WAITING_ROBUX

    # WB ДОСТАВКА
    elif f"{EMOJIS['wb']} Доставка WB" in text or f"{EMOJIS['wb']} WB Delivery" in text:
        wb_instruction_text = (
            f"{EMOJIS['wb']} **Wildberries - Онлайн выдача**\n\n"
            f"🔢 **Нужен пятизначный код получения** из личного кабинета Wildberries — он нужен для подтверждения и выдачи цифрового товара.\n\n"
            f"📍 **Где найти код подтверждения?**\n"
            f"Он находится в личном кабинете Wildberries (раздел «Заказы»), рядом с QR-кодом.\n\n"
            f"🔐 **Как это работает:**\n"
            f"Это так же, как при выдаче посылки — только вместо QR вы отправляете нам этот код, чтобы мы могли выдать вам вашу покупку (цифровой товар).\n\n"
            f"✏️ **Введите ваш 5-значный код:**"
            if lang == "ru" else
            f"{EMOJIS['wb']} **Wildberries - Online Delivery**\n\n"
            f"🔢 **Need 5-digit pickup code** from Wildberries personal account — it's needed to confirm and issue digital goods.\n\n"
            f"📍 **Where to find confirmation code?**\n"
            f"It's located in Wildberries personal account ('Orders' section), next to QR code.\n\n"
            f"🔐 **How it works:**\n"
            f"Same as package pickup — instead of QR you send us this code so we can issue your purchase (digital goods).\n\n"
            f"✏️ **Enter your 5-digit code:**"
        )
        await update.message.reply_text(
            wb_instruction_text,
            reply_markup=get_cancel_menu(lang),
            parse_mode="Markdown"
        )
        return WAITING_WB_CODE

    # СЕРТИФИКАТ - ОБНОВЛЕНО!
    elif f"{EMOJIS['gift']} Сертификат" in text or f"{EMOJIS['gift']} Certificate" in text:
        cert_text = (
            f"{EMOJIS['gift']} **Активация сертификата**\n\n"
            f"⚠️ **Извините, данный функционал пока у нас не работает.**\n\n"
            f"📞 **Для получения дополнительной информации свяжитесь с нашей поддержкой:**\n"
            f"👉 [Поддержка G&L Dream](https://t.me/GL_Dreams)\n\n"
            f"💬 **Наши специалисты помогут вам с активацией сертификата или предложат альтернативные решения.**"
            if lang == "ru" else
            f"{EMOJIS['gift']} **Certificate Activation**\n\n"
            f"⚠️ **Sorry, this feature is not working yet.**\n\n"
            f"📞 **For additional information contact our support:**\n"
            f"👉 [G&L Dream Support](https://t.me/GL_Dreams)\n\n"
            f"💬 **Our specialists will help you with certificate activation or offer alternative solutions.**"
        )
        await update.message.reply_text(cert_text, parse_mode="Markdown")
        return MAIN_MENU

    # ИНСТРУКЦИИ
    elif f"{EMOJIS['info']} Инструкции" in text or f"{EMOJIS['info']} Instructions" in text:
        instructions_text = (
            f"{EMOJIS['info']} **Инструкции по использованию**\n\n"
            f"{EMOJIS['robux']} **Покупка Robux:**\n"
            f"• Нажмите «Купить Robux»\n"
            f"• Введите количество (мин. {MIN_ROBUX})\n"
            f"• Заполните данные\n"
            f"• Дождитесь оператора\n\n"
            f"{EMOJIS['wb']} **WB онлайн-выдача:**\n"
            f"• Подготовьте 5-значный код из личного кабинета\n"
            f"• Укажите адрес доставки\n"
            f"• Опишите товар\n\n"
            f"{EMOJIS['clock']} **Время обработки:** 5-15 минут\n"
            f"📞 **Поддержка:** [GL Dreams](https://t.me/GL_Dreams)"
            if lang == "ru" else
            f"{EMOJIS['info']} **Usage Instructions**\n\n"
            f"{EMOJIS['robux']} **Buy Robux:**\n"
            f"• Click 'Buy Robux'\n"
            f"• Enter amount (min. {MIN_ROBUX})\n"
            f"• Fill in details\n"
            f"• Wait for operator\n\n"
            f"{EMOJIS['wb']} **WB online delivery:**\n"
            f"• Prepare 5-digit code from personal account\n"
            f"• Specify delivery address\n"
            f"• Describe product\n\n"
            f"{EMOJIS['clock']} **Processing time:** 5-15 minutes\n"
            f"📞 **Support:** [GL Dreams](https://t.me/GL_Dreams)"
        )
        await update.message.reply_text(instructions_text, parse_mode="Markdown")
        return MAIN_MENU

    # СТАТУС ЗАКАЗА
    elif f"{EMOJIS['clock']} Статус заказа" in text or f"{EMOJIS['clock']} Order Status" in text:
        status_text = (
            f"{EMOJIS['clock']} **Статус вашего заказа**\n\n"
            f"🎮 **Если с вами связался менеджер и вам оплатили пас, то вы сможете проверить:**\n\n"
            f"📊 Статус оплаты вы можете проверить по ссылке:\n"
            f"👉 **roblox.com/transactions**\n\n"
            f"⏱️ **Время обработки:**\n"
            f"• Стандартные заказы: 5-15 минут\n"
            f"• Крупные заказы: 15-30 минут\n"
            f"• В пиковое время: до 1 часа\n\n"
            f"💬 **Нужна помощь?** [Наша поддержка](https://t.me/GL_Dreams)"
            if lang == "ru" else
            f"{EMOJIS['clock']} **Your Order Status**\n\n"
            f"🎮 **If manager contacted you and paid for pass, you can check:**\n\n"
            f"📊 You can check payment status at:\n"
            f"👉 **roblox.com/transactions**\n\n"
            f"⏱️ **Processing time:**\n"
            f"• Standard orders: 5-15 minutes\n"
            f"• Large orders: 15-30 minutes\n"
            f"• Peak hours: up to 1 hour\n\n"
            f"💬 **Need help?** [Our support](https://t.me/GL_Dreams)"
        )
        await update.message.reply_text(status_text, parse_mode="Markdown")
        return MAIN_MENU

    # ПОДДЕРЖКА
    elif f"{EMOJIS['support']} Поддержка" in text or f"{EMOJIS['support']} Support" in text:
        support_text = (
            f"{EMOJIS['support']} **Поддержка G&L Dream**\n\n"
            f"👥 **Наша команда поддержки поможет вам с любыми вопросами!**\n\n"
            f"📞 **Связаться с нами:**\n"
            f"👉 [Поддержка G&L Dream](https://t.me/GL_Dreams)\n\n"
            f"⏰ **Режим работы:**\n"
            f"• 24/7 без выходных\n"
            f"• Быстрый ответ: 2-5 минут\n"
            f"• Решение проблем: до 15 минут\n\n"
            f"💡 **Мы поможем с:**\n"
            f"• Оформлением заказов\n"
            f"• Проблемами с оплатой\n"
            f"• Вопросами по доставке\n"
            f"• Техническими неполадками\n\n"
            f"❤️ **G&L Dream - всегда рядом с вами!**"
            if lang == "ru" else
            f"{EMOJIS['support']} **G&L Dream Support**\n\n"
            f"👥 **Our support team will help you with any questions!**\n\n"
            f"📞 **Contact us:**\n"
            f"👉 [G&L Dream Support](https://t.me/GL_Dreams)\n\n"
            f"⏰ **Working hours:**\n"
            f"• 24/7 without weekends\n"
            f"• Quick response: 2-5 minutes\n"
            f"• Problem solving: up to 15 minutes\n\n"
            f"💡 **We help with:**\n"
            f"• Order processing\n"
            f"• Payment issues\n"
            f"• Delivery questions\n"
            f"• Technical problems\n\n"
            f"❤️ **G&L Dream - always with you!**"
        )
        await update.message.reply_text(support_text, parse_mode="Markdown")
        return MAIN_MENU

    else:
        await update.message.reply_text(
            f"{EMOJIS['question']} Используйте кнопки меню" if lang == "ru" else f"{EMOJIS['question']} Use menu buttons"
        )
        return MAIN_MENU


# ===================== ЗАКАЗ ROBUX =====================

async def robux_order_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение количества Robux"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    text = update.message.text.strip()

    logger.info(f"💰 Пользователь {user_id} ввел количество: {text}")

    if text in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        robux_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Заказ отменен" if lang == "ru" else f"{EMOJIS['info']} Order cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if not text.isdigit():
        await update.message.reply_text(
            f"{EMOJIS['error']} Введите только числа! Пример: 1000"
            if lang == "ru" else
            f"{EMOJIS['error']} Enter numbers only! Example: 1000"
        )
        return WAITING_ROBUX

    amount = int(text)

    if amount < MIN_ROBUX:
        min_price = format_price(calculate_robux_price(MIN_ROBUX))
        await update.message.reply_text(
            f"{EMOJIS['warning']} **Минимальный заказ {MIN_ROBUX} Robux!**\n\n"
            f"Вы ввели: {amount}\n"
            f"Минимум: {MIN_ROBUX} Robux = {min_price}\n\n"
            f"Попробуйте еще раз:"
            if lang == "ru" else
            f"{EMOJIS['warning']} **Minimum order {MIN_ROBUX} Robux!**\n\n"
            f"You entered: {amount}\n"
            f"Minimum: {MIN_ROBUX} Robux = {min_price}\n\n"
            f"Try again:",
            parse_mode="Markdown"
        )
        return WAITING_ROBUX

    total_price = calculate_robux_price(amount)
    formatted_price = format_price(total_price)

    robux_temp_data[user_id] = {
        "amount": amount,
        "price": total_price
    }

    success_text = (
        f"{EMOJIS['success']} **Данные приняты!**\n\n"
        f"{EMOJIS['robux']} Количество: **{amount:,} Robux**\n"
        f"{EMOJIS['diamond']} Стоимость: **{formatted_price}**\n"
        f"📊 Расчет: {amount} × 0.85 = {formatted_price}\n\n"
        f"📝 **Шаг 1/4 завершен**\n\n"
        f"Введите ваше имя:"
        if lang == "ru" else
        f"{EMOJIS['success']} **Data accepted!**\n\n"
        f"{EMOJIS['robux']} Amount: **{amount:,} Robux**\n"
        f"{EMOJIS['diamond']} Price: **{formatted_price}**\n"
        f"📊 Calculation: {amount} × 0.85 = {formatted_price}\n\n"
        f"📝 **Step 1/4 completed**\n\n"
        f"Enter your name:"
    )

    await update.message.reply_text(
        success_text,
        parse_mode="Markdown",
        reply_markup=get_cancel_menu(lang)
    )
    return WAITING_ROBUX_NAME


async def robux_name_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение имени"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    name = update.message.text.strip()

    if name in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        robux_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Заказ отменен" if lang == "ru" else f"{EMOJIS['info']} Order cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if len(name) < 2 or len(name) > 50:
        await update.message.reply_text(
            f"{EMOJIS['error']} Имя должно быть от 2 до 50 символов"
            if lang == "ru" else
            f"{EMOJIS['error']} Name must be 2-50 characters"
        )
        return WAITING_ROBUX_NAME

    robux_temp_data[user_id]["name"] = name

    await update.message.reply_text(
        f"{EMOJIS['success']} **Имя сохранено:** {name}\n\n"
        f"📝 **Шаг 2/4 завершен**\n\n"
        f"Введите ваш Telegram:\nПример: @username"
        if lang == "ru" else
        f"{EMOJIS['success']} **Name saved:** {name}\n\n"
        f"📝 **Step 2/4 completed**\n\n"
        f"Enter your Telegram:\nExample: @username",
        parse_mode="Markdown",
        reply_markup=get_cancel_menu(lang)
    )
    return WAITING_ROBUX_TELEGRAM


async def robux_telegram_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение Telegram никнейма"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    telegram_nick = update.message.text.strip()

    if telegram_nick in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        robux_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Заказ отменен" if lang == "ru" else f"{EMOJIS['info']} Order cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if not telegram_nick.startswith("@") or len(telegram_nick) < 4:
        await update.message.reply_text(
            f"{EMOJIS['error']} **Неверный формат!**\n\n"
            f"Telegram должен начинаться с @ и быть длиннее 3 символов\n"
            f"Пример: @username"
            if lang == "ru" else
            f"{EMOJIS['error']} **Invalid format!**\n\n"
            f"Telegram must start with @ and be longer than 3 characters\n"
            f"Example: @username",
            parse_mode="Markdown"
        )
        return WAITING_ROBUX_TELEGRAM

    robux_temp_data[user_id]["telegram"] = telegram_nick

    await update.message.reply_text(
        f"{EMOJIS['success']} **Telegram сохранен:** {telegram_nick}\n\n"
        f"📝 **Шаг 3/4 завершен**\n\n"
        f"Введите ваш Roblox никнейм:\nПример: PlayerName123"
        if lang == "ru" else
        f"{EMOJIS['success']} **Telegram saved:** {telegram_nick}\n\n"
        f"📝 **Step 3/4 completed**\n\n"
        f"Enter your Roblox username:\nExample: PlayerName123",
        parse_mode="Markdown",
        reply_markup=get_cancel_menu(lang)
    )
    return WAITING_ROBUX_ROBLOX


async def robux_roblox_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """✅ ИСПРАВЛЕНО: Получение Roblox никнейма"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    roblox_nick = update.message.text.strip()

    if roblox_nick in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        robux_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Заказ отменен" if lang == "ru" else f"{EMOJIS['info']} Order cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if len(roblox_nick) < 3 or len(roblox_nick) > 20:
        await update.message.reply_text(
            f"{EMOJIS['error']} Roblox никнейм должен быть от 3 до 20 символов"
            if lang == "ru" else
            f"{EMOJIS['error']} Roblox username must be 3-20 characters"
        )
        return WAITING_ROBUX_ROBLOX

    robux_temp_data[user_id]["roblox"] = roblox_nick
    data = robux_temp_data[user_id]

    formatted_price = format_price(data['price'])

    # ✅ ИСПРАВЛЕНО: Убираем проблемные символы из отображения
    safe_name = escape_markdown(data['name'])
    safe_telegram = escape_markdown(data['telegram'])
    safe_roblox = escape_markdown(data['roblox'])

    confirm_text = (
        f"{EMOJIS['celebration']} **Заказ готов к подтверждению!**\n\n"
        f"📝 **Шаг 4/4 - ПОДТВЕРЖДЕНИЕ**\n\n"
        f"🔍 **Проверьте данные:**\n"
        f"• {EMOJIS['robux']} Количество: **{data['amount']:,} Robux**\n"
        f"• {EMOJIS['diamond']} Стоимость: **{formatted_price}**\n"
        f"• 👤 Имя: {safe_name}\n"
        f"• 📱 Telegram: {safe_telegram}\n"
        f"• 🎮 Roblox: {safe_roblox}\n\n"
        f"{EMOJIS['question']} **Все верно?**"
        if lang == "ru" else
        f"{EMOJIS['celebration']} **Order ready for confirmation!**\n\n"
        f"📝 **Step 4/4 - CONFIRMATION**\n\n"
        f"🔍 **Check data:**\n"
        f"• {EMOJIS['robux']} Amount: **{data['amount']:,} Robux**\n"
        f"• {EMOJIS['diamond']} Price: **{formatted_price}**\n"
        f"• 👤 Name: {safe_name}\n"
        f"• 📱 Telegram: {safe_telegram}\n"
        f"• 🎮 Roblox: {safe_roblox}\n\n"
        f"{EMOJIS['question']} **Everything correct?**"
    )

    await update.message.reply_text(
        confirm_text,
        parse_mode="Markdown",
        reply_markup=get_confirm_menu(lang)
    )
    return WAITING_ROBUX_CONFIRM


async def robux_confirm_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """✅ ИСПРАВЛЕНО: ФИНАЛЬНОЕ ПОДТВЕРЖДЕНИЕ"""
    user_id = update.effective_user.id
    lang = lang_dict.get(user_id, "ru")
    text = update.message.text

    if text in ["❌ Отмена", "❌ Cancel", "🔙 Назад в меню", "🔙 Back to Menu"]:
        robux_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Заказ отменен" if lang == "ru" else f"{EMOJIS['info']} Order cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if text in ["✅ Подтвердить", "✅ Confirm"]:
        data = robux_temp_data.pop(user_id, {})
        if not data:
            await update.message.reply_text("❌ Ошибка: данные заказа потеряны. Начните заново /start")
            return MAIN_MENU

        order_id = len(wb_requests) + 1
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        order = {
            "id": order_id,
            "type": "robux",
            "user_id": user_id,
            "username": update.effective_user.username or "NoUsername",
            "amount": data["amount"],
            "price": data["price"],
            "name": data["name"],
            "telegram": data["telegram"],
            "roblox": data["roblox"],
            "lang": lang,
            "status": "new",
            "timestamp": timestamp
        }

        wb_requests.append(order)

        if user_id in user_stats:
            user_stats[user_id]['requests_count'] += 1

        logger.info(
            f"🆕 НОВЫЙ ЗАКАЗ #{order_id}: {data['amount']} Robux = {format_price(data['price'])} для {data['name']}")

        # ✅ ИСПРАВЛЕНО: Безопасное сообщение админу с экранированием
        formatted_price = format_price(data['price'])
        safe_name = escape_markdown(data['name'])
        safe_telegram = escape_markdown(data['telegram'])
        safe_roblox = escape_markdown(data['roblox'])
        safe_username = escape_markdown(order['username'])

        admin_message = (
            f"🆕 НОВЫЙ ЗАКАЗ ROBUX #{order_id}\n\n"
            f"💰 Количество: {data['amount']:,} Robux\n"
            f"💎 Стоимость: {formatted_price}\n"
            f"📊 Расчет: {data['amount']} × 0.85 = {formatted_price}\n\n"
            f"👤 Данные клиента:\n"
            f"• Имя: {safe_name}\n"
            f"• Telegram: {safe_telegram}\n"
            f"• Roblox: {safe_roblox}\n"
            f"• User ID: {user_id}\n"
            f"• Username: @{safe_username}\n\n"
            f"🕐 Время: {timestamp}\n"
            f"🌐 Язык: {lang.upper()}\n\n"
            f"❗ СВЯЖИТЕСЬ С КЛИЕНТОМ ДЛЯ ОПЛАТЫ!\n"
            f"💬 Поддержка: https://t.me/GL_Dreams"
        )

        admin_sent = await safe_send_to_admin(context, admin_message, parse_mode=None)  # Без Markdown

        if admin_sent:
            success_message = (
                f"{EMOJIS['celebration']} **ЗАКАЗ ПРИНЯТ!**\n\n"
                f"🎯 **Номер заказа:** #{order_id}\n"
                f"💰 **Сумма:** {formatted_price} за {data['amount']} Robux\n"
                f"🕐 **Время:** {datetime.datetime.now().strftime('%H:%M')}\n\n"
                f"🚀 **ЧТО ДАЛЬШЕ:**\n"
                f"1️⃣ Администратор свяжется через 5-10 минут\n"
                f"2️⃣ Оплатите заказ удобным способом\n"
                f"3️⃣ Получите робуксы на аккаунт\n\n"
                f"📞 **Поддержка:** [GL Dreams](https://t.me/GL_Dreams)"
                if lang == "ru" else
                f"{EMOJIS['celebration']} **ORDER ACCEPTED!**\n\n"
                f"🎯 **Order number:** #{order_id}\n"
                f"💰 **Amount:** {formatted_price} for {data['amount']} Robux\n"
                f"🕐 **Time:** {datetime.datetime.now().strftime('%H:%M')}\n\n"
                f"🚀 **WHAT'S NEXT:**\n"
                f"1️⃣ Admin will contact in 5-10 minutes\n"
                f"2️⃣ Pay for order in convenient way\n"
                f"3️⃣ Receive robux to your account\n\n"
                f"📞 **Support:** [GL Dreams](https://t.me/GL_Dreams)"
            )
        else:
            success_message = (
                f"⚠️ **ЗАКАЗ СОЗДАН, НО ЕСТЬ ПРОБЛЕМА!**\n\n"
                f"Ваш заказ #{order_id} создан, но администратор мог не получить уведомление.\n\n"
                f"🔴 **СРОЧНО свяжитесь:** [GL Dreams](https://t.me/GL_Dreams)\n"
                f"📋 **Номер заказа:** #{order_id}"
            )

        await update.message.reply_text(
            success_message,
            parse_mode="Markdown",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    await update.message.reply_text(
        f"{EMOJIS['question']} Используйте кнопки для подтверждения"
        if lang == "ru" else
        f"{EMOJIS['question']} Use buttons to confirm"
    )
    return WAITING_ROBUX_CONFIRM


# ===================== WB ФУНКЦИИ =====================

async def wb_code_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """WB код"""
    user_id = update.effective_user.id
    code = update.message.text.strip()
    lang = lang_dict.get(user_id, "ru")

    if code in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        await update.message.reply_text(
            f"{EMOJIS['info']} Отменено" if lang == "ru" else f"{EMOJIS['info']} Cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if not (code.isdigit() and len(code) == 5):
        await update.message.reply_text(
            f"{EMOJIS['error']} Код должен содержать ровно 5 цифр. Пример: 12345"
            if lang == "ru" else
            f"{EMOJIS['error']} Code must contain exactly 5 digits. Example: 12345"
        )
        return WAITING_WB_CODE

    wb_temp_data[user_id] = {"code": code}

    await update.message.reply_text(
        f"{EMOJIS['success']} Код {code} принят!\n\nВведите адрес доставки:"
        if lang == "ru" else
        f"{EMOJIS['success']} Code {code} accepted!\n\nEnter delivery address:",
        parse_mode="Markdown"
    )
    return WAITING_WB_ADDRESS


async def wb_address_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """WB адрес"""
    user_id = update.effective_user.id
    address = update.message.text.strip()
    lang = lang_dict.get(user_id, "ru")

    if address in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        wb_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Отменено" if lang == "ru" else f"{EMOJIS['info']} Cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if len(address) < 10:
        await update.message.reply_text(
            f"{EMOJIS['error']} Адрес слишком короткий" if lang == "ru" else f"{EMOJIS['error']} Address too short"
        )
        return WAITING_WB_ADDRESS

    wb_temp_data[user_id]["address"] = address

    await update.message.reply_text(
        f"{EMOJIS['success']} Адрес сохранен!\n\nОпишите товар:"
        if lang == "ru" else
        f"{EMOJIS['success']} Address saved!\n\nDescribe the product:",
        parse_mode="Markdown"
    )
    return WAITING_WB_ITEM


async def wb_item_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """✅ ИСПРАВЛЕНО: WB товар - финал"""
    user_id = update.effective_user.id
    item = update.message.text.strip()
    lang = lang_dict.get(user_id, "ru")

    if item in ["🔙 Назад в меню", "🔙 Back to Menu"]:
        wb_temp_data.pop(user_id, None)
        await update.message.reply_text(
            f"{EMOJIS['info']} Отменено" if lang == "ru" else f"{EMOJIS['info']} Cancelled",
            reply_markup=get_main_menu(lang)
        )
        return MAIN_MENU

    if len(item) < 3:
        await update.message.reply_text(
            f"{EMOJIS['error']} Описание слишком короткое" if lang == "ru" else f"{EMOJIS['error']} Description too short"
        )
        return WAITING_WB_ITEM

    data = wb_temp_data.pop(user_id, {})
    data.update({
        "item": item,
        "user_id": user_id,
        "username": update.effective_user.username or "NoUsername",
        "lang": lang,
        "status": "new",
        "type": "wb",
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    wb_requests.append(data)

    # ✅ ИСПРАВЛЕНО: Безопасное сообщение админу
    safe_username = escape_markdown(data['username'])
    safe_item = escape_markdown(data['item'])
    safe_address = escape_markdown(data['address'][:50])

    admin_wb_message = (
        f"📦 НОВАЯ WB ЗАЯВКА #{len(wb_requests)}\n\n"
        f"• Код: {data['code']}\n"
        f"• Адрес: {safe_address}...\n"
        f"• Товар: {safe_item}\n"
        f"• Клиент: @{safe_username} (ID: {user_id})\n\n"
        f"💬 Поддержка: https://t.me/GL_Dreams"
    )

    await safe_send_to_admin(context, admin_wb_message, parse_mode=None)  # Без Markdown

    success_text = (
        f"{EMOJIS['celebration']} **WB заявка создана!**\n\n"
        f"Номер: #{len(wb_requests)}\n"
        f"Оператор свяжется с вами в течение 15 минут.\n\n"
        f"📞 **Поддержка:** [GL Dreams](https://t.me/GL_Dreams)"
        if lang == "ru" else
        f"{EMOJIS['celebration']} **WB request created!**\n\n"
        f"Number: #{len(wb_requests)}\n"
        f"Operator will contact you within 15 minutes.\n\n"
        f"📞 **Support:** [GL Dreams](https://t.me/GL_Dreams)"
    )

    await update.message.reply_text(
        success_text,
        parse_mode="Markdown",
        reply_markup=get_main_menu(lang)
    )
    return MAIN_MENU


# ===================== АДМИН ФУНКЦИИ =====================

async def admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Админ вход"""
    await update.message.reply_text(
        f"{EMOJIS['admin']} **Админ-панель**\n\nВведите пароль:",
        parse_mode="Markdown"
    )
    return ADMIN_PASSWORD_INPUT


async def admin_password_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверка пароля админа"""
    if update.message.text == ADMIN_PASSWORD:
        admin_id = update.effective_user.id
        admins_online.add(admin_id)

        await update.message.reply_text(f"{EMOJIS['success']} **Доступ разрешен!**", parse_mode="Markdown")
        await show_admin_panel(update, context)
        return ConversationHandler.END

    await update.message.reply_text(f"{EMOJIS['error']} Неверный пароль!")
    return ADMIN_PASSWORD_INPUT


async def show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """✅ ИСПРАВЛЕННАЯ: Админ панель"""
    total_requests = len(wb_requests)
    new_requests = len([r for r in wb_requests if r['status'] == 'new'])
    robux_requests = len([r for r in wb_requests if r['type'] == 'robux' and r['status'] == 'new'])

    stats_text = (
        f"{EMOJIS['admin']} **АДМИН-ПАНЕЛЬ G&L DREAM**\n\n"
        f"📊 **СТАТИСТИКА:**\n"
        f"• Всего заявок: {total_requests}\n"
        f"• Новых: {new_requests}\n"
        f"• Robux заказов: {robux_requests}\n"
        f"• Время: {datetime.datetime.now().strftime('%H:%M:%S')}\n"
        f"────────────────"
    )
    await update.message.reply_text(stats_text, parse_mode="Markdown")

    new_found = False
    for i, req in enumerate(wb_requests[-10:], len(wb_requests) - 10):
        if req["status"] == "new":
            new_found = True

            if req["type"] == "robux":
                formatted_price = format_price(req['price'])
                # ✅ Экранируем данные для админа
                safe_name = escape_markdown(req['name'])
                safe_telegram = escape_markdown(req['telegram'])
                safe_roblox = escape_markdown(req['roblox'])
                safe_username = escape_markdown(req['username'])

                text = (
                    f"💰 **ROBUX ЗАКАЗ #{req.get('id', i + 1)}**\n\n"
                    f"• Количество: {req['amount']:,} Robux\n"
                    f"• Сумма: {formatted_price}\n"
                    f"• Имя: {safe_name}\n"
                    f"• Telegram: {safe_telegram}\n"
                    f"• Roblox: {safe_roblox}\n"
                    f"• Время: {req['timestamp']}\n"
                    f"• Клиент: @{safe_username} (ID: {req['user_id']})"
                )
            else:
                safe_item = escape_markdown(req['item'])
                safe_address = escape_markdown(req['address'][:50])
                safe_username = escape_markdown(req['username'])

                text = (
                    f"📦 **WB ЗАЯВКА #{i + 1}**\n\n"
                    f"• Код: {req['code']}\n"
                    f"• Адрес: {safe_address}...\n"
                    f"• Товар: {safe_item}\n"
                    f"• Клиент: @{safe_username} (ID: {req['user_id']})"
                )

            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(f"✅ Подтвердить", callback_data=f"confirm_{i}"),
                    InlineKeyboardButton(f"❌ Отклонить", callback_data=f"reject_{i}")
                ]
            ])
            await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

    if not new_found:
        await update.message.reply_text(f"{EMOJIS['info']} Новых заявок нет")


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопок админа"""
    query = update.callback_query
    await query.answer()

    data = query.data
    idx = int(data.split("_")[1])

    if idx >= len(wb_requests):
        await query.edit_message_text("❌ Заявка не найдена")
        return

    req = wb_requests[idx]
    user_id = req["user_id"]
    lang = req.get("lang", "ru")

    wb_requests[idx]["status"] = "processed"

    if data.startswith("confirm_"):
        if req["type"] == "robux":
            formatted_price = format_price(req['price'])
            message = (
                f"✅ **Ваш заказ робуксов подтвержден!**\n\n"
                f"💰 Количество: {req['amount']:,} Robux\n"
                f"💎 Сумма: {formatted_price}\n\n"
                f"📞 **Для создания геймпасса свяжитесь:** [GL Dreams](https://t.me/GL_Dreams)\n\n"
                f"📋 **Инструкция:**\n"
                f"1️⃣ Откройте Roblox Studio\n"
                f"2️⃣ Создайте геймпасс\n"
                f"3️⃣ Установите цену {formatted_price}\n"
                f"4️⃣ Отправьте ссылку администратору"
                if lang == "ru" else
                f"✅ **Your robux order confirmed!**\n\n"
                f"💰 Amount: {req['amount']:,} Robux\n"
                f"💎 Price: {formatted_price}\n\n"
                f"📞 **For gamepass creation contact:** [GL Dreams](https://t.me/GL_Dreams)"
            )
        else:
            message = (
                f"✅ **WB заявка подтверждена!**\n\n"
                f"Свяжитесь с поддержкой: [GL Dreams](https://t.me/GL_Dreams)"
                if lang == "ru" else
                f"✅ **WB request confirmed!**\n\n"
                f"Contact support: [GL Dreams](https://t.me/GL_Dreams)"
            )

        try:
            await context.bot.send_message(user_id, message, parse_mode="Markdown")
            await query.edit_message_text(f"{query.message.text}\n\n✅ **ПОДТВЕРЖДЕНО И ОТПРАВЛЕНО КЛИЕНТУ**",
                                          parse_mode="Markdown")
        except Exception as e:
            await query.edit_message_text(
                f"{query.message.text}\n\n⚠️ **ПОДТВЕРЖДЕНО, НО НЕ УДАЛОСЬ ОТПРАВИТЬ КЛИЕНТУ**", parse_mode="Markdown")

    else:
        message = (
            f"❌ **Ваш заказ отклонен**\n\n"
            f"Свяжитесь с поддержкой: [GL Dreams](https://t.me/GL_Dreams)"
            if lang == "ru" else
            f"❌ **Your order rejected**\n\n"
            f"Contact support: [GL Dreams](https://t.me/GL_Dreams)"
        )

        try:
            await context.bot.send_message(user_id, message, parse_mode="Markdown")
            await query.edit_message_text(f"{query.message.text}\n\n❌ **ОТКЛОНЕНО И ОТПРАВЛЕНО КЛИЕНТУ**",
                                          parse_mode="Markdown")
        except Exception as e:
            await query.edit_message_text(f"{query.message.text}\n\n⚠️ **ОТКЛОНЕНО, НО НЕ УДАЛОСЬ ОТПРАВИТЬ КЛИЕНТУ**",
                                          parse_mode="Markdown")


# ===================== ГЛАВНАЯ ФУНКЦИЯ =====================

def main():
    """✅ ИСПРАВЛЕНО: Запуск бота"""

    if API_TOKEN == "ВАШ_ТОКЕН_СЮДА":
        print("❌ ОШИБКА: Не указан API_TOKEN!")
        return

    if ADMIN_ID == 123456789:
        print("⚠️ ВНИМАНИЕ: ADMIN_ID не настроен! Установите ваш реальный Telegram ID")

    print("=== G&L DREAM BOT - ИСПРАВЛЕННАЯ ВЕРСИЯ ===")
    print(f"✅ Курс: 1 Robux = {ROBUX_RATE} руб")
    print(f"✅ Минимум: {MIN_ROBUX} Robux = {format_price(calculate_robux_price(MIN_ROBUX))}")
    print(f"✅ Пример: 600 Robux = {format_price(calculate_robux_price(600))}")
    print(f"✅ Поддержка: https://t.me/GL_Dreams")
    print(f"✅ Админ ID: {ADMIN_ID}")
    print(f"🔧 Исправлены проблемы с Markdown разметкой")

    application = ApplicationBuilder().token(API_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CommandHandler("admin", admin_start)
        ],
        states={
            LANGUAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_language)],
            MAIN_MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_main_menu)],
            WAITING_ROBUX: [MessageHandler(filters.TEXT & ~filters.COMMAND, robux_order_receive)],
            WAITING_ROBUX_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, robux_name_receive)],
            WAITING_ROBUX_TELEGRAM: [MessageHandler(filters.TEXT & ~filters.COMMAND, robux_telegram_receive)],
            WAITING_ROBUX_ROBLOX: [MessageHandler(filters.TEXT & ~filters.COMMAND, robux_roblox_receive)],
            WAITING_ROBUX_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, robux_confirm_receive)],
            WAITING_WB_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, wb_code_received)],
            WAITING_WB_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, wb_address_received)],
            WAITING_WB_ITEM: [MessageHandler(filters.TEXT & ~filters.COMMAND, wb_item_received)],
            ADMIN_PASSWORD_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_password_check)]
        },
        fallbacks=[CommandHandler("start", start)],
        allow_reentry=True,
    )

    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(admin_callback))

    print("🚀 Бот запущен с исправленными ошибками!")
    application.run_polling()


if __name__ == "__main__":
    main()