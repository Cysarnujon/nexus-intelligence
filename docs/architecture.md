# Arquitetura inicial

## Componentes

1. **API (FastAPI):** recebe solicitações e valida os dados.
2. **Adaptador de modelo:** envia mensagens a um endpoint compatível com OpenAI Chat Completions, hospedado em infraestrutura escolhida pelo operador.
3. **Memória:** histórico de conversas e, futuramente, recuperação de documentos (RAG).
4. **Agentes:** módulos especializados coordenados pelo backend.
5. **Ferramentas:** integrações com permissões explícitas e registro de ações.
6. **Cliente Nexus:** integração futura por HTTPS; nenhuma chave de modelo ficará no APK.

## Fluxo atual

Cliente → `POST /v1/chat` → adaptador HTTP → endpoint de modelo configurado → resposta.

## Estado da versão 0.2

Implementados:
- `GET /` e `GET /health`.
- `POST /v1/chat` com validação do texto.
- Adaptador para endpoint compatível com OpenAI Chat Completions.
- Tratamento de configuração ausente, timeout e falhas do servidor de modelo.
- Testes automatizados básicos e workflow de CI.

Ainda não implementados:
- Pesos/modelo hospedados pelo próprio projeto.
- Memória persistente, RAG e agentes.
- Autenticação de usuários, rate limiting e painel administrativo.
- Integração com o APK Nexus.

## Configuração do modelo

Defina no ambiente do backend:
- `MODEL_CHAT_COMPLETIONS_URL`: URL completa do endpoint `/v1/chat/completions`.
- `MODEL_NAME`: identificador do modelo aceito pelo servidor.
- `MODEL_API_KEY`: opcional; mantenha o segredo apenas no servidor.
- `MODEL_TIMEOUT_SECONDS`: tempo máximo de espera.

O adaptador usa um protocolo compatível; isso não significa que um modelo esteja incluído ou que o servidor esteja hospedado. Para independência real, o endpoint deverá apontar para uma instância executada em infraestrutura controlada pelo projeto.

## Segurança

- Não coloque chaves no APK, frontend, documentação ou Git.
- Não exponha o backend publicamente sem autenticação, limites de uso e HTTPS.
- Use apenas modelos e pesos cuja licença permita o uso pretendido.
- Ações externas de agentes exigirão autorização explícita.
