# Changelog — PawMind

Todas as mudanças notáveis do **PawMind** são documentadas neste arquivo.

## [1.7.0] — 2026-12-17

### Segurança, Hardening & Auditoria
- **Sandbox AST (`core/self_module_forge.py`):** bloqueio de nós `ast.Match*`, `ast.match_case` e `ast.TryStar` (fechando escape via `MatchClass.kwd_attrs` em Python 3.11), restrição de `format_spec` dinâmico/`>64` em f-strings, bloqueio de potências encadeadas e crescimento exponencial em laços (`x += x`, `x = x * x`), além de guarda de execução `_run_with_guard()` via `sys.settrace` (limites de passos, profundidade e tempo).
- **Armazenamento de Segredos & Rede (`secret_store.py`, `ai_chat.py`, `lan_sync.py`, `screen_vision.py`, `SecureKeyStore.java`, `network_security_config.xml`, `data_extraction_rules.xml`):** recusa de fallback silencioso em texto puro quando DPAPI (Windows) ou AndroidKeyStore (Android) falham; migração automática DPAPI também para `ollama_api_key`; bloqueio de `user:pass@`, IPs link-local (`169.254.169.254`) e `http://` remoto quando `has_api_key=True`; `parse_constant=_sem_nan` no `/transfer` do LAN Sync; aviso na UI recomendando QR Code 128-bit sobre PIN; `screen_vision.py` *fail-closed* fora do Windows; Android bloqueando `cleartext` externo e excluindo `ai_chat.xml`/memória de transferências de dispositivo.
- **Auditoria & `.gitignore` (`tools/audit_clean_repo.py`, `.gitignore`, `android/.gitignore`):** correção de case-sensitivity para `treinamento de voz/`, listagem via `git -c core.quotepath=false ls-files -z`, cobertura ampliada de extensões/sufixos sensíveis (`.safetensors`, `.onnx`, `.kdbx`, `.bak`, `.db-wal`, `.corrompido`, `preferences.json`, `registry.json`, `.env.*` exceto `.env.example`) e novos padrões de segredos (`sk-`, `AKIA`, `xox*`, `dpapi:`, `cm_app_`, `CENTRAL_APP_TOKEN`, chaves privadas criptografadas) + suporte a `PAWMIND_AUDIT_EXTRA_PATTERNS`.

### Desktop (Voz Neural, Concorrência, Áudio & Observabilidade)
- **Cliente e Worker de Voz Neural (`voice_neural_client.py`, `voice_neural_worker.py`, `voice_engine.py`):** `stop()` livre de deadlock, leitor assíncrono com timeout, Job Object Windows (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), `stderr` redirecionado para `voice_worker.log` (512 KB), cache em `trained_voice_info()`, suporte a `PAWMIND_DATA_DIR`/`XDG_DATA_HOME`, validação `_is_allowed_python_exe()`, `redirect_stdout`/`redirect_stderr` no worker, resample automático quando `sr != 24000`, correções de normalização (`R$ 10,5`, `10,05`) e divisão de trechos longos sem pontuação; correção de underflow em `_queued_items`, `configure()`/`start()` sob lock e interrupção imediata ao desativar voz.
- **Áudio, Persistência & Ciclo de Vida (`audio_router.py`, `persistence.py`, `single_instance.py`, `media_vision.py`, `music_player.py`, `app.py`, `sessao.py`, `lockscreen_win.py`, `cuda_loader.py`, `cuda_driver.py`, `vram_orchestrator.py`, `vector_memory.py`, `pet_computer_service.py`):** `VolumeGuard` reentrante e seguro para saídas não-padrão sem `wasapi_device_id`; merge de pendências em `_schedule_plus_flush`; `SingleInstanceGuard` só remove servidor adquirido; `module_forge.tick_active_modules()` movido para `neural_worker`; proteção `shiboken6.isValid` em sinais; `hybrid_cortex.shutdown(wait=True)` e trava `_quitting` no encerramento; `WAL/NORMAL` e cache de schema em `SemanticVectorMemory`; escape de aspas curvas Unicode no PowerShell 5.1.
- **Logs SQLite & Integração Opt-in com Central de Monitoramento (`log.py`, `services/central_bridge.py`, `.env.example`):** correção de `\r\r\n` e trim atômico em `log.py`; ponte 100% opt-in e *fail-open* (`PAWMIND_CENTRAL_MONITOR=1` + `CENTRAL_LOGS_ROOT`) gravando `logs.db` `(id, timestamp, level, source, message, raw_line)`, manifesto atômico `central-app.json` v2.0, `GET /health` opcional (`CENTRAL_HEALTH_PORT > 0`) e eventos/heartbeats assíncronos sem nenhuma URL, token ou IP embutido no repositório.

