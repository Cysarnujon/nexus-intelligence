# Arquitetura modular do Nexus Intelligence

## Objetivo

Evoluir a fundação FastAPI existente para uma plataforma de IA completa, sem instalar ou executar todos os componentes ao mesmo tempo. O projeto deve permanecer independente do APK Nexus principal.

## Princípios

1. **Núcleo pequeno:** FastAPI, validação, configuração e adaptadores ficam no núcleo.
2. **Integrações opcionais:** memória vetorial, RAG e agentes são adicionados somente quando necessários.
3. **Provedor substituível:** a API não deve depender diretamente de um fornecedor ou runtime específico.
4. **Processamento separado:** o APK funciona como cliente; modelos e dados ficam no backend/servidor.
5. **Segurança por padrão:** segredos apenas no servidor; ferramentas externas começam desativadas e exigem permissões.
6. **Custo transparente:** software aberto não significa hospedagem, GPU ou armazenamento gratuitos.

## Camadas

| Camada | Responsabilidade | Estado |
|---|---|---|
| API FastAPI | Endpoints, validação e respostas | Fundação existente |
| Provider de modelo | Interface comum para modelos OpenAI-compatible e runtimes próprios | Adaptador HTTP existente; abstração futura |
| Runtime de inferência | Executar os pesos do modelo | Não implantado |
| Memória de conversa | Histórico persistente por usuário/conversa | Planejado |
| Conhecimento (RAG) | Ingestão, indexação e recuperação de documentos | Planejado |
| Agentes | Planejamento e fluxos com estado | Planejado |
| Ferramentas | Ações externas com permissões e auditoria | Planejado |
| Identidade e segurança | Autenticação, autorização, limites e auditoria | Planejado |
| Cliente Android | Consome a API por HTTPS | Integração futura |

## Fluxo lógico

Cliente Nexus → API autenticada → orquestração → provider de modelo → runtime configurado.

Quando habilitados, memória e recuperação de conhecimento fornecem contexto à orquestração. Agentes só podem chamar ferramentas explicitamente registradas e autorizadas.

## Componentes candidatos

As dependências abaixo são opcionais e não devem ser instaladas todas no núcleo:

- **Ollama:** runtime simples para modelos locais e API HTTP.
- **llama.cpp:** alternativa de inferência eficiente, especialmente para modelos quantizados.
- **Chroma:** armazenamento vetorial opcional para recuperação semântica.
- **LlamaIndex:** ferramentas de ingestão e recuperação de documentos.
- **LangGraph:** orquestração de agentes e fluxos com estado.

A escolha final deve considerar licença do código, licença do modelo/pesos, compatibilidade, manutenção, recursos e testes. Não incorporar código de terceiros copiando repositórios inteiros sem revisão.

## Perfis de execução

### Perfil mínimo
- FastAPI e adaptador atual.
- Sem banco vetorial, agentes ou runtime embutido.
- Adequado para CI, desenvolvimento da API e testes sem inferência.

### Perfil de laboratório
- API + um runtime de modelo escolhido.
- Executado apenas quando houver máquina compatível ou cota gratuita disponível.
- Não promete disponibilidade contínua.

### Perfil completo
- API, runtime, banco persistente, RAG e agentes.
- Só ativar os módulos necessários.
- Requer dimensionamento, segurança operacional, backups e monitoramento.

## Regras de segurança

- Nunca colocar tokens, senhas ou chaves no APK, frontend, notebooks públicos ou Git.
- Não publicar endpoints de inferência sem HTTPS, autenticação, rate limiting e monitoramento.
- Não permitir que agentes executem ações destrutivas ou externas sem autorização explícita.
- Isolar arquivos enviados por usuários e limitar tamanho, tipo e tempo de processamento.
- Registrar ações de ferramentas sem registrar segredos ou conteúdo sensível desnecessário.
- Aplicar limites de contexto, tamanho de arquivo e tempo de execução.

## Critérios para aceitar um novo componente

1. Resolve uma necessidade concreta da fase atual.
2. Tem licença e dependências verificadas.
3. Não aumenta o núcleo sem necessidade.
4. Possui testes automatizados ou teste de integração reproduzível.
5. Tem configuração desativada por padrão quando envolver serviço externo.
6. Documenta consumo aproximado, persistência, backup e limitações.
