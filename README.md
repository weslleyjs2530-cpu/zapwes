# Whats (Projeto)

README detalhado para o projeto "whats" — um serviço Flask que integra a API do WhatsApp Business com o modelo Gemini (Google) para responder automaticamente mensagens recebidas.

## Visão geral

Este projeto implementa um webhook Flask que recebe mensagens do WhatsApp Business (via Meta Graph API), processa o texto usando o modelo Gemini (biblioteca `google.genai`) e responde ao usuário via chamada à API do WhatsApp.

Público-alvo: desenvolvedores que querem integrar automação de respostas com LLM (Gemini) e WhatsApp Business.

Principais componentes:
- `app.py`: servidor Flask principal com rotas para verificação do webhook (`GET /webhook`) e recebimento de mensagens (`POST /webhook`).
- Integração com Gemini API com rotação de chaves para resiliência básica.
- Envio de mensagens de volta ao cliente via WhatsApp Business API (endpoint Graph API).

## Recursos

- Recebe mensagens do WhatsApp via webhook.
- Gera respostas usando o modelo Gemini (com rotação de chaves para redundância).
- Envia respostas de texto para o número do cliente via API do WhatsApp.
- Tratamento básico de erros e logs.

## Requisitos

- Python 3.10+ (recomendado)
- Conta/credenciais do WhatsApp Business API (Meta)
- Chaves da API Gemini (pelo menos 1; o projeto suporta até GEMINI_API_KEY_10)
- Conexão pública para receber webhooks (ngrok ou host público)

Dependências Python principais (instalar com pip):
- flask
- python-dotenv
- requests
- google-genai (biblioteca cliente usada pelo projeto)

Exemplo de instalação (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install flask python-dotenv requests google-genai
```

> Observação: se você preferir, crie um `requirements.txt` com essas dependências.

## Configuração (.env)

O projeto lê variáveis sensíveis a partir de um arquivo `.env` — NUNCA comite esse arquivo em repositórios públicos.

Variáveis esperadas (obrigatórias):

- VERIFY_TOKEN — token usado para verificar o webhook no processo de validação do WhatsApp/Meta.
- WHATSAPP_ACCESS_TOKEN — token de acesso (Bearer) da API do WhatsApp Business.
- WHATSAPP_PHONE_NUMBER_ID — ID do número de telefone associado à conta do WhatsApp Business (usado na URL da Graph API).
- GEMINI_API_KEY_1 .. GEMINI_API_KEY_10 — chaves de acesso à API Gemini. O projeto busca até 10 chaves e escolhe uma aleatoriamente para cada requisição.

Exemplo de `.env`:

```
VERIFY_TOKEN=seu_verify_token
WHATSAPP_ACCESS_TOKEN=EAA...seu_token_da_meta
WHATSAPP_PHONE_NUMBER_ID=123456789012345
GEMINI_API_KEY_1=sk-abc... (ou a forma que a Google exigir)
# GEMINI_API_KEY_2=...
```

## Como executar (desenvolvimento)

1. Ative o ambiente virtual (exemplo PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

2. Garanta que o `.env` está configurado corretamente.

3. Execute a aplicação Flask:

```powershell
python app.py
```

Por padrão o servidor Flask rodará na porta 5000 (http://127.0.0.1:5000).

### Expondo o servidor para o WhatsApp (ngrok)

Durante desenvolvimento, você pode usar o ngrok para expor seu webhook localmente:

1. Baixe e execute ngrok:

```powershell
ngrok http 5000
```

2. Copie a URL pública (ex.: `https://abcd-1234.ngrok.io`) e configure seu webhook no painel do Meta (WhatsApp Business) apontando para `https://<seu-host>/webhook`.

## Endpoints

- GET /webhook — usado pela Meta para verificação do webhook. Deve responder ao challenge quando `hub.mode=subscribe` e `hub.verify_token` corresponder ao `VERIFY_TOKEN` configurado.
- POST /webhook — recebe eventos (mensagens). O código tenta extrair `entry[0].changes[0].value.messages[0]` e processar apenas mensagens de texto do usuário.

## Fluxo interno (resumo técnico)

1. Recebe POST do WhatsApp com a payload da Meta.
2. Extrai o número do remetente (`from`) e o corpo do texto.
3. Chama `gerar_guia_de_preco(texto_cliente)` que:
   - seleciona uma chave Gemini aleatória (rotação simples)
   - cria um cliente `genai.Client(api_key=...)`
   - chama `models.generate_content` com o prompt construído
4. Obtém a resposta e chama `enviar_mensagem_whatsapp(recipient_id, message_body)` para postar a resposta via Graph API.

## Observações de segurança e produção

- Nunca armazene chaves em repositórios públicos.
- Use um sistema de gerenciamento de segredos em produção (Secret Manager, Vault, Azure Key Vault, etc.).
- Rotação de chaves atual é aleatória; para produção considere políticas de retry e controle de rate limit por chave.
- Habilite logging estruturado e monitore erros e falhas de entrega.
- Verifique limites da API do WhatsApp e custos associados.

## Testes rápidos (simulação)

Você pode simular um POST para `/webhook` com um payload reduzido (exemplo minimal) para testar localmente a lógica de parsing e resposta. Exemplo via curl (PowerShell):

```powershell
$payload = '{"entry":[{"changes":[{"value":{"messages":[{"from":"5511999999999","text":{"body":"Olá, quero um orçamento"}}]}}]}]}'
Invoke-RestMethod -Uri http://127.0.0.1:5000/webhook -Method POST -ContentType 'application/json' -Body $payload
```

Observe os logs no console — o app imprimirá a resposta gerada pela Gemini (ou a mensagem de fallback em caso de erro).

## Debug e transferência de erros

- Em `gerar_guia_de_preco` há tratamento que imprime qual chave Gemini falhou (últimos 4 caracteres) para facilitar auditoria.
- Em `enviar_mensagem_whatsapp` o código captura exceções de `requests` e tenta imprimir o `response.text` da Meta quando disponível.

## Estrutura de arquivos

- `app.py` — servidor e lógica principal.
- `.env` — variáveis de ambiente (não comitar).

## Como contribuir

1. Abra uma issue descrevendo a sua sugestão ou bug.
2. Crie um branch a partir de `main` com um nome descritivo.
3. Faça commits pequenos e claros e abra um PR.

Sugestões de melhorias úteis:
- Implementar um `requirements.txt` e/ou `pyproject.toml`.
- Adicionar testes unitários (mocks para chamadas externas: Gemini e WhatsApp).
- Implementar backoff e retry por chave Gemini com circuit breaker.
- Registrar métricas (ex.: Prometheus) e logs estruturados.

## Licença

Adicione a licença que preferir (ex.: MIT). Este projeto não contém atualmente um arquivo de licença no repositório.

## Contato

Se precisar de ajuda para configurar ou testar, deixe uma issue no repositório ou envie detalhes do erro/saída do log.

---

Arquivo gerado automaticamente a partir do código em `app.py`.
