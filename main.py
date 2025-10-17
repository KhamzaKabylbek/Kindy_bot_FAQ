import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.constants import ParseMode

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфигурация бота
BOT_TOKEN = "8411007920:AAHe4PFAWlQW2OioXjellKbDudYrYthZ6wg"

# Каналы поддержки для разных категорий
SUPPORT_CHANNELS = {
    "partnership": -1002731080010,  # Сотрудничество / Партнёрство
    "learning": -1002731080010,     # Не разобрался с функцией
    "technical": -1002731080010,    # Что-то не работает / Ошибка
    "billing": -1002731080010,      # Оплата / Биллинг
    "other": -1002731080010         # Другое
}

# ID топиков для каждой категории
TOPIC_IDS = {
    "partnership": 2,
    "learning": 3,
    "technical": 4,
    "billing": 5,
    "other": 6
}

ADMIN_USERNAMES = ["anything_ai", "xisocomeow"]  # Пользователи для отметки

# Режим тестирования - если True, сообщения не отправляются в каналы
TEST_MODE = False

class SupportBot:
    def __init__(self):
        self.application = Application.builder().token(BOT_TOKEN).build()
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        # Обработчик команды /start
        self.application.add_handler(CommandHandler("start", self._start_command))
        self.application.add_handler(CommandHandler("help", self._help_command))
        
        # Обработчик callback запросов (нажатия на кнопки)
        self.application.add_handler(CallbackQueryHandler(self._handle_category_selection, pattern="^category_"))
        self.application.add_handler(CallbackQueryHandler(self._handle_back_to_menu, pattern="^back_to_menu$"))
        
        # Обработчик всех текстовых сообщений
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text_message))
        
        # Обработчик медиа сообщений (фото, видео, документы и т.д.)
        self.application.add_handler(MessageHandler(
            filters.PHOTO | filters.VIDEO | filters.Document.ALL | filters.AUDIO | filters.VOICE | filters.VIDEO_NOTE,
            self._handle_media_message
        ))
        
        # Обработчик ошибок
        self.application.add_error_handler(self._error_handler)
    
    async def _start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /start"""
        await self._show_welcome_menu(update, context)
    
    async def _help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /help"""
        help_message = (
            "📋 <b>Справка по использованию бота:</b>\n\n"
            "📝 <b>Отправка сообщения:</b>\n"
            "• Просто напишите текст сообщения\n"
            "• Отправьте фото, видео или документ\n"
            "• Запишите голосовое сообщение\n\n"
            "📤 <b>Что происходит:</b>\n"
            "• Ваше сообщение пересылается в группу поддержки\n"
            "• Специалисты получат уведомление\n"
            "• Ответ придет в личные сообщения\n\n"
            "⚡ <b>Команды:</b>\n"
            "/start - Начать работу с ботом\n"
            "/help - Показать эту справку\n\n"
            "🕐 <b>Время ответа:</b> до 24 часов"
        )
        
        await update.message.reply_text(help_message, parse_mode=ParseMode.HTML)
    
    async def _show_welcome_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Показать приветственное меню с выбором категории"""
        welcome_message = (
            "👋 Добро пожаловать в Kindy Техподдержку!\n"
            "Выберите, с чем связано ваше обращение:"
        )
        
        keyboard = [
            [InlineKeyboardButton("🧾 Сотрудничество / Партнёрство", callback_data="category_partnership")],
            [InlineKeyboardButton("🧠 Не разобрался с функцией", callback_data="category_learning")],
            [InlineKeyboardButton("⚙️ Что-то не работает / Ошибка", callback_data="category_technical")],
            [InlineKeyboardButton("💳 Оплата / Биллинг", callback_data="category_billing")],
            [InlineKeyboardButton("💬 Другое", callback_data="category_other")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=welcome_message,
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                text=welcome_message,
                reply_markup=reply_markup
            )
    
    async def _handle_category_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик выбора категории"""
        query = update.callback_query
        await query.answer()
        
        category = query.data.replace("category_", "")
        context.user_data['selected_category'] = category
        
        # Показываем форму для сбора информации
        await self._show_info_form(query, context)
    
    async def _handle_back_to_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Возврат к главному меню"""
        query = update.callback_query
        await query.answer()
        
        # Очищаем данные пользователя
        context.user_data.clear()
        await self._show_welcome_menu(update, context)
    
    async def _show_info_form(self, query, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Показать форму для сбора информации"""
        category_names = {
            "partnership": "🧾 Сотрудничество / Партнёрство",
            "learning": "🧠 Не разобрался с функцией", 
            "technical": "⚙️ Что-то не работает / Ошибка",
            "billing": "💳 Оплата / Биллинг",
            "other": "💬 Другое"
        }
        
        selected_category = context.user_data.get('selected_category', '')
        category_name = category_names.get(selected_category, "Неизвестная категория")
        
        form_message = (
            f"📋 <b>Категория:</b> {category_name}\n\n"
            "Пожалуйста, предоставьте следующую информацию:\n\n"
            "1️⃣ <b>Ваше имя</b>\n"
            "2️⃣ <b>Контакт для связи</b> (если у вас нет Telegram username)\n"
            "3️⃣ <b>Краткое описание проблемы</b>\n\n"
            "Отправьте всю информацию одним сообщением."
        )
        
        keyboard = [[InlineKeyboardButton("🔙 Назад к меню", callback_data="back_to_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text=form_message,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup
        )
    
    async def _process_user_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработка запроса пользователя и маршрутизация"""
        try:
            user = update.effective_user
            selected_category = context.user_data.get('selected_category')
            user_message = update.message.text
            
            # Формируем информацию о пользователе
            user_info = self._format_user_info(user)
            
            # Формируем сообщение для группы поддержки
            category_names = {
                "partnership": "🧾 Сотрудничество / Партнёрство",
                "learning": "🧠 Не разобрался с функцией",
                "technical": "⚙️ Что-то не работает / Ошибка", 
                "billing": "💳 Оплата / Биллинг",
                "other": "💬 Другое"
            }
            
            category_name = category_names.get(selected_category, "Неизвестная категория")
            
            support_message = (
                f"🆕 <b>Новое обращение в службу поддержки</b>\n\n"
                f"📋 <b>Категория:</b> {category_name}\n\n"
                f"👤 <b>Пользователь:</b>\n{user_info}\n\n"
                f"📝 <b>Описание проблемы:</b>\n<code>{user_message}</code>\n\n"
                f"🆔 <b>Chat ID:</b> <code>{update.effective_chat.id}</code>"
            )
            
            # Получаем канал и топик для выбранной категории
            channel_id = SUPPORT_CHANNELS.get(selected_category, SUPPORT_CHANNELS["other"])
            topic_id = TOPIC_IDS.get(selected_category, TOPIC_IDS["other"])
            
            if TEST_MODE:
                # В тестовом режиме только логируем
                logger.info(f"[ТЕСТ] Сообщение для отправки в топик {topic_id} канала {channel_id}:")
                logger.info(f"[ТЕСТ] {support_message}")
                admin_mentions = " ".join([f"@{username}" for username in ADMIN_USERNAMES])
                logger.info(f"[ТЕСТ] Уведомление для {admin_mentions}")
            else:
                # Отправляем сообщение в соответствующий топик канала
                logger.info(f"Отправляю сообщение в топик {topic_id} канала {channel_id}")
                sent_message = await context.bot.send_message(
                    chat_id=channel_id,
                    text=support_message,
                    parse_mode=ParseMode.HTML,
                    message_thread_id=topic_id
                )
                
                # Отмечаем администратора
                await context.bot.send_message(
                    chat_id=channel_id,
                    text=f"{' '.join([f'@{username}' for username in ADMIN_USERNAMES])} новое обращение!",
                    reply_to_message_id=sent_message.message_id,
                    message_thread_id=topic_id
                )
            
            # Отправляем подтверждение пользователю
            confirmation_message = (
                f"✅ <b>Ваш запрос принят!</b>\n\n"
                f"📋 <b>Категория:</b> {category_name}\n"
                f"📤 Мы передали информацию ответственному специалисту.\n"
                f"⏳ Ожидайте ответа.\n\n"
                f"🆔 <b>Номер обращения:</b> <code>{update.effective_chat.id}</code>"
            )
            
            await update.message.reply_text(confirmation_message, parse_mode=ParseMode.HTML)
            
            # Очищаем данные пользователя
            context.user_data.clear()
            
            logger.info(f"Запрос от пользователя {user.id} обработан и отправлен в топик {topic_id}")
            
        except Exception as e:
            logger.error(f"Ошибка при обработке запроса: {e}")
            await update.message.reply_text(
                "❌ Произошла ошибка при отправке запроса. Попробуйте позже или используйте /start для начала заново."
            )
    
    async def _handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик текстовых сообщений"""
        # Обрабатываем только сообщения из личных чатов (не из каналов)
        if update.effective_chat.type == "private":
            # Проверяем, есть ли выбранная категория
            if 'selected_category' in context.user_data:
                await self._process_user_request(update, context)
            else:
                # Если категория не выбрана, показываем меню
                await self._show_welcome_menu(update, context)
        else:
            logger.info(f"Игнорирую текстовое сообщение из чата типа {update.effective_chat.type}")
    
    async def _handle_media_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик медиа сообщений"""
        # Обрабатываем только сообщения из личных чатов (не из каналов)
        if update.effective_chat.type == "private":
            # Если есть выбранная категория, обрабатываем медиа как часть запроса
            if 'selected_category' in context.user_data:
                await self._process_media_request(update, context)
            else:
                # Если категория не выбрана, показываем меню
                await self._show_welcome_menu(update, context)
        else:
            logger.info(f"Игнорирую медиа сообщение из чата типа {update.effective_chat.type}")
    
    async def _process_media_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработка медиа запроса пользователя"""
        try:
            user = update.effective_user
            selected_category = context.user_data.get('selected_category')
            message_type = self._get_message_type(update.message)
            
            # Формируем информацию о пользователе
            user_info = self._format_user_info(user)
            
            # Формируем сообщение для группы поддержки
            category_names = {
                "partnership": "🧾 Сотрудничество / Партнёрство",
                "learning": "🧠 Не разобрался с функцией",
                "technical": "⚙️ Что-то не работает / Ошибка", 
                "billing": "💳 Оплата / Биллинг",
                "other": "💬 Другое"
            }
            
            category_name = category_names.get(selected_category, "Неизвестная категория")
            
            support_message = (
                f"🆕 <b>Новое обращение в службу поддержки</b>\n\n"
                f"📋 <b>Категория:</b> {category_name}\n\n"
                f"👤 <b>Пользователь:</b>\n{user_info}\n\n"
                f"📎 <b>Тип вложения:</b> {message_type}\n"
                f"🆔 <b>Chat ID:</b> <code>{update.effective_chat.id}</code>\n\n"
                f"📋 <b>Вложение:</b>"
            )
            
            # Получаем канал и топик для выбранной категории
            channel_id = SUPPORT_CHANNELS.get(selected_category, SUPPORT_CHANNELS["other"])
            topic_id = TOPIC_IDS.get(selected_category, TOPIC_IDS["other"])
            
            if TEST_MODE:
                # В тестовом режиме только логируем
                logger.info(f"[ТЕСТ] Медиа сообщение для отправки в топик {topic_id} канала {channel_id}:")
                logger.info(f"[ТЕСТ] {support_message}")
                admin_mentions = " ".join([f"@{username}" for username in ADMIN_USERNAMES])
                logger.info(f"[ТЕСТ] Уведомление для {admin_mentions}")
            else:
                # Отправляем описание в соответствующий топик канала
                logger.info(f"Отправляю описание медиа в топик {topic_id} канала {channel_id}")
                sent_message = await context.bot.send_message(
                    chat_id=channel_id,
                    text=support_message,
                    parse_mode=ParseMode.HTML,
                    message_thread_id=topic_id
                )
                
                # Пересылаем оригинальное медиа сообщение
                await update.message.forward(
                    chat_id=channel_id,
                    message_thread_id=topic_id
                )
                
                # Отмечаем администратора
                await context.bot.send_message(
                    chat_id=channel_id,
                    text=f"{' '.join([f'@{username}' for username in ADMIN_USERNAMES])} новое обращение!",
                    reply_to_message_id=sent_message.message_id,
                    message_thread_id=topic_id
                )
            
            # Отправляем подтверждение пользователю
            confirmation_message = (
                f"✅ <b>Ваш запрос принят!</b>\n\n"
                f"📋 <b>Категория:</b> {category_name}\n"
                f"📎 <b>Вложение:</b> {message_type}\n"
                f"📤 Мы передали информацию ответственному специалисту.\n"
                f"⏳ Ожидайте ответа.\n\n"
                f"🆔 <b>Номер обращения:</b> <code>{update.effective_chat.id}</code>"
            )
            
            await update.message.reply_text(confirmation_message, parse_mode=ParseMode.HTML)
            
            # Очищаем данные пользователя
            context.user_data.clear()
            
            logger.info(f"Медиа запрос от пользователя {user.id} обработан и отправлен в топик {topic_id}")
            
        except Exception as e:
            logger.error(f"Ошибка при обработке медиа запроса: {e}")
            await update.message.reply_text(
                "❌ Произошла ошибка при отправке запроса. Попробуйте позже или используйте /start для начала заново."
            )
    
    def _get_message_type(self, message) -> str:
        """Определение типа сообщения"""
        if message.photo:
            return "фото"
        elif message.video:
            return "видео"
        elif message.document:
            return "документ"
        elif message.audio:
            return "аудио"
        elif message.voice:
            return "голосовое сообщение"
        elif message.video_note:
            return "видео-заметка"
        else:
            return "медиа файл"
    
    
    def _format_user_info(self, user) -> str:
        """Форматирование информации о пользователе"""
        user_info = []
        
        if user.first_name:
            user_info.append(f"Имя: {user.first_name}")
        if user.last_name:
            user_info.append(f"Фамилия: {user.last_name}")
        if user.username:
            user_info.append(f"Username: @{user.username}")
        user_info.append(f"ID: {user.id}")
        
        return "\n".join(user_info)
    
    async def _error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик ошибок"""
        logger.error(f"Ошибка при обработке обновления {update}: {context.error}")
    
    def run(self):
        """Запуск бота"""
        logger.info("Запуск бота службы поддержки Kindy...")
        logger.info(f"Каналы поддержки: {SUPPORT_CHANNELS}")
        logger.info(f"Топики: {TOPIC_IDS}")
        admin_mentions = " ".join([f"@{username}" for username in ADMIN_USERNAMES])
        logger.info(f"Администраторы для отметки: {admin_mentions}")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

def main():
    """Главная функция"""
    try:
        bot = SupportBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")

if __name__ == '__main__':
    main()
