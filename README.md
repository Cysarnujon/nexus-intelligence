# Nexus Intelligence

Plataforma independente de inteligência artificial baseada em modelos de pesos abertos, memória própria, agentes e ferramentas.

## Objetivo
Construir uma plataforma modular que possa executar modelos abertos em infraestrutura controlada, mantendo o Nexus APK como cliente independente para uma integração futura.

## Princípios
- **Independência:** evitar dependência obrigatória de APIs comerciais de modelos.
- **Segurança:** segredos somente no backend; nunca incluir chaves no aplicativo Android ou no Git.
- **Modularidade:** separar API, modelos, memória, agentes e ferramentas.
- **Evolução gradual:** validar cada etapa antes de adicionar complexidade.
- **Transparência:** documentar limitações, custos e licenças dos modelos utilizados.

## Estrutura inicial
```text
backend/
  app/
  agents/
  memory/
  tools/
config/
docs/
tests/
```

## Estado atual
Fundação inicial do projeto. Nesta etapa existe apenas um endpoint de verificação da API; ainda não há modelo de IA conectado, memória persistente ou agentes.

## Desenvolvimento
Recomendado Python 3.11 ou superior.

1. Crie um ambiente virtual.
2. Instale as dependências de `backend/requirements.txt`.
3. Copie `.env.example` para `.env`.
4. Execute a partir da pasta `backend`:

```bash
uvicorn app.main:app --reload
```

A documentação interativa ficará disponível em `/docs`.

## Segurança
Não publique arquivos `.env`, tokens, senhas ou chaves privadas. O arquivo `.env.example` contém apenas valores demonstrativos.

## Licenças
As licenças do código e de cada modelo de IA serão verificadas antes de incorporar dependências ou pesos ao projeto.
