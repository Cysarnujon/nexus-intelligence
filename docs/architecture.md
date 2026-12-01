# Arquitetura inicial

## Componentes planejados

1. **API (FastAPI):** recebe solicitações dos clientes e aplica autenticação, validação e limites.
2. **Camada de modelos:** conecta modelos de pesos abertos por meio de um adaptador substituível.
3. **Memória:** histórico de conversas e, futuramente, recuperação de documentos (RAG).
4. **Agentes:** módulos especializados coordenados pelo backend.
5. **Ferramentas:** integrações com permissões explícitas e registro de ações.
6. **Cliente Nexus:** integração futura por HTTPS; nenhuma chave de provedor ficará no APK.

## Fluxo futuro

Cliente → API segura → orquestrador → modelo e/ou memória/ferramentas → resposta.

## Estado desta versão

Somente a estrutura inicial e os endpoints `/` e `/health` estão implementados. Autenticação, persistência, seleção de modelo, RAG, agentes e integração Android ainda não foram implementados.

## Decisões de segurança

- Configurações sensíveis ficam em variáveis de ambiente no servidor.
- O cliente não recebe credenciais de provedores.
- Ferramentas com efeitos externos exigirão autorização e validação.
- Modelos e bibliotecas serão avaliados individualmente quanto à licença, segurança e requisitos de hardware.
