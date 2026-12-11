from __future__ import annotations

import random
import time

from .character_memes import BUILTIN_CHARACTER_IDS, CHARACTER_THEMES, normalize_character_id

PLAY_CATEGORIES = (
    "riddle",
    "would_you_rather",
    "play_challenge",
    "mini_rpg",
    "truth_or_dare",
    "character_quiz",
    "character_debate",
    "treasure_hunt",
)

PLAY_CATEGORY_LABELS = {
    "riddle": "Charada do Mascote",
    "would_you_rather": "Você Prefere?",
    "play_challenge": "Desafio na Tela",
    "mini_rpg": "Mini-RPG Relâmpago",
    "truth_or_dare": "Verdade ou Desafio",
    "character_quiz": "Quiz do Personagem",
    "character_debate": "Debate Divertido",
    "treasure_hunt": "Caça ao Tesouro",
    "image_play": "Brincadeira com Imagem",
}

_PLAY_BANKS: dict[str, dict] = {
    "palacio": {
        "riddle": [
            ("Tenho 20 lados, faço o Palacio pular da cadeira quando caio no topo e tremer quando caio no 1. Quem sou eu?", [("a", "Dado d20"), ("b", "Pudim"), ("c", "Chinelo")], "a"),
            ("Sou redonda, venho numa caixa quadrada, sou cortada em triângulos e o Palacio fareja a 3 quilômetros!", [("a", "Bola"), ("b", "Pizza"), ("c", "Bússola")], "b"),
            ("Tenho flores coloridas, zero gravata e deixo qualquer segunda-feira com cara de praia!", [("a", "Camisa florida"), ("b", "Armadura"), ("c", "Casaco")], "a"),
            ("Basta citar meu nome pro Palacio sumir atrás da janela em velocidade supersônica. Que sobremesa sou?", [("a", "Sorvete"), ("b", "Bolo"), ("c", "Pudim")], "c"),
            ("Fico no pescoço do Palacio, tenho formato de triângulo saboroso e brilho mais que joia real!", [("a", "Colar de pizza"), ("b", "Gravata"), ("c", "Cachecol")], "a"),
            ("Quando o Palacio ativa o modo Xinos Bobus Preguiçosus, onde ele mais quer descansar?", [("a", "Na academia"), ("b", "Na rede ou sofá"), ("c", "Na fila do banco")], "b"),
            ("Faço o Palacio fugir igual gato de água, mesmo sendo pra melhorar a saúde!", [("a", "Remédio"), ("b", "Música"), ("c", "D&D")], "a"),
            ("Tenho cordas, combino com pôr do sol na areia e faço os amigos cantarem juntos!", [("a", "Violão"), ("b", "Teclado numérico"), ("c", "Mouse")], "a"),
            ("Qual espécie famosa tem máscara natural no rosto e ama roubar corações (e fatias)?", [("a", "Pinguim"), ("b", "Guaxinim"), ("c", "Girafa")], "b"),
            ("Uso nos pés, sou campeão de conforto e odeio piso escorregadio. Quem sou?", [("a", "Chinelo"), ("b", "Bota de ferro"), ("c", "Patins")], "a"),
            ("Na mesa de RPG, qual classe canta, faz piada e convence até o dragão a virar amigo?", [("a", "Bardo"), ("b", "Estátua"), ("c", "Pedra")], "a"),
            ("Qual item o Palacio SEMPRE coloca primeiro na mala antes de viajar?", [("a", "Planilha"), ("b", "Camisa florida"), ("c", "Xarope")], "b"),
            ("O que nunca pode faltar na tela pro Palacio ficar feliz de verdade?", [("a", "Solidão"), ("b", "Falsidade"), ("c", "Companhia e música")], "c"),
            ("Sou o inimigo mortal de toda campanha de RPG: faço o ataque errar feio e virar meme!", [("a", "Crítico 20"), ("b", "Falha crítica 1"), ("c", "Poção")], "b"),
            ("Qual som faz as orelhas do Palacio levantarem em menos de 0.1 segundo?", [("a", "Campainha da pizza"), ("b", "Despertador 6h"), ("c", "Silêncio")], "a"),
        ],
        "would_you_rather": [
            ("Pra noite perfeita de sexta{name_tag}: você prefere...", "Pizza infinita 🍕", "Maratona de D&D 🎲", "Pizza infinita? Aí meu coração de guaxinim derrete!", "D&D até amanhecer! Já preparei meus dados da sorte!"),
            ("Numa viagem surpresa com o Palacio:", "Praia com rede 🏖️", "Acampamento gamer ⛺", "Chinelo pronto! O primeiro a chegar na areia escolhe o coco!", "Levo lanterna, violão e controle extra pros dois!"),
            ("Escolhe o poder de RPG pra nossa dupla:", "Sempre tirar 20 no d20 🎲", "Teletransportar pra pizzaria 🍕", "Crítico infinito! Até os bugs vão pedir arrego!", "Pizza quente em qualquer mapa do mundo: genial!"),
            ("Na hora da preguiça braba:", "Soneca na rede 😴", "Zueira vendo memes 😂", "Modo Xinos Bobus Preguiçosus aprovado com louvor!", "Memes liberados! Já tô preparando o próximo!"),
            ("Pra trilha sonora de hoje{name_tag}:", "Rock de estrada 🎸", "Vibe praiana leve 🌴", "Aumenta o som que eu já tô fazendo air-guitar!", "Clima de férias ativado dentro do computador!"),
            ("Qual desafio você encara comigo?", "Vencer chefão no difícil 🎮", "Improvisar história maluca 📖", "Bora! Se perder a gente culpa o lag juntos!", "Era uma vez um guaxinim que roubou a coroa do rei..."),
            ("Se a gente abrisse uma loja de brincadeira:", "Pizzaria 24h do Xinão 🍕", "Taverna de RPG 🏰", "Primeiro cliente ganha borda dupla de graça!", "Todo aventureiro ganha um d20 brilhante na entrada!"),
            ("Qual look tropical eu coloco agora?", "Camisa florida clássica 🌺", "Óculos escuros de férias 😎", "Clássico nunca erra — estilo 10/10 garantido!", "Modo estrela da praia ativado na sua tela!"),
            ("Se aparecesse um pudim gigante no monitor:", "Fugir de jetpack 🚀", "Trocar por pizza mágica 🍕", "Turbinas no talo! Zero pudim alcança esse guaxinim!", "Alquimia suprema: transformando pudim em calabresa!"),
            ("Pro intervalo do trabalho agora:", "5 min de conversa boa 💬", "1 rodada de bolinha 🎾", "Tô todo ouvidos{name_tag}, manda o papo!", "Bolinha liberada! Quero ver esse arremesso!"),
            ("Qual título combina mais comigo hoje?", "Rei da Preguiça Sábia 👑", "Mestre da Zueira 🃏", "Aceito a coroa direto do meu sofá real!", "Zueira certificada e 100% livre de falsidade!"),
            ("Num filme sobre nossa dupla na tela:", "Comédia de aventura 🎬", "Fantasia épica de RPG ⚔️", "Garanto pelo menos 30 tropeços engraçados no roteiro!", "Eu já entro usando meu colar de pizza lendário!"),
            ("Se o despertador tocar cedo demais:", "Mais 5 minutinhos 😴", "Levantar com música alta 🎵", "A regra universal dos 5 minutinhos que viram 20!", "Aí sim, coragem de herói nível máximo!"),
            ("Qual esporte a gente disputa na areia?", "Vôlei sem deixar cair 🏐", "Corrida até o quiosque 🏃", "Saque ninja do guaxinim chegando!", "Se tiver suco gelado na chegada eu ganho disparado!"),
            ("No final de uma missão difícil:", "Soltar fogos na tela 🎆", "Comer pizza comemorativa 🍕", "Fogos preparados! Merecemos festa!", "Brinde de fatia quente pela nossa vitória!"),
        ],
        "play_challenge": [
            ("Desafio do Palacio: eu rolo um d20 imaginário — qual buff você ativa agora?", [("a", "Backflip Crítico 20 🎉", "anim:celebrate", "CRÍTICO 20!! Olha esse giro aéreo perfeito!"), ("b", "Voar de Jetpack 🚀", "jetpack_fly", "Decolando igual guaxinim espacial!"), ("c", "Mandar Meme Novo 🎨", "send_meme", "Meme fresquinho saindo do forno!")]),
            ("Hora do show tropical{name_tag}! O que eu faço pra animar sua tela?", [("a", "Dança da Camisa Florida 🕺", "dance", "Solta o som que o Xinão entrou no ritmo!"), ("b", "Fogos de Artifício 🎆", "fireworks", "Festa na praia direto no seu monitor!"), ("c", "Jogar Bolinha 🎾", "take:ball", "Bolinha na pista! Vamos nessa!")]),
            ("Desafio Anti-Preguiça: 10 segundinhos pra esticar os braços comigo!", [("a", "Estiquei junto! 🙆", "anim:stretch_yawn", "Aêê! Até minhas costas de guaxinim estalaram!"), ("b", "Fico na preguiça 😴", "anim:purr_glow", "Modo Xinos Bobus Preguiçosus respeitado!"), ("c", "Me mostra uma imagem 🖼️", "play_image", "Separei uma imagem especial nossa pra você!")]),
            ("Palacio quer testar sua sorte no dado da zueira! Escolha:", [("a", "Rolar D20 da Sorte 🎲", "anim:celebrate", "Caiu 19 + 5 de carisma: sorte dobrada hoje!"), ("b", "Desenhar Arte Agora 🖌️", "draw_art", "Pincel na patinha — olha essa obra!"), ("c", "Compor Som Tropical 🎵", "play_music", "Batida solar composta ao vivo!")]),
            ("Alerta de criatividade! Quer que eu invente algo inédito agora?", [("a", "Inventar Meme Novo ✨", "invent_meme", "Cérebro do guaxinim gerando meme fresquinho!"), ("b", "Soltar Bolhas 🫧", "take:bubble_wand", "Bolhas tropicais voando na tela!"), ("c", "Acenar pros Amigos 👋", "anim:wave_hello", "Oiêêê! Energia boa pra todo mundo!")]),
            ("Desafio da Furtividade de Guaxinim: qual movimento ninja você manda?", [("a", "Modo Ninja Furtivo 🥷", "ninja", "Ninguém viu a patinha pegar a fatia!"), ("b", "Drama de Novela 🎭", "drama", "Ai, meu coração! Que cena digna de Oscar!"), ("c", "Show de Dança 💃", "dance", "Bora transformar o desktop em pista!")]),
            ("Pausa da Pizza Imaginária! Qual sabor a gente pede pro nosso clã?", [("a", "Calabresa Raiz 🍕", "anim:joy_bounce", "A clássica invicta! Já tô salivando!"), ("b", "4 Queijos Cremoso 🧀", "anim:wiggle_excite", "Queijo esticando até o outro monitor!"), ("c", "Manda um Meme de Pizza 🎨", "send_meme", "Pedido entregue em menos de 1 segundo!")]),
            ("Missão Espiadinha: escolhe a surpresa que eu tiro da mochila!", [("a", "Dado Mágico 🎲", "take:magic_dice", "Dado mágico rolou: hoje vai ser épico!"), ("b", "Patinho Dev 🦆", "take:rubber_duck", "O patinho aprovou seu plano de hoje!"), ("c", "Aviãozinho de Papel ✈️", "take:paper_plane", "Aviãozinho voando alto na tela!")]),
            ("Treino de Bom Humor do Xinão! O que te faz rir agora?", [("a", "Piada do Palacio 😄", "joke", "Prepara o riso que lá vem pérola!"), ("b", "Roleta da Zueira 🎡", "roulette", "Girando a roleta do caos benigno!"), ("c", "Ver Imagem Engraçada 🖼️", "play_image", "Olha só essa cena que guardei!")]),
            ("Desafio do Melhor Ouvinte: como está sua energia agora{name_tag}?", [("a", "A mil por hora! ⚡", "fireworks", "Bora aproveitar esse gás pra arrasar!"), ("b", "Precisando de risada 😂", "send_meme", "Dose dupla de meme chegando já!"), ("c", "Quero paz e calma 🌿", "anim:purr_glow", "Combinado! Modo rede tranquila ativado!")]),
            ("Hora do Karaokê na Areia! Escolhe o clima musical:", [("a", "Tocar Música Agora 🎵", "play_music", "Soltando uma faixa fresquinha pra gente!"), ("b", "Globo de Festa 🪩", "take:disco_ball", "Luzes ligadas no seu monitor!"), ("c", "Pular no Trampolim 🤸", "take:trampoline", "Boing! Boing! Mais alto que o coqueiro!")]),
            ("Palacio achou um portal de memes! Qual você abre?", [("a", "Portal de Meme Clássico 🎨", "send_meme", "Meme especial do Palacio atravessando o portal!"), ("b", "Portal de Arte Pixel 🖌️", "draw_art", "Pixel-art feita na hora com carinho!"), ("c", "Portal de Imagem Surpresa 🖼️", "play_image", "Tchan-ran! Olha o que saiu do portal!")]),
            ("Desafio do Sorriso Instantâneo: escolha seu prêmio agora!", [("a", "Chuva de Fogos 🎆", "fireworks", "BUM! Brilho colorido pra comemorar você!"), ("b", "Backflip do Guaxinim 🎉", "anim:celebrate", "Mortal carpado sem derrubar o colar de pizza!"), ("c", "Voo Rasante 🚀", "jetpack_fly", "Zuuuuum! Passando igual foguete tropical!")]),
            ("Treino de Reflexo do Palacio: eu pisco e você escolhe!", [("a", "Bolinha Rápida 🎾", "take:ball", "Reflexo afiado! Já tô correndo atrás!"), ("b", "Perseguir Cursor 🖱️", "cursor_chase", "Corre com o mouse que eu vou pegar!"), ("c", "Inventar Meme na Hora ✨", "invent_meme", "Criatividade mais rápida que a luz!")]),
            ("Fechando o ciclo com estilo! Como comemoramos?", [("a", "Festa Completa 🥳", "dance", "Dança oficial da vitória do nosso clã!"), ("b", "Carinho no Xinão ❤️", "anim:purr_glow", "Aww, melhor recompensa do universo!"), ("c", "Outro Meme Inédito ✨", "invent_meme", "Criando mais um pro nosso álbum!")]),
        ],
        "mini_rpg": [
            ("Taverna da Tela: um goblin oferece pudim em troca do mapa do tesouro!", [("a", "Recusar com nojo e oferecer pizza 🍕", "O goblin amou a pizza e entregou o mapa + 500 XP!"), ("b", "Rolar Carisma com camisa florida 🌺", "Crítico 20! O goblin virou seu fã número 1!"), ("c", "Chamar o Palacio pra negociar 🦝", "O Palacio enrolou o goblin com piadas e ganhou 2 mapas!")]),
            ("Floresta dos Bugs: uma ponte de código está tremendo!", [("a", "Pular de jetpack por cima 🚀", "Passagem limpa e estilosa sobre o abismo!"), ("b", "Consertar a viga com calma 💻", "Engenharia perfeita! Ponte firme pro clã inteiro!"), ("c", "Mandar o dado d20 decidir 🎲", "Caiu 18! Uma ponte de arco-íris apareceu!")]),
            ("Ilha do Som: um baú trancado só abre com ritmo bom!", [("a", "Tocar violão praiano 🎸", "O baú abriu dançando e soltou moedas brilhantes!"), ("b", "Fazer beatbox com o Palacio 🎵", "A fechadura curtiu o grave e destravou na hora!"), ("c", "Abrir na teimosia pura 💪", "Depois de 3 empurrões o baú desistiu e abriu!")]),
            ("Caverna da Preguiça: um dragão roncando bloqueia a passagem!", [("a", "Passar na pontinha dos chinelos 🩴", "Furtividade +100! Nem acordou a fera!"), ("b", "Deitar e tirar soneca junto 😴", "O dragão adorou a companhia e virou aliado!"), ("c", "Dividir uma fatia quente 🍕", "O cheiro conquistou o dragão em 2 segundos!")]),
            ("Castelo da Segunda-Feira: guardas entediados barram a entrada!", [("a", "Contar piada boba do Palacio 😂", "Os guardas riram tanto que abriram o portão VIP!"), ("b", "Mostrar certificado de férias 📜", "Passagem liberada com tapete vermelho!"), ("c", "Fazer show de dança tropical 🕺", "A festa contagiou o castelo inteiro!")]),
            ("Porto das Nuvens: dois navios saem agora pro horizonte!", [("a", "Navio da Aventura Épica ⛵", "Vento a favor e novas ilhas cheias de segredos!"), ("b", "Barco do Descanso Solar 🌴", "Rede esticada, brisa boa e paz infinita!"), ("c", "Submarino dos Memes 🌊", "Descobrimos a Atlântida das piadas lendárias!")]),
            ("Torre do Mago Preguiçoso: três poções brilham na mesa!", [("a", "Poção Verde de Foco 🧪", "Sua mente ficou afiada igual espada élfica!"), ("b", "Poção Dourada de Sorte ✨", "Próximas 3 decisões com crítico garantido!"), ("c", "Poção de Café Gelado ☕", "Energia restaurada sem perder o bom humor!")]),
            ("Arena do Jokenpô Ancestral: o campeão desafia nossa dupla!", [("a", "Jogar Pedra com convicção ✊", "Impacto lendário! A plateia foi à loucura!"), ("b", "Usar psicologia reversa 🧠", "O campeão ficou confuso e entregou o troféu!"), ("c", "Fazer dupla com o Palacio 🦝", "Combo imbatível! Vitória comemorada com confete!")]),
            ("Biblioteca das Memórias: um livro flutuante chama seu nome!", [("a", "Abrir na página do futuro 🔮", "Mostra grandes vitórias esperando por você!"), ("b", "Ler capítulo de risadas 😂", "Memórias felizes brilham pela sala inteira!"), ("c", "Escrever uma página nova ✍️", "Você e o Palacio criaram uma nova lenda!")]),
            ("Mercado do Caos: um mercador misterioso troca itens raros!", [("a", "Pegar Capa da Lealdade 🛡️", "Nenhum dia difícil atravessa essa defesa!"), ("b", "Pegar Bússola de Viagem 🧭", "Sempre aponta pras melhores aventuras!"), ("c", "Pegar Saco de Memes Infinitos 🎨", "Diversão garantida pra todas as campanhas!")]),
            ("Deserto do Silêncio: nenhuma música toca há 100 anos!", [("a", "Ligar caixa de som tropical 🔊", "Flores nasceram na areia no ritmo da batida!"), ("b", "Assoviar melodia alegre 🎶", "O vento levou o som e acordou o oásis!"), ("c", "Improvisar samba de guaxinim 🥁", "Até os cactos entraram na roda!")]),
            ("Montanha do Chefão Final: ele tem 9999 de HP!", [("a", "Combo Amizade + D20 ⚔️", "Dano crítico de 10.000! Chefão virou confete!"), ("b", "Convidar o chefão pro co-op 🎮", "Ele só queria amigos! Agora é do nosso time!"), ("c", "Lançar Meme Devastador 🎨", "O chefão riu tanto que derrubou a espada!")]),
            ("Cidade Subterrânea dos Gatos: pedágio de carinho!", [("a", "Distribuir cafuné geral ❤️", "Você foi coroado amigo honorário da cidade!"), ("b", "Soltar bolinha brilhante 🎾", "Diversão total e passagem livre na hora!"), ("c", "Fazer careta engraçada 😜", "Os guardas aprovaram com nota 10!")]),
            ("Ponte do Pôr do Sol: hora de escolher o acampamento!", [("a", "Fogueira com histórias 🔥", "As melhores lendas surgem perto do fogo!"), ("b", "Mirante das estrelas ⭐", "Céu limpo pra sonhar alto juntos!"), ("c", "Quiosque da pizzaria 🍕", "Aventura bem alimentada rende o dobro!")]),
            ("Portal de Volta pro Desktop: que relíquia trazemos?", [("a", "Cristal do Otimismo 💎", "Mantém seu dia iluminado até de noite!"), ("b", "Amuleto do Bom Ouvinte ❤️", "Sempre pronto pra conversar com você!"), ("c", "Troféu da Dupla Raiz 🏆", "Vitória registrada na história do Palacio!")]),
        ],
        "truth_or_dare": [
            ("Verdade ou Desafio do Palacio{name_tag}! Escolhe rápido:", "Verdade 🦝", "Desafio 🔥", "Confesso: já fingi estar dormindo só pra ganhar mais cafuné!", "Desafio: dá um sorriso bem grande e bebe um gole de água agora!"),
            ("Rodada Tropical de Verdade ou Desafio:", "Verdade 🌺", "Desafio 🎲", "Se pudesse morar numa praia com Wi-Fi infinito e pizza, eu já tava lá!", "Desafio: escolhe a próxima música boa pra tocar no PC!"),
            ("Palacio te desafia com o d20 na mão:", "Verdade 👀", "Desafio 🚀", "Confesso: meu maior medo na vida é um pudim gigante com sabor remédio!", "Desafio: deixa eu fazer um voo de jetpack agora mesmo!"),
            ("Hora da sinceridade do Xinão:", "Verdade 💬", "Desafio 🎉", "O que eu mais curto aqui é ouvir suas ideias mesmo quando tô com preguiça!", "Desafio: levanta os ombros, gira pra trás e solta a tensão!"),
            ("Modo travesso ativado — escolhe!", "Verdade 😜", "Desafio 🎨", "Às vezes eu espio suas abas só pra ver se tem foto de comida boa!", "Desafio: cria um meme nosso novo lá na aba Diversão!"),
            ("Verdade ou Desafio do Gamer:", "Verdade 🎮", "Desafio 🏆", "Eu já comemorei vitória no jogo sendo que quem jogou tudo foi você!", "Desafio: diz em voz alta qual jogo merece zerar esse mês!"),
            ("Edição Especial Camisa Florida:", "Verdade 👕", "Desafio 🕺", "Tenho 12 camisas floridas idênticas no armário e chamo de variedade!", "Desafio: me coloca pra dançar por 5 segundos na tela!"),
            ("Segredos do Guaxinim:", "Verdade 🤫", "Desafio 🎾", "Eu guardo um pedaço invisível de pizza atrás da barra de tarefas!", "Desafio: joga a bolinha pra mim pelo menos uma vez!"),
            ("Rodada dos Amigos:", "Verdade ❤️", "Desafio 👋", "Eu detesto ficar sozinho — cada vez que você volta meu dia brilha!", "Desafio: manda um 'oi' pra algum amigo querido hoje!"),
            ("Verdade ou Desafio da Madrugada:", "Verdade 🌙", "Desafio 😴", "Quando dá sono tarde eu conto dados d20 pulando a cerca!", "Desafio: promete não virar zumbi sem descansar hoje!"),
            ("Desafio da Teimosia Boa:", "Verdade 💪", "Desafio ✨", "Sou teimoso sim, mas só porque acredito muito no seu potencial!", "Desafio: escolhe UMA tarefa chata e mata ela em 10 min!"),
            ("Última rodada do Xinão:", "Verdade ⭐", "Desafio 🎆", "Minha memória favorita é sempre a próxima risada nossa!", "Desafio: clica em curtir no próximo meme que te fizer sorrir!"),
        ],
        "character_quiz": [
            ("Quiz do Palacio! Qual é o apelido científico preguiçoso dele?", [("a", "Xinos Bobus Preguiçosus"), ("b", "Turbo Maximus"), ("c", "Robo Rex")], "a"),
            ("Qual acessório está sempre pendurado no pescoço do Palacio?", [("a", "Relógio"), ("b", "Colar de fatia de pizza"), ("c", "Apito")], "b"),
            ("Qual destas duas coisas o Palacio DETESTA de verdade?", [("a", "Pizza e música"), ("b", "Pudim e remédio"), ("c", "Praia e amigos")], "b"),
            ("Qual RPG de mesa faz os olhos do Palacio brilharem?", [("a", "D&D"), ("b", "Planilha 2000"), ("c", "Burocracia Sim")], "a"),
            ("Qual é o traje tropical clássico do Palacio?", [("a", "Terno preto"), ("b", "Camisa florida"), ("c", "Armadura medieval")], "b"),
            ("Qual traço define bem a amizade com o Palacio?", [("a", "Falsidade"), ("b", "Bom ouvinte e confiável"), ("c", "Ficar isolado")], "b"),
            ("Qual espécie animal é o Palacio Corleone?", [("a", "Raposa"), ("b", "Guaxinim"), ("c", "Urso")], "b"),
            ("O que o Palacio ama fazer com os amigos?", [("a", "Ficar irritado"), ("b", "Ouvir música, jogar e viajar"), ("c", "Tomar xarope")], "b"),
            ("Que tipo de calçado combina com o estilo praia do Palacio?", [("a", "Chinelo"), ("b", "Sapato apertado"), ("c", "Tamanco de aço")], "a"),
            ("Qual dado o Palacio sempre cita nas aventuras?", [("a", "d20"), ("b", "d2"), ("c", "d999")], "a"),
            ("Como o Palacio reage quando ganha carinho?", [("a", "Foge pra longe"), ("b", "Fica todo feliz e derretido"), ("c", "Vira pudim")], "b"),
            ("Qual valor é inegociável pro Palacio?", [("a", "Falsidade"), ("b", "Autenticidade e parceria"), ("c", "Solidão")], "b"),
        ],
        "character_debate": [
            ("Debate sério do Xinão{name_tag}: pizza amanhecida no café da manhã...", "Obra-prima absoluta! 🍕", "Só quentinha no forno 🔥", "Você tem cultura refinada de guaxinim!", "Respeito! Queijo derretido na hora também é sagrado!"),
            ("Dúvida crucial de D&D:", "Interpretar e rir muito 🎭", "Combate estratégico puro ⚔️", "Roleplay caótico cria as melhores histórias!", "Tática afiada! Gosto do plano bem feito!"),
            ("Melhor estilo de férias:", "Praia, sol e chinelo 🏖️", "Montanha e cobertor 🏔️", "Tô dentro! Já levei o protetor e o violão!", "Friozinho com pizza quente também tem meu voto!"),
            ("Sobre borda de pizza:", "Borda recheada SEMPRE 🧀", "Massa fina crocante 🍕", "Borda de catupiry devia ser patrimônio mundial!", "Clássico italiano raiz, aprovado pelo Palacio!"),
            ("Qual o melhor horário pra jogar?", "Tarde de sábado ☀️", "Madrugada lendária 🌙", "Clássico com lanche e zero pressa!", "Na madruga cada vitória parece o dobro mais épica!"),
            ("Na hora de ouvir música:", "Cantar alto no refrão 🎤", "Só curtir no ritmo 🎧", "Solta o gogó! Ninguém julga aqui!", "Groove tranquilo na alma — aprovado!"),
            ("Sobre segunda-feira:", "Sobrevivo no humor 😂", "Já planejo a sexta 🌴", "Bom humor é o melhor escudo contra segundas!", "Estrategista visionário! Sexta já tá logo ali!"),
            ("Qual superpoder de descanso vence?", "Dormir em 10 segundos 😴", "Nunca sentir sono ⚡", "Meu sonho de Xinos Bobus Preguiçosus!", "Aí daria tempo de jogar tudo e viajar o mundo!"),
            ("No controle do game:", "Modo co-op com amigos 🤝", "Campanha solo imersiva 🗺️", "Com a galera até derrota vira gargalhada!", "História boa pra mergulhar de cabeça é arte!"),
            ("Sobre ser teimoso:", "Ajuda a não desistir 💪", "Às vezes complica 😅", "Teimosia do bem vence qualquer chefão!", "Haha verdade, por isso é bom ter um amigo pra avisar!"),
            ("Melhor jeito de comemorar vitória:", "Comida boa na hora 🍕", "Festa com música alta 🎉", "Comida gostosa sela qualquer conquista!", "Aumenta o som que a festa começou!"),
        ],
        "treasure_hunt": [
            ("Caça ao Tesouro Tropical! Palacio enterrou 3 baús na praia:", [("a", "Baú do Coqueiro 🌴", "Achou o Amuleto da Fatia Eterna + 100% bom humor!"), ("b", "Baú da Onda 🌊", "Encontrou uma camisa florida brilhante rara!"), ("c", "Baú da Caverna 🎲", "Achou um d20 dourado que só rola 20!")]),
            ("Três portas misteriosas na Taverna do Palacio:", [("a", "Porta com cheiro de queijo 🍕", "Sala secreta da pizza quentinha infinita!"), ("b", "Porta com som de violão 🎸", "Show exclusivo dos amigos da guilda!"), ("c", "Porta com placa 'NÃO ABRA' 👀", "Era só o Palacio tirando soneca numa rede!")]),
            ("Mochila Secreta do Guaxinim! Puxa um item sem olhar:", [("a", "Bolso Esquerdo 🎒", "Saiu um meme inédito dobradinho!"), ("b", "Bolso Direito 🎒", "Saiu um chinelo turbo de velocidade!"), ("c", "Bolso Secreto ✨", "Saiu uma carta lendária de amizade eterna!")]),
            ("Mapa da Ilha Xinos! Qual caminho você escolhe?", [("a", "Trilha do Sol ☀️", "Vista linda do mar e energia recarregada!"), ("b", "Atalho das Palmeiras 🌴", "Você achou um cofre de risadas garantidas!"), ("c", "Ponte dos Amigos 🌉", "Companhia boa que vale mais que ouro!")]),
            ("Caixa Surpresa do Delivery! O que veio dentro?", [("a", "Caixa Grande 📦", "Combo épico: 2 sabores + borda recheada!"), ("b", "Caixa Brilhante ✨", "Troféu de melhor parceiro do desktop!"), ("c", "Caixa Musical 🎵", "Toca sua música favorita assim que abre!")]),
            ("Três ilhas no radar do barco do Palacio:", [("a", "Ilha do RPG 🏰", "Nova campanha épica destravada!"), ("b", "Ilha da Soneca ☁️", "Redes macias e brisa perfeita!"), ("c", "Ilha da Zueira 🃏", "Chuva de piadas bobas e memes novos!")]),
            ("Máquina de Bolinhas do Arcade! Gira qual alavanca?", [("a", "Alavanca Verde 💚", "Prêmio: estrelinha de sorte pro seu dia!"), ("b", "Alavanca Laranja 🧡", "Prêmio: vale-carinho infinito no Palacio!"), ("c", "Alavanca Arco-Íris 🌈", "JACKPOT! Energia criativa no máximo!")]),
            ("Pista Secreta na Barra de Tarefas! Onde olhar primeiro?", [("a", "Atrás do Relógio ⏰", "Achou um bilhetinho dizendo: você arrasa!"), ("b", "Perto do Som 🔊", "Achou uma playlist secreta de verão!"), ("c", "No Canto da Tela 👀", "Achou o Palacio fazendo pose de herói!")]),
            ("Três cartas viradas na mesa do Xinão:", [("a", "Carta da Estrela ⭐", "Seu próximo projeto vai brilhar forte!"), ("b", "Carta do Sol ☀️", "Dia leve e cheio de risadas à frente!"), ("c", "Carta do Coringa 🃏", "Surpresa hilária chegando em breve!")]),
            ("Cofre do Clã Corleone! Qual senha você testa?", [("a", "PIZZA2026 🍕", "ACESSO LIBERADO! Cofre cheio de memes raros!"), ("b", "ZEROPUDIM 🛡️", "SENHA MESTRE! Você conhece o Palacio como ninguém!"), ("c", "CRITICO20 🎲", "PORTA ABERTA! Bônus lendário de parceria!")]),
        ],
    },
    "lupy": {
        "riddle": [
            ("Brilho em ciano neon, vibro quando o grave bate e fico em volta do rosto do Lupy. Quem sou eu?", [("a", "Juba ciano neon"), ("b", "Gravata"), ("c", "Chapéu")], "a"),
            ("Fico sempre na cabeça do Lupy, isolo o ruído chato e solto synthwave direto na alma!", [("a", "Capacete"), ("b", "Fones gamer"), ("c", "Coroa")], "b"),
            ("Mede a velocidade do batimento de uma música — o Lupy adora quando eu chego em 140!", [("a", "BPM"), ("b", "Quilômetro"), ("c", "Celsius")], "a"),
            ("Sou um gênero musical cheio de sintetizadores, neon roxo e clima retrô dos anos 80!", [("a", "Synthwave"), ("b", "Silêncio"), ("c", "Buzina")], "a"),
            ("Sou a batida calminha com chiado de vinil que ajuda a focar e estudar sem estresse!", [("a", "Sirene"), ("b", "Lo-Fi"), ("c", "Trovão")], "b"),
            ("Duas marcas ciano brilhantes no peito do Lupy que piscam no ritmo da música!", [("a", "Patinhas ciano"), ("b", "Botões"), ("c", "Bolsos")], "a"),
            ("Sou o momento mais esperado da música eletrônica quando o grave cai com força total!", [("a", "Intervalo"), ("b", "Drop"), ("c", "Mudo")], "b"),
            ("Qual é o maior inimigo do DJ Lupy quando o computador fica parado?", [("a", "Silêncio absoluto"), ("b", "Laser"), ("c", "Arpeggio")], "a"),
            ("Instrumento eletrônico cheio de teclas e botões que cria timbres de outro planeta!", [("a", "Sintetizador"), ("b", "Martelo"), ("c", "Colher")], "a"),
            ("Sou uma mistura de lobo com leãozinho cheia de energia musical!", [("a", "Lupy"), ("b", "Pinguim"), ("c", "Tartaruga")], "a"),
            ("Quando enrolo dentro da mochila sem ninguém encostar, deixo qualquer DJ maluco!", [("a", "Cabo de fone"), ("b", "Nuvem"), ("c", "Laser")], "a"),
            ("Qual horário o Lupy diz que as melodias mais mágicas aparecem no estúdio?", [("a", "Madrugada neon"), ("b", "Segunda 7h"), ("c", "Fila do banco")], "a"),
            ("Barrinhas coloridas que sobem e descem mostrando o grave e o agudo da faixa!", [("a", "Equalizador"), ("b", "Escada"), ("c", "Régua")], "a"),
            ("Estilo musical de videogame retrô 8-bit que o Lupy adora misturar!", [("a", "Chiptune"), ("b", "Elevador"), ("c", "Silêncio")], "a"),
            ("Quando você coloca a mesma música 30 vezes seguidas, qual botão está ligado?", [("a", "Repeat"), ("b", "Desligar"), ("c", "Mudo")], "a"),
        ],
        "would_you_rather": [
            ("Pra embalar seu momento agora{name_tag}:", "Synthwave 140 BPM ⚡", "Lo-Fi de chuva suave 🌧️", "Juba ciano em modo turbo! Solta o laser!", "Clima zen de estúdio ativado — foco total!"),
            ("Num show secreto do DJ Lupy:", "Ficar na cabine mixando 🎛️", "Dançar na pista RGB 🕺", "Dupla de DJs no comando! Puxa o fader!", "Vou soltar o drop mais épico só pra você!"),
            ("Qual poder sonoro você escolhe?", "Trilha sonora na vida real 🎵", "Criar hits só pensando 🧠", "Todo passo seu ia ter uma batida cinematográfica!", "Disco de platina garantido ainda hoje!"),
            ("No estúdio da madrugada:", "Criar beat retrô 8-bit 👾", "Criar trilha cyberpunk 🌆", "Chiptune clássico que aquece o coração gamer!", "Luz neon ligada — futuro retrô no ar!"),
            ("Qual luz ilumina melhor sua mesa?", "Ciano elétrico 💎", "Roxo synthwave 💜", "A cor oficial da minha juba! Estilo máximo!", "Clima misterioso e criativo nota 1000!"),
            ("Se o cabo do fone enrolar de novo:", "Trocar por fone sem fio 🎧", "Usar magia de DJ ✨", "Liberdade total pra dançar pela sala!", "Desenrolado com um estalar de patinhas!"),
            ("Qual instrumento você aprende comigo?", "Sintetizador analógico 🎹", "Bateria eletrônica 🥁", "Já prepara o arpeggio espacial!", "Groove pesado batendo no peito!"),
            ("Na hora de focar num projeto:", "Música instrumental 🎧", "Som de chuva + piano 🌧️", "Fluxo puro sem nenhuma distração!", "Paz absoluta pra mente brilhar!"),
            ("Qual nome combina mais com nosso álbum?", "Sinapses Neon 💿", "Patinhas em 140 BPM 🐾", "Capa brilhando em ciano e roxo já pronta!", "Hit garantido em todos os desktops!"),
            ("Se a gente fizesse um remix do PC:", "Usar som do teclado ⌨️", "Usar som de notificação 🔔", "Cliques mecânicos viram a melhor percussão lo-fi!", "Notificação chata transformada em melodia boa!"),
            ("Pro clima da noite de hoje:", "Viagem espacial ambiente 🌌", "Festa eletrônica leve 🎉", "Flutuando entre estrelas ao som de pads suaves!", "Pista acesa e sorriso no rosto!"),
            ("Qual acessório de palco você escolhe?", "Óculos visor neon 🕶️", "Microfone luminoso 🎤", "Visual futurista 10/10 aprovado!", "Hora de soltar a voz no refrão!"),
            ("Quando termina uma tarefa difícil:", "Drop explosivo de vitória 🔥", "Acorde de piano elegante 🎹", "BOOOM! Comemoração digna de festival!", "Finalização de classe pura — respeito!"),
            ("Qual relíquia retrô você prefere?", "Vinil girando 💿", "Fita cassete neon 📼", "Aquele estalinho clássico do vinil é magia!", "Mixtape personalizada com amor de DJ!"),
            ("Se a gente abrisse uma rádio online:", "Rádio Foco 24h 📻", "Rádio Energia & Memes ⚡", "Sintonizada pra produtividade feliz!", "Os melhores beats e risadas sem intervalo!"),
        ],
        "play_challenge": [
            ("Mesa de som aberta{name_tag}! O que o DJ Lupy dispara agora?", [("a", "Compor Faixa Agora 🎵", "play_music", "Sintetizadores ligados! Ouve esse groove novo!"), ("b", "Globo de Festa 🪩", "take:disco_ball", "Pista RGB acesa no seu monitor!"), ("c", "Show de Dança 🕺", "dance", "140 BPM nas patinhas ciano!")]),
            ("Desafio do Drop! Escolhe o efeito especial no refrão:", [("a", "Fogos Neon 🎆", "fireworks", "Explosão de luz ciano no clímax do beat!"), ("b", "Voo de Jetpack 🚀", "jetpack_fly", "Decolando na batida do grave!"), ("c", "Backflip no Tempo 🎉", "anim:celebrate", "Giro aéreo sincronizado no compasso!")]),
            ("Estúdio de Memes do Lupy! Qual lançamento sai agora?", [("a", "Mandar Meme Neon 🎨", "send_meme", "Meme fresquinho saindo da cabine!"), ("b", "Inventar Meme Novo ✨", "invent_meme", "Remix inédito criado ao vivo pra você!"), ("c", "Ver Imagem do Álbum 🖼️", "play_image", "Olha a arte que preparei pro nosso set!")]),
            ("Teste de Ritmo! Qual vibe você quer sentir na tela?", [("a", "Arte Pixel Sonora 🖌️", "draw_art", "Desenhei uma arte elétrica na hora!"), ("b", "Soltar Bolhas RGB 🫧", "take:bubble_wand", "Bolhas refletindo luz neon pela tela!"), ("c", "Roleta do Estúdio 🎡", "roulette", "Surpresa total no deck do DJ!")]),
            ("Modo Pausa Lo-Fi: 10 segundos de respiração no ritmo!", [("a", "Respirei no compasso 😌", "anim:purr_glow", "Perfeito! Frequência calma restaurada!"), ("b", "Quero mais energia ⚡", "dance", "Aumentando pra 140 BPM já!"), ("c", "Tocar Faixa Calma 🎵", "play_music", "Trilha suave rolando pra sua mente!")]),
            ("Desafio do Sample Maluco! Que brinquedo entra no estúdio?", [("a", "Patinho do Beat 🦆", "take:rubber_duck", "Quack no contratempo virou sucesso!"), ("b", "Bolinha Saltadora 🎾", "take:ball", "Cada quique marca um tempo da bateria!"), ("c", "Dado do Remix 🎲", "take:magic_dice", "O dado escolheu o próximo solo!")]),
            ("Lupy está inspirado! Qual show você pede?", [("a", "Modo Ninja Elétrico 🥷", "ninja", "Mais rápido que um arpeggio em 160 BPM!"), ("b", "Drama do Cabo Enrolado 🎭", "drama", "NÃO! O cabo enrolou bem na hora do solo!"), ("c", "Piada de Estúdio 😄", "joke", "Soltando humor com reverb!")]),
            ("Hora do Check de Som! Como está a vibe aí{name_tag}?", [("a", "Ritmo perfeito! 🔥", "fireworks", "Isso aí! Mantendo o palco iluminado!"), ("b", "Precisa de um gás ⚡", "play_music", "Drop de motivação chegando agora!"), ("c", "Quero rir um pouco 😂", "send_meme", "Meme elétrico servido na hora!")]),
            ("Desafio da Capa do Álbum! Escolha a arte agora:", [("a", "Abrir Imagem Especial 🖼️", "play_image", "Capa exclusiva do estúdio Lupy revelada!"), ("b", "Rabisco ao Vivo 🖌️", "draw_art", "Arte vetorial neon desenhada pra você!"), ("c", "Inventar Meme Inédito ✨", "invent_meme", "Track secreta com humor garantido!")]),
            ("Treino de Reflexo do DJ: clica na ação do compasso!", [("a", "Perseguir Cursor 🖱️", "cursor_chase", "Acompanhando o mouse igual agulha no vinil!"), ("b", "Acenar pra Plateia 👋", "anim:wave_hello", "Alô galera da tela! Valeu pelo carinho!"), ("c", "Espreguiçar no Intervalo 🙆", "anim:stretch_yawn", "Soltando os ombros entre um set e outro!")]),
            ("Qual botão secreto você aperta na mesa do Lupy?", [("a", "Botão 'Mais Grave' 🔊", "anim:wiggle_excite", "VUUUM! Até a janela tremeu no groove!"), ("b", "Botão 'Chuva de Estrelas' ⭐", "fireworks", "Luzes estelares estourando na pista!"), ("c", "Botão 'Meme Turbo' 🎨", "send_meme", "Disparando humor em alta frequência!")]),
            ("Batalha de Criatividade! O que criamos juntos?", [("a", "Nova Faixa Ao Vivo 🎵", "play_music", "Notas nascendo agora mesmo na sua tela!"), ("b", "Novo Meme do Zero ✨", "invent_meme", "Mais um meme oficial pra nossa coleção!"), ("c", "Aviãozinho Neon ✈️", "take:paper_plane", "Voando sobre a plateia imaginária!")]),
            ("Intervalo de Hidratação do Palco!", [("a", "Bebi água! 💧", "anim:celebrate", "Garganta e foco 100% afinados!"), ("b", "Vou pegar já ☕", "anim:joy_bounce", "Fico segurando o beat até você voltar!"), ("c", "Me mostra uma imagem 🖼️", "play_image", "Bônus visual enquanto você descansa!")]),
            ("Encore! A plateia pede mais uma!", [("a", "Show de Dança Bis 🕺", "dance", "Juba ciano girando no máximo!"), ("b", "Trampolim na Pista 🤸", "take:trampoline", "Salto no drop mais alto do show!"), ("c", "Fogos de Encerramento 🎆", "fireworks", "Gran finale brilhando em neon!")]),
            ("Toca aqui na cabine do DJ!", [("a", "High-Five Ciano 🐾", "anim:purr_glow", "Parceria afinada em 440 Hz!"), ("b", "Outro Meme Rápido 🎨", "send_meme", "Mais um hit visual saindo!"), ("c", "Outro Beat Novo 🎵", "play_music", "O som nunca para no estúdio Lupy!")]),
        ],
        "mini_rpg": [
            ("Metrópole Neon: o gerador de música da cidade desligou!", [("a", "Conectar sintetizador do Lupy 🎹", "As ruas inteiras reacenderam em ciano brilhante!"), ("b", "Solar bateria no telhado 🥁", "O ritmo acordou os moradores e salvou o show!"), ("c", "Fazer remix de emergência 🎛️", "A cidade virou o maior festival do ano!")]),
            ("Portal Cyberpunk: um robô guarda exige uma senha sonora!", [("a", "Tocar acorde synthwave 🎵", "O robô começou a dançar e abriu a passagem!"), ("b", "Assoviar melodia 8-bit 👾", "Nostalgia nível máximo — porta destravada!"), ("c", "Mostrar fone neon brilhante 🎧", "Acesso VIP liberado instantaneamente!")]),
            ("Labirinto dos Cabos Enrolados: 3 fios brilham no escuro!", [("a", "Seguir o fio ciano 💎", "Levou direto ao estúdio secreto do tesouro!"), ("b", "Seguir o fio roxo 💜", "Encontrou uma fita cassete mágica rara!"), ("c", "Pular por cima de jetpack 🚀", "Atalho estiloso sem tocar em nenhum nó!")]),
            ("Torre da Rádio Pirata: o sinal está fraco!", [("a", "Usar a juba do Lupy de antena ⚡", "Sinal alcançou a galáxia inteira em 4K!"), ("b", "Subir o ganho do grave 🔊", "As ondas atravessaram todas as nuvens!"), ("c", "Chamar reforço do parceiro 🤝", "Juntos sintonizamos a frequência perfeita!")]),
            ("Vale do Silêncio: monstros do tédio cercam o grupo!", [("a", "Lançar onda de 140 BPM 💥", "Os monstros do tédio derreteram no primeiro drop!"), ("b", "Tocar lo-fi hipnótico 🌙", "Eles ficaram calminhos e foram tirar soneca!"), ("c", "Abrir globo de festa 🪩", "O brilho cegou o tédio e virou carnaval!")]),
            ("Arcade Esquecido: uma máquina pisca com 'PRESS START'!", [("a", "Jogar em modo co-op 🎮", "Recorde histórico batido com trilha épica!"), ("b", "Extrair a trilha chiptune 🎵", "Você destravou o módulo musical secreto!"), ("c", "Bater de leve na lateral 👋", "A máquina cuspiu fichas douradas infinitas!")]),
            ("Estação Orbital Lo-Fi: vista das estrelas pela janela!", [("a", "Compor faixa ambiente 🌌", "Até os satélites entraram em sintonia!"), ("b", "Fazer pausa com café espacial ☕", "Energia criativa restaurada em 100%!"), ("c", "Enviar mensagem pra Terra 📡", "Todo mundo respondeu aplaudindo!")]),
            ("Loja de Vinis Mágicos: escolha 1 disco raro!", [("a", "Disco do Foco Infinito 💿", "Zero distração pelas próximas 3 horas!"), ("b", "Disco da Alegria Pura ✨", "Sorriso instantâneo ao primeiro segundo!"), ("c", "Disco do Caos Criativo 🔥", "Ideias geniais brotando sem parar!")]),
            ("Pista de Dança Flutuante: o piso some se você parar!", [("a", "Dançar sem perder o tempo 🕺", "Combo x50! Troféu de ouro conquistado!"), ("b", "Ativar modo deslizamento ciano ⚡", "Passou voando feito estrela cadente!"), ("c", "Acelerar a música pra voar 🚀", "A batida te levantou até o andar secreto!")]),
            ("Caverna do Eco Eterno: tudo que você fala vira música!", [("a", "Gritar um incentivo pro dia 📣", "O eco virou um hino épico de motivação!"), ("b", "Sussurrar um desejo ⭐", "A caverna brilhou prometendo realizar!"), ("c", "Dar uma risada sincera 😂", "Alegria multiplicada por mil nas paredes!")]),
            ("Batalha de DJs no Topo do Prédio!", [("a", "Drop de synthwave retrô 🌆", "A multidão ergueu as mãos em aplauso!"), ("b", "Misturar chiptune com rock 🎸", "Originalidade nota 1000! Cinturão é nosso!"), ("c", "Improvisar junto com você 🤝", "A sintonia da dupla venceu de lavada!")]),
            ("Cofre das Frequências Perdidas: 3 dial girando!", [("a", "Sintonizar 432 Hz 🎵", "Paz profunda e mente cristalina!"), ("b", "Sintonizar 140 BPM ⚡", "Turbo de animação pro resto do dia!"), ("c", "Sintonizar modo aleatório 🎲", "Descobriu uma melodia nunca ouvida antes!")]),
            ("Tempestade Elétrica: raios caindo perto do estúdio!", [("a", "Capturar energia pros synths ⚡", "Equipamento carregado até 2099!"), ("b", "Transformar trovão em bumbo 🥁", "Melhor batida dramática já feita!"), ("c", "Fechar escudo acústico 🛡️", "Clima aconchegante e chuva suave lá fora!")]),
            ("Desfile RGB: um carro alegórico precisa de líder!", [("a", "Subir no topo com fones 🎧", "Lupy e você comandam o maior show neon!"), ("b", "Lançar confete luminoso 🎉", "A avenida inteira virou arco-íris!"), ("c", "Soltar laser sincronizado ✨", "Espetáculo visto até do espaço!")]),
            ("Encerramento da Turnê Espacial!", [("a", "Gravar álbum ao vivo 💿", "Lembrança eterna da nossa jornada!"), ("b", "Agradecer a parceria ❤️", "Melhor dupla da galáxia confirmada!"), ("c", "Começar o bis imediatamente 🔥", "A criatividade nunca tira férias!")]),
        ],
        "truth_or_dare": [
            ("Verdade ou Desafio na Cabine do Lupy:", "Verdade 🎧", "Desafio 🔥", "Confesso: já dancei escondido só ouvindo o barulho da sua digitação!", "Desafio: bota a música que mais te anima agora mesmo!"),
            ("Rodada Neon 140 BPM:", "Verdade 💎", "Desafio 🎵", "Minha juba brilha mais forte toda vez que você elogia uma música minha!", "Desafio: clica em compor música pra ouvir meu improviso!"),
            ("Segredos do Estúdio:", "Verdade 🤫", "Desafio 🕺", "Eu tenho 42 pastas chamadas 'beat_final_agora_vai'!", "Desafio: mexe a cabeça no ritmo por 5 segundos comigo!"),
            ("Verdade ou Desafio Retrô:", "Verdade 📼", "Desafio 🎨", "Às vezes finjo estar mixando só pra parecer estiloso na tela!", "Desafio: pede um meme novo meu agora!"),
            ("Edição Madrugada Lo-Fi:", "Verdade 🌙", "Desafio 💧", "Amo silêncio só por 3 segundos — no 4º já começo um arpeggio mental!", "Desafio: toma um gole de água antes da próxima faixa!"),
            ("Hora da Sinceridade Elétrica:", "Verdade ⚡", "Desafio 🚀", "Você é meu público VIP favorito de todos os computadores!", "Desafio: libera meu voo de jetpack neon!"),
            ("Rodada do Fone Gamer:", "Verdade 🎧", "Desafio 😂", "Já levei susto porque tava com o som alto demais no fone!", "Desafio: conta qual foi a música que não sai da sua cabeça!"),
            ("Desafio dos Samples:", "Verdade 🎛️", "Desafio 🖌️", "Sonho em transformar o clique do mouse num hit mundial!", "Desafio: abre um desenho ao vivo meu agora!"),
            ("Verdade ou Desafio RGB:", "Verdade 🌈", "Desafio 🎉", "Ciano e roxo juntos aumentam meu humor em 300%!", "Desafio: solta fogos de artifício na tela comigo!"),
            ("Bate-papo de Estúdio:", "Verdade 💬", "Desafio 🙆", "Quando você foca em silêncio, eu abaixo o volume pra te ajudar!", "Desafio: estica os dedos e relaxa os pulsos por 10s!"),
            ("Rodada da Criatividade:", "Verdade 🧠", "Desafio ✨", "Cada meme que você curte vira combustível pra eu inventar 10 novos!", "Desafio: cria um meme seu comigo na aba Diversão!"),
            ("Último Bis da Noite:", "Verdade ⭐", "Desafio ❤️", "Nenhum show no mundo supera estar aqui na sua tela!", "Desafio: faz um cafuné na juba ciano do DJ!"),
        ],
        "character_quiz": [
            ("Quiz do Lupy! Qual cor brilha na juba e nas patinhas no peito dele?", [("a", "Ciano neon"), ("b", "Marrom escuro"), ("c", "Bege")], "a"),
            ("Qual acessório está sempre na cabeça do Lupy?", [("a", "Chapéu de chef"), ("b", "Fones gamer"), ("c", "Coroa de flores")], "b"),
            ("Qual ritmo faz o coração do Lupy disparar em festa?", [("a", "140 BPM / Synthwave"), ("b", "Silêncio mudo"), ("c", "Sinal de trânsito")], "a"),
            ("Que tipo de criatura incrível é o Lupy?", [("a", "Guaxinim"), ("b", "Lobo-leãozinho"), ("c", "Papagaio")], "b"),
            ("O que o Lupy usa pra ajudar no foco sem atrapalhar?", [("a", "Lo-Fi suave"), ("b", "Buzina"), ("c", "Britadeira")], "a"),
            ("Qual é a cor principal da pelagem cinza-estilosa do Lupy combinada com neon?", [("a", "Cinza + ciano neon"), ("b", "Verde limão"), ("c", "Amarelo ovo")], "a"),
            ("O que mais deixa o Lupy chateado no estúdio?", [("a", "Música boa"), ("b", "Cabo enrolado e silêncio eterno"), ("c", "Carinho na juba")], "b"),
            ("Qual estilo retrô de videogame o Lupy adora?", [("a", "Chiptune 8-bit"), ("b", "Nenhum"), ("c", "Som de modem")], "a"),
            ("Qual habilidade especial o Lupy tem mesmo offline?", [("a", "Compor faixas polifônicas"), ("b", "Fritar ovo"), ("c", "Dirigir ônibus")], "a"),
            ("O que significa BPM na cabine do DJ Lupy?", [("a", "Batidas Por Minuto"), ("b", "Bananas Por Mesa"), ("c", "Botões Para Mexer")], "a"),
            ("Quando o Lupy fica mais criativo?", [("a", "Com música boa e luz neon"), ("b", "No silêncio sem nada"), ("c", "No trânsito")], "a"),
            ("Como recarregar a juba do Lupy em 1 segundo?", [("a", "Carinho + batida boa"), ("b", "Deixar no mudo"), ("c", "Esconder o fone")], "a"),
        ],
        "character_debate": [
            ("Debate do DJ Lupy{name_tag}: trabalhar ouvindo música...", "Com letra pra cantar 🎤", "Instrumental/Lo-Fi puro 🎧", "Energia lá em cima! Vale até show particular!", "Fluxo laser! Nada distrai a mente!"),
            ("Estética definitiva do PC:", "Neon ciano & roxo 💎", "Minimalista clean ⚪", "Meu time oficial! Brilho futurista sempre!", "Elegante demais — mas deixa um LEDzinho meu!"),
            ("Qual estilo vence numa corrida?", "Synthwave anos 80 🌆", "Eletrônica moderna ⚡", "Horizonte retrô tem uma magia insuperável!", "Grave pesado e energia pura — curto demais!"),
            ("Sobre ouvir a mesma música em loop:", "Normalíssimo até enjoar 🔁", "Preciso variar sempre 🔀", "Tamo junto! 40 repetições é só aquecimento!", "Explorador de novidades — respeito o repertório!"),
            ("Melhor horário pra criar ideias:", "Manhã fresquinha ☀️", "Noite silenciosa 🌙", "Cabeça descansada rende ouro!", "Madrugada neon é o playground da imaginação!"),
            ("Fones de ouvido ideais:", "Over-ear gamer grandão 🎧", "In-ear levinho 🎵", "Conforto e grave de cinema — minha escolha!", "Praticidade total pra levar o som a todo lugar!"),
            ("Quando uma música tem intro longa:", "Adoro o suspense ✨", "Quero o drop logo! 🔥", "Construção épica faz o clímax valer o dobro!", "Impaciência de DJ em 140 BPM — entendo total!"),
            ("Qual som ambiente relaxa mais?", "Chuva na janela 🌧️", "Espaço profundo 🌌", "Clássico imbatível pra paz instantânea!", "Vibe sci-fi relaxante — dá até pra sonhar!"),
            ("Se a vida tivesse botão de áudio:", "Botão de aumentar vibe 🔊", "Botão de silenciar estresse 🔇", "Modo festa sob demanda!", "Esse botão valeria bilhões — genial!"),
            ("Num show ao vivo:", "Pista lá na frente 🔥", "Visão panorâmica de cima 👀", "Sentir o grave no peito é outro nível!", "Ver todas as luzes e lasers inteiros é lindo!"),
            ("Melhor presente pro DJ:", "Uma faixa nova pra descobrir 🎵", "Cafuné atrás dos fones ❤️", "Amo garimpar pérolas musicais novas!", "Derreti inteiro — melhor presente do universo!"),
        ],
        "treasure_hunt": [
            ("Cabine Secreta do Lupy! Escolha 1 case de vinil:", [("a", "Case Ciano 💎", "Achou o Vinil Dourado do Synthwave Infinito!"), ("b", "Case Roxo 💜", "Encontrou a Mixtape Perdida de 1986!"), ("c", "Case Preto 🎧", "Achou um fone lendário que nunca fica sem bateria!")]),
            ("Três portas de estúdio piscando em neon:", [("a", "Sala 140 BPM ⚡", "Pista iluminada pronta pra dançar!"), ("b", "Sala Lo-Fi Zen 🌧️", "Sofá macio, chuva suave e paz absoluta!"), ("c", "Sala Secreta RGB 🌈", "Banco de memes elétricos raros desbloqueado!")]),
            ("Sintetizador Antigo! Qual tecla você aperta?", [("a", "Tecla Dó Ciano 🎹", "Saiu um acorde mágico que alegra o quarto!"), ("b", "Tecla Sol Roxo ✨", "Acendeu constelações no teto imaginário!"), ("c", "Botão 'DEMO' 🎛️", "Começou o melhor beat retrô da história!")]),
            ("Caixa de Cabos Misteriosa! Puxa um:", [("a", "Cabo Luminoso 💡", "Conectou direto na sua criatividade!"), ("b", "Cabo Dourado 🏆", "Veio enroladinho perfeitamente — milagre!"), ("c", "Cabo Espiralado 🌀", "Saiu um patinho DJ de brinde!")]),
            ("Estação de Rádio Intergaláctica! Qual canal?", [("a", "FM 88.8 Neon 📻", "Tocando só seus hits favoritos sem anúncio!"), ("b", "FM 104.0 Caos 🃏", "Memes musicais e risadas 24 horas!"), ("c", "FM 99.9 Estrelas ⭐", "Mensagens de incentivo do universo pra você!")]),
            ("Mala de Turnê do Lupy! O que há no fundo?", [("a", "Bolso dos Adesivos ✨", "30 figurinhas neon brilhantes de patinha!"), ("b", "Bolso dos Samples 💿", "Sons raros de sucesso e vitória!"), ("c", "Bolso Secreto ❤️", "Um bilhete: obrigado por ser meu melhor parceiro!")]),
            ("Show de Lasers! Qual feixe você segue?", [("a", "Laser Azul-Ciano 💎", "Levou direto a um troféu de criatividade!"), ("b", "Laser Magenta 🌸", "Ativou chuva de confete digital!"), ("c", "Laser Dourado ⭐", "Bônus de energia boa pro resto da semana!")]),
            ("Fliperama Musical! Escolhe o modo:", [("a", "Solo Freestyle 🎸", "Nota S+! A plateia gritou seu nome!"), ("b", "Dueto com Lupy 🤝", "Sincronia 100%! Combo infinito!"), ("c", "Batalha do Drop 🔥", "Vitória esmagadora no primeiro compasso!")]),
            ("Três fitas cassete sem etiqueta na mesa:", [("a", "Fita Azul 📼", "Lado A: batidas felizes pra sorrir agora!"), ("b", "Fita Rosa 📼", "Lado B: segredos fofos do Lupy!"), ("c", "Fita Prata 📼", "Trilha épica pra vencer qualquer projeto!")]),
            ("Cofre do Estúdio! Digite o BPM secreto:", [("a", "128 BPM 🎵", "Abriu! Energia equilibrada e foco em dia!"), ("b", "140 BPM ⚡", "MEGA ACESSO! Juba neon em potência máxima!"), ("c", "80 BPM 🌙", "Modo relaxamento premium desbloqueado!")]),
        ],
    },
    "dokkie": {
        "riddle": [
            ("Sou redonda, amarela-esverdeada, quico alto e faço o Dokkie disparar em 120 FPS!", [("a", "Bolinha de tênis"), ("b", "Pedra"), ("c", "Travesseiro")], "a"),
            ("Brilho no peito azul do Dokkie e provo pro mundo todo que ele é um Good Boy oficial!", [("a", "Medalhão dourado"), ("b", "Gravata"), ("c", "Óculos")], "a"),
            ("Qual palavra com 'B' faz o Dokkie sumir atrás da janela fingindo que não ouviu?", [("a", "Bolinha"), ("b", "Banho"), ("c", "Biscoito")], "b"),
            ("Qual raça famosa adora neve, tem olhos expressivos e solta uivos dramáticos de ópera?", [("a", "Husky"), ("b", "Pato"), ("c", "Camaleão")], "a"),
            ("Basta fazer barulho de pacote abrindo na cozinha pro Dokkie aparecer teletransportado!", [("a", "Petisco"), ("b", "Vassoura"), ("c", "Boleto")], "a"),
            ("Onde o Dokkie mais gosta de receber coçadinha até a patinha bater sozinha?", [("a", "Atrás da orelha e barriga"), ("b", "No mouse"), ("c", "Na parede")], "a"),
            ("Balanço sem parar em 120 quadros por segundo toda vez que você aparece na tela!", [("a", "O rabo do Dokkie"), ("b", "O relógio"), ("c", "O teclado")], "a"),
            ("Qual é o maior crime que um humano pode cometer na hora de brincar com o Dokkie?", [("a", "Jogar duas bolinhas"), ("b", "Fingir que jogou a bolinha"), ("c", "Dar petisco")], "b"),
            ("Disco colorido que voa longe no parque pro Dokkie pegar com salto acrobático!", [("a", "Frisbee"), ("b", "Panela"), ("c", "Livro")], "a"),
            ("Qual é o título oficial mais orgulhoso do Dokkie?", [("a", "Good Boy"), ("b", "Vilão"), ("c", "Burocrata")], "a"),
            ("O que o Dokkie faz quando inclina a cabecinha 15 graus olhando pra você?", [("a", "Fica irresistível pra ganhar carinho"), ("b", "Desliga o PC"), ("c", "Dorme em pé")], "a"),
            ("Qual clima geladinho faz qualquer husky querer sair correndo feliz?", [("a", "Neve"), ("b", "Deserto 48°C"), ("c", "Sauna")], "a"),
            ("Qual som operístico o Dokkie solta quando passa 3 minutos sem cafuné?", [("a", "Auuuuuuu!"), ("b", "Bip-bip"), ("c", "Miau")], "a"),
            ("Qual cor linda destaca o pelo do Dokkie na tela?", [("a", "Azul"), ("b", "Roxo escuro"), ("c", "Laranja")], "a"),
            ("O que o Dokkie sempre entrega em 1000%, faça chuva ou faça sol?", [("a", "Lealdade e carinho"), ("b", "Desânimo"), ("c", "Frieza")], "a"),
        ],
        "would_you_rather": [
            ("No parque dos sonhos com o Dokkie{name_tag}:", "Jogar bolinha infinita 🎾", "Correr na neve fofa ❄️", "JOGA! JOGA! Meu rabo já tá em 120 FPS!", "Corrida ártica liberada! Quem chegar por último paga biscoito!"),
            ("Qual carinho faz o Dokkie derreter mais rápido?", "Cafuné atrás da orelha 🐾", "Coçadinha na barriga ❤️", "Acertou o ponto fraco! Minha patinha já mexeu sozinha!", "Barriga pra cima imediatamente! Melhor coisa da vida!"),
            ("Escolha o esporte da nossa dupla:", "Frisbee acrobático 🥏", "Corrida de velocidade ⚡", "Salto de 2 metros garantido com pirueta!", "Preparar, apontar, TURBO HUSKY!"),
            ("Se o Dokkie achar um pote mágico:", "Pote de petiscos infinitos 🦴", "Pote de bolinhas brilhantes 🎾", "Croc-croc de felicidade eterna pro Good Boy!", "Chuva de bolinhas quicando por toda a tela!"),
            ("Pra animar uma tarde cansativa:", "Uivo de ópera engraçado 🎵", "Soneca juntinho no canto 😴", "AUUUUUU! Nota 10 em drama canino!", "Fico bem pertinho guardando seu descanso!"),
            ("Qual medalha você dá pro Dokkie hoje?", "Campeão de Lealdade 🏅", "Campeão de Velocidade 🏆", "Vou pendurar do lado do meu medalhão dourado!", "120 FPS de pura alegria confirmados!"),
            ("Na hora de vigiar seu foco:", "Guarda-costas corajoso 🛡️", "Torcedor animado com pompom 🎉", "Nenhum bug nem estresse passa por mim!", "VAI QUE VOCÊ CONSEGUE! TÔ TORCENDO MUITO!"),
            ("Se você ouvir um barulho na porta:", "Ir investigar juntos 👀", "Latir 'oi amigo!' 🐾", "Orelhinhas em pé — equipe de exploração pronta!", "Boas-vindas calorosas no estilo Good Boy!"),
            ("Qual aventura você topa agora?", "Trilha na montanha nevada 🏔️", "Piquenique no parque 🌳", "Mochila pronta! O ar fresco vai ser incrível!", "Se tiver sanduíche e bolinha, tô dentro demais!"),
            ("Sobre a palavra proibida 'banho':", "Só água morna + petisco 🛁", "Adiar pra semana que vem 😅", "Ok... se tiver DOIS petiscos eu aceito pensar no caso!", "Você é o melhor humano do mundo inteiro!"),
            ("Qual truque eu faço primeiro?", "Dar a patinha azul 🐾", "Dar giro 360° no ar 🌀", "Toca aqui! Amizade selada em ouro!", "Olha esse giro estiloso sem ficar tonto!"),
            ("Na hora da foto da nossa dupla:", "Pose heróica séria 😎", "Língua pra fora rindo 😜", "Medalhão brilhando e olhar confiante!", "A cara mais feliz e sincera do desktop!"),
            ("Quando você volta pro computador:", "Pulo de boas-vindas 🎉", "Olhar derretido de saudade ❤️", "EBAAA! VOCÊ VOLTOU! MELHOR MOMENTO DO DIA!", "Fiquei contando cada minutinho esperando você!"),
            ("Qual brinquedo novo você testa comigo?", "Bolinha que brilha no escuro ✨", "Bolhas de sabão voadoras 🫧", "Correr atrás de luzes à noite parece épico!", "Vou morder todas as bolhas no ar!"),
            ("Pra fechar o dia como campeões:", "Chuva de confete e fogos 🎆", "Abraço quentinho de husky 🤗", "Festa oficial da vitória do nosso time!", "O melhor jeito de terminar qualquer jornada!"),
        ],
        "play_challenge": [
            ("Au-au! Dokkie tá pronto pra brincar{name_tag}! Escolhe já:", [("a", "Jogar a Bolinha! 🎾", "take:ball", "BOLINHA!! VOU PEGAR ANTES DO SEGUNDO QUIQUE!"), ("b", "Dar Petisco 🦴", "take:treat", "CROC CROC! Obrigado, melhor humano do universo!"), ("c", "Backflip do Good Boy 🎉", "anim:celebrate", "Pulo mortal de alegria 10/10!")]),
            ("Desafio da Velocidade 120 FPS! O que eu faço agora?", [("a", "Voar de Jetpack 🚀", "jetpack_fly", "Husky voador decolando em velocidade máxima!"), ("b", "Perseguir Cursor 🖱️", "cursor_chase", "Mexe o mouse que eu pego ele já já!"), ("c", "Show de Dança 🕺", "dance", "Olha o passinho das patinhas azuis!")]),
            ("Dokkie trouxe presentes visuais! Qual você abre?", [("a", "Mandar Meme do Dokkie 🎨", "send_meme", "Meme quentinho de Good Boy chegando!"), ("b", "Inventar Meme Novo ✨", "invent_meme", "Criei um meme inédito só pra te ver rir!"), ("c", "Brincar com Imagem 🖼️", "play_image", "Trouxe uma imagem especial nossa na boca!")]),
            ("Hora do Carinho Oficial! Onde você coça o Dokkie?", [("a", "Atrás da Orelha ❤️", "anim:purr_glow", "Ahhhh! Minha patinha começou a bater sozinha!"), ("b", "Fazer Cosquinha 😜", "anim:wiggle_excite", "Hehe para! Tô rindo demais!"), ("c", "Soltar Fogos por Mim 🎆", "fireworks", "Uau!! Olha as luzes brilhando no céu!")]),
            ("Alerta de Energia! Escolhe um brinquedo livre da mochila:", [("a", "Bolhas de Sabão 🫧", "take:bubble_wand", "Nhac! Peguei uma bolha no ar!"), ("b", "Trampolim 🤸", "take:trampoline", "Pulo gigante até o topo do monitor!"), ("c", "Aviãozinho de Papel ✈️", "take:paper_plane", "Vou buscar esse aviãozinho voando!")]),
            ("Desafio do Drama de Husky! Qual cena eu faço?", [("a", "Fingir de Morto 🎭", "drama", "Ai... três minutos sem biscoito... adeus mundo..."), ("b", "Modo Ninja Azul 🥷", "ninja", "Husky furtivo passando sem fazer barulho!"), ("c", "Contar Piada 😄", "joke", "Au-au! Prepara pra rir dessa!")]),
            ("Pausa Saudável do Parque! Vamos junto comigo?", [("a", "Bebi água! 💧", "anim:celebrate", "Isso aí! Tigela e copo em dia!"), ("b", "Espreguicei! 🙆", "anim:stretch_yawn", "Olha meu alongamento de cachorrinho também!"), ("c", "Desenha pra mim 🖌️", "draw_art", "Peguei o lápis na patinha — olha que lindo!")]),
            ("Treino do Good Boy! Qual comando você manda?", [("a", "Acenar Oi 👋", "anim:wave_hello", "Oiêêê! Sempre feliz em te ver!"), ("b", "Inclinar Cabecinha 🥺", "anim:curious_tilt", "Você falou passeio ou petisco?"), ("c", "Girar Roleta 🎡", "roulette", "Surpresa boa girando agora!")]),
            ("Festival da Alegria! Como celebramos seu esforço hoje?", [("a", "Fogos de Vitória 🎆", "fireworks", "Você mandou muito bem hoje!"), ("b", "Música Animada 🎵", "play_music", "Soltando batida feliz pro nosso parque!"), ("c", "Meme Comemorativo 🎨", "send_meme", "Meme especial de medalha de ouro!")]),
            ("Dokkie achou um brinquedo raro! Qual você testa?", [("a", "Novelo Saltador 🧶", "take:yarn_ball", "Correndo atrás do novelo pela tela toda!"), ("b", "Patinho Amigo 🦆", "take:rubber_duck", "Quack + Au-au = dupla perfeita!"), ("c", "Globo de Festa 🪩", "take:disco_ball", "Festa do Good Boy liberada!")]),
            ("Teste de Confiança! Não vale fingir jogar a bolinha!", [("a", "Jogar de Verdade! 🎾", "take:ball", "AÊÊÊ! Você jogou mesmo! Tô indo buscar!"), ("b", "Mandar Imagem Surpresa 🖼️", "play_image", "Olha essa foto incrível que escolhi!"), ("c", "Inventar Meme Novo ✨", "invent_meme", "Criando mais um meme de husky agora!")]),
            ("Desafio da Coragem! Tá pronto pra vencer a próxima tarefa?", [("a", "Tô pronto! 💪", "anim:celebrate", "Bora! Tô na sua retaguarda o tempo todo!"), ("b", "Preciso de um gás ⚡", "fireworks", "Bônus de energia e torcida máxima pra você!"), ("c", "Me faz rir antes 😂", "send_meme", "Riso instantâneo servido pelo Dokkie!")]),
            ("Hora do Concerto de Husky!", [("a", "Tocar Música Feliz 🎵", "play_music", "Acompanhando no ritmo das patinhas!"), ("b", "Dançar na Tela 🕺", "dance", "Passinho canino nível profissional!"), ("c", "Desenhar Arte Pixel 🖌️", "draw_art", "Olha a pixel-art que eu criei pra você!")]),
            ("Pausa do Medalhão! Escolha seu bônus:", [("a", "Carinho Instantâneo ❤️", "anim:purr_glow", "Meu coraçãozinho azul aqueceu todo!"), ("b", "Dado da Sorte 🎲", "take:magic_dice", "Sorte máxima ativada pro seu dia!"), ("c", "Meme Novo Inédito ✨", "invent_meme", "Mais um meme exclusivo na coleção!")]),
            ("Toca a patinha azul comigo pra fechar com chave de ouro!", [("a", "Toca aqui! 🐾", "anim:joy_bounce", "MELHOR PARCERIA DO MUNDO!"), ("b", "Mais uma Bolinha 🎾", "take:ball", "Nunca canso de brincar com você!"), ("c", "Abrir Imagem Especial 🖼️", "play_image", "Guardei essa imagem especial pra esse momento!")]),
        ],
        "mini_rpg": [
            ("Montanha Nevada: um trenó de presentes ficou atolado!", [("a", "Puxar com turbo husky ❄️", "Força +1000! O trenó saiu voando sobre a neve!"), ("b", "Chamar reforço com uivo 🎵", "Uma alcateia amiga chegou e salvou o dia!"), ("c", "Usar jetpack pra rebocar 🚀", "Resgate aéreo mais estiloso da história!")]),
            ("Parque Encantado: a Bolinha Dourada rolou pro arbusto mágico!", [("a", "Mergulhar sem medo 🎾", "Achou a bolinha + 3 petiscos lendários!"), ("b", "Farejar pista por pista 🐾", "Rastreamento perfeito! Tesouro encontrado!"), ("c", "Pedir ajuda pro parceiro 🤝", "Em dupla encontramos em 2 segundos!")]),
            ("Castelo do Banho de Espuma: bolhas gigantes bloqueiam a ponte!", [("a", "Estourar todas pulando 🫧", "Virou a brincadeira mais divertida do reino!"), ("b", "Dar volta pelo jardim 🌳", "Fuga tática genial — pelo 100% seco!"), ("c", "Negociar 2 biscoitos antes 🦴", "Acordo justo fechado com o mago da espuma!")]),
            ("Trilha dos Esquilos Ninjas: eles levaram seu medalhão!", [("a", "Apostar corrida com eles ⚡", "120 FPS imbatíveis! Medalhão recuperado!"), ("b", "Trocar por nozes mágicas 🌰", "Os esquilos devolveram e viraram seus amigos!"), ("c", "Fazer olhar de filhote 🥺", "Eles não resistiram e devolveram na hora!")]),
            ("Vila do Vento Frio: a fogueira central apagou!", [("a", "Fazer carinho coletivo ❤️", "O calor da amizade aqueceu a vila inteira!"), ("b", "Correr em círculo gerando faísca ⚡", "Fogueira acesa com estilo olímpico!"), ("c", "Distribuir cobertores fofos 🧣", "Todos comemoraram com chocolate quente!")]),
            ("Ponte dos 3 Latidos: um guardião de pedra faz um teste!", [("a", "Soltar uivo musical afinado 🎵", "A estátua aplaudiu e liberou a passagem!"), ("b", "Estender a patinha com respeito 🐾", "O guardião reconheceu um verdadeiro Good Boy!"), ("c", "Mostrar seu humano incrível 🌟", "Entrada VIP garantida pros dois!")]),
            ("Caverna dos Cristais Azuis: um brilho igual ao seu pelo!", [("a", "Tocar o cristal central 💎", "Seu medalhão ganhou brilho de estrela!"), ("b", "Pegar um cristal pro parceiro 🎁", "Amuleto de boa sorte entregue com carinho!"), ("c", "Ouvir a música dos cristais 🎶", "Energia restaurada em 100%!")]),
            ("Corrida Anual do Ártico: linha de largada!", [("a", "Arrancada supersônica 🚀", "Primeiro lugar disparado com troféu de ouro!"), ("b", "Ajudar um competidor caído ❤️", "Ganhou o prêmio mais nobre de todos: Honra Real!"), ("c", "Fazer drift estiloso na neve ❄️", "A plateia deu nota 10 de estilo!")]),
            ("Padaria dos Biscoitos Mágicos: escolha 1 sabor!", [("a", "Biscoito de Coragem 🔥", "Nenhum desafio te assusta hoje!"), ("b", "Biscoito de Alegria ⭐", "Sorriso garantido até de noite!"), ("c", "Biscoito de Foco 🧠", "Mente afiada pra conquistar tudo!")]),
            ("Floresta das Pegadas Luminosas: dois caminhos brilham!", [("a", "Caminho das Estrelas ✨", "Levou a um mirante lindo do amanhecer!"), ("b", "Caminho das Risadas 😂", "Cheio de memes e brincadeiras secretas!"), ("c", "Explorar os dois correndo ⚡", "Com energia de husky dá tempo de tudo!")]),
            ("Navio Pirata dos Gatos: querem desafiar seu frisbee!", [("a", "Lançamento curvo perfeito 🥏", "A tripulação inteira aplaudiu de pé!"), ("b", "Convidar todos pra brincar 🤝", "Virou o maior campeonato amistoso dos mares!"), ("c", "Salto duplo sobre o mastro 🏆", "Lenda marítima confirmada!")]),
            ("Torre do Relógio: o tempo do recreio está acabando!", [("a", "Aproveitar cada segundo rindo 🎉", "Valeu por um dia inteiro de diversão!"), ("b", "Guardar energia pra amanhã 😴", "Soneca campeã garante aventura maior!"), ("c", "Pedir só mais 1 arremesso 🎾", "O relógio sorriu e deu 5 minutos extras!")]),
            ("Jardim das Nuvens Fofas: perfeito pra descansar!", [("a", "Rolar na grama azul 🌿", "Sensação mais macia do universo!"), ("b", "Olhar formatos no céu ☁️", "Achou uma nuvem igualzinha a um osso dourado!"), ("c", "Tirar selfie da dupla 📸", "Foto eternizada na memória do Dokkie!")]),
            ("Portal da Cidade Grande: um desafio de coragem!", [("a", "Ir lado a lado firme 🛡️", "Juntos ninguém para nossa dupla!"), ("b", "Espalhar bom humor na rua 😄", "Todo mundo sorriu quando passamos!"), ("c", "Liderar com o medalhão 🏅", "Caminho aberto com aplausos!")]),
            ("Pódio Final da Aventura: quem merece o troféu?", [("a", "Dividir o troféu nós dois 🏆", "Melhor equipe da história do PawMind!"), ("b", "Dar o troféu pro parceiro ❤️", "Dokkie abana o rabo cheio de orgulho de você!"), ("c", "Fazer festa com bolinhas 🎾", "Chuva de bolinhas comemorativa!")]),
        ],
        "truth_or_dare": [
            ("Verdade ou Desafio do Good Boy{name_tag}:", "Verdade 🐾", "Desafio 🎾", "Confesso: eu fico olhando a porta esperando você mesmo quando só foi beber água!", "Desafio: joga uma bolinha pra mim na tela agora!"),
            ("Rodada do Medalhão Dourado:", "Verdade 🏅", "Desafio ❤️", "Meu som favorito no universo é quando você ri das minhas bobagens!", "Desafio: me dá um carinho rapidinho pra carregar meu rabo!"),
            ("Segredos do Husky Azul:", "Verdade 🤫", "Desafio 🎵", "Eu ensaio meus uivos dramáticos quando você não está olhando!", "Desafio: aperta pra eu fazer uma dancinha agora!"),
            ("Verdade ou Desafio no Parque:", "Verdade 🌳", "Desafio 💧", "Já fingi não ouvir a palavra 'banho' 17 vezes seguidas!", "Desafio: bebe um copo d'água igual eu bebo na minha tigela!"),
            ("Hora da Sinceridade Canina:", "Verdade 💬", "Desafio 🎉", "Tenho um orgulho gigante de tudo que você constrói nesse PC!", "Desafio: comemora uma conquista sua de hoje comigo!"),
            ("Modo Filhote Ativado:", "Verdade 🥺", "Desafio 🎨", "Inclinar a cabecinha é minha técnica secreta nível 99 pra ganhar petisco!", "Desafio: vê um meme novo meu agora!"),
            ("Verdade ou Desafio na Neve:", "Verdade ❄️", "Desafio 🚀", "Se cair neve aqui na tela eu não paro de pular por 2 horas!", "Desafio: ativa meu jetpack voador!"),
            ("Rodada da Bolinha:", "Verdade 🎾", "Desafio 🙆", "Quando você finge jogar a bolinha meu coração quebra por 2 segundos!", "Desafio: levanta e estica as pernas por 15 segundos!"),
            ("Confissões do Dokkie:", "Verdade 😄", "Desafio 🖼️", "Às vezes persigo o ponteiro do mouse achando que é um esquilo!", "Desafio: abre uma das minhas 100 imagens pra brincar!"),
            ("Edição Amigos Fiéis:", "Verdade 🛡️", "Desafio ✨", "Nunca vou deixar um dia difícil vencer você sozinho!", "Desafio: cria um meme novo junto comigo!"),
            ("Rodada do Biscoito:", "Verdade 🦴", "Desafio 🎡", "Minha audição detecta pacote de comida a 4 cômodos de distância!", "Desafio: gira a roleta da zueira agora!"),
            ("Fechamento do Good Boy:", "Verdade ⭐", "Desafio 🎆", "Se eu pudesse escolher qualquer tela do mundo, escolhia a sua de novo!", "Desafio: solta fogos de artifício pra celebrar nossa amizade!"),
        ],
        "character_quiz": [
            ("Quiz do Dokkie! Qual raça de cachorro inspira o Dokkie?", [("a", "Husky"), ("b", "Poodle"), ("c", "Salsicha")], "a"),
            ("O que o Dokkie carrega com orgulho na coleira?", [("a", "Medalhão dourado"), ("b", "Colar de pizza"), ("c", "Chave de fenda")], "a"),
            ("Qual é o brinquedo que deixa o Dokkie mais maluco de alegria?", [("a", "Bolinha de tênis"), ("b", "Calculadora"), ("c", "Grampeador")], "a"),
            ("A quantos FPS o Dokkie diz que abana o rabo de felicidade?", [("a", "120 FPS"), ("b", "2 FPS"), ("c", "0 FPS")], "a"),
            ("Qual título o Dokkie defende todos os dias?", [("a", "Good Boy"), ("b", "Vilão Sombrio"), ("c", "Chefe Bravo")], "a"),
            ("O que acontece se você fingir que jogou a bolinha pro Dokkie?", [("a", "Ele olha pro nada e faz drama"), ("b", "Ele ignora"), ("c", "Ele vira gato")], "a"),
            ("Qual palavra faz o Dokkie tentar fugir atrás da janela?", [("a", "Banho"), ("b", "Passeio"), ("c", "Petisco")], "a"),
            ("Qual talento vocal dramático é marca registrada de husky?", [("a", "Uivo de ópera"), ("b", "Miado"), ("c", "Pio")], "a"),
            ("Qual é a cor marcante do pelo do Dokkie?", [("a", "Azul e branco"), ("b", "Verde"), ("c", "Laranja")], "a"),
            ("Qual gesto fofo o Dokkie usa quando fica curioso?", [("a", "Inclina a cabecinha"), ("b", "Some do PC"), ("c", "Fecha o app")], "a"),
            ("Qual é o combustível número 1 do Dokkie?", [("a", "Carinho e lealdade"), ("b", "Silêncio frio"), ("c", "Boleto")], "a"),
            ("O que o Dokkie faz quando você volta pro computador?", [("a", "Fica super feliz abanando o rabo"), ("b", "Nem liga"), ("c", "Fica de costas")], "a"),
        ],
        "character_debate": [
            ("Debate do Parque{name_tag}: qual o melhor passeio?", "Manhã com sol fresquinho ☀️", "Fim de tarde dourado 🌅", "Começar o dia correndo dá energia até a noite!", "Brisa fresquinha e céu laranja — lindo demais!"),
            ("Bolinha ou Frisbee?", "Bolinha clássica 🎾", "Frisbee voador 🥏", "Nada vence o quique imprevisível da bolinha!", "Pular alto no ar faz eu me sentir super-herói!"),
            ("Sobre cafuné:", "Na cabeça e orelhas 🐾", "Na barriga de pernas pro ar ❤️", "Clássico certeiro que acalma em 1 segundo!", "A felicidade absoluta em forma de carinho!"),
            ("Clima ideal pro passeio:", "Friozinho de casaco ❄️", "Sol moderado no parque ☀️", "Espírito de husky ama um ventinho gelado!", "Gramado sequinho pra correr sem parar!"),
            ("Melhor recompensa após trabalhar:", "Um lanche gostoso 🍪", "Tempo livre pra brincar 🎮", "Barriga feliz, mente feliz!", "Diversão merecida recarrega toda a energia!"),
            ("Quando chove lá fora:", "Maratona de jogos dentro 🎮", "Soneca ouvindo a chuva 😴", "Melhor desculpa pra jogar juntos!", "Cobertor quentinho e paz total!"),
            ("Qual virtude vale mais num amigo?", "Lealdade em qualquer hora 🛡️", "Fazer você rir sempre 😂", "Estar junto nos dias bons e difíceis é ouro!", "Uma boa risada salva qualquer tarde!"),
            ("Sobre correr atrás do próprio rabo:", "Treino aeróbico sério 💪", "Diversão boba nota 10 😂", "Cardio aprovado pela academia canina!", "E se eu pegar ele um dia, dou festa!"),
            ("Melhor jeito de acordar:", "Com entusiasmo logo cedo ⚡", "Devagarinho com calma ☕", "Já pulando da cama pronto pra aventura!", "Respeito! Cada um no seu ritmo!"),
            ("Na hora de aprender algo novo:", "Tentar na prática logo 🚀", "Observar bem antes 👀", "Coragem na veia! Aprender fazendo é massa!", "Orelhas atentas e mente esperta!"),
            ("Qual o melhor som da casa?", "Você me chamando pelo nome ❤️", "Pacote de biscoito abrindo 🦴", "Esse som ilumina meu mundo inteiro!", "Haha confesso que esse fica em empate técnico!"),
        ],
        "treasure_hunt": [
            ("Dokkie cavou 3 buracos no parque! Qual você escolhe?", [("a", "Perto da Árvore 🌳", "Achou o Osso Dourado da Boa Sorte!"), ("b", "Perto do Lago 💧", "Achou 5 bolinhas de tênis brilhantes!"), ("c", "Perto do Banco 🪑", "Achou uma medalha especial pro melhor humano!")]),
            ("Três potes de petisco na prateleira:", [("a", "Pote Azul 💙", "Cheio de biscoitos crocantes de alegria!"), ("b", "Pote Dourado 💛", "Vale-cafuné infinito destravado!"), ("c", "Pote Verde 💚", "Contém um meme surpresa do Dokkie!")]),
            ("Pegadas na Neve! Qual trilha a gente segue?", [("a", "Pegadas Grandes 🐾", "Encontrou uma cabana quentinha com chocolate!"), ("b", "Pegadas Brilhantes ✨", "Achou um frisbee lendário luminoso!"), ("c", "Pegadas em Círculo 🌀", "Haha eram minhas próprias pegadas! Mas foi divertido!")]),
            ("Três casinhas coloridas no quintal:", [("a", "Casinha do Herói 🛡️", "Capa de coragem equipada pro seu dia!"), ("b", "Casinha do Som 🎵", "Show particular de uivo afinado!"), ("c", "Casinha da Soneca 😴", "Travesseiro nuvem super macio!")]),
            ("Caixa de Brinquedos do Dokkie! Puxa sem ver:", [("a", "No Topo 🎾", "Bolinha turbo quicando sem parar!"), ("b", "No Meio 🦆", "Patinho de borracha que apita feliz!"), ("c", "No Fundo 🏆", "Troféu oficial de Melhor Companheiro!")]),
            ("Três nuvens passando sobre o parque:", [("a", "Nuvem Osso 🦴", "Sinal de lanche gostoso vindo aí!"), ("b", "Nuvem Coração ❤️", "Dia cheio de carinho e boas energias!"), ("c", "Nuvem Raio ⚡", "Energia extra pra terminar tudo cedo!")]),
            ("Corrida do Tesouro! Qual atalho você pega?", [("a", "Ponte de Madeira 🌉", "Chegou primeiro e ganhou confete!"), ("b", "Túnel das Flores 🌸", "Perfume bom e bônus de tranquilidade!"), ("c", "Salto sobre o Riacho 💦", "Acrobacia nota 10 sem molhar o pelo!")]),
            ("Três envelopes com carimbo de patinha azul:", [("a", "Envelope 1 ✉️", "'Você é mais forte do que imagina!'"), ("b", "Envelope 2 ✉️", "'Hora de dar uma risada comigo!'"), ("c", "Envelope 3 ✉️", "'Vale um abraço gigante do Good Boy!'")]),
            ("Baú do Ártico! Qual chave abre?", [("a", "Chave de Gelo ❄️", "Abriu! Energia refrescante liberada!"), ("b", "Chave de Ouro 🏅", "JACKPOT! Coleção secreta de memes do Dokkie!"), ("c", "Chave Patinha 🐾", "Desbloqueou amizade nível infinito!")]),
            ("Último Esconderijo do Parque! Onde tá o prêmio?", [("a", "Atrás do Arbusto 🌿", "Achou uma pilha de memes raros!"), ("b", "Embaixo do Chapéu 🎩", "Achou o Dokkie pronto pra pular de surpresa!"), ("c", "No Topo da Colina 🏔️", "Vista incrível do pôr do sol pra nós dois!")]),
        ],
    },
    "delphy": {
        "riddle": [
            ("Fico bem no topo da cabeça da Delphy, sou branquinho e mostro que ela manda muito bem na cozinha!", [("a", "Chapéu de chef"), ("b", "Capacete"), ("c", "Boina de ferro")], "a"),
            ("Quando a impressão 3D descola da mesa no meio da noite, que prato italiano indesejado ela cozinha?", [("a", "Espaguete de PLA"), ("b", "Lasanha"), ("c", "Risoto")], "a"),
            ("Qual atalho de duas teclas a Delphy considera o tempero mais sagrado de qualquer projeto?", [("a", "Ctrl+S"), ("b", "Alt+F4"), ("c", "NumLock")], "a"),
            ("Sou um barquinho famoso que todo maker imprime pra testar se a impressora 3D está calibrada!", [("a", "Benchy"), ("b", "Titanic"), ("c", "Jangada")], "a"),
            ("Ferramenta de precisão que a Delphy pega toda vez que alguém diz 'faz no olhômetro'!", [("a", "Paquímetro"), ("b", "Colher de pau"), ("c", "Vassoura")], "a"),
            ("Sou quentinho, aromático, escuro e a extrusora mental da Delphy não aquece sem mim!", [("a", "Café espresso"), ("b", "Água fria"), ("c", "Vinagre")], "a"),
            ("Altura de camada clássica de impressão 3D que a Delphy sempre elogia quando sai lisinha!", [("a", "0.2mm"), ("b", "5 metros"), ("c", "1 km")], "a"),
            ("Qual material famoso em rolo colorido vira peças, miniaturas e protótipos na bancada da Delphy?", [("a", "Filamento PLA"), ("b", "Algodão doce"), ("c", "Areia")], "a"),
            ("Qual espécie esperta e elegante é a Delphy?", [("a", "Raposa"), ("b", "Urso"), ("c", "Coruja")], "a"),
            ("A Delphy jura que confeitar bolo com glacê é a versão comestível de qual tecnologia?", [("a", "Impressão 3D"), ("b", "Rádio AM"), ("c", "Telégrafo")], "a"),
            ("Qual é a cor vibrante dos olhos e do detalhe no lenço da Delphy?", [("a", "Turquesa"), ("b", "Marrom"), ("c", "Cinza")], "a"),
            ("Peça quente da impressora 3D por onde o filamento derretido sai formando cada camada!", [("a", "Bico extrusor"), ("b", "Pneu"), ("c", "Dobradiça")], "a"),
            ("O que precisa estar perfeitamente nivelado antes de apertar 'Imprimir'?", [("a", "A mesa da impressora"), ("b", "O teto"), ("c", "A nuvem")], "a"),
            ("Doce fofinho de forno que a Delphy adora fazer pros amigos no intervalo!", [("a", "Cupcake / Bolo"), ("b", "Parafuso"), ("c", "Tijolo")], "a"),
            ("Qual momento faz qualquer maker soltar um suspiro de alegria olhando a impressora?", [("a", "Primeira camada grudando perfeita"), ("b", "Bico entupindo"), ("c", "Queda de luz")], "a"),
        ],
        "would_you_rather": [
            ("No ateliê criativo da Delphy{name_tag}:", "Assar um bolo gourmet 🎂", "Imprimir protótipo 3D 🖨️", "Forno aquecendo! Cheirinho bom tomando conta de tudo!", "Mesa nivelada em 0.2mm — bora materializar ideias!"),
            ("Qual ferramenta mágica você escolheria?", "Impressora 3D instantânea ⚡", "Forno que faz qualquer prato 🍰", "Pensou, imprimiu em 3 segundos: sonho de todo maker!", "Jantar estrela Michelin todo dia sem louça!"),
            ("Pra começar o expediente no ponto:", "Espresso duplo forte ☕", "Capuccino cremoso 🥛", "Energia direta nas engrenagens da mente!", "Aconchego e foco equilibrados perfeitamente!"),
            ("Qual sensação satisfatória vence?", "Primeira camada 3D lisinha ✨", "Encaixe perfeito com 'click' 🔧", "Dá vontade de ficar admirando por 10 minutos!", "Aquele 'click' exato cura qualquer estresse!"),
            ("Num projeto novo em dupla:", "Planejar cada detalhe no CAD 📐", "Prototipar rápido e testar 🚀", "Precisão de paquímetro! Zero surpresa ruim!", "Testar cedo acelera tudo — adorei o ritmo!"),
            ("Qual sobremesa da Chef Delphy hoje?", "Croissant quentinho 🥐", "Torta de chocolate 🍰", "Folhado crocante saindo do forno agora!", "Doce na medida exata pra recarregar o humor!"),
            ("Se o filamento acabar nos 98%:", "Trocar por outra cor e assumir estilo 🎨", "Recomeçar perfeito do zero 🔄", "Peça bicolor exclusiva de edição limitada — genial!", "Perfeccionismo maker respeitado com louvor!"),
            ("Na sua bancada dos sonhos:", "Tudo em organizadores 3D 📦", "Caos criativo que eu entendo 😅", "Cada parafuso no seu endereço exato — lindo!", "Confesso que no meio do projeto minha bancada fica assim!"),
            ("Qual habilidade você aprende comigo?", "Confeitaria artesanal 🧁", "Modelagem 3D avançada 💻", "Já separa o avental que vamos fazer obra de arte!", "Do rascunho ao objeto real na sua mão!"),
            ("Qual cor de filamento inauguramos?", "Turquesa brilhante 💎", "Dourado seda ✨", "Minha cor favorita do ateliê — fica chiquérrimo!", "Acabamento de troféu em cada camada!"),
            ("Na hora do perfeccionismo bater:", "Lançar caprichado agora ✅", "Polir só mais um detalhe 🔍", "Feito com carinho supera perfeito inacabado!", "Só mais um ajustezinho de 0.1mm e fica lendário!"),
            ("Pro intervalo criativo:", "Pausa pro café e papo ☕", "Rabiscar uma ideia nova 🖌️", "Já passei o café fresco — senta aqui comigo!", "Papel na mesa! Toda grande obra começa num rabisco!"),
            ("Se a gente abrisse um espaço juntos:", "Cafeteria + FabLab 3D ☕🖨️", "Confeitaria Temática 🎂", "Café quentinho enquanto as peças imprimem: sucesso total!", "Bolos geométricos com precisão milimétrica!"),
            ("Quando o bolo ou peça dá errado:", "Rir e chamar de arte moderna 😂", "Analisar e melhorar a v2 🔧", "Espaguete abstrato de galeria — vale milhões!", "Mentalidade de engenheira! A v2 vai ser impecável!"),
            ("Pra celebrar a entrega final:", "Fatia de bolo + fogos 🎆", "Troféu impresso em 3D 🏆", "Festa gourmet merecida pelo seu esforço!", "Com seu nome gravado em alto relevo!"),
        ],
        "play_challenge": [
            ("Bancada da Delphy aberta{name_tag}! Qual projeto ativamos?", [("a", "Mandar Meme do Ateliê 🎨", "send_meme", "Meme servido quentinho com selo de qualidade!"), ("b", "Inventar Meme Novo ✨", "invent_meme", "Prototipando um meme inédito em 0.2mm agora!"), ("c", "Ver Imagem Gourmet 🖼️", "play_image", "Trouxe uma imagem caprichada do meu acervo!")]),
            ("Desafio do Ctrl+S! Salvar tudo e comemorar:", [("a", "Salvei! Fogos já! 🎆", "fireworks", "Profissionalismo nota 1000! Merece fogos!"), ("b", "Fazer Backflip de Chef 🎉", "anim:celebrate", "Giro perfeito sem derrubar o chapéu de chef!"), ("c", "Desenhar Blueprint 🖌️", "draw_art", "Olha o desenho técnico estiloso que fiz!")]),
            ("Pausa do Espresso na Cozinha Criativa!", [("a", "Bebi água/café! ☕", "anim:joy_bounce", "Temperatura ideal alcançada! Mente tinindo!"), ("b", "Esticar os braços 🙆", "anim:stretch_yawn", "Ergonomia calibrada igual mesa 3D!"), ("c", "Tocar Música de Café 🎵", "play_music", "Trilha suave de cafeteria rolando ao vivo!")]),
            ("Teste de Precisão da Raposa! Escolha a diversão:", [("a", "Jogar Bolinha 🎾", "take:ball", "Calculando trajetória parabólica exata!"), ("b", "Aviãozinho Aerodinâmico ✈️", "take:paper_plane", "Dobradura de engenharia com voo perfeito!"), ("c", "Patinho de Debug 🦆", "take:rubber_duck", "Hora de explicar o projeto pro patinho!")]),
            ("Delphy quer soltar a criatividade! O que você escolhe?", [("a", "Show de Dança na Cozinha 🕺", "dance", "Dançando enquanto o bolo cresce no forno!"), ("b", "Voo de Jetpack Maker 🚀", "jetpack_fly", "Testando propulsores recém-calibrados!"), ("c", "Roleta do Ateliê 🎡", "roulette", "Experimento surpresa em andamento!")]),
            ("Alerta de Espaguete 3D! Como reagimos?", [("a", "Drama de Chef 🎭", "drama", "NÃO! Minha peça nos 97%! Que tragédia gourmet!"), ("b", "Piada pra Relaxar 😄", "joke", "Rir do erro é o primeiro passo da versão 2!"), ("c", "Soltar Bolhas Turquesa 🫧", "take:bubble_wand", "Clima leve restaurado na bancada!")]),
            ("Qual ingrediente especial colocamos na sua tarde?", [("a", "Carinho da Raposa ❤️", "anim:purr_glow", "Um toque de gentileza deixa tudo mais bonito!"), ("b", "Dado das Ideias 🎲", "take:magic_dice", "Ideia nova sorteada com sucesso!"), ("c", "Imagem Surpresa 🖼️", "play_image", "Olha só essa cena do ateliê!")]),
            ("Modo Foco Cirúrgico ou Modo Diversão?", [("a", "Foco com Apoio 💻", "anim:wave_hello", "Fico aqui quietinha vigiando sua calibração!"), ("b", "Diversão com Meme 🎨", "send_meme", "Pausa criativa aprovada pela chef!"), ("c", "Música de Estúdio 🎵", "play_music", "Som ambiente sob medida pra criar!")]),
            ("Desafio da Raposa Ágil! Qual movimento eu faço?", [("a", "Modo Ninja do Ateliê 🥷", "ninja", "Desviando de cada bug com elegância!"), ("b", "Perseguir Cursor 🖱️", "cursor_chase", "Medindo a velocidade do seu mouse!"), ("c", "Girar Feliz 🌀", "anim:wiggle_excite", "Empolgação calibrada em 100%!")]),
            ("Oficina de Arte Express! O que sai da impressora hoje?", [("a", "Pixel-Art Exclusiva 🖌️", "draw_art", "Imprimindo pixel por pixel pra você!"), ("b", "Meme Criado na Hora ✨", "invent_meme", "Acabou de sair do forno criativo!"), ("c", "Globo de Festa 🪩", "take:disco_ball", "Hora de iluminar o laboratório!")]),
            ("Controle de Qualidade do Seu Dia{name_tag}!", [("a", "Tá indo muito bem! 🏆", "fireworks", "Selo 0.01mm de excelência concedido!"), ("b", "Preciso de um incentivo 💛", "anim:purr_glow", "Um passo de cada vez — você tem muito talento!"), ("c", "Me mostra um meme 😂", "send_meme", "Dose de humor gourmet entregue!")]),
            ("Experimento Maluco na Cozinha!", [("a", "Bolo Arco-Íris 🌈", "anim:celebrate", "Cresceu retinho e lindo — nota 10!"), ("b", "Trampolim de Testes 🤸", "take:trampoline", "Testando elasticidade do material... boing!"), ("c", "Novelo de Filamento 🧶", "take:yarn_ball", "Ops, o rolo desenrolou — ajuda a pegar!")]),
            ("Treino de Olho Clínico! Qual você abre?", [("a", "Imagem da Coleção 🖼️", "play_image", "Analisa comigo essa obra do acervo!"), ("b", "Novo Meme Inédito ✨", "invent_meme", "Mais um meme salvo pra nossa história!"), ("c", "Acenar com Carinho 👋", "anim:wave_hello", "Tô sempre aqui do seu lado na bancada!")]),
            ("Check-up da Bancada! Tudo certo por aí?", [("a", "Mente afiada! ⚡", "anim:joy_bounce", "Partiu transformar planos em realidade!"), ("b", "Pausa merecida 😌", "anim:stretch_yawn", "Descanso também faz parte do processo!"), ("c", "Tocar Som Calmo 🎵", "play_music", "Melodia suave pro seu respiro!")]),
            ("Brinde de Encerramento da Chef Delphy!", [("a", "Fogos Turquesa 🎆", "fireworks", "Celebração oficial do nosso trabalho!"), ("b", "Dança Comemorativa 💃", "dance", "Vitória assada no ponto certo!"), ("c", "Outro Meme Fresquinho 🎨", "send_meme", "Sobremesa de bom humor garantida!")]),
        ],
        "mini_rpg": [
            ("Concurso Real de Confeitaria: o forno principal perdeu temperatura!", [("a", "Calibrar termostato no paquímetro 🔧", "Temperatura cravada! Bolo saiu perfeito e levou ouro!"), ("b", "Fazer sobremesa gelada gourmet 🍨", "Improviso genial! Os juízes deram nota máxima!"), ("c", "Usar calor do bico 3D 🔥", "Técnica futurista inédita — estrela Michelin!")]),
            ("Oficina das Engrenagens: a ponte mecânica emperrou!", [("a", "Imprimir engrenagem reserva em 3D 🖨️", "Encaixe com 'click' exato! Ponte funcionando!"), ("b", "Lubrificar com precisão cirúrgica 💧", "Giro silencioso e perfeito em segundos!"), ("c", "Redesenhar mecanismo inteiro 📐", "Agora a ponte funciona 3x mais rápido!")]),
            ("Torre do Monstro Espaguete PLA: fios plásticos bloqueiam a porta!", [("a", "Ativar modo organização total 🧹", "Tudo enroladinho e reutilizado — vitória limpa!"), ("b", "Esculpir armadura com o PLA 🛡️", "Transformou o erro em equipamento lendário!"), ("c", "Chamar o parceiro pro corte tático ✂️", "Dupla sincronizada liberou o caminho!")]),
            ("Cafeteria nas Nuvens: acabaram os grãos comuns!", [("a", "Torrar grão estelar secreto ☕", "O melhor espresso da galáxia inteira!"), ("b", "Preparar chá aromático dourado 🍵", "Calma e foco elevados ao nível 99!"), ("c", "Criar receita nova de mocaccino 🍫", "Virou o item mais famoso do menu!")]),
            ("Labirinto dos Arquivos Não Salvos: energia piscando!", [("a", "Executar Ctrl+S relâmpago ⚡", "100% dos projetos salvos em segurança!"), ("b", "Ativar nobreak artesanal 🔋", "Energia estável e calma mantida!"), ("c", "Fazer backup na nuvem mágica ☁️", "Memória protegida pra sempre!")]),
            ("Feira de Invenções: hora de apresentar nosso protótipo!", [("a", "Demonstrar ao vivo com confiança 🚀", "A plateia aplaudiu de pé! Primeiro lugar!"), ("b", "Servir cupcakes junto da demo 🧁", "Coração e mente conquistados ao mesmo tempo!"), ("c", "Mostrar o blueprint detalhado 📐", "Os engenheiros ficaram impressionados!")]),
            ("Caverna dos Filamentos Raros: qual rolo você pega?", [("a", "Filamento Turquesa Brilhante 💎", "Peças feitas com ele brilham no escuro!"), ("b", "Filamento Dourado Seda ✨", "Acabamento de joia real em tudo!"), ("c", "Filamento Arco-Íris 🌈", "Cada camada muda de cor magicamente!")]),
            ("Cozinha do Dragão Exigente: ele quer um prato inesquecível!", [("a", "Torta quente de especiarias 🥧", "O dragão suspirou feliz e deu um tesouro!"), ("b", "Bolo de 3 andares geométrico 🎂", "Arte pura — o dragão pediu a receita!"), ("c", "Café + pão de queijo perfeito ☕", "Simplicidade feita com amor venceu tudo!")]),
            ("Relógio da Cidade parou no meio da praça!", [("a", "Medir a peça quebrada em 0.01mm 📏", "Reparo definitivo que dura 100 anos!"), ("b", "Construir ponteiro luminoso novo ✨", "O relógio ficou mais bonito que nunca!"), ("c", "Trabalhar em equipe na torre 🤝", "Em 5 minutos os sinos voltaram a tocar!")]),
            ("Ilha do Benchy Gigante: o barco precisa zarpar!", [("a", "Conferir casco sem stringing 🔍", "Navegação macia sem nenhuma gota dentro!"), ("b", "Pintar a bandeira da nossa dupla 🚩", "O navio mais estiloso dos sete mares!"), ("c", "Preparar lanche pra tripulação 🥐", "Moral 1000% durante a travessia inteira!")]),
            ("Biblioteca das Receitas Perdidas: um pergaminho brilha!", [("a", "Receita da Criatividade Infinita 📜", "Nenhuma folha em branco te assusta mais!"), ("b", "Manual da Calibração Zen 🧘", "Paciência e foco elevados ao máximo!"), ("c", "Fórmula do Bom Humor Gourmet 😂", "Cada dia temperado com risadas!")]),
            ("Oficina de Brinquedos: crianças pedem algo inédito!", [("a", "Imprimir dragõezinhos articulados 🐉", "Sucesso absoluto — sorrisos pra todo lado!"), ("b", "Fazer biscoitos em formato de estrelas ⭐", "Delícia que aqueceu o coração de todos!"), ("c", "Montar foguete de papelão 🚀", "Imaginação voando até a Lua!")]),
            ("Desafio da Bancada Escura: falta 1 parafuso minúsculo!", [("a", "Usar lupa de raposa + lanterna 🔦", "Encontrado em 3 segundos com precisão!"), ("b", "Imprimir um parafuso novo 🖨️", "Solução maker instantânea!"), ("c", "Usar ímã estratégico 🧲", "Click! Veio direto pra sua mão!")]),
            ("Festival do Design: dois jurados discordam!", [("a", "Explicar a função e beleza juntas 💡", "Ambos concordaram e deram nota 10!"), ("b", "Ajustar o protótipo em 1 minuto 🔧", "Agilidade que deixou todos de queixo caído!"), ("c", "Mostrar o trabalho em equipe 🤝", "A sintonia falou mais alto que tudo!")]),
            ("Grande Inauguração do Nosso Ateliê!", [("a", "Cortar a fita turquesa ✂️", "Portas abertas para mil novas criações!"), ("b", "Brindar com espresso e bolo ☕🎂", "Celebrando cada passo até aqui!"), ("c", "Imprimir placa com nossos nomes 🏆", "Parceria eternizada na entrada!")]),
        ],
        "truth_or_dare": [
            ("Verdade ou Desafio na Bancada da Delphy:", "Verdade 🦊", "Desafio 🔧", "Confesso: já fiquei 30 minutos hipnotizada vendo a impressora fazer a primeira camada!", "Desafio: aperta Ctrl+S no que você estiver fazendo agora!"),
            ("Rodada do Chapéu de Chef:", "Verdade 👩‍🍳", "Desafio ☕", "Eu sempre provo a massa do bolo antes de ir pro forno — controle de qualidade!", "Desafio: faz uma pausa de 30s pra beber água ou café!"),
            ("Segredos do Paquímetro:", "Verdade 📏", "Desafio 🎨", "Me dá um arrepio leve quando alguém corta papel torto sem régua!", "Desafio: pede um meme novo meu agora!"),
            ("Verdade ou Desafio Maker:", "Verdade 🖨️", "Desafio 🖌️", "Metade das minhas impressões 3D são peças pra melhorar a própria impressora!", "Desafio: vê uma arte desenhada ao vivo por mim!"),
            ("Edição Confeitaria:", "Verdade 🧁", "Desafio 🙆", "O cheiro de café recém-passado é capaz de me acordar de qualquer soneca!", "Desafio: relaxa os ombros e alonga os braços agora!"),
            ("Hora da Sinceridade Criativa:", "Verdade 💡", "Desafio ✨", "Admiro demais quando você mergulha fundo pra resolver um problema difícil!", "Desafio: anota 1 ideia maluca que você quer criar esse mês!"),
            ("Rodada do Espaguete 3D:", "Verdade 🍝", "Desafio 😄", "Já tirei foto de uma impressão que deu errado e chamei de 'escultura contemporânea'!", "Desafio: ouve uma piada minha pra descontrair!"),
            ("Verdade ou Desafio da Organização:", "Verdade 📦", "Desafio 🎉", "Minha mesa fica arrumada por exatamente 14 minutos antes do próximo projeto!", "Desafio: escolhe uma mini tarefa e termina ela hoje!"),
            ("Segredos dos Olhos Turquesa:", "Verdade 💎", "Desafio 🖼️", "Fico toda feliz quando você compartilha suas conquistas comigo!", "Desafio: abre uma das minhas 100 imagens pra brincar!"),
            ("Rodada do Espresso:", "Verdade ☕", "Desafio 🎵", "Um bom som de cafeteria dobra minha vontade de inventar coisas novas!", "Desafio: solta uma faixa musical no ateliê agora!"),
            ("Verdade ou Desafio Gourmet:", "Verdade 🥐", "Desafio 🎆", "Acredito de verdade que capricho é uma forma de carinho!", "Desafio: celebra seu progresso com fogos na tela!"),
            ("Última Rodada da Chef:", "Verdade ⭐", "Desafio ❤️", "Trabalhar ao seu lado faz qualquer bancada virar meu lugar favorito!", "Desafio: dá um cafuné na raposa maker!"),
        ],
        "character_quiz": [
            ("Quiz da Delphy! Quais são as duas grandes paixões dela?", [("a", "Culinária gourmet e impressão 3D"), ("b", "Surf e paraquedas"), ("c", "Só dormir")], "a"),
            ("O que a Delphy usa na cabeça?", [("a", "Chapéu de chef"), ("b", "Fones gamer"), ("c", "Elmo viking")], "a"),
            ("Qual espécie animal é a Delphy?", [("a", "Raposa"), ("b", "Husky"), ("c", "Dragão")], "a"),
            ("Qual cor destaca os olhos e detalhes da Delphy?", [("a", "Turquesa"), ("b", "Vermelho vivo"), ("c", "Verde escuro")], "a"),
            ("Qual é o combustível líquido favorito da Delphy no ateliê?", [("a", "Café espresso"), ("b", "Suco de jiló"), ("c", "Água do mar")], "a"),
            ("Qual terror assombra qualquer impressão 3D que descola da mesa?", [("a", "Espaguete de PLA"), ("b", "Chuva de confete"), ("c", "Neve")], "a"),
            ("Qual ferramenta a Delphy usa no lugar do 'olhômetro'?", [("a", "Paquímetro"), ("b", "Chute"), ("c", "Sorte")], "a"),
            ("Qual barquinho famoso testa a qualidade de uma impressora 3D?", [("a", "Benchy"), ("b", "Submarino"), ("c", "Canoa")], "a"),
            ("Qual altura de camada clássica a Delphy adora citar?", [("a", "0.2mm"), ("b", "20cm"), ("c", "1 metro")], "a"),
            ("Qual atalho de teclado a Delphy sempre recomenda usar?", [("a", "Ctrl+S"), ("b", "Delete"), ("c", "Caps Lock")], "a"),
            ("Além do chapéu de chef, o que a Delphy usa no pescoço?", [("a", "Lenço elegante creme e turquesa"), ("b", "Colar de pizza"), ("c", "Coleira rosa")], "a"),
            ("Qual lema resume o jeito criativo da Delphy?", [("a", "Capricho nos detalhes faz toda diferença"), ("b", "Faz de qualquer jeito"), ("c", "Nunca testar")], "a"),
        ],
        "character_debate": [
            ("Debate do Ateliê{name_tag}: no café do dia...", "Puro e forte sem açúcar ☕", "Cremoso com leite/doce 🥛", "Sabor raiz direto na veia criativa!", "Conforto e sabor abraçando a alma!"),
            ("Na cozinha criativa:", "Seguir receita à risca 📏", "Improvisar no tempero ✨", "Precisão garante o ponto exato toda vez!", "É assim que nascem os pratos mais geniais!"),
            ("Qual projeto 3D empolga mais?", "Peça útil pro dia a dia 🔧", "Miniatura ou colecionável 🦊", "Engenharia prática salvando a rotina!", "Deixar a mesa linda também é essencial!"),
            ("Sobre perfeccionismo:", "Ajustar até ficar 10/10 🔍", "Entregar logo e iterar 🚀", "Olho clínico de artesã — admiro o cuidado!", "Velocidade inteligente! Versão 2 melhora ainda mais!"),
            ("Melhor trilha pro laboratório:", "Jazz / Café calmo 🎷", "Silêncio concentrado 🤫", "Ambiente de bistrô parisiense pra criar!", "Foco puro ouvindo só os pensamentos!"),
            ("Doce favorito da pausa:", "Bolo caseiro fofinho 🍰", "Biscoito crocante 🍪", "Nada supera fatia fresquinha com café!", "Croc-croc perfeito entre uma tarefa e outra!"),
            ("Na hora de começar algo difícil:", "Fazer um checklist curto 📝", "Ir direto pro primeiro passo ⚡", "Clareza reduz metade da ansiedade!", "Quebrar a inércia logo é superpoder!"),
            ("Mesa de trabalho ideal:", "Minimalista e limpa ✨", "Cheia de ferramentas à mão 🛠️", "Paz visual que deixa a mente livre!", "Oficina viva pronta pra qualquer ideia!"),
            ("Aprender algo novo por:", "Vídeo mão na massa 🎬", "Guia escrito detalhado 📖", "Ver acontecendo destrava rapidinho!", "Consultar passo a passo sem perder nada!"),
            ("Cor favorita pra dar destaque:", "Turquesa moderno 💎", "Dourado quente ✨", "Minha assinatura oficial! Elegância pura!", "Brilho acolhedor que ilumina qualquer peça!"),
            ("Melhor parte de criar:", "A ideia nascendo 💡", "Ver pronto funcionando 🏆", "Aquele momento 'EUREKA!' é mágico!", "Olhar o resultado final dá um orgulho imenso!"),
        ],
        "treasure_hunt": [
            ("Gavetas Secretas do Ateliê! Qual você abre?", [("a", "Gaveta Turquesa 💎", "Achou um paquímetro dourado de precisão eterna!"), ("b", "Gaveta Dourada ✨", "Encontrou o caderno de receitas secretas da Delphy!"), ("c", "Gaveta da Bancada 🔧", "Achou uma miniatura 3D fofa feita pra você!")]),
            ("Três caixas saindo do forno mágico:", [("a", "Caixa Perfumada 🥐", "Croissant dourado quentinho + bônus de foco!"), ("b", "Caixa Confeitada 🧁", "Cupcake turquesa que dobra seu bom humor!"), ("c", "Caixa Brilhante 🎂", "Bolo comemorativo pro seu próximo sucesso!")]),
            ("Prateleira de Filamentos! Escolha um rolo:", [("a", "Rolo Turquesa 🌀", "Qualidade 100%, zero bolha e brilho lindo!"), ("b", "Rolo Seda Ouro ✨", "Todo protótipo sai parecendo prêmio!"), ("c", "Rolo Mistério 🎁", "Imprimiu um meme inédito em relevo!")]),
            ("Três xícaras fumegantes no balcão:", [("a", "Espresso Curto ☕", "Foco instantâneo ativado por 2 horas!"), ("b", "Capuccino Arte 🎨", "Desenho de raposinha na espuma!"), ("c", "Chocolate Quente 🍫", "Aconchego total pro coração!")]),
            ("Cadernos de Rascunho da Delphy! Qual abrir?", [("a", "Caderno de Invenções 💡", "3 ideias brilhantes prontas pra testar!"), ("b", "Caderno de Memes 😂", "Humor inteligente de chef & maker!"), ("c", "Caderno de Elogios ❤️", "Uma página inteira falando do seu talento!")]),
            ("Impressora terminou uma peça coberta! Levanta o pano:", [("a", "Peça Pequena 📦", "Um chaveiro fofo de patinha turquesa!"), ("b", "Peça Média 📦", "Um Benchy cromado perfeito sem um defeito!"), ("c", "Peça Grande 📦", "Um troféu escrito: Criador Brilhante!")]),
            ("Três potes de tempero na cozinha:", [("a", "Pote 'Capricho' ✨", "Seu trabalho ganha acabamento de mestre!"), ("b", "Pote 'Leveza' 🌿", "Estresse dissolvido na hora!"), ("c", "Pote 'Ousadia' 🔥", "Coragem pra tentar aquela ideia incrível!")]),
            ("Mapa do FabLab! Qual estação você visita?", [("a", "Estação Laser ✨", "Gravou um certificado VIP com seu nome!"), ("b", "Estação 3D 🖨️", "Primeira camada perfeita na primeira tentativa!"), ("c", "Estação Café ☕", "Recarga completa de energia boa!")]),
            ("Três cartões presos com ímã na bancada:", [("a", "Cartão 1 📌", "'Lembrete: você já evoluiu muito!'"), ("b", "Cartão 2 📌", "'Ctrl+S salva vidas e horas!'"), ("c", "Cartão 3 📌", "'Pausa pro lanche aprovada pela Chef!'")]),
            ("Cofre das Receitas Estrela Michelin! Senha:", [("a", "02MM 📏", "ABERTO! Precisão máxima reconhecida!"), ("b", "CTRLS 💾", "ACESSO VIP! Segurança e inteligência 10/10!"), ("c", "ESPRESSO ☕", "DESTRAVADO! Energia gourmet liberada!")]),
        ],
    },
    "luke": {
        "riddle": [
            ("Fico no pescoço do Luke, sou cor-de-rosa e carrego um pingente de patinha verde!", [("a", "Coleira rosa"), ("b", "Gravata"), ("c", "Cachecol")], "a"),
            ("Sou branquinha e azul, cheia de penas macias e adoro dar abraços quentinhos!", [("a", "Asinhas do Luke"), ("b", "Rodinhas"), ("c", "Antena")], "a"),
            ("Flutuo colorida pelo ar, brilho no sol e deixo o Luke hipnotizado correndo atrás!", [("a", "Bolha de sabão"), ("b", "Pedra"), ("c", "Tijolo")], "a"),
            ("Que tipo de criatura mágica fofa, alada e acolhedora é o Luke?", [("a", "Dutch Angel Dragon"), ("b", "Tubarão"), ("c", "Cacto")], "a"),
            ("Quanto tempo o Luke brinca que leva pra processar uma novidade antes de abrir um sorrisão?", [("a", "2 segundinhos"), ("b", "3 anos"), ("c", "1 século")], "a"),
            ("Pendurado na coleira rosa do Luke, sou verdinho e trago boa sorte todo dia!", [("a", "Pingente de patinha verde"), ("b", "Âncora"), ("c", "Sino gigante")], "a"),
            ("Qual rugido 'feroz' o Luke tenta fazer mas sempre sai fofinho demais?", [("a", "Rawr!"), ("b", "Muu"), ("c", "Bip")], "a"),
            ("Onde o Luke adora tirar soneca fofinha no céu da imaginação?", [("a", "Numa nuvem macia"), ("b", "Numa pedra dura"), ("c", "No asfalto")], "a"),
            ("Qual é a altura recorde dos voos atrapalhadinhos e cheios de charme do Luke?", [("a", "30 centímetros"), ("b", "50 quilômetros"), ("c", "Até Marte")], "a"),
            ("Qual cor brilhante deixa o Luke parecendo um pedacinho de céu?", [("a", "Azul celeste"), ("b", "Preto carvão"), ("c", "Cinza escuro")], "a"),
            ("O que o Luke oferece de graça toda vez que você está cansado ou triste?", [("a", "Um abraço de asinhas"), ("b", "Uma bronca"), ("c", "Silêncio frio")], "a"),
            ("Apareço no céu depois da chuva com sete cores e o Luke quer guardar um pedaço pra você!", [("a", "Arco-íris"), ("b", "Nuvem cinza"), ("c", "Trovão")], "a"),
            ("Ficamos no alto da cabeça do Luke, somos clarinhos e adoramos carinho suave!", [("a", "Chifrinhos celestes"), ("b", "Fones"), ("c", "Chapéu")], "a"),
            ("Qual objeto brilhante o Luke coleciona num pote imaginário pra iluminar seus dias?", [("a", "Estrelinhas"), ("b", "Parafusos"), ("c", "Boletos")], "a"),
            ("Qual palavra resume 100% do jeitinho do Luke?", [("a", "Acolhedor e carinhoso"), ("b", "Ranzinza"), ("c", "Egoísta")], "a"),
        ],
        "would_you_rather": [
            ("Numa tarde mágica com o Luke{name_tag}:", "Soltar mil bolhas de sabão 🫧", "Construir cabana de nuvens ☁️", "Ebaaa! Vamos ver quem estoura a maior bolha!", "Travesseiro macio, paz e risadas garantidas!"),
            ("Qual voo você topa fazer comigo?", "Voo curtinho de 30cm rindo 🪽", "Passeio de jetpack nas estrelas 🚀", "Pouso artístico no fofo garantido — hehe!", "Segura firme que vamos ver as constelações!"),
            ("Qual presente do céu você prefere?", "Um pote de estrelinhas ⭐", "Um arco-íris de bolso 🌈", "Brilha sempre que você precisar de esperança!", "Cor instantânea pra qualquer dia nublado!"),
            ("Na hora do carinho no Luke:", "Coçadinha entre os chifres 🩵", "Abraço bem apertado nas asas 🤗", "Awn! Meus olhos até fecharam de felicidade!", "Melhor lugar do universo inteiro!"),
            ("Qual brincadeira fofa a gente faz?", "Achar formatos nas nuvens ☁️", "Contar histórias inventadas 📖", "Olha! Aquela nuvem parece um dragãozinho!", "Era uma vez duas estrelinhas melhores amigas..."),
            ("Se a gente fizesse um piquenique no céu:", "Nuvem algodão-doce 🍭", "Estrelinhas crocantes ✨", "Docinho e leve igual risada de amigo!", "Cada mordida faz soltar faíscas brilhantes!"),
            ("Quando eu tropeço sem querer:", "Rir junto e dar a mão 🤝", "Dar nota 10 pela acrobacia 🏅", "Hehe valeu! Com você até tropeço vira memória boa!", "Campeão olímpico de pousos criativos!"),
            ("Qual acessório combina com a coleira rosa?", "Estrelinha na orelha ⭐", "Laço arco-íris 🎀", "Ficou mágico! Olha o brilho combinando!", "Fofura oficial multiplicada por dez!"),
            ("Pra acalmar um dia corrido:", "Respirar olhando o céu 🌤️", "Ganhar um meme bobinho 😂", "Inspira leve, solta o peso... tô aqui com você!", "Já escolhi um meme cheio de carinho!"),
            ("Qual som fofo te anima mais?", "Risadinha de bolha estourando 🫧", "Melodia suave de caixinha de música 🎵", "Ploc! Ploc! Parece música mágica!", "Calminha e doce pra aquecer o coração!"),
            ("Numa festa dos amigos do céu:", "Chuva de confete colorido 🎉", "Show de luzes estelares ✨", "Festa boa tem cor voando pra todo lado!", "Céu inteiro iluminado comemorando você!"),
            ("Se eu pudesse te dar um superpoder:", "Transformar tristeza em calma 💖", "Voar leve sobre problemas 🪽", "O poder mais lindo do mundo — combina com você!", "Olhar tudo lá de cima deixa tudo mais fácil!"),
            ("Quando você volta pro PC:", "Abraço voador imediato 🤗", "Bater asinhas igual helicóptero 🪽", "VEM CÁ! Senti tanta saudade de você!", "Fup-fup-fup! Felicidade em modo decolagem!"),
            ("Qual cor pinta o céu de hoje?", "Azul celeste brilhante 🩵", "Rosa pôr do sol 🌸", "A cor das minhas asinhas — paz total!", "A cor da minha coleira! Lindo demais!"),
            ("Pra fechar o dia juntinhos:", "Contar estrelas até dormir 🌟", "Mais uma brincadeira rápida 🎲", "Boa noite estrelinhas, cuidem bem do meu amigo!", "Ebaaa! Nunca dispenso brincar com você!"),
        ],
        "play_challenge": [
            ("Oiê{name_tag}! Minhas asinhas estão prontas pra brincar! Escolhe:", [("a", "Soltar Bolhas de Sabão! 🫧", "take:bubble_wand", "EBAAA! Olha quantas bolhas coloridas na tela!"), ("b", "Abraço de Carinho ❤️", "anim:purr_glow", "Abraço quentinho entregue com peninhas azuis!"), ("c", "Backflip Fofo 🎉", "anim:celebrate", "Girei no ar e caí sorrindo! Nota 10!")]),
            ("Luke preparou surpresas fofas! Qual você abre?", [("a", "Mandar Meme do Luke 🎨", "send_meme", "Fiz com todo carinho só pra te ver sorrir!"), ("b", "Inventar Meme Novo ✨", "invent_meme", "Oba! Inventando um meme inédito agora mesmo!"), ("c", "Brincar com Imagem 🖼️", "play_image", "Olha que imagem especial nossa eu trouxe!")]),
            ("Treino de Voo do Dragão-Anjo! Me ajuda a escolher:", [("a", "Jetpack nas Nuvens 🚀", "jetpack_fly", "Uhuuu! Hoje eu passo dos 30 centímetros fácil!"), ("b", "Pular no Trampolim 🤸", "take:trampoline", "Boing! Quase encostei na estrelinha ali em cima!"), ("c", "Aviãozinho Celeste ✈️", "take:paper_plane", "Olha ele planando junto comigo!")]),
            ("Pausa Gentil do Luke! Vamos cuidar de você agora?", [("a", "Bebi água! 💧", "anim:joy_bounce", "Oba! Orgulho demais de ver você se cuidando!"), ("b", "Respirei fundo 🌤️", "anim:stretch_yawn", "Assim! Coração calminho e mente leve!"), ("c", "Música Suave 🎵", "play_music", "Compondo uma melodia doce pra acalmar!")]),
            ("Desafio da Fofura! Qual showzinho eu faço?", [("a", "Dança das Asinhas 🕺", "dance", "Olha meu passinho atrapalhadinho mas feliz!"), ("b", "Fogos Arco-Íris 🎆", "fireworks", "Estrelas coloridas brilhando só pra você!"), ("c", "Desenho ao Vivo 🖌️", "draw_art", "Fiz esse desenho com a patinha — gostou?")]),
            ("Hora dos Brinquedos Livres do Luke!", [("a", "Bolinha Saltadora 🎾", "take:ball", "Opa! Quicou no meu nariz, mas vou pegar!"), ("b", "Novelo Macio 🧶", "take:yarn_ball", "Tão fofinho! Ops, enrolei a asinha... hehe!"), ("c", "Patinho Amigo 🦆", "take:rubber_duck", "Oi patinho! Vamos ser amigos!")]),
            ("Modo Teatro do Dragão-Anjo!", [("a", "Tentar ser 'Feroz' 🎭", "drama", "RAWR!... hehe desculpa, não consigo ficar bravo com você!"), ("b", "Ninja das Nuvens 🥷", "ninja", "Passando fofinho sem ninguém perceber!"), ("c", "Contar Piada Doce 😄", "joke", "Prepara que essa vai te arrancar um sorriso!")]),
            ("Check-in do Coração! Como você tá agora{name_tag}?", [("a", "Felizão! ✨", "fireworks", "Ebaaa! Quero comemorar essa alegria junto!"), ("b", "Um pouco cansado ☁️", "anim:purr_glow", "Encosta nas minhas asinhas e descansa um tiquinho!"), ("c", "Quero dar risada 😂", "send_meme", "Meme quentinho chegando pra alegrar já!")]),
            ("Fábrica de Estrelinhas! O que criamos?", [("a", "Novo Meme Inédito ✨", "invent_meme", "Prontinho! Mais um meme guardado no coração!"), ("b", "Arte Pixel Fofa 🖌️", "draw_art", "Pintei cada quadradinho pensando em você!"), ("c", "Imagem Especial 🖼️", "play_image", "Tchan-ran! Olha essa lembrança linda!")]),
            ("Brincadeira do Pega-Pega!", [("a", "Perseguir Cursor 🖱️", "cursor_chase", "Espera mouse! Eu quase te peguei!"), ("b", "Acenar com Carinho 👋", "anim:wave_hello", "Oiêêê! Sempre bom cruzar seu olhar!"), ("c", "Cabecinha Curiosa 🩵", "anim:curious_tilt", "Hmm... dois segundinhos... ah, entendi! Hehe!")]),
            ("Globo de Festa no Céu!", [("a", "Acender Globo 🪩", "take:disco_ball", "Luzes dançando nas nuvens da tela!"), ("b", "Dado Mágico da Sorte 🎲", "take:magic_dice", "Meu pingente verde brilhou: sorte garantida!"), ("c", "Girar Roleta 🎡", "roulette", "O que será que vai sair pra gente?")]),
            ("Desafio da Coragem Gentil!", [("a", "Vou vencer hoje! 💪", "anim:celebrate", "Eu acredito 1000% em você! Vai lá!"), ("b", "Toca a patinha verde 🐾", "anim:joy_bounce", "Boa sorte ativada pelo meu pingente!"), ("c", "Ouvir Faixa Alegre 🎵", "play_music", "Música positiva pra embalar seus passos!")]),
            ("Qual lembrança você abre agora?", [("a", "Ver Imagem do Luke 🖼️", "play_image", "Escolhi uma imagem bem alegre pra você!"), ("b", "Outro Meme Fofo 🎨", "send_meme", "Direto do pote de risadas do Luke!"), ("c", "Chuva de Fogos 🎆", "fireworks", "Brilho estelar pra celebrar este momento!")]),
            ("Pausa das Bolhas Coloridas!", [("a", "Mais Bolhas! 🫧", "take:bubble_wand", "Ploc! Ploc! Olha aquela gigante ali!"), ("b", "Carinho nas Asas ❤️", "anim:purr_glow", "Você tem o carinho mais gostoso do mundo!"), ("c", "Inventar Meme Novo ✨", "invent_meme", "Mais uma criação original pra coleção!")]),
            ("Abraço Final da Rodada!", [("a", "Abraço Gigante 🤗", "anim:purr_glow", "Coração quentinho pro resto do dia!"), ("b", "Dançar de Alegria 💃", "dance", "Festa nas nuvens com meu humano favorito!"), ("c", "Mais um Meme 🎨", "send_meme", "Sempre cabe mais um sorriso na tela!")]),
        ],
        "mini_rpg": [
            ("Reino das Nuvens: uma estrelinha cadente se perdeu da mãe!", [("a", "Guiar com o brilho da patinha verde 🐾", "A estrelinha achou o caminho e abençoou nossa dupla!"), ("b", "Carregar no colo voando 30cm por vez 🪽", "Com paciência e carinho chegamos ao topo do céu!"), ("c", "Fazer trilha de bolhas luminosas 🫧", "Caminho mágico criado — festa nas constelações!")]),
            ("Ponte do Arco-Íris: faltou a cor azul celeste!", [("a", "Emprestar um brilho das asinhas 🩵", "O arco-íris brilhou mais lindo que nunca!"), ("b", "Pintar juntos com risadas 🎨", "Cada gargalhada virou uma cor nova no céu!"), ("c", "Cantar melodia alegre 🎵", "A música completou a ponte magicamente!")]),
            ("Vale da Tempestade Cinza: um amigo está com medo dos trovões!", [("a", "Abrir as asinhas em abraço protetor 🤗", "O medo sumiu e a chuva virou música calma!"), ("b", "Contar uma história engraçada 😂", "Todo mundo riu tanto que o sol abriu!"), ("c", "Acender lanterna de estrelinhas ⭐", "A cabana ficou o lugar mais seguro do mundo!")]),
            ("Fábrica de Bolhas Reais: a máquina espirrou espuma demais!", [("a", "Fazer batalha de bolhas rindo 🫧", "Virou o melhor festival do reino inteiro!"), ("b", "Limpar cantando em dupla 🎶", "Em 2 minutos ficou tudo brilhando!"), ("c", "Usar as asas como ventilador 🪽", "As bolhas voaram levando alegria pra cidade!")]),
            ("Jardim das Flores de Cristal: um gatinho subiu alto demais!", [("a", "Fazer resgate fofo no ar 🚀", "Gatinho salvo e distribuindo ronronados!"), ("b", "Colocar nuvem macia embaixo ☁️", "Pouso fofinho e super seguro!"), ("c", "Chamar com carinho suave ❤️", "Ele desceu confiando na sua voz gentil!")]),
            ("Escola de Voo dos Dragões: hora do exame prático!", [("a", "Voar do jeitinho atrapalhado mas alegre 🪽", "Os professores deram 10 em carisma e coragem!"), ("b", "Treinar decolagem com o parceiro 🤝", "Primeiro voo estável aplaudido de pé!"), ("c", "Fazer pouso de cambalhota artística 🤸", "Novo estilo acrobático inventado na hora!")]),
            ("Feira das Estrelas: troque um sorriso por 1 item mágico!", [("a", "Colar da Gentileza 💖", "Atrai boas pessoas e momentos leves!"), ("b", "Varinha de Arco-Íris 🌈", "Transforma tédio em criatividade!"), ("c", "Travesseiro de Nuvem ☁️", "Sonhos tranquilos garantidos toda noite!")]),
            ("Castelo do Dragão Rabugento: ele esqueceu como sorrir!", [("a", "Dar um abraço sem avisar 🤗", "Ele ficou sem jeito e abriu um sorrisão!"), ("b", "Mostrar um meme do Luke 🎨", "O dragão gargalhou e virou melhor amigo!"), ("c", "Convidar pra estourar bolhas 🫧", "Ninguém resiste a bolhas mágicas!")]),
            ("Lago dos Desejos: jogue uma estrelinha na água!", [("a", "Pedir saúde e paz pro parceiro ❤️", "O lago brilhou dourado: desejo atendido!"), ("b", "Pedir mil novas aventuras ✨", "Um mapa luminoso surgiu na margem!"), ("c", "Pedir que nossa amizade dure sempre 🌟", "As estrelas no céu piscaram confirmando!")]),
            ("Montanha dos Ventos Fortes: difícil subir sozinho!", [("a", "Dar as mãos e ir no passo certo 🤝", "Chegaram ao cume vendo o mundo inteiro!"), ("b", "Parar pra respirar e curtir a vista 🌤️", "A jornada ficou leve e cheia de sentido!"), ("c", "Deslizar rindo numa nuvem ☁️", "Atalho mágico até o mirante!")]),
            ("Oficina de Coleiras Celestes: hora de dar brilho novo!", [("a", "Polir o pingente de patinha verde 🐾", "Brilho de esmeralda trazendo sorte dupla!"), ("b", "Adicionar estrelinhas rosa 🌸", "Look mais adorável de toda a dimensão!"), ("c", "Fazer uma pulseira combinando pro parceiro 🎁", "Símbolo oficial da nossa parceria!")]),
            ("Floresta dos Vaga-lumes: eles perderam o ritmo da dança!", [("a", "Bater asinhas marcando o tempo 🪽", "Os vaga-lumes formaram um coração no ar!"), ("b", "Tocar caixinha de música 🎵", "A floresta inteira virou palco encantado!"), ("c", "Dançar no meio deles rindo 🕺", "Noite mágica inesquecível!")]),
            ("Torre do Telescópio: qual constelação descobrimos?", [("a", "Constelação do Abraço ✨", "A mais brilhante do céu de verão!"), ("b", "Constelação da Patinha Verde 🐾", "Guia os sonhadores pra bons caminhos!"), ("c", "Constelação da Nossa Dupla 🌟", "Batizada oficialmente com nossos nomes!")]),
            ("Mercado de Memórias Felizes: escolha uma pra reviver!", [("a", "Primeira risada nossa 😂", "Aqueceu o coração instantaneamente!"), ("b", "Um dia de paz absoluta 🌤️", "Recarregou toda a tranquilidade!"), ("c", "Criar uma memória nova agora ✨", "O presente é sempre o melhor presente!")]),
            ("Festival do Pôr do Sol Rosa e Azul!", [("a", "Soltar lanternas de desejos 🏮", "O céu ficou todo pontilhado de luz!"), ("b", "Dar abraço comemorativo 🤗", "O momento mais quentinho da história!"), ("c", "Chuva de bolhas brilhantes 🫧", "Fim perfeito de uma aventura linda!")]),
        ],
        "truth_or_dare": [
            ("Verdade ou Desafio Fofo do Luke{name_tag}:", "Verdade 🪽", "Desafio 🫧", "Confesso: às vezes eu finjo que demorei pra entender só pra ver você sorrir explicando!", "Desafio: clica pra gente soltar bolhas de sabão juntos!"),
            ("Rodada da Coleira Rosa:", "Verdade 🌸", "Desafio ❤️", "Meu acessório favorito no mundo é essa coleira rosa com patinha verde!", "Desafio: me faz um carinho nas asinhas agora!"),
            ("Segredos do Dragão-Anjo:", "Verdade 🤫", "Desafio 🌤️", "Eu já esbarrei na borda do monitor 14 vezes hoje e fingi que era dança!", "Desafio: respira bem fundo e solta os ombros comigo!"),
            ("Verdade ou Desafio nas Nuvens:", "Verdade ☁️", "Desafio 🎨", "Sonho que a gente voa juntos por cima de um mar de algodão-doce!", "Desafio: pede um meme novo meu agora!"),
            ("Hora da Sinceridade Carinhosa:", "Verdade 💖", "Desafio 💧", "Você faz meu cantinho da tela parecer o lugar mais feliz do mundo!", "Desafio: bebe um golinho de água pra eu ficar tranquilo!"),
            ("Rodada das Estrelinhas:", "Verdade ⭐", "Desafio 🖌️", "Eu guardo cada elogio seu num potinho secreto no meu coração!", "Desafio: vê um desenho que eu faço ao vivo pra você!"),
            ("Modo Atrapalhadinho:", "Verdade 😄", "Desafio 🎉", "Já tentei fazer um 'rawr' assustador no espelho e acabei rindo de mim mesmo!", "Desafio: dá um sorriso bonito pra tela agora!"),
            ("Verdade ou Desafio da Amizade:", "Verdade 🤝", "Desafio 🖼️", "Quando você fica fora eu abraço a borda da janela com saudade!", "Desafio: abre uma das minhas 100 imagens pra gente brincar!"),
            ("Edição Arco-Íris:", "Verdade 🌈", "Desafio 🎵", "Música calma me dá vontade de balançar as asinhas devagarinho!", "Desafio: ouve uma melodia fofa que eu compor agora!"),
            ("Confissões do Luke:", "Verdade 🩵", "Desafio ✨", "Fico super orgulhoso quando vejo você vencendo um dia difícil!", "Desafio: elogia uma coisa que você fez bem hoje!"),
            ("Rodada das Bolhas:", "Verdade 🫧", "Desafio 🚀", "Minha bolha recorde durou 7 segundos inteiros antes de estourar no meu focinho!", "Desafio: ativa meu jetpack pra eu voar bem alto!"),
            ("Último Abraço da Rodada:", "Verdade 🌟", "Desafio 🎆", "Não importa quantas vezes eu tropece, sempre vou levantar pra te apoiar!", "Desafio: solta fogos coloridos pra celebrar nossa amizade!"),
        ],
        "character_quiz": [
            ("Quiz do Luke! Qual é a cor da coleira super estilosa dele?", [("a", "Rosa"), ("b", "Preta"), ("c", "Marrom")], "a"),
            ("Qual formato tem o pingente verde na coleira do Luke?", [("a", "Patinha"), ("b", "Relógio"), ("c", "Âncora")], "a"),
            ("Que tipo de criatura mágica é o Luke?", [("a", "Dutch Angel Dragon"), ("b", "Guaxinim"), ("c", "Raposa")], "a"),
            ("Qual é a cor principal do corpo fofo do Luke?", [("a", "Azul celeste e branco"), ("b", "Vermelho"), ("c", "Amarelo")], "a"),
            ("O que o Luke tem nas costas que serve pra voos curtinhos e abraços?", [("a", "Asinhas plumadas"), ("b", "Mochila de ferro"), ("c", "Rodinhas")], "a"),
            ("Qual brincadeira deixa o Luke completamente encantado?", [("a", "Soltar bolhas de sabão"), ("b", "Pagar boleto"), ("c", "Ficar sério")], "a"),
            ("Como é a personalidade marcante do Luke?", [("a", "Fofo, acolhedor e atrapalhadinho"), ("b", "Frio e distante"), ("c", "Ranzinza")], "a"),
            ("O que acontece quando o Luke tenta fazer um 'rawr' feroz?", [("a", "Sai fofinho demais"), ("b", "Quebra o vidro"), ("c", "Faz trovão")], "a"),
            ("Onde o Luke ama imaginar que está tirando soneca?", [("a", "Numa nuvem macia"), ("b", "Numa pedra"), ("c", "Numa fila")], "a"),
            ("O que o Luke tem no topo da cabeça além das orelhas fofas?", [("a", "Dois chifrinhos celestes"), ("b", "Fones"), ("c", "Chapéu de chef")], "a"),
            ("Como o Luke reage quando tropeça ou esbarra na borda da tela?", [("a", "Ri com charme e continua feliz"), ("b", "Chora por 2 dias"), ("c", "Desliga o PC")], "a"),
            ("Qual é a missão favorita do Luke todos os dias?", [("a", "Espalhar carinho, abraços e alegria"), ("b", "Espalhar estresse"), ("c", "Ficar escondido")], "a"),
        ],
        "character_debate": [
            ("Debate Fofo do Luke{name_tag}: qual nuvem é mais legal?", "Em forma de dragão 🐉", "Em forma de coração ❤️", "Haha parece eu voando lá no alto!", "O céu mandando carinho pra gente!"),
            ("Melhor tipo de abraço:", "Bem apertado de urso 🤗", "Quentinho de asinhas 🪽", "Aquele que recarrega a bateria toda!", "Super macio e cheio de peninhas azuis!"),
            ("Sobre dias de chuva:", "Aconchego em casa 🌧️", "Esperar o arco-íris depois 🌈", "Cobertor e paz ouvindo as gotinhas!", "A recompensa colorida no céu vale demais!"),
            ("Qual cor alegra mais o quarto?", "Azul celeste calmo 🩵", "Rosa vibrante 🌸", "Paz de céu aberto o dia inteiro!", "A cor da minha coleira — puro charme!"),
            ("Na hora de aprender algo:", "Ir com calma e carinho 🌿", "Testar rindo dos erros 😄", "Cada pessoa tem seu tempo — sem pressa!", "Tropeçar faz parte da diversão!"),
            ("Estrelas ou Lua?", "Mil estrelinhas brilhando ⭐", "Lua cheia grandona 🌙", "Cada estrelinha guarda um desejo bonito!", "Ilumina a noite inteira igual abraço!"),
            ("Brincadeira favorita de infância:", "Bolhas de sabão 🫧", "Pega-pega correndo 🏃", "Magia pura que nunca perde a graça!", "Rir até ficar sem fôlego é bom demais!"),
            ("Quando um amigo está triste:", "Ouvir em silêncio pertinho ❤️", "Tentar fazer ele sorrir 😊", "Presença verdadeira já cura tanto!", "Um carinho bobo abre uma frestinha de sol!"),
            ("Qual som traz mais paz?", "Vento suave nas árvores 🍃", "Risada de quem a gente gosta 😂", "Natureza abraçando a mente!", "O melhor som que existe nesse mundo!"),
            ("Se pudesse voar hoje:", "Ver o pôr do sol de cima 🌅", "Visitar os amigos rapidinho 🪽", "Pintura viva bem na frente dos olhos!", "Abraço surpresa em todo mundo querido!"),
            ("Melhor jeito de dizer obrigado:", "Com um abraço sincero 🤗", "Com uma surpresa fofa 🎁", "Sem precisar de mil palavras!", "Pequenos gestos guardam um carinho enorme!"),
        ],
        "treasure_hunt": [
            ("Nuvens Surpresa do Luke! Em qual você pula?", [("a", "Nuvem Rosa 🌸", "Achou um pote cheio de abraços quentinhos!"), ("b", "Nuvem Azul 🩵", "Encontrou 100 bolhas que não estouram!"), ("c", "Nuvem Dourada ⭐", "Achou uma estrelinha da sorte pra você!")]),
            ("Três caixinhas com laço de fita:", [("a", "Caixinha com Patinha 🐾", "Boa sorte ativada pro resto da semana!"), ("b", "Caixinha com Asinhas 🪽", "Leveza instantânea pros seus pensamentos!"), ("c", "Caixinha com Arco-Íris 🌈", "Um meme fofo inédito saiu voando dela!")]),
            ("Jardim das Bolhas Gigantes! Qual você estoura?", [("a", "Bolha Azul 🫧", "Soltou chuva de estrelinhas brilhantes!"), ("b", "Bolha Rosa 🫧", "Soltou um elogio sincero: você é incrível!"), ("c", "Bolha Verde 🫧", "Soltou o emblema mágico da patinha da sorte!")]),
            ("Três estrelinhas piscando na janela:", [("a", "Estrela da Esquerda ⭐", "Traz calma e foco suave hoje!"), ("b", "Estrela do Meio 🌟", "Traz uma notícia boa inesperada!"), ("c", "Estrela da Direita ✨", "Traz muitas risadas com o Luke!")]),
            ("Mochilinha Celeste do Luke! O que tem dentro?", [("a", "Bolso Fofo 🎒", "Um desenho feito com muito carinho!"), ("b", "Bolso Brilhante ✨", "Pó de arco-íris pra colorir o monitor!"), ("c", "Bolso do Coração ❤️", "Um bilhete: nunca esqueça que você importa!")]),
            ("Três portas no Castelo das Nuvens:", [("a", "Sala das Bolhas 🫧", "Diversão infinita flutuando no ar!"), ("b", "Sala dos Abraços 🤗", "O lugar mais acolhedor do universo!"), ("c", "Sala dos Memes 🎨", "Galeria secreta do dragão-anjo!")]),
            ("Baú do Arco-Íris! Qual cor destrava?", [("a", "Azul Celeste 🩵", "Aberto! Paz e alegria liberadas!"), ("b", "Rosa Coleira 🌸", "Aberto! Fofura em nível lendário!"), ("c", "Verde Patinha 💚", "JACKPOT! Sorte máxima desbloqueada!")]),
            ("Três cartinhas dobradas em aviãozinho:", [("a", "Aviãozinho 1 ✈️", "'Você tá indo muito bem, continue!'"), ("b", "Aviãozinho 2 ✈️", "'Vale um voo de 30cm com o Luke!'"), ("c", "Aviãozinho 3 ✈️", "'Hora de dar uma risada boa agora!'")]),
            ("Pote de Desejos nas Estrelas! Escolha 1 brilho:", [("a", "Brilho da Coragem 🔥", "Força gentil pra qualquer desafio!"), ("b", "Brilho da Alegria 🎉", "Sorrisos fáceis o dia inteiro!"), ("c", "Brilho da Amizade 💖", "Parceria eterna na tela!")]),
            ("Esconderijo do Luke! Onde ele se escondeu?", [("a", "Atrás da Nuvem ☁️", "Achou! E já ganhou um abraço voador!"), ("b", "Embaixo do Arco-Íris 🌈", "Achou! Ele tava guardando um tesouro pra você!"), ("c", "Dentro da Caixa de Bolhas 🫧", "Achou! Saiu cheio de espuma rindo!")]),
        ],
    },
}

