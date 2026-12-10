# Changelog — PawMind

Todas as mudanças notáveis do **PawMind** são documentadas neste arquivo.

## [1.1.0] — 2026-12-10

### Adicionado
- **Mascotes Furry de Corpo Inteiro (PC + Android):** Todos os 5 personagens autorais (**Palacio Corleone**, **Lupy**, **Dokkie**, **Delphy** e **Luke**) foram atualizados de bustos para **ilustrações furry cel-shaded de corpo inteiro** (`1024×1024` RGBA transparente) divididas em **rigs articulados de 6 partes** (`head`, `torso`, `larm`, `rarm`, `lleg`, `rleg` — e **8 partes** para o Luke com asas articuladas `lwing` e `rwing`), além de fallback vetorial de corpo inteiro para pets customizados.
- **Animação Articulada de Corpo Inteiro em Tempo Real:** Cinemática procedural (`compute_fullbody_pose`) para caminhada com passadas alternadas e balanço natural de braços/cabeça, **cauda animada exclusiva por espécie** (guaxinim listrada, lobo neon, husky, raposa chef e dragão), batida de asas do Luke, aceno com a pata levantada (`wave_hello`), comemoração, dança, voo com Jetpack, pose sentada relaxada e pose dormindo encolhida — idêntica no PC (`furry_face.py`) e no Android (`PetView.java`).
- **Pausa Automática Quando Aguarda Resposta do Usuário:** O mascote agora **para de andar, cancela voos e senta-se atentamente** (`waiting_user`) sempre que abre um cartão interativo/enquete, lembrete, card de meme, balão com pergunta, escuta ativa do microfone ou aba de Chat/Lembretes; cartões pausam o temporizador automaticamente enquanto o mouse estiver sobre eles.

### Melhorado
- **Cadência Natural de Caminhada e Fala ("Melhor Momento"):**
  - Eliminada a inquietação constante: intervalos de descanso realistas entre caminhadas (`12–26s` em `ativo`, `24–52s` em `calmo`, ampliados em `1,75×` quando você está digitando ou focado), sem resetar o temporizador de caminhada a cada mudança de humor.
  - Novo **Governador Global de Fala Espontânea** (`_can_speak_ambient`): bloqueia comentários espontâneos durante digitação, foco, espera de resposta ou cooldown global (`180s` no modo `equilibrado`, `320s` no `calmo`), removendo o disparo duplicado de expressão livre em `think()` e mantendo respostas diretas (Chat, Microfone, Lembretes e cliques) 100% instantâneas.
- **Acabamento Fino do Rig Facial:** Polimento final nos cantos da máscara de boca de Lupy e Delphy em zoom aproximado.

## [1.0.3] — 2026-12-10

### Corrigido
- **Nariz & Boca do Dokkie (e todos os 5 mascotes) com Contorno Anatômico em U (PC + Android):** Atualizada a borda superior da máscara de boca em `desktop/pawmind/body/furry_face.py` e `android/app/src/main/java/com/manciastudios/pawmind/PetView.java` para contornar **por baixo** da ponta inferior do nariz no centro (`mask_mid_y`) enquanto sobe nas laterais para apagar 100% dos cantos do sorriso original — preservando o nariz inteiro do Dokkie (e também de Palacio, Lupy e Delphy) sem nenhum corte, centralizando perfeitamente o filtro nasal e a boca em todas as expressões.

## [1.0.2] — 2026-12-10

### Corrigido
- **Focinho / Nariz do Luke 100% Preservado (PC + Android):** Ajustada a máscara de boca do Luke em `desktop/pawmind/body/furry_face.py` e `android/app/src/main/java/com/manciastudios/pawmind/PetView.java` para cobrir exclusivamente a cavidade da boca abaixo da curva inferior do focinho azul, removendo qualquer sobreposição ou recorte sobre o nariz/focinho original do dragão em todas as emoções (incluindo sorriso fechado natural em `Dormindo` e encaixe suave no lip-sync de fala).

## [1.0.1] — 2026-12-09

