# Nexus Intelligence

Plataforma modular de inteligência artificial baseada em modelos de pesos abertos, com evolução planejada para memória, conhecimento, agentes e ferramentas. O projeto permanece separado do APK Nexus principal.

## Objetivo
Construir uma plataforma que possa usar diferentes runtimes e modelos sem dependência obrigatória de APIs comerciais. O APK será um cliente; modelos, credenciais e dados permanecerão no backend/servidor.

## Princípios
- **Núcleo leve:** manter FastAPI e o adaptador atual como base.
- **Módulos opcionais:** adicionar runtime, memória vetorial, RAG e agentes somente quando necessários.
- **Segurança:** segredos apenas no backend; nunca incluir chaves no APK ou no Git.
- **Evolução gradual:** validar cada fase antes de adicionar complexidade.
- **Transparência:** documentar limitações, custos e licenças do código e dos modelos.

## Estado atual
Já existe:
- API FastAPI com endpoints de saúde, status, chat e gerenciamento de conversas.
- Adaptador HTTP para endpoint compatível com OpenAI Chat Completions.
- Memória relacional opcional para histórico e contexto, compatível com PostgreSQL.
- Testes automatizados de persistência, retomada de contexto e isolamento.
- Configurações opcionais de implantação com Docker/Ollama (CPU) e Docker/vLLM (GPU), ainda não executadas em hardware real.

Ainda falta:
- Configurar um banco PostgreSQL persistente no serviço Render.
- Política configurável de retenção, exportação e backups automatizados.
- Memória semântica de fatos e preferências, RAG e agentes.
- Autenticação multiusuário completa e integração com o APK Nexus.

## Arquitetura modular
| Necessidade | Opção candidata |
|---|---|
| Runtime de modelo | Ollama ou llama.cpp |
| Memória de conversa | PostgreSQL com SQLAlchemy |
| Memória semântica | Chroma |
| Ingestão e RAG | LlamaIndex |
| Orquestração de agentes | LangGraph |

## Memória persistente
A primeira versão salva o histórico de conversas e envia as últimas mensagens como contexto ao modelo. Para ativá-la no serviço, configure MEMORY_ENABLED=true e DATABASE_URL com uma conexão PostgreSQL persistente. O armazenamento local do Render gratuito não deve ser tratado como permanente. Veja a documentação da memória em docs/conversation-memory.md.

A memória de conversa não é ainda uma memória semântica que extrai fatos ou preferências. Essa capacidade será desenvolvida em uma fase posterior.

## Documentação
- Arquitetura modular: docs/modular-architecture.md
- Perfis de recursos e execução: docs/resource-profiles.md
- Roteiro de implementação: docs/implementation-roadmap.md
- Arquitetura inicial: docs/architecture.md
- Memória persistente: docs/conversation-memory.md
- Implantação opcional com Ollama (CPU): deploy/ollama/README.md
- Implantação de referência com vLLM (GPU): deploy/vllm/README.md

## Desenvolvimento
Recomendado Python 3.11 ou superior.
1. Crie um ambiente virtual.
2. Instale backend/requirements.txt.
3. Configure as variáveis necessárias no ambiente do backend.
4. Execute a partir da pasta backend: uvicorn app.main:app --reload
A documentação interativa ficará disponível em /docs.

## Custos e disponibilidade
O código e bibliotecas open source podem ser usados sem taxa de licença, respeitando suas licenças. Isso não torna gratuitos ou ilimitados GPU, servidores, energia, armazenamento, tráfego ou disponibilidade contínua. Ambientes gratuitos possuem cotas e sessões limitadas. Nenhum serviço pago deve ser contratado ou iniciado sem autorização explícita.

## Segurança
Não publique arquivos .env, tokens, senhas ou chaves privadas. Não exponha a API publicamente sem HTTPS, autenticação, limites de uso, monitoramento e proteção contra abuso. Ações de agentes deverão exigir permissões explícitas e confirmação humana quando forem externas ou sensíveis.

## Modo de demonstração
É possível testar a API e o fluxo de conversa sem instalar Ollama nem baixar pesos. Habilite explicitamente DEMO_MODE=true no ambiente do backend. Consulte GET /v1/status para ver o modo ativo. O modo de demonstração não simula inteligência real nem substitui o teste com um modelo conectado.

## Publicação da demonstração no Render
O serviço Render usa autenticação HTTP Basic e pode suspender após inatividade no plano gratuito. Defina credenciais fortes e exclusivas no painel. O endpoint /health fica público para a verificação da plataforma; as demais rotas exigem autenticação. O plano gratuito pode demorar para acordar após períodos de inatividade.

Para memória persistente, configure também MEMORY_ENABLED=true e DATABASE_URL para um PostgreSQL gerenciado e durável. Não use o disco efêmero do serviço Render como banco de memória.