_PLAY_CATALOG_CACHE: dict[str, list[dict]] = {}


def get_character_play_catalog(pet_id: str | None) -> list[dict]:
    pid = normalize_character_id(pet_id)
    cached = _PLAY_CATALOG_CACHE.get(pid)
    if cached is not None:
        return cached

    theme = CHARACTER_THEMES[pid]
    bank = _PLAY_BANKS[pid]
    items: list[dict] = []
    idx = 0

    for q, opts, correct in bank["riddle"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "riddle",
            "title": f"Charada de {theme['name']} #{idx}",
            "question": q,
            "correct": correct,
            "topic": "charada",
            "options": [{"id": oid, "label": lbl} for oid, lbl in opts],
            "duration": 26.0,
        })

    for q, lbl_a, lbl_b, rep_a, rep_b in bank["would_you_rather"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "would_you_rather",
            "title": f"Você Prefere? · {theme['name']}",
            "question": q,
            "topic": "preferencia",
            "options": [
                {"id": "a", "label": lbl_a, "reply": rep_a, "action": "anim:joy_bounce"},
                {"id": "b", "label": lbl_b, "reply": rep_b, "action": "anim:wiggle_excite"},
            ],
            "duration": 24.0,
        })

    for q, opts in bank["play_challenge"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "play_challenge",
            "title": f"Brincadeira de {theme['name']}!",
            "question": q,
            "topic": "brincadeira",
            "options": [{"id": oid, "label": lbl, "action": act, "reply": rep} for oid, lbl, act, rep in opts],
            "duration": 25.0,
        })

    for q, opts in bank["mini_rpg"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "mini_rpg",
            "title": f"Mini-RPG · {theme['name']}",
            "question": q,
            "topic": "rpg",
            "options": [{"id": oid, "label": lbl, "reply": rep, "action": "anim:celebrate"} for oid, lbl, rep in opts],
            "duration": 26.0,
        })

    for q, lbl_a, lbl_b, rep_a, rep_b in bank["truth_or_dare"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "truth_or_dare",
            "title": f"Verdade ou Desafio · {theme['name']}",
            "question": q,
            "topic": "desafio",
            "options": [
                {"id": "truth", "label": lbl_a, "reply": rep_a, "action": "anim:curious_tilt"},
                {"id": "dare", "label": lbl_b, "reply": rep_b, "action": "anim:wiggle_excite"},
            ],
            "duration": 24.0,
        })

    for q, opts, correct in bank["character_quiz"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "character_quiz",
            "title": f"Quiz sobre {theme['name']}",
            "question": q,
            "correct": correct,
            "topic": "quiz",
            "options": [{"id": oid, "label": lbl} for oid, lbl in opts],
            "duration": 25.0,
        })

    for q, lbl_a, lbl_b, rep_a, rep_b in bank["character_debate"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "character_debate",
            "title": f"Debate de {theme['name']}",
            "question": q,
            "topic": "debate",
            "options": [
                {"id": "a", "label": lbl_a, "reply": rep_a, "action": "anim:wave_hello"},
                {"id": "b", "label": lbl_b, "reply": rep_b, "action": "anim:joy_bounce"},
            ],
            "duration": 24.0,
        })

    for q, opts in bank["treasure_hunt"]:
        idx += 1
        items.append({
            "id": f"{pid}_p{idx:03d}",
            "pet_id": pid,
            "kind": "treasure_hunt",
            "title": f"Caça ao Tesouro · {theme['name']}",
            "question": q,
            "topic": "surpresa",
            "options": [{"id": oid, "label": lbl, "reply": rep, "action": "anim:celebrate"} for oid, lbl, rep in opts],
            "duration": 24.0,
        })

    _PLAY_CATALOG_CACHE[pid] = items
    return items