### Android (Paridade, Bateria, RAM & Estabilidade)
- **Ponte Python (`android_brain.py`):** fila `deque` de ações entregues uma por tick; habilitação de memes, post-its, petiscos, `petos_check` e expressão livre espontânea com `speak_voice`; `downgrade_ram_profile()` atômico; fechamento de `vector_memory` antes de `apply_brain_files_atomic()`; proteção com `_LAN_LOCK` e `_LIVE_LOCK` em `_on_recv`/`quiz_next_api`/`reminders_api`/`assistant_mode_api`; `status` sem gravações desnecessárias em disco; remoção de textos residuais de loja/PawCoins.
- **App Nativo Java (`PetService`, `MainActivity`, `DeviceRamGuard`, `PetVoiceEngine`, `PetView`, `PetArt`, `PetMemeOverlay`, `PetWorld`, `MemoryActivity`, `TeleportActivity`, `QrScannerActivity`, `LockScreenActivity`, `AssistantReceiver`, `PetStudioActivity`, `FeedClient`, `build.gradle`):** despacho de todas as ações de cartões interativos (`dance`, `ninja`, `drama`, `fireworks`, `joke`, `roulette`, `cursor_chase`, `play_music`, `draw_art`, `play_image`, `send_meme`, `invent_meme`, `take:*`); toggles de voz TTS e volume dinâmico na `MainActivity`; `Process.is64Bit()` e ignorar `TRIM_MEMORY_UI_HIDDEN`; `PetVoiceEngine` sem desmutar em grito; `PetView` sem loop permanente de 30 FPS por `starFxEnabled`; `PetArt` decodificando fora de `synchronized`; validação de caminho canônico em `PetMemeOverlay`; inclusão de `PRIVACIDADE.md` e `NOTICE.md` nos assets; migração de `TiltPhysicsTest` para JUnit 4 sob `android/app/src/test/`.

### Empacotamento, Documentação & Comunidade
- Inclusão de `PRIVACIDADE.md` no `.exe` (`PawMind.spec`), no ZIP portátil (`build_portable_zip.py`) e nos APKs; auditoria automática `audit_clean_repo.py` no `build_exe.ps1`; checagem de `major.minor` do Python no `build_portable_zip.py`; `setuptools>=77.0.3` em `desktop/pyproject.toml`.
- Atualização de `README.md`, `PRIVACIDADE.md`, `android/README.md`, `android/README-DEV.md` e `docs/ci-templates/README.md`; adição de botão **Sobre / Apoiar** no Desktop e na `MainActivity` Android com links para Política de Privacidade online, APOIA.se, Ko-fi e Hall de Créditos / Sponsors; banner de lançamento `docs/assets/pawmind-release-800x500.png` (`800×500 px`).
- Suíte de testes ampliada com isolamento de `PAWMIND_DATA_DIR` em `desktop/conftest.py`, correção de estabilidade em `test_single_instance_guard_blocks_duplicate_and_notifies_primary`, novos testes de voz neural e nova suíte `test_v170_security_and_compliance.py`.

## [1.6.5] — 2026-12-14

### Melhorado & Corrigido (Voz Neural v2 de Estúdio para o Dokkie & Fim Total do Fallback Robótico)
- **Treinamento v2 de alta fidelidade (`tools/train_character_voice.py`):** curadoria limpa removendo batida de microfone (`51,4s–54,2s`) e trecho final fora de contexto (`>86,3s`), filtragem passa-banda de estúdio (`65 Hz–10,8 kHz`) + limiter suave + recorte exato de bordas com `50 ms` de silêncio final (padrão F5-TTS), dataset ampliado para **33 exemplos** (`11` falas limpas + `22` pares em contexto na mesma emoção) e fine-tuning profundo de **360 passos EMA** (`lr=1.5e-5`, decaimento cosseno, aumentação de ganho ±1,5 dB) — reduzindo o desvio de tom do Dokkie de `16,6 Hz` (base) / `9,8 Hz` (v1) para **`4,5 Hz`** (`mfcc_sim = 0.9962`, `asr_acc = 90,79%` em 5 frases inéditas auditadas uma a uma).
- **Paridade exata da inferência v2 no worker GPU (`voice_neural_worker.py`):** atualização do worker persistente para replicar bit-a-bit a inferência v2 de estúdio (`nfe_step=32`, `convert_char_to_pinyin`, escala inversa de RMS `target_rms=0.1`, calibragem dedicada de ritmo para frases curtas `<12` e `<28` bytes, carregamento direto na GPU via `safetensors.torch.load_file(..., device=self.device)` e normalização fonética PT-BR ampliada incluindo nomes dos personagens e pontuação repetida).
- **Fim total da voz robótica ("bot") SAPI5 durante o aquecimento (`voice_engine.py`, `voice_neural_client.py`, `tab_visual.py`, `tab_chat.py`):** corrigido o fallback que fazia o modo `auto` cair na voz Windows SAPI5 enquanto a GPU ainda carregava o modelo — agora personagens com voz treinada sempre aguardam o worker neural ficar pronto (`wait_if_warming=True`, sem travar a interface) antes de falar, eliminando a voz robótica; adicionados controle geracional de prioridade (`_priority_gen`) sem condição de corrida, limite anti-acúmulo de falas ambientes durante o boot, prioridade automática nas respostas do Chat e aquecimento imediato ao trocar motor/ativar voz.

