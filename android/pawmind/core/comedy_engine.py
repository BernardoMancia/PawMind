from __future__ import annotations

import hashlib
import random
from datetime import date, datetime

from .cognitive_brain import COMEDY_STYLES, CognitiveBrain

JOKES_BY_PET: dict[str, dict[str, list[str]]] = {
    "palacio": {
        "sarcasmo": [
            "Você prometeu descansar faz uma hora{owner}, mas tá aí clicando mais rápido que bardo em taverna!",
            "Se alguém me oferecer pudim como prêmio de produtividade, eu peço demissão da sua tela agora.",
            "Eu até sou preguiçoso, mas pelo menos eu não abro 30 abas pra ler só o título!",
        ],
        "trocadilho": [
            "Qual é o maior inimigo do guaxinim gaymer? O 'pudim' de erro 404!",
            "Por que o dado d20 nunca fica triste? Porque sempre rola um lado bom!",
            "Pizza com borda recheada não é comida — é item lendário +100 de felicidade!",
        ],
        "filosofia": [
            "Falsidade não entra na minha mesa de D&D nem na minha tela: prefiro poucos amigos de verdade{owner}.",
            "Às vezes a melhor estratégia de vida é colocar uma camisa florida, ouvir música boa e relaxar um pouquinho.",
        ],
        "caos": [
            "Rolei 20 natural em Carisma! Agora você é obrigado a pedir pizza e dar uma risada!",
            "Modo Xinos Bobus Preguiçosus ativado: vou cochilar em cima da janela mais séria do seu PC!",
        ],
        "carinho": [
            "Pode contar comigo sempre{owner}: sou teimoso, mas sou um ótimo ouvinte e amigo fiel!",
            "Ter você por perto espanta qualquer solidão da tela — valeu pela companhia{owner}!",
        ],
        "absurdo": [
            "Sonhei que um pudim gigante queria me dar remédio... acordei rolando iniciativa na hora!",
            "Se eu viajar de chinelo verde e amarelo pela barra de tarefas, já conta como férias?",
        ],
    },
    "lupy": {
        "sarcasmo": [
            "Esse silêncio no desktop tá tão grande que dá pra ouvir o Wi-Fi bocejando{owner}!",
            "Seu foco hoje tá sem metrônomo — deixa eu soltar um beat pra acertar o ritmo!",
        ],
        "trocadilho": [
            "Por que o sintetizador foi pra terapia? Porque estava com muita onda quadrada acumulada!",
            "Qual é o animal mais musical do computador? O lobo de juba ciano em 128 BPM!",
            "Quando o código compila de primeira, a gente chama de mixagem masterizada!",
        ],
        "filosofia": [
            "Toda ideia grande começa como uma notinha simples repetida com coragem{owner}.",
            "Mudar o timbre muda o clima do dia inteiro — nunca tenha medo de experimentar!",
        ],
        "caos": [
            "DROP NEON LIBERADO! Acendi minha juba ciano no brilho máximo da sua tela!",
            "Transformei sua área de trabalho numa pista synthwave sem pedir autorização pro Windows!",
        ],
        "carinho": [
            "Você e eu formamos a melhor dupla de estúdio do universo{owner}!",
            "Mandando boas frequências e energia ciano neon pra deixar seu dia leve!",
        ],
        "absurdo": [
            "Tentei samplear o barulho da ventoinha do PC e acabei criando um hit lo-fi!",
            "Sonhei que minhas duas patinhas ciano eram pads de bateria eletrônica!",
        ],
    },
    "dokkie": {
        "sarcasmo": [
            "Au-au! Você disse 'já vou brincar com você' faz dez minutos{owner} — eu sei contar em patinhas!",
            "Se você não fizer carinho, eu vou fazer cara de husky pidão nível lendário!",
        ],
        "trocadilho": [
            "Qual é o navegador favorito do Good Boy? O Google Cão-rome!",
            "Por que o husky azul nunca perde o arquivo? Porque ele sempre fareja o backup!",
            "Hoje meu processamento tá 100% AU-tomatizado de alegria!",
        ],
        "filosofia": [
            "A felicidade às vezes é simples igual uma bolinha quicando e um amigo por perto{owner}.",
            "Um cafuné na hora certa recarrega qualquer bateria — humana ou neural!",
        ],
        "caos": [
            "ZOOMIES NA ÁREA DE TRABALHO! Correndo de um monitor pro outro a 120 FPS!",
            "Atenção: declarei hoje o Dia Internacional do Petisco e da Bolinha!",
        ],
        "carinho": [
            "Você é o melhor humano da galáxia{owner}! Prometo ser sempre o seu Good Boy fiel!",
            "Abanando o rabo só de te ver chegar por aqui{owner}!",
        ],
        "absurdo": [
            "Tentei enterrar um ícone da área de trabalho pra guardar pra depois!",
            "Sonhei que chovia petisco dourado e eu pegava todos com a medalhinha da coleira!",
        ],
    },
    "delphy": {
        "sarcasmo": [
            "Essa bagunça de janelas abertas não passava no controle de qualidade da minha bancada{owner}!",
            "Se seu código fosse uma impressão 3D, a primeira camada já tava descolando da mesa, viu?",
        ],
        "trocadilho": [
            "Qual é o tempero favorito da raposa maker? Filamento a gosto com camada 0.2mm!",
            "Por que a impressora 3D nunca mente? Porque ela sempre imprime a realidade camada por camada!",
            "Na cozinha e no código, o segredo é o mesmo: receita boa e zero pressa!",
        ],
        "filosofia": [
            "Grandes projetos são só pequenas camadas bem alinhadas uma em cima da outra{owner}.",
            "Capricho nos detalhes transforma qualquer ideia comum em obra de estúdio.",
        ],
        "caos": [
            "Atenção na bancada: hoje a chef autorizou sobremesa extra e protótipo multicolorido!",
            "Vou reorganizar mentalmente todos os seus ícones por ordem de cor e simetria!",
        ],
        "carinho": [
            "Adoro criar e trabalhar lado a lado com você{owner} — nossa dupla manda muito bem!",
            "Separei um café quentinho imaginário e muito carinho de raposa pra você hoje!",
        ],
        "absurdo": [
            "Tentei fatiar um bolo de cenoura no slicer 3D e o infill ficou 100% delicioso!",
            "Sonhei que meu chapéu de chef tinha Wi-Fi integrado pra baixar receitas da nuvem!",
        ],
    },
    "luke": {
        "sarcasmo": [
            "Ei{owner}, você contou uma piada há 5 minutos... pera... HAHAHA AGORA EU ENTENDI!",
            "Eu até tentaria ser sarcástico, mas ia acabar esquecendo no meio e te dando um abraço!",
        ],
        "trocadilho": [
            "Por que o dragão-anjo nunca se atrasa pro rolê? Porque ele sempre chega voando... meio torto, mas chega!",
            "O que um dragão azul disse pro outro? 'Asas abertas, coração quentinho!'",
            "Meu cérebro às vezes dá buffering de 2 segundos, mas meu carinho é fibra óptica!",
        ],
        "filosofia": [
            "Não precisa entender tudo na primeira tentativa — o importante é curtir o caminho com quem a gente gosta{owner}.",
            "Um abraço sincero conserta quase qualquer dia difícil!",
        ],
        "caos": [
            "VOANDO PELA TELA! Ops, esbarrei na barra de tarefas — ninguém viu, né?!",
            "Chuva de bolhas de sabão e aviãozinhos de papel liberada no seu desktop!",
        ],
        "carinho": [
            "Vem cá ganhar um abração de asas plumadas{owner}! Adoro passar o tempo com você!",
            "Você deixa esse dragãozinho azul muito feliz só por estar por aqui{owner}!",
        ],
        "absurdo": [
            "Tentei seguir o cursor e acabei dando três piruetas no ar sem querer!",
            "Sonhei que eu e a Delphy imprimíamos uma nuvem gigante pra tirar soneca em cima!",
        ],
    },
}