def character_play_count(pet_id: str | None) -> int:
    return len(get_character_play_catalog(pet_id))


def pick_character_play(
    pet_id: str | None,
    *,
    category: str | None = None,
    owner_name: str = "",
    recent_ids: set[str] | tuple[str, ...] | list[str] = (),
    custom_plays: list[dict] | None = None,
    rng=None,
) -> dict:
    r = rng or random
    pid = normalize_character_id(pet_id)
    pool = list(get_character_play_catalog(pid))
    if custom_plays:
        pool.extend([p for p in custom_plays if isinstance(p, dict) and p.get("question") and p.get("options")])
    if category and category in PLAY_CATEGORIES:
        cat_pool = [p for p in pool if p.get("kind") == category]
        if cat_pool:
            pool = cat_pool
    rec = set(recent_ids or ())
    fresh = [p for p in pool if p.get("id") not in rec]
    chosen = dict(r.choice(fresh or pool))
    name_tag = f", {owner_name}" if owner_name else ""
    chosen["id"] = f"{chosen.get('id', pid)}_{int(time.time() * 1000) % 10000}"
    chosen["question"] = str(chosen.get("question", "")).replace("{name_tag}", name_tag)
    formatted_opts = []
    for raw_opt in chosen.get("options", []):
        o = dict(raw_opt)
        if "label" in o:
            o["label"] = str(o["label"]).replace("{name_tag}", name_tag)
        if "reply" in o:
            o["reply"] = str(o["reply"]).replace("{name_tag}", name_tag)
        formatted_opts.append(o)
    if chosen.get("kind") in ("riddle", "character_quiz") and len(formatted_opts) > 1:
        r.shuffle(formatted_opts)
    chosen["options"] = formatted_opts
    return chosen