## [1.6.4] — 2026-12-14

### Corrigido & Otimizado (Voz Neural Instantânea — Fim do Bloqueio de Fala no Aquecimento da GPU)
- **Worker neural enxuto com inferência direta (`voice_neural_worker.py`):** removidos imports pesados desnecessários no boot (`f5_tts.infer.utils_infer`, `librosa`, `pydub`, `matplotlib`, `scipy`, `transformers`, `torchaudio`, `huggingface_hub`), carregamento direto do `Vocos` local do cache offline (`0,25s`), pré-cálculo e cache dos mel-spectrogramas de referência na GPU e inferência direta `model.sample` (`nfe=20`, chunking de frases longas) — reduzindo o boot a frio de `~186s` para `~7s–36s` e a síntese quente para **`~1,67s`** por fala.
- **Aquecimento não-bloqueante & status ao vivo (`voice_neural_client.py`, `voice_engine.py`, `tab_visual.py`):** corrigido o bloqueio de fila em que `warmup_async()` mantinha o lock impedindo o pet de falar nos primeiros minutos; no modo `auto`, o pet fala imediatamente (`~1s`) via fallback enquanto o modelo treinado carrega em segundo plano e alterna automaticamente para a voz IA treinada do personagem assim que fica pronta (`⏳ Carregando Voz IA...` → `Voz IA ativa na GPU ✓`).

## [1.6.3] — 2026-12-14

### Adicionado (IA de Voz Neural Treinada por Personagem — F5-TTS PT-BR + Multi-Emoção em GPU)
- **Pipeline de Treinamento Local de Voz por Personagem (`tools/train_character_voice.py`):**
  - Pipeline reutilizável de fine-tuning neural baseado em `F5-TTS-pt-br` + `Vocos` 24 kHz na GPU NVIDIA (TF32/FP32 + EMA + cosine LR) a partir de gravações locais colocadas em `Treinamento de Voz/` (pasta 100% ignorada no Git via `.gitignore`, garantindo que nenhum áudio `.ogg` de treinamento ou peso local seja versionado).
  - Masterização automática (24 kHz mono, filtro passa-alta 55 Hz, normalização de RMS e proteção contra ruídos/cortes), segmentação por emoção (`normal`, `triste`, `bravo`, `animado`), avaliação comparativa por checkpoint (similaridade MFCC + desvio F0) e registro automático em `%LOCALAPPDATA%\PawMind\voices\neural\registry.json`.
  - Primeiro modelo treinado e validado para o **Dokkie** (`160` passos EMA na RTX 5070, `mfcc_sim = 0.9962`, `f0_diff = 9.8 Hz`, com 4 referências emocionais dedicadas).
- **Motor de Voz Neural Persistente & Integração Total (`voice_neural_worker.py`, `voice_neural_client.py`, `voice_engine.py`, `tab_visual.py`, `app.py`):**
  - Worker persistente isolado em GPU (`voice_neural_worker.py`) com pré-aquecimento assíncrono no boot (`warmup_async()`), modo offline automático quando o cache local do `Vocos` está presente (`0,63s`), normalizador fonético PT-BR (números por extenso, `R$`, `%`, `°C`, horários, siglas e termos como `PawMind`, `Jetpack`, `PetOS`), roteamento das 18 emoções + sussurro/grito para os 4 registros treinados e desligamento limpo liberando VRAM.
  - Novo modo **Voz IA Treinada do Personagem (GPU Offline)** na Central Visual (`tab_visual.py`), prioridade automática no modo `auto` com preservação do timbre/pitch autêntico (`preserve_trained_voice=True`) e fallback transparente para Piper / SAPI5 nos demais mascotes.

## [1.6.2] — 2026-12-13

### Refinado & Adicionado (Jetpack Mk.III: Visual Aeroespacial, Arnês Frontal, 8 Manobras Aéreas, Afterburner & Áudio de Turbina)
- **Física de Voo, Afterburner e 8 Manobras Cinematográficas (`core/jetpack.py` sincronizado PC ↔ Android):**
  - Adicionados 3 novos modos de voo (`figure_eight` — Dança em Oito `∞`, `turbo_swoop` — Rasante Turbo com afterburner e `hover_inspect` — Pairar Curioso) somados aos modos refinados (`cruise`, `aerial_loop` 360° circular com pico de boost, `cursor_escort` acompanhando o mouse ao vivo, `window_hop` e `screen_cross`).
  - Adicionado sistema de **Afterburner dinâmico** (`boost`, `trigger_boost()`, `flight_phase`), suavização contínua de empuxo (`thrust`), retro-queima de pouso mais suave (`dist_surface <= 130px`) e reacionamento do botão de voo durante o ar para disparar turbo instantâneo.
