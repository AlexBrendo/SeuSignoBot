"""
bot.py
Bot de horóscopo diário para Telegram.

Comandos:
  /start   - Boas-vindas + escolha do signo
  /signo   - Alterar o signo escolhido
  /horario - Definir o horário diário de notificação (formato HH:MM)
  /hoje    - Ver o horóscopo de hoje na hora
  /parar   - Pausar as notificações diárias
  /ajuda   - Lista de comandos

Requer a variável de ambiente BOT_TOKEN com o token do @BotFather.
"""

import os
import re
import logging
from datetime import datetime

import pytz
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import database as db
import content

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TIMEZONE = pytz.timezone("America/Sao_Paulo")
BOT_TOKEN = os.environ.get("BOT_TOKEN")

# Estado temporário: quais chats estão no meio da definição de horário
AGUARDANDO_HORARIO = set()


def teclado_signos() -> InlineKeyboardMarkup:
    botoes = []
    linha = []
    for i, signo in enumerate(content.SIGNOS, start=1):
        emoji = content.EMOJI_SIGNO.get(signo, "")
        linha.append(InlineKeyboardButton(f"{emoji} {signo}", callback_data=f"signo:{signo}"))
        if i % 3 == 0:
            botoes.append(linha)
            linha = []
    if linha:
        botoes.append(linha)
    return InlineKeyboardMarkup(botoes)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    nome = update.effective_user.first_name
    db.upsert_usuario(chat_id, nome)

    texto = (
        f"Olá, {nome}! 🔮\n\n"
        "Eu sou seu assistente de horóscopo diário. Todos os dias posso te enviar:\n"
        "💼 Trabalho · 🧘 Bem-estar · ❤️ Amor · 🍀 Sorte do dia · 🎨 Cor do dia\n\n"
        "Primeiro, escolha o seu signo abaixo:"
    )
    await update.message.reply_text(texto, reply_markup=teclado_signos())


async def escolher_signo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    nome = update.effective_user.first_name
    db.upsert_usuario(chat_id, nome)
    await update.message.reply_text(
        "Escolha o seu signo:", reply_markup=teclado_signos()
    )


async def callback_signo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    signo = query.data.split(":", 1)[1]
    db.set_signo(chat_id, signo)
    db.set_ativo(chat_id, True)

    usuario = db.get_usuario(chat_id)
    if usuario and usuario["horario"]:
        texto = (
            f"Signo definido como *{signo}* ✅\n\n"
            f"Você já recebe seu horóscopo todos os dias às *{usuario['horario']}*.\n"
            "Quer mudar o horário? Use /horario"
        )
    else:
        texto = (
            f"Signo definido como *{signo}* ✅\n\n"
            "Agora me diga em qual horário você quer receber seu horóscopo todos os dias.\n"
            "Use o comando /horario e depois me envie o horário no formato *HH:MM* "
            "(exemplo: 08:00)."
        )
    await query.edit_message_text(texto, parse_mode=ParseMode.MARKDOWN)


async def pedir_horario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    usuario = db.get_usuario(chat_id)
    if not usuario or not usuario["signo"]:
        await update.message.reply_text(
            "Antes de definir o horário, escolha seu signo com /signo 😉"
        )
        return

    AGUARDANDO_HORARIO.add(chat_id)
    await update.message.reply_text(
        "Certo! Me envie o horário desejado no formato *HH:MM* (exemplo: 07:30).",
        parse_mode=ParseMode.MARKDOWN,
    )


async def receber_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in AGUARDANDO_HORARIO:
        return  # ignora mensagens fora de contexto

    texto = update.message.text.strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", texto):
        await update.message.reply_text(
            "Formato inválido. Envie o horário como *HH:MM*, por exemplo 07:30.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    db.set_horario(chat_id, texto)
    db.set_ativo(chat_id, True)
    AGUARDANDO_HORARIO.discard(chat_id)

    await update.message.reply_text(
        f"Prontinho! ⏰ Você receberá seu horóscopo todos os dias às *{texto}* "
        "(horário de Brasília).\n\nQuer ver o de hoje agora? Use /hoje",
        parse_mode=ParseMode.MARKDOWN,
    )


async def hoje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    usuario = db.get_usuario(chat_id)
    if not usuario or not usuario["signo"]:
        await update.message.reply_text(
            "Você ainda não escolheu um signo. Use /signo para escolher 😉"
        )
        return

    texto = content.gerar_horoscopo(usuario["signo"])
    await update.message.reply_text(texto, parse_mode=ParseMode.MARKDOWN)


async def parar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    db.set_ativo(chat_id, False)
    await update.message.reply_text(
        "Notificações diárias pausadas. Quando quiser voltar, use /signo ou /horario novamente."
    )


async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = (
        "*Comandos disponíveis:*\n"
        "/start - Começar e escolher o signo\n"
        "/signo - Alterar o signo\n"
        "/horario - Definir o horário da notificação diária\n"
        "/hoje - Ver o horóscopo de hoje agora\n"
        "/parar - Pausar as notificações diárias\n"
        "/ajuda - Ver esta mensagem"
    )
    await update.message.reply_text(texto, parse_mode=ParseMode.MARKDOWN)


async def enviar_notificacoes(app: Application):
    """Job executado a cada minuto: verifica quem deve receber o horóscopo agora."""
    agora = datetime.now(TIMEZONE).strftime("%H:%M")
    usuarios = db.get_usuarios_por_horario(agora)
    for usuario in usuarios:
        try:
            texto = content.gerar_horoscopo(usuario["signo"])
            await app.bot.send_message(
                chat_id=usuario["chat_id"], text=texto, parse_mode=ParseMode.MARKDOWN
            )
        except Exception as e:
            logger.warning("Falha ao enviar para %s: %s", usuario["chat_id"], e)


def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Defina a variável de ambiente BOT_TOKEN com o token do seu bot (via @BotFather)."
        )

    db.init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("signo", escolher_signo))
    app.add_handler(CommandHandler("horario", pedir_horario))
    app.add_handler(CommandHandler("hoje", hoje))
    app.add_handler(CommandHandler("parar", parar))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CallbackQueryHandler(callback_signo, pattern=r"^signo:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receber_texto))

    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(enviar_notificacoes, "cron", minute="*", args=[app])
    scheduler.start()

    logger.info("Bot iniciado. Aguardando mensagens...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
