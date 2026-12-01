# Execução própria do modelo (GPU)

Esta configuração prepara dois serviços na mesma máquina Linux com Docker Compose:

- `model`: servidor vLLM com API compatível com OpenAI Chat Completions.
- `api`: backend Nexus Intelligence, conectado ao serviço de modelo pela rede interna do Compose.

## Requisitos

- Máquina Linux remota com GPU NVIDIA compatível com a versão do vLLM.
- Driver NVIDIA instalado e Docker Engine + Docker Compose.
- NVIDIA Container Toolkit configurado para o Docker.
- Espaço em disco para imagem e pesos do modelo.
- Acesso SSH para administrar o servidor.

O notebook Windows de 4 GB e o celular Android não executam esse servidor GPU. Eles podem acessar a API remotamente depois de uma implantação segura.

## Modelo inicial

O padrão é `Qwen/Qwen3-0.6B`, usado apenas como primeiro teste de integração e funcionamento. É um modelo pequeno; não representa a capacidade final planejada. Depois de medir memória de GPU, velocidade e qualidade, podemos testar uma variante maior, como Qwen3-4B. Confira a licença e o cartão do modelo antes de qualquer uso ou redistribuição.

## Preparação no servidor

1. Instale Docker, Docker Compose e NVIDIA Container Toolkit seguindo a documentação oficial do seu sistema.
2. Clone o repositório no servidor.
3. Entre em `deploy/vllm`.
4. Copie `.env.example` para `.env`.
5. Gere uma chave aleatória longa para `MODEL_API_KEY` e coloque somente no arquivo `.env` do servidor.
6. Inicie com `docker compose up -d --build`.
7. Acompanhe com `docker compose logs -f model api`.

## Endereços locais

- API Nexus: `http://127.0.0.1:8000`
- Saúde: `http://127.0.0.1:8000/health`
- Documentação: `http://127.0.0.1:8000/docs`
- vLLM: `http://127.0.0.1:8001` (somente loopback do servidor)

As portas estão vinculadas a `127.0.0.1`; não ficam abertas diretamente à internet. Para acessar de outro dispositivo, use primeiro um túnel SSH. Não publique a API antes de adicionar autenticação de usuários, HTTPS, limites de uso, monitoramento e proteção contra abuso.

## Teste via túnel SSH

No computador cliente, abra um túnel para a porta 8000 do servidor:

```bash
ssh -L 8000:127.0.0.1:8000 usuario@IP_DO_SERVIDOR
```

Em outro terminal, teste:

```bash
curl http://127.0.0.1:8000/health
```

Para testar a conversa:

```bash
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Olá! Apresente-se em português."}'
```

## Custos e controle

Este repositório não cria nem contrata um servidor. A implantação em GPU remota pode gerar cobrança por hora, armazenamento e tráfego. Não inicie uma máquina paga sem conferir preço, região, armazenamento persistente, cobrança mínima e mecanismo de desligamento. Para manter o projeto sem custo agora, podemos validar código e configuração no GitHub Actions; isso não executa inferência real do modelo.

## Limitações desta etapa

- A configuração é um modelo de implantação, ainda não foi executada em uma GPU real.
- A disponibilidade e compatibilidade da GPU precisam ser confirmadas no provedor escolhido.
- A API ainda não possui autenticação própria de usuários nem rate limiting; mantenha-a privada.
- A persistência de conversas, memória/RAG e agentes serão etapas posteriores.