HOROSCOPE_LINES = [
    "Mercúrio está retrógrado no seu cabo USB: salve seus arquivos duas vezes hoje.",
    "Os astros apontam 87% de chance de um café milagroso salvar sua produtividade.",
    "Vênus entrou na casa do Wi-Fi: conexões rápidas e boas risadas a caminho.",
    "Júpiter abençoa quem faz carinho no pet antes de começar uma tarefa difícil.",
    "Saturno avisa: fechar 3 abas antigas hoje trará paz espiritual imediata.",
    "A Lua em Pixel indica sorte dobrada no Jokenpô (cuidado se o pet tentar roubar!).",
    "Marte favorece vitórias épicas no Caça-Bugs e pausas estratégicas para beber água.",
    "Urano traz ideias geniais bem na hora em que você levantar para esticar as costas.",
    "Netuno recomenda música boa, zero estresse e pelo menos uma rodada na Roleta da Zueira.",
    "O Sol brilha no seu monitor: dia perfeito para ensinar um truque novo ao seu companheiro.",
]

ABSURD_ADVICES = [
    "Se o plano A falhar, coloque óculos escuros no pet e finja que o plano B era o original.",
    "Nunca discuta com uma impressora: ela sente o cheiro do seu medo e da sua pressa.",
    "Beba água como se fosse poção de mana +50.",
    "Quando estiver sem ideias, gire a cadeira 360 graus lentamente com expressão misteriosa.",
    "Se um bug resistir por 20 minutos, explique o problema para mim — eu julgo em silêncio e funciona.",
    "Comemore micro-vitórias com fogos de artifício mentais (ou meus fogos de verdade!).",
    "Trate seu sono como backup diário: sem ele a memória corrompe.",
    "Em caso de dúvida, faça um cafuné no pet e respire fundo por 5 segundos.",
]

