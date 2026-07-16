"""
database.py
Camada simples de persistência usando SQLite.
Guarda: chat_id, signo escolhido e horário (HH:MM) em que o usuário
quer receber o horóscopo diário.
"""

import sqlite3
from contextlib import contextmanager
from typing import Optional, List, Tuple

DB_PATH = "horoscopo_bot.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                chat_id INTEGER PRIMARY KEY,
                nome TEXT,
                signo TEXT,
                horario TEXT,
                ativo INTEGER DEFAULT 1
            )
            """
        )


def upsert_usuario(chat_id: int, nome: Optional[str] = None):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO usuarios (chat_id, nome)
            VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET nome=excluded.nome
            """,
            (chat_id, nome),
        )


def set_signo(chat_id: int, signo: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE usuarios SET signo = ? WHERE chat_id = ?", (signo, chat_id)
        )


def set_horario(chat_id: int, horario: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE usuarios SET horario = ? WHERE chat_id = ?", (horario, chat_id)
        )


def set_ativo(chat_id: int, ativo: bool):
    with get_conn() as conn:
        conn.execute(
            "UPDATE usuarios SET ativo = ? WHERE chat_id = ?", (1 if ativo else 0, chat_id)
        )


def get_usuario(chat_id: int) -> Optional[sqlite3.Row]:
    with get_conn() as conn:
        cur = conn.execute("SELECT * FROM usuarios WHERE chat_id = ?", (chat_id,))
        return cur.fetchone()


def get_usuarios_por_horario(horario: str) -> List[sqlite3.Row]:
    """Retorna todos os usuários ativos, com signo definido, cujo horário
    de notificação bate com o horário informado (formato HH:MM)."""
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT * FROM usuarios
            WHERE horario = ? AND signo IS NOT NULL AND ativo = 1
            """,
            (horario,),
        )
        return cur.fetchall()


def listar_todos() -> List[sqlite3.Row]:
    with get_conn() as conn:
        cur = conn.execute("SELECT * FROM usuarios")
        return cur.fetchall()