- **Visual 3D Aeroespacial, Chamas Plasma Bezier sem Corte, Arnês Frontal & Pose Aérea (`desenho_rosto.py`, `furry_face.py`, `pet.py`, `PetView.java`):**
  - Jetpack redesenhado em PC e Android com chassi metálico escovado, grades de entrada de ar, asinhas aerodinâmicas curvadas que brilham no boost, barra de LED de combustível integrada em cada cilindro, bocais com empuxo vetorial e abertura no pouso (`flare`), chamas curvas Bezier em 4 camadas com diamantes de choque Mach e halo puro (dourado-laranja em cruzeiro / ciano-neon no afterburner) sem nenhum corte na borda da janela 220×220.
  - Novo **arnês de peito frontal** (`_jetpack_harness` / `drawJetpackHarness`) com alças ergonômicas e fivela metálica com LED posicionada abaixo das coleiras/medalhões de todos os 5 mascotes.
  - Pose corporal aérea dinâmica (`compute_fullbody_pose` reagindo a `walk_vy`, `jetpack_thrust` e `jetpack_boost`) + sistema de partículas evoluído (`flame`, `plasma`, `smoke` expansiva e `shockring` no boost e no pouso via `emit_landing_burst()`).
- **Áudio Realista de Turbina & Controles (`sound_engine.py`, `app.py`, `interacao.py`, `tab_visual.py`, `widgets.py`):**
  - Síntese dedicada de efeitos aerodinâmicos (`jetpack`, `jetpack_boost`, `jetpack_land`) combinando sweep harmônico de turbina e ruído filtrado.
  - Novo submenu **Jetpack Voador 🚀** no menu de botão direito e seletor de manobras + botão **Turbo Afterburner** na Central PawMind.

## [1.6.1] — 2026-12-13

### Corrigido & Melhorado (Caminhada Completa até o Notebook PawOS, Zero Teleporte & Trava de Leitura)
- **Zero Teleporte para o Notebook (`desktop/pawmind/mind/mesa.py`, `desktop/pawmind/app.py`, `desktop/pawmind/body/behavior.py`, `desktop/pawmind/body/pet_state.py`):**
  - Substituído o salto instantâneo em `MesaController.tick()` / `pin()` por um estado físico de caminhada (`approaching` + `step_approach()` + `check_arrival()`): de qualquer ponto da tela — inclusive entre múltiplos monitores, plataformas de janelas ou quando o notebook é arrastado para outro canto — o mascote **caminha o trajeto inteiro** a pé até alcançar o computador antes de sentar.
  - Adicionado assentamento suave ao sentar (`_sit_settle_until`), proteção contra interferência de `Behavior.tick`, brinquedos, jetpack ou `waiting_user` durante o deslocamento (`going_to_desk`), e manutenção de 60 FPS durante toda a caminhada até o notebook.
- **Sentar Antes de Falar & Só Sair Quando Terminar de Ler (`desktop/pawmind/services/pet_computer_service.py`, `desktop/pawmind/services/voice_engine.py`, `desktop/pawmind/mind/inventory_ctl.py`, `desktop/pawmind/controle/interacao.py`):**
  - Todas as ações faladas/lidas do PetOS (notícias PT-BR autônomas ou manuais, clima, cotações BRL, saúde do PC, foco Pomodoro, estúdio musical e comandos `/noticias`, `/saude`, `/clima`, `/dolar`, `/foco`, `/estudio`) agora enfileiram a fala em `_run_when_seated()` e só disparam balão e voz **depois** que o pet chega e senta atrás do notebook (`on_pet_seated()`).
  - Adicionada trava de leitura (`is_reading_locked()` + `should_leave_after_reading()` + `PetVoiceEngine.is_busy` cobrindo fila, síntese e reprodução de voz) mantendo o mascote sentado no computador enquanto houver voz ativa, balão de leitura visível, tarefa pendente ou tempo mínimo de leitura, levantando-se suavemente somente após concluir a leitura.
  - Cancelamento limpo ao arrastar o pet, esconder/arrancar o notebook ou clicar em sair do notebook, além da nova suíte de regressão `desktop/tests/test_v161_petos_walk_sit_read.py`.

## [1.6.0] — 2026-12-13

