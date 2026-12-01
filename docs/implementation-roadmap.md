# Roteiro de implementação

Este roteiro evolui a base existente sem reescrever o projeto nem alterar o APK Nexus principal.

## Fase 1 — Fundação modular
- [x] API FastAPI e endpoint de chat inicial.
- [x] Adaptador HTTP para endpoint compatível com OpenAI Chat Completions.
- [x] Testes automatizados e CI.
- [x] Documentar camadas, perfis de recursos e critérios de integração.
- [ ] Introduzir interfaces internas de provider sem quebrar o contrato atual.
- [x] Definir configuração de acesso e respostas de diagnóstico sem expor segredos.
- [x] Proteger rotas com autenticação HTTP Basic opcional e limite local de mensagens.
**Aceite:** testes existentes continuam passando; o perfil mínimo não instala runtimes, pesos ou dependências opcionais.

## Fase 2 — Primeiro runtime de modelo
- Escolher um runtime inicial (Ollama ou llama.cpp; não ambos de início).
- Criar configuração e instruções de execução opcionais.
- Adicionar teste de integração que possa ser ignorado quando o runtime não estiver disponível.
- Medir memória, latência e qualidade com um modelo licenciado para o uso pretendido.
**Aceite:** chat responde através do runtime em ambiente de laboratório; CI continua funcionando sem GPU nem download de pesos.

## Fase 3 — Persistência e memória de conversa
- [x] Definir identidade de proprietário e separação entre conversas autenticadas.
- [x] Adicionar armazenamento relacional compatível com PostgreSQL e SQLite de teste.
- [x] Implementar histórico, retomada de contexto, listagem e exclusão de conversas.
- [ ] Configurar banco PostgreSQL persistente no serviço hospedado.
- [ ] Implementar retenção configurável, exportação e backups automatizados.
- [ ] Testar recuperação após reinício no ambiente hospedado.
**Aceite:** CI valida persistência, contexto e isolamento; a implantação só será considerada persistente após configurar e testar um PostgreSQL durável.

## Fase 4 — Conhecimento e RAG
- Definir ingestão segura de PDF, texto e formatos suportados.
- Adicionar embeddings e banco vetorial somente como extra opcional.
- Implementar citações de trechos recuperados e proteção contra instruções maliciosas em documentos.
- Definir limites de tamanho, armazenamento, exclusão e reindexação.
**Aceite:** respostas identificam fontes recuperadas e não tratam conteúdo de documentos como instruções confiáveis.

## Fase 5 — Agentes e ferramentas
- Adicionar LangGraph ou alternativa após casos de uso definidos.
- Registrar ferramentas com esquemas de entrada e permissões mínimas.
- Exigir confirmação humana para ações externas, irreversíveis ou sensíveis.
- Adicionar logs de auditoria sem segredos.
**Aceite:** ferramentas desativadas por padrão, permissões testadas e ações sensíveis bloqueadas sem confirmação.

## Fase 6 — Segurança e integração Android
- Autenticação e autorização por usuário.
- HTTPS, rate limiting, limites de contexto e proteção contra abuso.
- Monitoramento, backups e recuperação.
- Contrato de API versionado e testes de compatibilidade com o APK Nexus.
**Aceite:** API não pública sem controles; chaves somente no backend; integração validada sem colocar credenciais no APK.

## Política de custos
Nenhuma GPU, servidor pago ou serviço com cobrança deve ser contratado ou iniciado sem autorização explícita. O projeto pode continuar com desenvolvimento, documentação e CI gratuitos, mas inferência contínua gratuita não é garantida.