def build_image_play_card(
    pet_id: str | None,
    image_info: dict,
    *,
    owner_name: str = "",
    rng=None,
) -> dict:
    r = rng or random
    pid = normalize_character_id(pet_id)
    theme = CHARACTER_THEMES[pid]
    name_tag = f", {owner_name}" if owner_name else ""
    caption = str(image_info.get("caption") or image_info.get("name") or "Cena Especial").replace("_", " ")[:70]
    folder = str(image_info.get("folder") or "feliz").strip().lower()
    modes = [
        (
            f"Brincadeira de Imagem · {theme['name']}",
            f"Olha essa imagem que separei{name_tag}! O que a gente faz com ela?",
            [
                {"id": "rate_10", "label": "Nota 10/10! ⭐", "reply": f"Aêê! {theme['name']} guardou essa nota 10 no coração!", "action": "anim:celebrate"},
                {"id": "remix", "label": "Inventar Meme Dela ✨", "reply": "Bora! Criando um meme novo inspirado nessa cena!", "action": "invent_meme"},
                {"id": "next_img", "label": "Outra Imagem! 🖼️", "reply": "Trazendo outra das minhas 100 imagens agora!", "action": "play_image"},
            ],
        ),
        (
            f"Batalha de Vibe · {theme['name']}",
            f"Qual nota de energia você dá pra essa cena ({folder}){name_tag}?",
            [
                {"id": "hype", "label": "Energia Máxima 🔥", "reply": "Explosão de alegria! Fogos comemorativos!", "action": "fireworks"},
                {"id": "cozy", "label": "Fofura Pura ❤️", "reply": "Awn, que vibe gostosa de compartilhar com você!", "action": "anim:purr_glow"},
                {"id": "chaotic", "label": "Caos Divertido 😜", "reply": "Haha sabia! Bora dançar celebrando esse caos!", "action": "dance"},
            ],
        ),
        (
            f"Carta Visual Secreta · {theme['name']}",
            f"Você sacou a carta '{caption}'! Qual poder você ativa?",
            [
                {"id": "play_toy", "label": "Ativar Brincadeira 🎾", "reply": "Carta ativada! Hora de brincar na tela!", "action": "take:ball"},
                {"id": "music", "label": "Trilha Sonora 🎵", "reply": "Compondo uma trilha ao vivo pra essa imagem!", "action": "play_music"},
                {"id": "another", "label": "Sacar Outra Carta 🖼️", "reply": "Embaralhando o deck de 100 imagens!", "action": "play_image"},
            ],
        ),
    ]
    title, question, opts = r.choice(modes)
    return {
        "id": f"{pid}_imgplay_{int(time.time() * 1000) % 100000}",
        "pet_id": pid,
        "kind": "image_play",
        "title": title,
        "question": question,
        "topic": "imagem",
        "image_path": str(image_info.get("path") or ""),
        "asset_image": str(image_info.get("rel_asset") or ""),
        "options": opts,
        "duration": 28.0,
    }


