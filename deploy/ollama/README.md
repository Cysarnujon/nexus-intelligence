# Execução opcional com Ollama

Esta é uma alternativa simples à implantação GPU/vLLM. O Ollama executa o modelo e expõe uma API compatível com OpenAI; o backend Nexus continua sendo o mesmo.

## Importante antes de começar

- Esta configuração é opcional e não altera a instalação do backend nem o APK Nexus.
- O modelo **não é baixado automaticamente** ao iniciar os serviços. O download só ocorre no passo explícito de preparação abaixo.
- O perfil padrão usa CPU. A velocidade depende bastante do processador e da memória disponível.
- O modelo inicial `qwen3:0.6b` é pequeno para validar a conexão; não representa a capacidade final da IA.
- Os pesos ocupam armazenamento e a inferência usa memória. Confira o espaço livre antes do download.
- Não há servidor hospedado, disponibilidade 24/7 ou custo de infraestrutura contratado por este repositório.

## Requisitos

- Linux, macOS ou Windows com Docker Desktop/Engine e Docker Compose.
- Memória e armazenamento suficientes para o modelo escolhido.
- Conexão à internet apenas para baixar a imagem Docker e, quando solicitado, os pesos do modelo.

O celular Android e o notebook com pouca memória não são recomendados para hospedar este serviço. Eles poderão ser clientes de uma API remota privada no futuro.

## Preparar e iniciar

1. Entre nesta pasta: `deploy/ollama`.
2. Copie `.env.example` para `.env`.
3. Inicie os serviços sem baixar pesos:

   ```bash
   docker compose up -d ollama api
   ```

4. Faça o download do modelo explicitamente:

   ```bash
   docker compose --profile setup run --rm model-setup
   ```

5. Consulte o estado:

   ```bash
   docker compose ps
   docker compose logs -f ollama api
   ```

6. Teste a API Nexus:

   ```bash
   curl http://127.0.0.1:8000/health
   curl -X POST http://127.0.0.1:8000/v1/chat \
     -H "Content-Type: application/json" \
     -d '{"message":"Olá! Apresente-se em português."}'
   ```

Se trocar `OLLAMA_MODEL` no arquivo `.env`, baixe esse mesmo modelo usando novamente o perfil `setup`. A primeira resposta pode demorar enquanto o modelo é carregado.

## Endereços locais

- API Nexus: `http://127.0.0.1:8000`
- Saúde: `http://127.0.0.1:8000/health`
- Documentação: `http://127.0.0.1:8000/docs`
- Ollama: `http://127.0.0.1:11434` (vinculado somente ao loopback)

## Segurança

As portas são publicadas apenas em `127.0.0.1`. Não altere para `0.0.0.0` nem exponha o serviço diretamente à internet. Antes de acesso remoto, implemente HTTPS, autenticação de usuários, limites de uso, monitoramento e regras de firewall. O endpoint local do Ollama não deve ser tratado como protegido por autenticação.

## Limitações desta etapa

- Configuração versionada, ainda não executada em uma máquina Docker real.
- O download dos pesos e a geração real de respostas ainda precisam ser testados no equipamento hospedeiro.
- Não inclui memória persistente, RAG, agentes ou integração com o APK.
- CPU pode ser lenta; para acelerar, será necessário hardware compatível e configuração específica.

## Teste automatizado de integração real

O teste opcional verifica se o Ollama responde, se o modelo indicado está instalado e se o backend Nexus consegue devolver uma resposta real desse modelo. Ele não baixa pesos nem inicia serviços.

Com Ollama e Nexus já em execução, configure as variáveis no ambiente do terminal:

```bash
export OLLAMA_BASE_URL=http://127.0.0.1:11434
export NEXUS_INTEGRATION_BASE_URL=http://127.0.0.1:8000
export OLLAMA_MODEL=qwen3:0.6b
```

Na raiz do repositório, execute:

```bash
python -m pip install -r backend/requirements.txt
PYTHONPATH=backend pytest tests/test_ollama_integration.py -q
```

Sem as duas URLs configuradas, os testes de integração real ficam marcados como ignorados (skip). O GitHub Actions padrão continua executando os testes automatizados sem baixar modelos. Para executar a validação real, é necessário ter o Ollama, o modelo e a API Nexus iniciados na máquina de teste.