### Adicionado & Corrigido (40 Brinquedos & Itens Interativos, IA de Brincadeira Ativa & Revisão Completa PC + Android)
- **Expansão de 14 → 40 Brinquedos & Itens 100% Liberados (`core/inventory.py`, `world/toys_pack.py`, `core/self_identity.py`, `core/pet_computer.py`):**
  - Adicionados **26 novos brinquedos físicos e animados** com gráficos vetoriais dedicados, sons sintetizados (`sound_engine.py`), drag/click e reações próprias: `Skate Turbo`, `Frisbee Luminoso`, `Bola de Praia Gigante`, `Bumerangue Curvo`, `Pula-Pula Molas`, `Cesta & Basquete` (com placar ao vivo), `Carrinho Controle Remoto`, `João-Bobo Inflável`, `Mini Teclado Sintetizador` (8 notas musicais reais), `Bateria Pocket`, `Pick-up DJ Scratch`, `Canhão de Confete`, `Microfone Karaokê Estelar`, `Varinha Mágica Estelar`, `Globo de Neve Encantado`, `Lâmpada de Lava Neon`, `Pote de Borboletas`, `Foguetinho Espacial`, `Bola de Cristal Oráculo` (12 previsões), `Fidget Spinner Neon`, `Ioiô Luminoso`, `Mini Drone Quadricóptero`, `Pelúcia Abraçável`, `Caixa de Pizza Quentinha`, `Fliperama Mini Retro` e `Cata-Vento Arco-Íris`.
  - Instanciação sob demanda (`ensure_toy_widget`) no Desktop mantendo boot rápido e zero desperdício de janelas/GDI quando brinquedos não estão abertos.
  - Afinidades canônicas de brinquedos atualizadas para os 5 mascotes (`Palacio`, `Lupy`, `Dokkie`, `Delphy`, `Luke`) e aliases PT-BR completos no terminal `/pegar` e `/guardar` do Notebook PawOS.
- **Correção Real da Autonomia e Brincadeira Ativa com Brinquedos (`core/inventory.py`, `mind/inventory_ctl.py`, `body/behavior.py`, `body/brincadeira.py`, `app.py`):**
  - Corrigido bloqueio que impedia o pet de pegar brinquedos quando estava em `observando` (estado padrão) ou `entediado` (tédio); agora ele pega, rotaciona sem repetir os últimos usados (`_recent_taken`) e respeita músicas externas em todos os brinquedos musicais (`MUSIC_CLASH_TOYS`).
  - Criado motor de **Brincadeira Ativa (`_tick_active_play`)**: quando qualquer brinquedo está na tela (pego pelo usuário ou pelo pet), o mascote olha para o brinquedo (`behavior.look_at`), caminha/corre/pula até ele e executa interações únicas (anda de skate, dá mortal na cama elástica, desenha novas pixel-arts na Lousa, arremessa na cesta de basquete, toca solos no piano/bateria/DJ, dispara confete, lança o foguetinho, aperta o patinho/pelúcia, consulta a bola de cristal, chuta a bolinha/novelo, etc.).
  - Coordenação `pet_state.playing_toy` com `Behavior.tick` evitando frenagem conflitante durante a brincadeira, guarda contra interferência em quedas/castigo e ajuste de FPS em `_adapt_frame_rate` mantendo animações fluidas sempre que houver brinquedo animado na tela.
  - Corrigidos `ScreenService.rescue_entities`, `WindowRegistryService`, `SessaoMixin.update_visibility` e `quit()` para gerenciar dinamicamente todos os 37 widgets de brinquedos.
- **Nova Interface da Mochila & Menu Rápido (`tab_backpack_shop.py`, `hub.py`, `interacao.py`):**
  - Filtro por categoria (`Todos`, `Na Tela Agora`, `Física & Esporte`, `Ação & Velocidade`, `Música & Festa`, `Criativo & Mágica`, `Tech & Arcade`, `Fofo & Relax`, `Essenciais`), barra de busca, selos de afinidade (`❤️ Ama`), contador de usos e botões rápidos **🎲 Brinquedo Aleatório**, **▶ Mandar Pet Brincar Agora** e **🎒 Guardar Todos**.
  - Novo submenu **Brinquedos Rápidos (40 livres)** no menu de botão direito do mascote + lançador rápido `Testar_PawMind.bat` na raiz do repositório.
- **Paridade Completa no Android (`android_brain.py`, `PetWorld.java`, `PetService.java`, `BackpackShopActivity.java`, `MainActivity.java`):**
  - Corrigido descarte de brinquedos extras na autonomia de `android_brain.py`, adicionado rastreio de ociosidade `_extra_since`, ações `take_random` e `stow_all`, overlay físico interativo para todos os 34 brinquedos extras em `PetWorld.java` com perseguição ativa em `chaseTarget()` e filtros de categoria em `BackpackShopActivity.java`.

## [1.5.0] — 2026-12-11