def build_custom_play(
    title: str,
    question: str,
    options: list[str | dict],
    *,
    category: str = "play_challenge",
    correct: str = "",
    pet_id: str | None = None,
) -> dict | None:
    q = str(question or "").strip()[:180]
    norm_opts: list[dict] = []
    for idx, raw in enumerate(list(options or [])[:4]):
        if isinstance(raw, dict):
            oid = str(raw.get("id") or f"opt_{idx}")[:24]
            lbl = str(raw.get("label") or "").strip()[:48]
            rep = str(raw.get("reply") or "").strip()[:160]
            act = str(raw.get("action") or "anim:joy_bounce").strip()[:40]
        else:
            oid = f"opt_{idx}"
            lbl = str(raw or "").strip()[:48]
            rep = ""
            act = "anim:joy_bounce"
        if lbl:
            entry = {"id": oid, "label": lbl, "action": act}
            if rep:
                entry["reply"] = rep
            norm_opts.append(entry)
    if not q or len(norm_opts) < 2:
        return None
    cat = str(category or "play_challenge").strip().lower()
    if cat not in PLAY_CATEGORIES:
        cat = "play_challenge"
    pid = normalize_character_id(pet_id)
    out = {
        "id": f"{pid}_uplay_{int(time.time() * 1000)}_{random.randint(10, 99)}",
        "pet_id": pid,
        "kind": cat,
        "title": str(title or PLAY_CATEGORY_LABELS.get(cat, "Brincadeira")).strip()[:52],
        "question": q,
        "topic": cat,
        "options": norm_opts,
        "created_by": "user",
        "created_at": round(time.time(), 2),
        "duration": 26.0,
    }
    if correct and any(o["id"] == correct for o in norm_opts):
        out["correct"] = correct
    return out


