# Teste do Nexus Intelligence no Kaggle

O arquivo `nexus_intelligence_kaggle.ipynb` prepara o primeiro teste gratuito do modelo Qwen3-0.6B em uma sessão GPU temporária do Kaggle.

## Como abrir no Kaggle pelo celular

1. Baixe o arquivo `nexus_intelligence_kaggle.ipynb deste repositório.
2. Entre em https://www.kaggle.com/code.
3. Crie um Notebook e use a opção de importar/enviar notebook para carregar o arquivo .ipynb. Se a opção não aparecer no app, abra o site no navegador em modo computador.
4. No painel Settings, escolha Accelerator: GPU.
5. Ative Internet para baixar Transformers e os pesos do modelo.
6. Execute as células de cima para baixo.
7. Na última seção, altere a pergunta e execute novamente para conversar.

## O que esperar

- O notebook verifica se a GPU está disponível.
- Instala Transformers e Accelerate.
- Baixa Qwen/Qwen3-0.6B e responde em português.
- Não exige Hugging Face login nem token para esse modelo público.

## Limites

Kaggle oferece computação gratuita por cotas e sessões temporárias. Não é um servidor permanente, não oferece garantia de GPU imediata e não deixa a API FastAPI do Nexus acessível continuamente. Esta etapa é um teste controlado do modelo, não a integração final com o aplicativo.
