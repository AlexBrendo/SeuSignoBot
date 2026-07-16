"""
content.py
Gera o horóscopo diário: trabalho, bem-estar, amor, sorte do dia e cor do dia.

A geração é determinística por (signo + categoria + data), ou seja: todo mundo
do mesmo signo recebe o mesmo texto no mesmo dia, mas o texto muda diariamente
e varia de signo para signo, sem precisar de nenhuma API externa.
"""

import random
import hashlib
from datetime import date

SIGNOS = [
    "Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem",
    "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes",
]

EMOJI_SIGNO = {
    "Áries": "♈", "Touro": "♉", "Gêmeos": "♊", "Câncer": "♋",
    "Leão": "♌", "Virgem": "♍", "Libra": "♎", "Escorpião": "♏",
    "Sagitário": "♐", "Capricórnio": "♑", "Aquário": "♒", "Peixes": "♓",
}

CORES = [
    "Vermelho", "Azul", "Verde", "Amarelo", "Roxo", "Laranja", "Rosa",
    "Branco", "Dourado", "Prateado", "Turquesa", "Coral", "Lilás", "Bordô",
    "Verde-água", "Azul-marinho",
]

NUMEROS_SORTE = list(range(1, 61))

TRABALHO = [
    "É um bom dia para colocar em ordem tarefas atrasadas; sua produtividade estará em alta.",
    "Evite discussões com colegas hoje; a paciência será sua melhor ferramenta.",
    "Uma proposta ou ideia sua pode ganhar destaque — tenha coragem de se posicionar.",
    "O dia pede foco: organize prioridades antes de começar qualquer tarefa nova.",
    "Boas notícias profissionais podem surgir, mesmo que de forma inesperada.",
    "Momento ideal para networking; uma conversa casual pode abrir portas.",
    "Cuidado com fofocas no ambiente de trabalho — mantenha-se neutro.",
    "Sua criatividade estará em alta, ótimo para resolver problemas complexos.",
    "É hora de rever planos financeiros ligados à carreira.",
    "Trabalho em equipe traz resultados melhores do que tentar fazer tudo sozinho hoje.",
    "Uma pequena vitória profissional vai renovar sua confiança.",
    "Evite prometer prazos apertados demais; seja realista com o tempo.",
]

BEM_ESTAR = [
    "Reserve um tempo para respirar fundo e desacelerar — seu corpo pede uma pausa.",
    "Uma caminhada ao ar livre pode melhorar muito o seu humor hoje.",
    "Cuidado com o excesso de cafeína; hidrate-se bem ao longo do dia.",
    "Dormir um pouco mais cedo hoje fará diferença na sua disposição amanhã.",
    "Pratique alguma atividade física leve, mesmo que por poucos minutos.",
    "Momento propício para meditar ou simplesmente ficar em silêncio por alguns minutos.",
    "Evite excessos alimentares; opte por refeições mais leves.",
    "Sua energia está em alta — aproveite para colocar o corpo em movimento.",
    "Cuide da sua saúde emocional conversando com alguém de confiança.",
    "Pequenos alongamentos ao longo do dia vão aliviar tensões acumuladas.",
    "Desconecte-se das telas por um tempo; seus olhos e mente agradecem.",
    "Um banho relaxante à noite ajuda a fechar o dia com leveza.",
]

AMOR = [
    "Alguém especial pode surpreendê-lo(a) com um gesto carinhoso hoje.",
    "Se está em um relacionamento, o diálogo aberto fortalece a conexão.",
    "Solteiros(as) podem ter um encontro inesperado e interessante.",
    "Evite ciúmes ou possessividade; confiança é a base de tudo hoje.",
    "Um clima de romance paira no ar — aproveite para se aproximar de quem gosta.",
    "Mágoas antigas podem vir à tona; use isso para uma conversa sincera.",
    "Demonstre mais afeto às pessoas que ama — pequenos gestos fazem diferença.",
    "Momento de reflexão sobre o que realmente busca em um relacionamento.",
    "Uma mensagem inesperada pode alegrar seu dia no campo amoroso.",
    "Evite decisões precipitadas no amor; dê tempo ao tempo.",
    "A paixão está em alta, aproveite para surpreender quem ama.",
    "Cuidado com desentendimentos bobos que podem virar discussão à toa.",
]

SORTE_FRASES = [
    "A sorte está do seu lado em pequenas decisões do dia a dia.",
    "Um convite inesperado pode trazer boas surpresas.",
    "Confie na sua intuição — ela estará bastante afiada hoje.",
    "Uma oportunidade financeira pode aparecer, fique atento(a).",
    "O universo conspira a seu favor em assuntos burocráticos hoje.",
    "Evite apostas ou riscos desnecessários; a cautela traz mais sorte.",
    "Boas notícias podem chegar por telefone ou mensagem.",
    "Um encontro casual pode se transformar em algo proveitoso.",
    "Dia favorável para resolver pendências que estavam paradas.",
    "A sorte favorece quem se arrisca com equilíbrio hoje.",
    "Pequenos imprevistos podem, na verdade, abrir boas portas.",
    "Mantenha-se otimista; os astros favorecem novos começos.",
]


def _seed_for(signo: str, categoria: str, dia: date) -> int:
    """Gera uma seed determinística a partir de signo + categoria + data."""
    chave = f"{signo}-{categoria}-{dia.isoformat()}"
    return int(hashlib.sha256(chave.encode("utf-8")).hexdigest(), 16)


def _escolher(lista, signo: str, categoria: str, dia: date):
    seed = _seed_for(signo, categoria, dia)
    rng = random.Random(seed)
    return rng.choice(lista)


def gerar_horoscopo(signo: str, dia: date = None) -> str:
    if dia is None:
        dia = date.today()

    trabalho = _escolher(TRABALHO, signo, "trabalho", dia)
    bem_estar = _escolher(BEM_ESTAR, signo, "bemestar", dia)
    amor = _escolher(AMOR, signo, "amor", dia)
    sorte_frase = _escolher(SORTE_FRASES, signo, "sorte", dia)
    cor = _escolher(CORES, signo, "cor", dia)
    numero = _escolher(NUMEROS_SORTE, signo, "numero", dia)

    emoji = EMOJI_SIGNO.get(signo, "🔮")
    data_fmt = dia.strftime("%d/%m/%Y")

    texto = (
        f"{emoji} *Horóscopo de {signo} — {data_fmt}*\n\n"
        f"💼 *Trabalho:*\n{trabalho}\n\n"
        f"🧘 *Bem-estar:*\n{bem_estar}\n\n"
        f"❤️ *Amor:*\n{amor}\n\n"
        f"🍀 *Sorte do dia:*\n{sorte_frase}\n"
        f"Número da sorte: *{numero}*\n\n"
        f"🎨 *Cor do dia:* {cor}"
    )
    return texto