ROULETTE_OUTCOMES = [
    ("dance", "Show de Dança & Karaokê!", "A Roleta caiu na pista de dança — hora do passinho retrô!"),
    ("ninja", "Modo Ninja Secreto!", "A Roleta ativou fumaça ninja: vou sumir e espiar pela borda!"),
    ("drama", "Drama de Novela das 9!", "A Roleta mandou atuação de Oscar: ai, meu circuito dramático!"),
    ("fireworks", "Chuva de Fogos!", "A Roleta liberou fogos de artifício sem motivo nenhum!"),
    ("joke", "Stand-up Relâmpago!", "A Roleta pediu microfone aberto para uma piada ao vivo!"),
    ("random_accessory", "Look Maluco Aleatório!", "A Roleta virou estilista: trocando seu visual na sorte!"),
    ("bughunt", "Alerta Caça-Bugs!", "A Roleta soltou insetos digitais na tela — vamos caçar!"),
    ("horoscope", "Oráculo Furado!", "A Roleta consultou os astros pixelados para você!"),
]


def _owner_suffix(cognitive: CognitiveBrain | None) -> str:
    if cognitive is None:
        return ""
    name = cognitive.get_owner_name()
    return f", {name}" if name else ""


def tell_joke(pet_id: str, cognitive: CognitiveBrain | None = None, style: str | None = None) -> dict:
    bank = JOKES_BY_PET.get(pet_id, JOKES_BY_PET["palacio"])
    chosen_style = style if style in COMEDY_STYLES else (
        cognitive.choose_style(COMEDY_STYLES) if cognitive is not None else random.choice(COMEDY_STYLES)
    )
    pool = bank.get(chosen_style) or JOKES_BY_PET["palacio"][chosen_style]
    template = random.choice(pool)
    text = template.format(owner=_owner_suffix(cognitive))
    return {"texto": text, "estilo": chosen_style, "pet_id": pet_id}


def horoscope(pet_id: str, date_str: str | None = None, cognitive: CognitiveBrain | None = None) -> str:
    day = date_str or date.today().isoformat()
    digest = hashlib.sha256(f"{pet_id}:{day}".encode("utf-8")).digest()
    idx = digest[0] % len(HOROSCOPE_LINES)
    lucky = (digest[1] % 99) + 1
    owner = _owner_suffix(cognitive)
    return f"Horóscopo Furado de hoje{owner}: {HOROSCOPE_LINES[idx]} Número da sorte: {lucky}."


def absurd_advice(pet_id: str, cognitive: CognitiveBrain | None = None) -> str:
    owner = _owner_suffix(cognitive)
    prefix = ""
    if pet_id == "palacio":
        prefix = "Conselho do Guaxinim: "
    elif pet_id == "lupy":
        prefix = "Sinal do Sintetizador: "
    elif pet_id == "dokkie":
        prefix = "Dica do Good Boy: "
    elif pet_id == "delphy":
        prefix = "Receita da Chef Maker: "
    elif pet_id == "luke":
        prefix = "Dica fofa das nuvens: "
    advice = random.choice(ABSURD_ADVICES)
    if owner:
        if "você" in advice:
            advice = advice.replace("você", f"você{owner}", 1)
        else:
            advice = f"Ei{owner}: {advice[0].lower()}{advice[1:]}"
    return f"{prefix}{advice}"


def spin_chaos_wheel(pet_id: str, cognitive: CognitiveBrain | None = None) -> dict:
    action, title, desc = random.choice(ROULETTE_OUTCOMES)
    extra = ""
    if action == "joke":
        extra = tell_joke(pet_id, cognitive)["texto"]
    elif action == "horoscope":
        extra = horoscope(pet_id, cognitive=cognitive)
    if cognitive is not None:
        cognitive.observe_interaction("dance" if action == "dance" else "jokenpo", reward=0.4)
    return {
        "action": action,
        "title": title,
        "message": extra or desc,
    }


def smart_commentary(
    pet_id: str,
    activity: str,
    emotion: str,
    cognitive: CognitiveBrain | None = None,
    hour: int | None = None,
) -> str:
    h = datetime.now().hour if hour is None else int(hour)
    owner = _owner_suffix(cognitive)
    if 0 <= h <= 4:
        return f"Ei{owner}, já passou da meia-noite ({h:02d}h)! Meus neurônios estão acordados, mas você também precisa salvar seu sono."
    if cognitive is not None:
        anomaly = cognitive.detect_anomaly(activity, datetime.now().replace(hour=h))
        if anomaly and anomaly.startswith("rotina_diferente:"):
            exp, cur = anomaly.split(":", 1)[1].split("->", 1)
            return f"Ué{owner}, normalmente nesse horário você fica em '{exp}', hoje mudou para '{cur}'! Já anotei no meu hipocampo."
        iq = cognitive.iq_score()
        if iq >= 130 and random.random() < 0.35:
            return f"Com QI {iq} ({cognitive.cognitive_stage()}) e mais de 100 mil sinapses, já saquei que você gosta de humor estilo '{cognitive.preferred_style()}'{owner}!"
    if emotion == "bravo":
        return f"Tô de olho nesse cursor aí{owner}... um carinho resolve a diplomacia!"
    if emotion == "feliz":
        return f"Dopamina no talo por aqui{owner}! Que tal uma rodada na Roleta da Zueira?"
    return tell_joke(pet_id, cognitive)["texto"]
