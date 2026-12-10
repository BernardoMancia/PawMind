# Changelog — PawMind

Todas as mudanças notáveis do **PawMind** são documentadas neste arquivo.

## [1.2.0] — 2026-12-10

### Adicionado (200+ Memes, 100 Imagens & 100+ Brincadeiras Personalizadas por Personagem + Criação Ilimitada)
- **206 Memes Personalizados Únicos por Personagem (`1.030` no total, zero repetição entre mascotes):**
  - Novo módulo compartilhado `core/character_memes.py` com bancos 100% escritos sob medida para a personalidade, gostos e bordões de **Palacio Corleone**, **Lupy**, **Dokkie**, **Delphy** e **Luke** em todos os 10 templates (`classic_meme`, `breaking_news`, `two_panel_comic`, `fake_chart`, `certificate`, `rpg_card`, `bsod_humor`, `motivational_chaos`, `pixel_art_canvas` com 10 pixel-arts exclusivos por mascote e `vector_doodle` com 10 desenhos vetoriais exclusivos por mascote).
- **100 Imagens Visuais Exclusivas Iniciais por Personagem (`500` imagens `.webp` no PC e Android):**
  - Gerador dedicado (`tools/generate_character_image_packs.py`) cria 100 cards visuais `320×240` `.webp` por personagem (`10` pastas de emoção × `10` imagens: `feliz`, `travesso`, `curioso`, `empolgado`, `inspirado`, `bravo`, `triste`, `sarcastico`, `dormindo` e `trabalho`) com a arte furry de corpo inteiro, poses/expressões dinâmicas e legendas próprias, empacotados em `desktop/pets/<id>/memes/` e `android/pets/<id>/memes/` (verificados no APK e no executável).
- **105 Brincadeiras Interativas Personalizadas por Personagem (`525` no total) + Brincadeira com Imagens:**
  - Novo módulo compartilhado `core/character_play.py` com 8 categorias exclusivas (`riddle`, `would_you_rather`, `play_challenge`, `mini_rpg`, `truth_or_dare`, `character_quiz`, `character_debate`, `treasure_hunt`) + novo modo visual `image_play` que usa as 100 imagens personalizadas para brincar com o usuário, acionando dança, fogos, jetpack, bolinha, bolhas, desenhos, música e memes ao vivo.
- **Criação Ilimitada de Novos Memes e Brincadeiras (Autônoma + Manual):**
  - `MemeEngine.invent_new_meme()`, `MemeEngine.create_meme()`, `MemeEngine.invent_new_play()` e `MemeEngine.create_custom_play()` permitem que tanto o próprio mascote (autonomamente e via Córtex Híbrido/LLM) quanto o usuário criem e salvem memes e brincadeiras extras sem limite no armazenamento local (`meme_state.json` v2 — jamais enviado ao Git).
- **Interface Renovada no PC e Paridade no Android:**
  - `PetMemeCard` atualizado com avatar furry do personagem e botões rápidos **`🎲 Outro`** e **`✨ Inventar Novo`**; aba **Diversão & Comédia** (`tab_fun.py`) com contadores ao vivo e diálogos **`Criar Meu Meme 🛠️`** e **`Criar Brincadeira ➕`**; atalhos rápidos no menu de contexto do mascote (`interacao.py`); `PetMemeOverlay.java` no Android atualizado para renderizar imagens `.webp` direto dos assets do APK e novas ações em `free_expression_api` / `interactive_card_api`.

## [1.1.1] — 2026-12-10

### Corrigido (Fim dos Travamentos & Otimização de Performance PC + Android)
- **Zero Travamentos HTTP na UI (Circuit-Breaker Ollama + Memória Semântica Assíncrona):**
  - Adicionado circuit-breaker thread-safe (`60s` de cooldown em falhas de conexão) em `core/ai_chat.py` (`fetch_local_embedding` e `call_local_freeform_json`), eliminando travamentos de `2–4s` quando o Ollama local não está em execução.
  - `HybridCortexService.remember_semantic_async()` agora grava memórias semânticas/SQLite e embeddings em fila dedicada em segundo plano (`pawmind-rag`), mantendo a UI principal 100% livre de I/O de rede/disco; buscas síncronas da sandbox usam hash local instantâneo (`< 0,5 ms`).
- **Orquestrador de VRAM & CUDA 100% Não-Bloqueante:**
  - `VRAMOrchestrator.evaluate_async()` executa telemetria NVML, probe CUDA NVRTC, ativação/compilação PTX e liberação de VRAM em thread dedicada em segundo plano (`think()` lê `snapshot_fast()` em `< 0,3 ms`), eliminando congelamentos multi-segundo ao ativar/liberar GPU.
  - Cache de `15s` no fallback `nvidia-smi` (`cuda_loader.py`) e ajuste de subpassos do driver nativo (`cuda_driver.py`) para reduzir stalls PCIe.
- **Super Cérebro LIF v7 Sem Contenção de GIL/Lock:**
  - `NeuralWorker` agora executa passos neurais em micro-chunks de `24 ms` com breve yield entre blocos e fila assíncrona `enqueue_call()` para evolução periódica e consolidação de sono.
  - `LIFBrain` mantém snapshots atômicos de leitura lock-free (`motor_activity()`, `pool_rates()`, `neuromodulator_rates()` em `~0,001 ms`) e desliga decaimento de `trace` quando o Monitor Neural não está gravando.
  - Limite padrão `OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1` no topo de `desktop/main.py`, cortando a explosão de threads pela metade (`61 → 30–36` threads).
- **Eliminação de Spikes em `sense()`, `PetComputerService`, Persistência & Renderização:**
  - `PetComputerService`: monitoramento de saúde (`psutil`) movido para thread assíncrona (`check_health_async`) e avaliação autônoma de manchetes limitada a cada `15s` (pico de `sense()` caiu de `74,2 ms` para **`0,27 ms`** — 275× mais rápido!).
  - `PersistenceService`: serialização do cérebro (`to_state_dict()`) movida para a thread de I/O `pawmind-io` (zero bloqueio na UI a cada 30s) e debounce de `1,5s` no `save_plus_state()` assíncrono; renderização da Tela de Bloqueio (`update_lockscreen_wallpaper`) movida integralmente para background quando `async_apply=True`.
  - `pet_art.load_rig_parts()`: pré-escala otimizada das partes do rig articulado (`≤ 200 px`) + pré-aquecimento na inicialização (pico do `paintEvent` caiu de `53,6 ms` para **`3,19 ms`**) e taxa de quadros adaptativa em 4 faixas (`16 ms` em movimento intenso, `33 ms` falando/animando, `66 ms` repouso calmo, `140–220 ms` dormindo/oculto), reduzindo a CPU em repouso de `41,5%` para **`~9,9%`** de 1 núcleo.
  - `zorder.ensure_always_on_top()`: evita chamadas redundantes `SetWindowPos` ao DWM quando a janela já está no topo sem obstruções.
- **Guarda de Instância Única (`SingleInstanceGuard`):**
  - Impede abrir múltiplas instâncias simultâneas do `PawMind.exe` por duplo-clique (evitando duplicar CPU/RAM/escrita de memória); ao tentar abrir uma segunda vez, traz o mascote já ativo para frente automaticamente (`--multi-instancia` disponível para testes).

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