### Corrigido & Melhorado (Anatomia Completa de 30 Acessórios Furry, Auditoria Profunda PC + Android + CUDA + Voz + Empacotamento)
- **Anatomia Furry Completa para Todos os 30 Acessórios (PC `desenho_rosto.py` + Android `PetView.java`):**
  - Reescrita das âncoras e proporções legadas (antigo corpo quadrado) para o corpo inteiro furry orgânico em todos os 30 acessórios combináveis: `aura_neon` e `aura_singularidade` em elipse orgânica, `asas` e `asas_fotonicas` acopladas às escápulas do tronco, `capa` ajustada aos ombros, `oculos` / `oculos_escuros` / `oculos_neural` / `visor_holografico` centralizados na linha dos olhos (`glasses_y`), `bigode` e `barba` ancorados abaixo do focinho (`mouth_y`), chapéus/coroas/antenas/elmo (`coroa`, `coroa_quantica`, `chapeu_mago`, `cartola`, `pirata`, `laco`, `elmo_viking`, `antena_cosmica`, `chapeu_chef`, `chifres_dragao`) assentados na testa (`hat_y`) com `halo_sinaptico` flutuando acima, e itens de pescoço (`gravata`, `faixa`, `colar_runico`, `colar_pizza`, `coleira_goodboy`, `cachecol`) ancorados ao pescoço do tronco (`collar_y`).
  - Renderização furry HD e `pet_id` propagados também para `StandbyScreenWindow`, `BrickGameWindow`, `BugHuntWindow` e `render_lockscreen_image` (`lockscreen_win.py`).
  - `PetView.java`: removida função morta `drawFur()`, corrigido pivô do pescoço no fallback vetorial furry e cache de hora a cada 60s + filtro dia/noite apenas quando sem arte HD.
- **Áudio, Voz, Microfone & Música (`audio_router.py`, `voice_engine.py`, `mic_listener.py`, `speech_recognition_svc.py`, `music_player.py`, `PetVoiceEngine.java`):**
  - `VolumeGuard` (PC) e `PetVoiceEngine` (Android): sussurro nunca aumenta o volume do sistema quando já está baixo ou mutado (`<= 0.08` no PC; `0` no Android), com guarda `math.isfinite()` contra `NaN`/`Inf`.
  - `voice_engine.py`: `pythoncom.CoInitialize()` protegido em `try/finally`, normalização PCM float corrigida (`> 2.0` + `nan_to_num`), correção de duplo ajuste de velocidade no SAPI5 e `shutdown_asyncgens()` antes de fechar loop no `edge-tts`.
  - `mic_listener.py` & `speech_recognition_svc.py`: buffer residual alinhado a frames (`_pcm_remainder`), sentinela de parada limpa com `join(timeout=1.0)`, validação de `sample_rate > 0` e downmix seguro de áudio estéreo 2D.
  - `music_player.py`: validação estrita de extensões suportadas em `play_local_file()`.
- **Super Cérebro, IA, Segurança, Privacidade & CUDA (`ai_chat.py`, `secret_store.py`, `media_vision.py`, `screen_vision.py`, `self_module_forge.py`, `unified_backup.py`, `episodic.py`, `browser_curiosity.py`, `vector_memory.py`, `hybrid_cortex.py`, `cuda_driver.py`, `cuda_loader.py`, `vram_orchestrator.py`, `nervous_system.py`, `cognitive_brain.py`, `news_radar.py`):**
  - `ai_chat.py` & `secret_store.py`: `thinkingConfig: {thinkingBudget: 0}` + filtro de blocos `thought` para Gemini 2.5, snapshots thread-safe de config/histórico, suporte a `/v1/embeddings` OpenAI + Bearer auth e proteção DPAPI para `ollama_api_key`, e guarda `math.isfinite()` em `offline_reply` e `build_system_prompt`.
  - `media_vision.py` & `screen_vision.py`: verificação obrigatória `_is_loopback_url` antes de enviar contexto visual local para Ollama, gate `_enrich_inflight` + `acquire_llm_slot()` e modo *fail-closed* (`window_check_error`) em falhas Win32 de checagem de privacidade.
  - `self_module_forge.py`: `RLock`, cópias isoladas em `_safe_import` (impedindo envenenamento de módulos compartilhados), bloqueio AST de funções dunder, shifts (`<<`/`>>`), `AugAssign` multiplicativo/exponencial, expoentes não-constantes, loops aninhados > 2 e slugs únicos em `forge_offline_combinatorial`.
  - `unified_backup.py`, `episodic.py`, `browser_curiosity.py`, `vector_memory.py`, `hybrid_cortex.py`, `assistant_mode.py`, `reminders.py`, `motor.py`, `homeostasis.py`: merge completo de `self_identity` e `meme_state`, limpeza de arquivos obsoletos no fallback Windows (`merge=False`), clamp e resiliência por entrada em `EpisodicMemory`, leitura correta de `self_identity.favorites()` em `BrowserCuriosityEngine`, busca vetorial agrupada por `(model, dim)` com teto lexical `0.45`, desligamento seguro de `HybridCortexService`, `_idle_sec` cumulativo + reset diário em `AssistantDirector` e validação finita de epoch em `ReminderManager`.
  - `cuda_driver.py`, `cuda_loader.py`, `vram_orchestrator.py`, `nervous_system.py`, `cuda_brain_backend.py`: retenção de cookies `add_dll_directory`, `RLock` em `NativeCUDACortex`, tratamento `[N/A]` no `nvidia-smi`, TTL de retentativa em falhas de probe, persistência de `neurogenesis_factor`, `set_recording()` thread-safe e encaminhamento completo de métodos em `CUDABrainBackend`.
