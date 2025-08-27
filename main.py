import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфигурация бота
BOT_TOKEN = "8345895815:AAGdBZipHzRiXWYDwHaRGEUzza8ej90SKFc"
SUPPORT_GROUP_ID = -1002655027782  # ID канала поддержки (из ссылки t.me/c/2655027782)
TOPIC_ID = 14769  # ID топика (из ссылки t.me/c/2655027782/14769)
ADMIN_USERNAME = "anything_ai"  # Пользователь для отметки

class SupportBot:
    def __init__(self):
        self.application = Application.builder().token(BOT_TOKEN).build()
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        # Обработчик команды /start
        self.application.add_handler(CommandHandler("start", self._start_command))
        self.application.add_handler(CommandHandler("help", self._help_command))
        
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
        user = update.effective_user
        welcome_message = (
            f"👋 Привет, {user.first_name}!\n\n"
            "🤖 Я бот службы поддержки.\n"
            "📝 Отправьте мне ваше сообщение, и я перешлю его в группу поддержки.\n"
            "⏳ Наши специалисты ответят вам в ближайшее время.\n\n"
            "💡 Используйте /help для получения справки."
        )
        
        await update.message.reply_text(welcome_message)
    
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
    
    async def _handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик текстовых сообщений"""
        # Обрабатываем только сообщения из личных чатов (не из каналов)
        if update.effective_chat.type == "private":
            await self._forward_message_to_support(update, context, "текстовое сообщение")
        else:
            logger.info(f"Игнорирую текстовое сообщение из чата типа {update.effective_chat.type}")
    
    async def _handle_media_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик медиа сообщений"""
        # Обрабатываем только сообщения из личных чатов (не из каналов)
        if update.effective_chat.type == "private":
            message_type = self._get_message_type(update.message)
            await self._forward_message_to_support(update, context, message_type)
        else:
            logger.info(f"Игнорирую медиа сообщение из чата типа {update.effective_chat.type}")
    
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
    
    async def _forward_message_to_support(self, update: Update, context: ContextTypes.DEFAULT_TYPE, message_type: str) -> None:
        """Пересылка сообщения в группу поддержки"""
        try:
            user = update.effective_user
            chat_id = update.effective_chat.id
            
            # Формируем информацию о пользователе
            user_info = self._format_user_info(user)
            
            # Формируем сообщение для группы поддержки
            support_message = (
                f"🆕 <b>Новое обращение в службу поддержки</b>\n\n"
                f"👤 <b>Пользователь:</b>\n{user_info}\n\n"
                f"📝 <b>Тип сообщения:</b> {message_type}\n"
                f"🆔 <b>Chat ID:</b> <code>{chat_id}</code>\n\n"
                f"📋 <b>Сообщение:</b>\n"
            )
            
            # Если это текстовое сообщение, добавляем текст
            if update.message.text:
                support_message += f"<code>{update.message.text}</code>"
            
            # Отправляем сообщение в топик канала поддержки
            logger.info(f"Отправляю сообщение в топик {TOPIC_ID} канала {SUPPORT_GROUP_ID}")
            sent_message = await context.bot.send_message(
                chat_id=SUPPORT_GROUP_ID,
                text=support_message,
                parse_mode=ParseMode.HTML,
                message_thread_id=TOPIC_ID
            )
            
            # Отмечаем пользователя @anything_ai в том же топике
            await context.bot.send_message(
                chat_id=SUPPORT_GROUP_ID,
                text=f"@{ADMIN_USERNAME} новое обращение!",
                reply_to_message_id=sent_message.message_id,
                message_thread_id=TOPIC_ID
            )
            
            # Пересылаем оригинальное сообщение в топик канала
            await update.message.forward(
                chat_id=SUPPORT_GROUP_ID,
                message_thread_id=TOPIC_ID
            )
            
            # Отправляем подтверждение пользователю
            confirmation_message = (
                f"✅ <b>Сообщение отправлено!</b>\n\n"
                f"📤 Ваше {message_type} переслано в топик службы поддержки.\n"
                f"👨‍💼 Специалисты рассмотрят ваше обращение.\n"
                f"⏳ Ожидайте ответа в ближайшее время.\n\n"
                f"🆔 <b>Номер обращения:</b> <code>{chat_id}</code>"
            )
            
            await update.message.reply_text(confirmation_message, parse_mode=ParseMode.HTML)
            
            logger.info(f"Сообщение от пользователя {user.id} переслано в топик канала поддержки")
            
        except Exception as e:
            logger.error(f"Ошибка при пересылке сообщения: {e}")
            await update.message.reply_text(
                "❌ Произошла ошибка при отправке сообщения. Попробуйте позже."
            )
    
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
        logger.info("Запуск бота службы поддержки...")
        logger.info(f"ID канала поддержки: {SUPPORT_GROUP_ID}")
        logger.info(f"ID топика: {TOPIC_ID}")
        logger.info(f"Администратор для отметки: @{ADMIN_USERNAME}")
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