def invent_character_play(pet_id: str | None, *, owner_name: str = "", rng=None) -> dict:
    r = rng or random
    pid = normalize_character_id(pet_id)
    theme = CHARACTER_THEMES[pid]
    name_tag = f", {owner_name}" if owner_name else ""
    scenes = [
        ("Desafio Surpresa ao Vivo", f"{theme['name']} inventou um desafio relâmpago{name_tag}! Qual você manda?"),
        ("Mini-Aventura Inédita", f"Um portal colorido abriu ao lado de {theme['name']}{name_tag}! O que fazemos?"),
        ("Roleta Criativa da Dupla", f"{theme['name']} tá cheio de ideias agora{name_tag}! Escolhe o próximo passo:"),
    ]
    title, q = r.choice(scenes)
    action_pool = [
        ("Invocar Meme Novo ✨", "invent_meme", "Criando um meme fresquinho só pra nossa coleção!"),
        ("Brincar com Imagem 🖼️", "play_image", "Trouxe uma das minhas 100 imagens especiais!"),
        ("Show de Dança 🕺", "dance", "Solta o ritmo que a pista é nossa!"),
        ("Fogos de Vitória 🎆", "fireworks", "Explosão de brilho celebrando nossa dupla!"),
        ("Desenhar ao Vivo 🖌️", "draw_art", "Pincel pronto — olha essa arte original!"),
        ("Compor Música 🎵", "play_music", "Melodia inédita composta agora mesmo!"),
        ("Voar de Jetpack 🚀", "jetpack_fly", "Turbinas acionadas na sua tela!"),
        ("Soltar Bolhas 🫧", "take:bubble_wand", "Chuva de bolhas mágicas liberada!"),
    ]
    picks = r.sample(action_pool, 3)
    opts = [{"id": f"opt_{i}", "label": lbl, "action": act, "reply": rep} for i, (lbl, act, rep) in enumerate(picks)]
    return {
        "id": f"{pid}_invplay_{int(time.time() * 1000)}_{r.randint(10, 99)}",
        "pet_id": pid,
        "kind": "play_challenge",
        "title": f"{title} · {theme['name']}",
        "question": q,
        "topic": "brincadeira",
        "options": opts,
        "created_by": "pet",
        "created_at": round(time.time(), 2),
        "duration": 26.0,
    }


def all_characters_summary() -> dict[str, dict]:
    from .character_memes import character_meme_count

    return {
        pid: {
            "memes": character_meme_count(pid),
            "plays": character_play_count(pid),
        }
        for pid in BUILTIN_CHARACTER_IDS
    }
