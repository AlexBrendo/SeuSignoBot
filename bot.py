"""
bot.py
Bot de horóscopo diário para Telegram — interface 100% por botões.

O usuário nunca precisa digitar comandos ou horários manualmente:
- Um menu fixo (teclado embaixo da tela) sempre visível com as opções.
- Escolha de signo por botões (inline).
- Escolha de horário por botões (inline, grade de horas).

O comando /start ainda existe porque o Telegram exige que a conversa seja
iniciada pelo usuário de alguma forma — mas depois disso, tudo é por botão.

Requer a variável de ambiente BOT_TOKEN com o token do @BotFather.
"""

import os
import logging
from datetime import datetime

import pytz
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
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

# Configuração da doação — preencha via variáveis de ambiente.
# PIX_CHAVE: sua chave Pix (CPF, e-mail, celular ou chave aleatória)
# PIX_NOME: nome do titular da chave (aparece para a pessoa conferir)
# DOACAO_LINK: link opcional de uma página externa (Livepix, Apoia.se, PayPal...)
PIX_CHAVE = os.environ.get("PIX_CHAVE", "").strip()
PIX_NOME = os.environ.get("PIX_NOME", "").strip()
DOACAO_LINK = os.environ.get("DOACAO_LINK", "").strip()

# Textos dos botões do menu fixo (ReplyKeyboard)
MENU_SIGNO = "🌟 Escolher Signo"
MENU_HORARIO = "⏰ Definir Horário"
MENU_HOJE = "🔮 Ver Horóscopo de Hoje"
MENU_PARAR = "⏸️ Parar Notificações"
MENU_DOAR = "💖 Apoiar o Projeto"
MENU_AJUDA = "❓ Ajuda"


def menu_principal() -> ReplyKeyboardMarkup:
    """Teclado fixo que fica sempre visível embaixo da tela do usuário."""
    botoes = [
        [KeyboardButton(MENU_SIGNO), KeyboardButton(MENU_HORARIO)],
        [KeyboardButton(MENU_HOJE)],
        [KeyboardButton(MENU_DOAR)],
        [KeyboardButton(MENU_PARAR), KeyboardButton(MENU_AJUDA)],
    ]
    return ReplyKeyboardMarkup(botoes, resize_keyboard=True)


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


def teclado_horarios() -> InlineKeyboardMarkup:
    """Grade de horários (de hora em hora, 00:00 a 23:00) para escolher sem digitar."""
    botoes = []
    linha = []
    for hora in range(24):
        rotulo = f"{hora:02d}:00"
        linha.append(InlineKeyboardButton(rotulo, callback_data=f"horario:{rotulo}"))
        if len(linha) == 4:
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
        "Use os botões abaixo para navegar. Primeiro, escolha o seu signo:"
    )
    await update.message.reply_text(texto, reply_markup=menu_principal())
    await update.message.reply_text("Escolha o seu signo:", reply_markup=teclado_signos())


async def mostrar_escolha_signo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    nome = update.effective_user.first_name
    db.upsert_usuario(chat_id, nome)
    await update.message.reply_text(
        "Escolha o seu signo:", reply_markup=teclado_signos()
    )


async def mostrar_escolha_horario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    usuario = db.get_usuario(chat_id)
    if not usuario or not usuario["signo"]:
        await update.message.reply_text(
            "Antes de definir o horário, escolha seu signo 😉",
            reply_markup=teclado_signos(),
        )
        return
    await update.message.reply_text(
        "Escolha o horário em que quer receber seu horóscopo todos os dias "
        "(horário de Brasília):",
        reply_markup=teclado_horarios(),
    )


async def enviar_hoje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    usuario = db.get_usuario(chat_id)
    if not usuario or not usuario["signo"]:
        await update.message.reply_text(
            "Você ainda não escolheu um signo. Escolha abaixo 😉",
            reply_markup=teclado_signos(),
        )
        return

    texto = content.gerar_horoscopo(usuario["signo"])
    await update.message.reply_text(texto, parse_mode=ParseMode.MARKDOWN)


