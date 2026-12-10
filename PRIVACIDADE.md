# Privacidade & Segurança — PawMind

O **PawMind** foi projetado com privacidade local em primeiro lugar (*local-first*):

1. **Memórias e Dados 100% Locais (Nunca no Git):**
   - Toda memória aprendida do cérebro neural, episódios, preferências, histórico de conversas, lembretes (`reminders.json`) e configurações ficam exclusivamente fora do repositório, em `%LOCALAPPDATA%\PawMind\memory\` (ou na pasta escolhida via `PAWMIND_DATA_DIR` no modo portátil) e no armazenamento privado do aplicativo no Android.
   - O repositório inclui bloqueio explícito no `.gitignore` e auditoria automatizada (`tools/audit_clean_repo.py`) para garantir que **nenhum arquivo de memória aprendida, credencial ou dado pessoal** seja enviado ao Git.
2. **IA, Voz e Microfone Sob Seu Controle:**
   - **Voz offline PT-BR:** opera localmente via Piper Neural PT-BR e SAPI5 nativo do Windows (reprodução Win32 `waveOut`), com `VolumeGuard` restaurando o volume original após sussurros e gritos.
   - **Microfone opt-in:** desligado por padrão; quando habilitado, processa transcrição localmente (`faster-whisper`) com supressão automática enquanto o mascote fala.
   - **Chat IA:** suporta Ollama 100% local (`127.0.0.1:11434`) ou provedores externos apenas se você configurar sua própria chave de API (armazenada com proteção DPAPI no Windows / AndroidKeyStore no Android, jamais versionada).
3. **Visão de Tela e Permissões Granulares:**
   - Toda percepção de janela ativa, mídia, áudio do sistema e clima pode ser ligada ou desligada individualmente na Central PawMind.
4. **Auto-Evolução Segura (`SelfModuleForge`):**
   - Módulos de aprendizado gerados pelo mascote passam obrigatoriamente por validação AST estrita (`SafeModuleValidator`), bloqueando acesso a rede, subprocessos e sistema de arquivos.