- **Desktop Runtime, UI & Android Runtime/Paridade:**
  - Desktop (`app.py`, `sessao.py`, `persistence.py`, `pet_computer_service.py`, `screen_service.py`, `focus_timer.py`, `inventory_ctl.py`, `tab_*.py`): preservação de `audio_selected_ids=[]`, `apply_notebook_theme` sincronizando extras visuais, `schedule_teleport_hide` no `PawMindApp` (não aborta ao fechar o diálogo), foco com pausar/retomar/resetar, encerramento completo de janelas/sinais/timers sem vazamentos, guarda anti-duplo envio no Chat, resolução segura de `install_cuda_accelerator.ps1`, sincronização de Jetpack ao editar/resetar visual e validação real de `is_autostart_enabled()`.
  - Android (`android_brain.py`, `PetService.java`, `PetVoiceEngine.java`, `WidgetActionReceiver.java`, `QrScannerActivity.java`, `PetMemeOverlay.java`, `GameOverlayHost.java`, `BugHuntOverlay.java`, `SlingshotGameOverlay.java`, `FunArcadeActivity.java`, `TeleportActivity.java`, `PetStudioActivity.java`, `BrainTricksActivity.java`): `has_stars` em `tick_light`, `custom_name` + `invalidateCache()` no Teletransporte, encerramento garantido do `buddyBrain` do Modo Duo em `onDestroy()`, lip-sync real no `PetView`, restauração de `auto_backpack`, suporte a `notebook_theme:` em cartões e `fireworks`/`random_accessory` na roleta, fechamento não-bloqueante da câmera QR, clamp nas 4 bordas em `PetMemeOverlay`, rotação segura de overlays de jogos e remoção de XP duplicado no Pet Studio.
- **Empacotamento & Scripts (`build.gradle`, `install_cuda_accelerator.ps1`, `build_portable_zip.py`, `PawMind.spec`, `build_exe.ps1`):**
  - Corrigida dependência faltante `typing_extensions` no ZIP portátil (restaurando detecção de música Spotify/YouTube via `winrt.windows.media.control`), remoção de binários não usados (`QtOpenGL`, `glue`, `metatypes`) reduzindo o ZIP portátil em `~2,8 MB` (`86,88 → 84,14 MB`), verificação automática de `QtMultimedia`/`QtNetwork`/`winrt` no boot isolado e no `.exe`, inclusão de `LICENSE` e `NOTICE.md` no `.exe`, validação de `>=100` memes `.webp` por personagem e suporte a versões semver flexíveis + APKs assinados/não-assinados em `build.gradle`.

## [1.4.1] — 2026-12-11

### Corrigido (Anatomia Furry dos Fones de Ouvido PC + Android)
- **Fones Anatômicos Sobre as Orelhas Reais (`fone_gamer` e `juba_neon` no PC e Android):**
  - Substituído o encaixe lateral em altura de bochecha por geometria anatômica dedicada por espécie em `FURRY_RIGS` (`desktop/pawmind/body/furry_face.py`) e `furryEarRig()` (`android/.../PetView.java`): conchas acústicas acolchoadas anguladas diretamente sobre as orelhas reais de **Palacio** (guaxinim), **Dokkie** (husky), **Delphy** (raposa chef, com arco contornando a base do chapéu), **Luke** (dragão, com inclinação acompanhando as orelhas e arco passando abaixo dos chifres), **Lupy** e pets customizados do Estúdio.
  - Arco ergonômico acolchoado acompanhando a curva do topo da cabeça com dobradiças metálicas, anel luminoso fechado e travamento total no pivô da cabeça durante dança, caminhada e inclinação.
  - Adicionado teste automatizado de regressão `test_fone_gamer_alinha_nas_orelhas_furry` em `desktop/tests/test_aparencia.py`.

## [1.4.0] — 2026-12-10

### Corrigido & Melhorado (Revisão Completa PC + Android + Empacotamento + Segurança)
- **Núcleo Cognitivo & Persistência Compartilhados (47 módulos idênticos PC ↔ Android):**
  - `core/nervous_system.py`: corrigido escopo dos métodos `to_state_dict()`, `save()`, `load()` e `_load_locked()` dentro de `LIFBrain` (impedindo queda para stubs vazios) e proteção contra perda de estado neural.
  - `core/unified_backup.py`: corrigidos atributos reais de `AutobiographicalTimeline.MAX_ITEMS` e `HomeostaticPlasticityEngine` (`growth_steps`, `stability_index`, `neurogenesis_factor`), merge estruturado de `anim_affinity`/`attention_profile`/`skill_tree` e preservação atômica de subdiretórios (`memes/`, `self_modules/`) em `apply_brain_files_atomic`.
  - `core/self_module_forge.py`: endurecimento da sandbox AST contra escape por introspection/dunders, atributos perigosos e `open`/`__import__` indiretos, mantendo execução segura dos módulos autônomos.
  - `core/reminders.py`, `core/ai_chat.py`, `core/pet_computer.py`, `core/media_classifier.py`, `core/vision_context.py`: correção de recorrência `weekdays`/`every_min`, reset automático do circuit-breaker Ollama ao redescobrir modelos, suporte completo ao handler `/moedas`, distinção precisa de vídeos (VLC `.mp4` e plataformas de vídeo como Netflix) vs. música e limites de palavra (`\b`) no filtro de privacidade de janelas sensíveis (evitando falsos positivos como `"Otherwise - Soldiers"` enquanto protege `"Wise -"` / `wise.com`).
