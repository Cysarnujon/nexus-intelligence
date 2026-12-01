# Nexus Intelligence

Plataforma modular de inteligência artificial baseada em modelos de pesos abertos, com evolução planejada para memória, conhecimento, agentes e ferramentas. O projeto permanece separado do APK Nexus principal.

## Objetivo

Construir uma plataforma que possa usar diferentes runtimes e modelos sem dependência obrigatória de APIs comerciais. O APK será um cliente; modelos, credenciais e dados permanecerão no backend/servidor.

## Princípios

- **Núcleo leve:** manter FastAPI e o adaptador atual como base.
- **Módulos opcionais:** adicionar runtime, memória vetorial, RAG e agentes somente quando necessários.
- **Segurança:** segredos apenas no backend; nunca incluir chaves no APK ou no Git.
- **Evolução gradual:** validar cada etapa antes de adicionar complexidade.
- **Transparência:** documentar limitações, custos e licenças do código e dos modelos.

## Estado atual

Já existe:
- API FastAPI com `GET /`, `GET /health` e `POST /v1/chat`.
- Adaptador HTTP para endpoint compatível com OpenAI Chat Completions.
- Testes automatizados básicos e GitHub Actions.
- Configurações opcionais de implantação com Docker/Ollama (CPU) e Docker/vLLM (GPU), ainda não executadas em hardware real.
- Notebook experimental para testar um modelo em ambiente temporário.

Ainda não existe:
- Modelo conectado e hospedado permanentemente pelo projeto.
- Memória persistente, RAG ou agentes implementados.
- Autenticação básica por ambiente e limite local por IP no endpoint de chat.
- Autenticação multiusuário, rate limit compartilhado e painel administrativo.
- Integração com o APK Nexus.

## Arquitetura modular

A API é o núcleo. Os componentes abaixo são candidatos opcionais, não dependências obrigatórias instaladas em conjunto:

| Necessidade | Opção candidata |
|---|---|
| Runtime de modelo | Ollama ou llama.cpp |
| Memória semântica | Chroma |
| Ingestão e RAG | LlamaIndex |
| Orquestração de agentes | LangGraph |

A escolha será feita por fase, após revisar licenças, compatibilidade, manutenção, consumo e testes. Não baixar pesos de modelos durante a instalação do backend nem nos testes de CI.

## Documentação

- [Arquitetura modular](docs/modular-architecture.md)
- [Perfis de recursos e execução](docs/resource-profiles.md)
- [Roteiro de implementação e critérios de aceite](docs/implementation-roadmap.md)
- [Arquitetura inicial e configuração do modelo](docs/architecture.md)
- [Implantação opcional com Ollama (CPU)](deploy/ollama/README.md)
- [Implantação de referência com vLLM (GPU)](deploy/vllm/README.md)

## Desenvolvimento

Recomendado Python 3.11 ou superior.

1. Crie um ambiente virtual.
2. Instale as dependências de `backend/requirements.txt`.
3. Configure as variáveis necessárias no ambiente do backend.
4. Execute a partir da pasta `backend`:

```bash
uvicorn app.main:app --reload
```

A documentação interativa ficará disponível em `/docs`.

## Custos e disponibilidade

O código e bibliotecas open source podem ser usados sem taxa de licença, respeitando suas licenças. Isso não torna gratuitos ou ilimitados GPU, servidores, energia, armazenamento, tráfego ou disponibilidade contínua. Ambientes gratuitos possuem cotas e sessões limitadas. Nenhum serviço pago deve ser contratado ou iniciado sem autorização explícita.

## Segurança

Não publique arquivos `.env`, tokens, senhas ou chaves privadas. Não exponha a API publicamente sem HTTPS, autenticação, limites de uso, monitoramento e proteção contra abuso. Ações de agentes deverão exigir permissões explícitas e confirmação humana quando forem externas ou sensíveis.


## Modo de demonstração (sem baixar modelo)

É possível testar a API e o fluxo de conversa sem instalar Ollama nem baixar pesos. Habilite explicitamente a variável `DEMO_MODE=true` no ambiente do backend e inicie a API normalmente:

```bash
DEMO_MODE=true uvicorn app.main:app --reload
```

Consulte `GET /v1/status` para ver o modo ativo e envie uma mensagem para `POST /v1/chat`. O retorno identifica claramente `nexus-demo (simulado)` e informa que a resposta não veio de um modelo de IA. O modo de demonstração não simula inteligência real nem substitui o teste com um modelo conectado.

Por segurança, `DEMO_MODE` é falso por padrão. Se um modelo estiver configurado mas falhar, a API informa o erro em vez de esconder a falha usando uma resposta simulada. Esse modo não altera nem exige atualização do APK.


## Interface de demonstração no navegador

Com o backend iniciado em modo demo, abra `http://127.0.0.1:8000/demo`. A página usa a mesma origem da API, mostra o estado do serviço e permite enviar mensagens pelo navegador. Ela não precisa de Node, banco de dados, Ollama ou download de modelo.

Para iniciar localmente, a partir de `backend/`:

```bash
DEMO_MODE=true uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Em seguida, abra `http://127.0.0.1:8000/demo`. A página é servida pelo próprio FastAPI; não é um site público hospedado automaticamente. Para acesso externo seguro será necessária uma implantação com HTTPS e autenticação.


## Publicação da demonstração no Render

O arquivo `render.yaml` prepara um serviço gratuito de demonstração, com `DEMO_MODE=true`, autenticação obrigatória e verificação de saúde. Para publicar:

1. No Render, crie um novo Blueprint e conecte este repositório.
2. Antes de liberar o serviço, defina `ACCESS_USERNAME` e `ACCESS_PASSWORD` como variáveis secretas no painel.
3. Gere uma senha longa e exclusiva. Não a coloque no Git nem no APK.
4. O endpoint `/health` fica público para a verificação da plataforma; as demais rotas exigem HTTP Basic.
5. A rota `POST /v1/chat` tem limite local de 20 requisições por minuto por IP e processo.

**Limitações:** o limite é por processo e não substitui um gateway de proteção compartilhado em implantações com múltiplas instâncias. O plano gratuito pode suspender o serviço após inatividade, e a primeira abertura pode demorar. O armazenamento do serviço gratuito não deve ser usado como memória persistente. Esta implantação é apenas uma demonstração simulada; não hospeda um modelo de IA.