async def parar_notificacoes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    db.set_ativo(chat_id, False)
    await update.message.reply_text(
        "Notificações diárias pausadas ⏸️\n\n"
        "Quando quiser voltar, é só escolher o horário de novo no menu.",
        reply_markup=menu_principal(),
    )


async def mostrar_doacao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not PIX_CHAVE and not DOACAO_LINK:
        await update.message.reply_text(
            "A doação ainda não foi configurada por aqui, mas obrigado pela "
            "intenção! 💖"
        )
        return

    partes = ["💖 *Apoie este projeto!*\n"]
    partes.append(
        "Este bot é mantido de forma independente. Se ele te ajuda no dia a "
        "dia, considere fazer uma doação — qualquer valor ajuda a manter o "
        "projeto no ar. 🙏\n"
    )

    if PIX_CHAVE:
        titular = f" ({PIX_NOME})" if PIX_NOME else ""
        partes.append(
            f"*Chave Pix{titular}:*\n`{PIX_CHAVE}`\n"
            "_(toque na chave acima para copiar)_"
        )

    texto = "\n".join(partes)

    botoes = None
    if DOACAO_LINK:
        botoes = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔗 Doar por outro meio", url=DOACAO_LINK)]]
        )

    await update.message.reply_text(
        texto, parse_mode=ParseMode.MARKDOWN, reply_markup=botoes
    )


async def mostrar_ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = (
        "*Como usar:*\n\n"
        f"{MENU_SIGNO} — escolher ou trocar seu signo\n"
        f"{MENU_HORARIO} — escolher o horário do envio diário\n"
        f"{MENU_HOJE} — ver o horóscopo de hoje na hora\n"
        f"{MENU_PARAR} — pausar os envios diários\n"
        f"{MENU_DOAR} — apoiar o projeto com uma doação\n\n"
        "É só usar os botões fixos do menu, sem precisar digitar nada!"
    )
    await update.message.reply_text(texto, parse_mode=ParseMode.MARKDOWN)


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
            f"Quer mudar o horário? Use o botão \"{MENU_HORARIO}\" no menu."
        )
        await query.edit_message_text(texto, parse_mode=ParseMode.MARKDOWN)
    else:
        texto = f"Signo definido como *{signo}* ✅\n\nAgora escolha o horário:"
        await query.edit_message_text(texto, parse_mode=ParseMode.MARKDOWN)
        await context.bot.send_message(
            chat_id=chat_id,
            text="Escolha o horário em que quer receber seu horóscopo todos os dias:",
            reply_markup=teclado_horarios(),
        )


async def callback_horario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    horario = query.data.split(":", 1)[1]

    db.set_horario(chat_id, horario)
    db.set_ativo(chat_id, True)

    texto = (
        f"Prontinho! ⏰ Você receberá seu horóscopo todos os dias às *{horario}* "
        "(horário de Brasília).\n\nQuer ver o de hoje agora? Use o menu abaixo."
    )
    await query.edit_message_text(texto, parse_mode=ParseMode.MARKDOWN)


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

    # /start continua existindo pois é a única forma do usuário iniciar a conversa
    app.add_handler(CommandHandler("start", start))

    # Roteamento dos botões do menu fixo (ReplyKeyboard)
    app.add_handler(MessageHandler(filters.Text([MENU_SIGNO]), mostrar_escolha_signo))
    app.add_handler(MessageHandler(filters.Text([MENU_HORARIO]), mostrar_escolha_horario))
    app.add_handler(MessageHandler(filters.Text([MENU_HOJE]), enviar_hoje))
    app.add_handler(MessageHandler(filters.Text([MENU_PARAR]), parar_notificacoes))
    app.add_handler(MessageHandler(filters.Text([MENU_DOAR]), mostrar_doacao))
    app.add_handler(MessageHandler(filters.Text([MENU_AJUDA]), mostrar_ajuda))

    # Botões inline (signo e horário)
    app.add_handler(CallbackQueryHandler(callback_signo, pattern=r"^signo:"))
    app.add_handler(CallbackQueryHandler(callback_horario, pattern=r"^horario:"))

    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(enviar_notificacoes, "cron", minute="*", args=[app])
    scheduler.start()

    logger.info("Bot iniciado. Aguardando mensagens...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