### Corrigido
- **Rig Facial de Bocas 100% Calibrado (PC + Android):** Reescrito o motor de bocas orgânicas em `desktop/pawmind/body/furry_face.py` e `android/app/src/main/java/com/manciastudios/pawmind/PetView.java` para todos os 5 mascotes (`Palacio`, `Lupy`, `Dokkie`, `Delphy` e `Luke`):
  - Máscara anatômica na cor exata do focinho de cada personagem (preservando o focinho azul do Luke e os bigodes da Delphy), eliminando completamente bocas duplas ou desalinhadas.
  - Lip-sync de fala redesenhado em estilo furry cel-shaded (lábio superior `:3`, mandíbula sorridente, língua recortada no interior da boca, presinhas sutis e linha do filtro nasal).
  - Bocas dedicadas para todas as emoções (`Bravo`, `Triste`, `Dormindo` com sorriso fechado tranquilo, `Bocejo`, `Assustado`, `Travesso`, `Sarcástico`, `Entediado`, `Confuso`, `Envergonhado`, `Dramático` e `Drama Morto`).
- **Capturas Atualizadas:** Recapturadas todas as screenshots reais de `docs/screenshots/` com as bocas corrigidas.

## [1.0.0] — 2026-12-10

### Lançamento Inicial Independente (Rebrand + Redesign Furry Orgânico + Assistente Pessoal)

- **Nova Identidade & Repositório Independente:** Projeto lançado de forma independente como **PawMind** (`com.manciastudios.pawmind`), com estrutura limpa (`desktop/`, `android/`, `tools/`, `docs/`), ícone próprio e banner institucional.
- **Visual 100% Furry Orgânico (Zero Caixa Quadrada):**
  - Elenco exclusivamente autoral de **5 mascotes furry cel-shaded** em alta definição (`1024×1024` RGBA transparente no PC e Android): **Palacio Corleone** (padrão), **Lupy**, **Dokkie**, **Delphy** e **Luke** (com coleira rosa e cristal).
  - Rig facial vivo sobre a arte furry (`furry_face.py` / `PetView.java`): piscadas suaves na cor do pelo, acompanhamento do cursor, **lip-sync animado durante a fala por voz**, 18 emoções expressivas (lágrimas, blush, estrelinhas, corações, veia de raiva, sono, bocejo, drama) e acessórios reposicionados organicamente (incluindo Jetpack Voador com propulsores visíveis e chamas animadas).
  - **Fallback Vetorial Furry Orgânico:** personagens criados no Estúdio PawMind agora renderizam uma cabeça furry orgânica estilizada (orelhas, bochechas felpudas, focinho e olhos expressivos) — sem moldura quadrada.
  - **Suporte a Sprite-Packs Customizados:** basta colocar frames PNG em `pets/<id>/sprites/` (`idle`, `blink`, `talking`, `happy`, `sleepy`, `angry`, `sad`, `surprised`, `love`).
- **Sistema de Assistente Pessoal & Meus Lembretes (PC & Android):**
  - Novo gerenciador **`Meus Lembretes`** (`core/reminders.py` + aba `Lembretes & Assistente`) com persistência atômica local, recorrência (`Uma vez`, `Todo dia`, `Dias úteis`, `A cada X min`), cartão interativo clicável (`Concluído ✅` / `Adiar 10 min ⏰` / `Adiar 30 min 💤`), aviso por voz e parser natural em PT-BR no Chat e no Microfone (ex.: *"me lembre às 19h30 de enviar relatório"*, *"daqui a 25 minutos tomar água"*).
  - Novo **`Modo Assistente Pessoal`** (`core/assistant_mode.py`) que pausa travessuras automáticas durante o trabalho e envia lembretes gentis de salvar (`Ctrl+S`), pausas/café e hidratação com frases personalizadas de cada mascote.
  - Menu de contexto assistant-first (Conversar, Meus Lembretes, Modo Assistente Pessoal, Central PawMind).
- **Super Cérebro LIF v7, Voz Neural, Microfone, Música & 14 Brinquedos Liberados:**
  - Núcleo neural LIF v7 compartilhado entre PC (CPU 2,2M+ sinapses / CUDA NVRTC nativo até 250M+ sinapses) e Android (até 8 GB RAM), com 14 neuromoduladores, 10 camadas cognitivas, 18 emoções, Modo Debug de Sentimentos, síntese de voz PT-BR com controle seguro de volume (`winmm.dll`), escuta de microfone (`faster-whisper`), composição musical polifônica e todos os 14 brinquedos desbloqueados.
- **Garantia Estrita Zero-Memória no Git e nos Pacotes:**
  - `.gitignore` endurecido + auditor automatizado `tools/audit_clean_repo.py` + teste de regressão `test_repo_clean_zero_memory_and_zero_secrets` garantindo que **zero** memórias aprendidas (`memory/`, `nervous.json`, `episodes.jsonl`, `reminders.json`) ou segredos jamais entrem no repositório ou no ZIP portátil.
