# Perfis de recursos e execução

## Objetivo

Manter o Nexus Intelligence leve por padrão. O consumo mais alto normalmente vem dos pesos do modelo e do runtime de inferência; bibliotecas de API e orquestração costumam representar uma parcela menor, mas o consumo real deve ser medido.

## Onde cada parte deve executar

| Componente | Local recomendado | Observação |
|---|---|---|
| APK Nexus | Celular | Apenas interface e chamadas HTTPS |
| FastAPI | Backend/servidor | Não precisa carregar pesos do modelo |
| Ollama ou llama.cpp | Máquina que executa o modelo | Instalar apenas um runtime por vez no início |
| Chroma | Backend com armazenamento persistente | Ativar quando houver RAG/memória semântica |
| LlamaIndex | Backend | Instalar apenas para ingestão e recuperação de documentos |
| LangGraph | Backend | Instalar quando houver agentes/fluxos reais |

O celular do usuário não deve hospedar a pilha completa. O notebook pessoal de baixa memória também não deve ser tratado como servidor de inferência.

## Perfis

### Minimal (padrão)
- Dependências atuais de FastAPI.
- Sem Ollama, Chroma, LlamaIndex ou LangGraph como dependências obrigatórias.
- Usado em testes, CI e desenvolvimento da API.

### Model lab (opcional)
- Um runtime de inferência por vez.
- Um modelo pequeno e compatível com os recursos disponíveis.
- Execução temporária em máquina própria ou ambiente gratuito com cotas.
- Sem promessa de serviço 24/7.

### Knowledge (opcional)
- Adicionar ingestão de documentos e armazenamento vetorial somente após definir formatos, limites, retenção e estratégia de backup.

### Agents (opcional)
- Adicionar orquestração somente após definir ferramentas, permissões, confirmação humana e trilha de auditoria.

## Regras para evitar peso desnecessário

1. Não adicionar dependências opcionais ao `backend/requirements.txt` principal.
2. Preferir arquivos extras de dependências por recurso quando a implementação começar.
3. Não baixar pesos de modelos durante a instalação do backend ou nos testes de CI.
4. Não iniciar runtime de inferência automaticamente em ambientes de desenvolvimento.
5. Não executar todos os serviços Docker por padrão.
6. Medir RAM, CPU, armazenamento, tempo de inicialização e latência antes de escolher um perfil maior.

## Custos

Código e bibliotecas open source podem ser usados sem taxa de licença, respeitando suas licenças. GPU, servidor, energia, armazenamento, tráfego e disponibilidade contínua podem gerar custos. Ambientes gratuitos têm cotas, filas, limites de sessão e disponibilidade variável.
