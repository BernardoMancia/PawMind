# Privacidade & Segurança — PawMind

O **PawMind** foi projetado com privacidade local em primeiro lugar (*local-first*):

1. **Memórias e Dados 100% Locais (Nunca no Git):**
   - Toda memória aprendida do cérebro neural, episódios, preferências, histórico de conversas, lembretes (`reminders.json`), memes gerados e configurações ficam exclusivamente fora do repositório, em `%LOCALAPPDATA%\PawMind\memory\` (ou na pasta escolhida via `PAWMIND_DATA_DIR` no modo portátil) e no armazenamento privado do aplicativo no Android.
   - Áudios de treinamento de voz e modelos locais ficam fora do repositório (`.gitignore` + `tools/audit_clean_repo.py` bloqueiam qualquer arquivo de memória, voz treinada, credencial ou `.env` antes de commits e builds portáteis).
2. **IA, Voz e Microfone Sob Seu Controle:**
   - **Voz offline PT-BR (Desktop):** opera localmente via **F5-TTS PT-BR em GPU NVIDIA** (quando um modelo treinado do personagem está instalado localmente), **Piper Neural PT-BR** e **SAPI5** nativo do Windows (reprodução Win32 `waveOut`), com `VolumeGuard` restaurando o volume original após sussurros e gritos.
   - **Voz online opcional (`edge-tts`):** desativada por padrão; se você escolher explicitamente o motor `edge-tts`, apenas o texto da fala atual é enviado ao serviço de síntese.
   - **Voz no Android:** usa exclusivamente o motor nativo **Android TTS** do aparelho.
   - **Microfone opt-in:** desligado por padrão; quando habilitado no Desktop, processa transcrição localmente (`faster-whisper`) com supressão automática enquanto o mascote fala.
   - **Chat IA:** suporta **Ollama 100% local** (`127.0.0.1:11434`) ou provedores externos apenas se você configurar sua própria chave de API. As chaves são armazenadas exclusivamente criptografadas via **DPAPI** (Windows) ou **AndroidKeyStore** (Android) — o app recusa salvar chaves em texto puro caso o cofre do sistema falhe, e bloqueia envio de chaves por `http://` remoto não criptografado.
3. **Consultas de Rede Opcionais e Permissões:**
   - **Notícias PT-BR (RSS):** consulta apenas os feeds HTTPS escolhidos pelo usuário no Radar de Notícias (com validação contra SSRF e limite de tamanho).
   - **Clima e Cotações (Notebook PawOS):** quando consultados, acessam apenas **Open-Meteo** (previsão do tempo) e APIs públicas de cotação em BRL (USD/EUR/BTC).
   - **Curiosidade no Navegador (Desktop):** opcional e desligada durante jogos; abre pesquisas no navegador padrão apenas quando habilitada.
   - **Câmera (Android — `CAMERA`):** usada exclusivamente sob demanda para ler o **QR Code** de sincronização Wi-Fi criptografada (LAN Sync) com o PC; nenhuma foto ou vídeo é gravado ou enviado.
   - **Acesso de Uso de Apps (Android — `PACKAGE_USAGE_STATS`):** permissão opcional usada apenas localmente para lembretes de pausas conscientes.
   - **Visão de Tela e Mídia (Desktop):** toda percepção de janela ativa, mídia e áudio do sistema pode ser ligada ou desligada individualmente na Central PawMind, com filtro *fail-closed* para janelas sensíveis (bancos, senhas, abas anônimas).
4. **Telemetria Local de Monitoramento (100% Opt-in no Desktop):**
   - Por padrão, **nenhuma** telemetria ou log externo é enviado. Usuários avançados que configurarem explicitamente `.env` / variáveis de ambiente (`PAWMIND_CENTRAL_MONITOR=1`, `CENTRAL_LOGS_ROOT` e, opcionalmente, `CENTRAL_API_URL` + `CENTRAL_APP_TOKEN`) ativam gravação local em SQLite (`logs.db`), manifesto `central-app.json` e heartbeats/eventos no seu próprio servidor de monitoramento. Nenhuma URL, token ou IP vem pré-configurado no repositório.
5. **Auto-Evolução Segura (`SelfModuleForge`):**
   - Módulos de aprendizado gerados pelo mascote passam obrigatoriamente por validação AST estrita (`SafeModuleValidator`) — bloqueando rede, subprocessos, sistema de arquivos, *pattern matching* (`match`/`case`), exceções em grupo e bombas de formatação — além de limites de tempo, passos e profundidade via `sys.settrace`.
6. **Versão Online & Contato:**
   - Esta política também está disponível em [https://manciastudios.com/policies/pawmind/](https://manciastudios.com/policies/pawmind/).