- **Desktop Windows (Ciclo de Vida, Áudio/Voz, Sensores & UI):**
  - `plataforma/audio_router.py` (`VolumeGuard`), `plataforma/single_instance.py`, `paths.py`, `body/toy.py`: garantia rigorosa de restauração do volume original do sistema após sussurros/gritos, ativação idempotente da guarda de instância única, cache sensível a variáveis de ambiente em `paths.py` e proteção de atributos opcionais em `toy.py`.
  - Proteção de `HideBehindController` manual, `is_external_audio_playing()`, `ScreenService.rescue_entities()` e limpeza de avisos estáticos em todo o projeto (`0` avisos `pyflakes`).
- **Android (Paridade Cognitiva, Memória RAM <= 8 GB, Estabilidade & Ciclo de Vida):**
  - `android_brain.py`: `gc.collect()` antes da reconstrução em `downgrade_ram_profile`, fechamento seguro de conexões SQLite (`vector_memory`) em `reload_from_disk` e `free_expression_api`, persistência completa de `self_identity`/`meme_engine`/`module_forge`, ações espontâneas completas (`interactive_card`, `meme_card`, `desktop_postit`, `free_expression`), `triggered_action` nunca nulo no chat e ação `toggle_extra` na Mochila.
  - Hardening em 22 arquivos Java + `AndroidManifest.xml`: `DeviceRamGuard` exigindo `>= 7200 MB` + ABI 64-bit para o perfil `android_8gb`, `PetService` com `tickGen` anti-duplicação, resposta a `onTrimMemory` com limpeza de cache e downgrade seguro de RAM, `PetMemeOverlay` com decodificação em background + `inSampleSize`, `SoundEngine` fora da UI thread, `PetVoiceEngine`/`QrScannerActivity`/`ProtestView` sem vazamentos de recursos ou janelas, `MemoryActivity` com suporte completo v2 (`pawmind`) e preservação de `vector_rag.db`/`memes`/`self_modules`, `PetView` com temas `aurora`/`vaporwave` e ajuste labial do Luke, `CareActivity`/`BackpackShopActivity`/`MainActivity`/`BrainTricksActivity`/`EmotionDebugActivity`/`ProgressionActivity`/`PetStudioActivity` atualizados para o padrão v7 (`14` neuromoduladores, `48` conquistas, `30` acessórios liberados).
- **Empacotamento, CI & Auditoria de Segurança:**
  - `tools/build_portable_zip.py`: detecção dinâmica da versão Python (`._pth`/DLL), instalação em `runtime/python/Lib/site-packages/` com DLLs `pywin32_system32` copiadas junto ao `python.exe` e verificação automatizada de imports (`win32gui`, `win32api`, `win32process`, `pywintypes`, `PySide6`, `numpy`, `psutil`) + boot isolado com `PATH` mínimo limpo e decodificação UTF-8 segura.
  - `tools/audit_clean_repo.py`, `desktop/pyproject.toml`, `docs/ci-templates/*`, `android/tests/conftest.py`: atualização de metadados, remoção de literais internos desnecessários e cobertura expandida de testes de regressão (`test_v140_audit_fixes.py` e `test_v140_android_audit.py`).

## [1.3.0] — 2026-12-10

### Adicionado & Melhorado (Sentidos de Tela & Música, Caminhada 60 FPS, Jetpack v2, Curiosidade Web & 500 Memes Temáticos)
- **500 memes em imagem `300×300` por universo temático (`100` por personagem no PC e Android):** Luke Cyberpunk Neon, Palacio Retro Arcade/D&D/Praia, Lupy Synthwave DJ, Dokkie Aurora Boreal Ártica e Delphy Maker 3D/Confeitaria.
- **Retorno de Memes na Tela, Post-its e Placas (`ImageThing`, `NoteThing`, `SignThing`/`FlagThing`):** reativados por padrão com controle amigável e bloqueio automático em jogos/foco/tela cheia.
- **Visão de Tela, Audição Musical & Bloqueio da Caixa de Música:** reação corporal contínua ao ritmo/música externa e bloqueio automático da Caixa de Música quando já há áudio externo tocando.
- **Caminhada `60 FPS` + Jetpack v2 com Auto-Retirada + Curiosidade Web Anti-Jogo (`core/browser_curiosity.py`):** movimento suave com *ease-in/out*, decolagem/pouso amortecidos, guarda automática após `22s` ocioso e buscas HTTPS em allowlist apenas fora de jogos.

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

## [1.0.1] — 2026-12-10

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
