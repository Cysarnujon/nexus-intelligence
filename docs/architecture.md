# Arquitetura inicial

## Componentes

1. **API (FastAPI):** recebe solicitações e valida os dados.
2. **Contrato de provider:** define a interface assíncrona comum para provedores de chat.
3. **Provider OpenAI-compatible:** implementação HTTP atual, compatível com endpoints Chat Completions.
4. **Memória:** histórico de conversas e, futuramente, recuperação de documentos (RAG).
5. **Agentes:** módulos especializados coordenados pelo backend.
6. **Ferramentas:** integrações com permissões explícitas e registro de ações.
7. **Cliente Nexus:** integração futura por HTTPS; nenhuma chave de modelo ficará no APK.

## Fluxo atual

Cliente → `POST /v1/chat` → função de compatibilidade `generate_reply` → contrato `ChatModelProvider` → `OpenAICompatibleProvider` → endpoint configurado → resposta.

O contrato permite adicionar outro provider no futuro sem alterar o contrato HTTP do endpoint de chat. Nesta etapa, apenas a implementação OpenAI-compatible está disponível.

## Estado da versão

Implementados:
- `GET /` e `GET /health`.
- `POST /v1/chat` com validação do texto.
- Contrato interno substituível para provedores de chat.
- Provider HTTP compatível com OpenAI Chat Completions.
- Tratamento de configuração ausente, timeout e falhas do servidor de modelo.
- Testes automatizados da API e do parsing do provider.
- Workflow de CI.

Ainda não implementados:
- Pesos/modelo hospedados permanentemente pelo projeto.
- Memória persistente, RAG e agentes.
- Autenticação de usuários, rate limiting e painel administrativo.
- Integração com o APK Nexus.

## Configuração do modelo

Defina no ambiente do backend:
- `MODEL_CHAT_COMPLETIONS_URL`: URL completa do endpoint `/v1/chat/completions`.
- `MODEL_NAME`: identificador do modelo aceito pelo servidor.
- `MODEL_API_KEY`: opcional; mantenha o segredo apenas no servidor.
- `MODEL_TIMEOUT_SECONDS`: tempo máximo de espera.

O provider usa um protocolo compatível; isso não significa que um modelo esteja incluído ou que o servidor esteja hospedado. Para independência real, o endpoint deverá apontar para uma instância executada em infraestrutura controlada pelo projeto.

## Segurança

- Não coloque chaves no APK, frontend, documentação ou Git.
- Não exponha o backend publicamente sem autenticação, limites de uso e HTTPS.
- Use apenas modelos e pesos cuja licença permita o uso pretendido.
- Ações externas de agentes exigirão autorização explícita.


## Modo de demonstração

O backend oferece um modo opcional controlado por `DEMO_MODE=true`. Quando não há endpoint/modelo configurado, o chat devolve uma resposta fixa que ecoa a mensagem e identifica explicitamente que é simulada. `GET /v1/status` informa se há modelo configurado, modo demo ou ausência de configuração. O modo fica desligado por padrão e não mascara falhas de um modelo já configurado.


## Interface web de demonstração

A página estática `backend/app/static/index.html` é servida pelo FastAPI em `GET /demo`. O navegador chama `GET /v1/status` e `POST /v1/chat` na mesma origem, sem CORS, Node ou dependências adicionais de frontend. O modo demo permanece explicitamente identificado como simulado.
