# Memória persistente de conversas

## O que esta etapa faz

- Salva conversas e mensagens em um banco relacional.
- Recupera as últimas mensagens antes de chamar o modelo.
- Permite listar, reabrir e excluir conversas.
- Separa dados pelo nome do usuário autenticado via HTTP Basic.
- Mantém a chave do provedor exclusivamente no backend.

Esta é memória de histórico/contexto. Ainda não é memória semântica de fatos, preferências ou conhecimento; essa será uma etapa posterior.

## Configuração do servidor

Configure no serviço:
- MEMORY_ENABLED=true
- DATABASE_URL: URL de conexão de um banco PostgreSQL persistente.
- MEMORY_CONTEXT_MESSAGES=12 (opcional; aceita de 0 a 40 mensagens anteriores).

A URL pode vir de um provedor PostgreSQL gerenciado. O serviço Render gratuito não deve usar o disco local como armazenamento permanente. Não use uma URL sem TLS em redes públicas. Não coloque a URL no Git, no frontend ou no APK.

A aplicação aceita URLs postgres:// e postgresql:// e usa Psycopg 3. Também aceita SQLite para testes locais, mas o armazenamento local do serviço hospedado pode ser apagado quando a instância reiniciar ou for substituída.

## Identidade e isolamento

Quando REQUIRE_AUTH=true, o nome de usuário HTTP Basic é usado como identificador do proprietário das conversas. O serviço atual tem uma única credencial configurada no Render, portanto representa uma única conta. O modo sem autenticação usa o proprietário local e serve apenas para desenvolvimento/testes privados; não publique esse modo com memória habilitada.

Autenticação multiusuário, cadastro, recuperação de conta e permissões administrativas não fazem parte desta etapa.

## Endpoints

- GET /v1/status: inclui o estado da memória.
- GET /v1/conversations: lista as conversas do usuário autenticado.
- GET /v1/conversations/{id}/messages: recupera mensagens de uma conversa própria.
- DELETE /v1/conversations/{id}: exclui uma conversa própria e suas mensagens.
- POST /v1/chat: aceita conversation_id opcional e retorna o identificador da conversa.

## Limites e privacidade

- O contexto enviado ao modelo é limitado por MEMORY_CONTEXT_MESSAGES.
- O histórico completo fica no banco; não é enviado inteiro ao provedor em cada mensagem.
- Conversas não são compartilhadas entre nomes de usuário autenticados.
- O conteúdo é armazenado em texto no banco. Restrinja o acesso e habilite criptografia em trânsito.
- Ainda faltam política configurável de retenção, exportação e backups automatizados.
- Excluir uma conversa remove seus registros pela API, mas backups do provedor podem seguir a política própria de retenção.

## Testes

A CI usa SQLite temporário para validar persistência, retomada de contexto, exclusão e isolamento. Isso não substitui a configuração e o teste de um PostgreSQL persistente no ambiente hospedado.
