from flask import Flask, request, jsonify # Framework web leve e eficiente
from google import genai # Biblioteca oficial do Google Gemini AI
from dotenv import load_dotenv # Para carregar variáveis de ambiente do .env
import os # ESSENCIAL para ler variáveis de ambiente
import json # Para manipulação de JSON
import random # Para rotação de chaves da Gemini
import requests # Para chamadas HTTP (enviar mensagens ao WhatsApp)

# --- CARREGA VARIÁVEIS DE AMBIENTE (.env) ---
# Se o .env não for carregado, o script irá parar no check de segurança.
load_dotenv() # Carrega as variáveis do arquivo .env

app = Flask(__name__) # Inicializa o app Flask

# --- 1. CONFIGURAÇÃO DE SEGURANÇA E CHAVES (LENDO DO .ENV) ---
# NENHUMA CHAVE ESTÁ HARDCODED AQUI!
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN") # Token de verificação para o webhook do WhatsApp
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")# Token de acesso da API do WhatsApp Business
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")# ID do número de telefone do WhatsApp Business

# Cria uma lista com as chaves Gemini para rotação.
# Ele busca de GEMINI_API_KEY_1 até GEMINI_API_KEY_10.
GEMINI_KEYS = [
    os.getenv(f"GEMINI_API_KEY_{i}") 
    for i in range(1, 11) if os.getenv(f"GEMINI_API_KEY_{i}")
]# Lista de chaves Gemini disponíveis

# Checagem de segurança essencial.
if not all([VERIFY_TOKEN, WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, GEMINI_KEYS]):
    print("--- ERRO CRÍTICO DE CONFIGURAÇÃO ---")
    print("VERIFIQUE SEU ARQUIVO .env:")
    if not VERIFY_TOKEN: print("- Falta VERIFY_TOKEN")
    if not WHATSAPP_ACCESS_TOKEN: print("- Falta WHATSAPP_ACCESS_TOKEN")
    if not WHATSAPP_PHONE_NUMBER_ID: print("- Falta WHATSAPP_PHONE_NUMBER_ID")
    if not GEMINI_KEYS: print("- Falta pelo menos uma GEMINI_API_KEY_1 (ou está mal formatada)")
    print("-----------------------------------")
    raise ValueError("Variáveis de ambiente críticas ausentes ou incorretas.")# --- FIM DA CONFIGURAÇÃO DE SEGURANÇA ---

# --- 2. FUNÇÃO PRINCIPAL DA IA (O Mestre do Orçamento) ---
def gerar_guia_de_preco(texto_cliente):
    """Gera a análise de orçamento usando o Gemini com rotação de chaves."""
    
    # Rotação de Chaves (Load Balancing simples): escolhe uma chave aleatória.
    chave_em_uso = random.choice(GEMINI_KEYS)
    client = genai.Client(api_key=chave_em_uso)
    
    # O Prompt Mestre focado em valor para o diarista
    prompt_mestre = f"""
    VOCE É O IZAQUE, um assistente virtual da empresa weslley!
    
    SOLICITAÇÃO DO CLIENTE: "{texto_cliente}"
    
    Gere resposta curtas e E BEM CACHORRAS! PRENDA O CLIENTE NA CONVERSA!
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt_mestre
        )
        return response.text
    except Exception as e:
        # Imprime no log qual chave falhou
        print(f"Erro na Gemini API (chave terminada em {chave_em_uso[-4:]}): {e}")
        return f"Desculpe, a IA falhou no processamento. Tente novamente."

# --- 3. FUNÇÃO DE ENVIO PARA O WHATSAPP ---
def enviar_mensagem_whatsapp(recipient_id, message_body):
    """Envia a resposta gerada pelo Gemini de volta para o cliente via API do WhatsApp."""
    
    # A URL para onde o WhatsApp Business API espera as mensagens
    url = f"https://graph.facebook.com/v19.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    
    # Prepara o payload (o corpo da mensagem)
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient_id,
        "type": "text",
        "text": {
            "body": message_body
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status() # Lança um erro se o status for 4xx ou 5xx
        print(f"Mensagem enviada com sucesso para {recipient_id}. Status: {response.status_code}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Erro ao enviar mensagem para {recipient_id}: {e}")
        try:
             # Tenta imprimir o erro detalhado da Meta
             print(f"Detalhes do Erro da Meta: {response.text}")
        except:
             pass
        return False

# --- 4. ROTA DE VERIFICAÇÃO DO WHATSAPP (GET) ---
@app.route('/webhook', methods=['GET'])
def verificar_webhook():
    """Confirma que o WhatsApp e o ngrok estão se comunicando (necessário para a Meta)."""
    if request.args.get("hub.mode") == "subscribe" and request.args.get("hub.challenge"):
        if not request.args.get("hub.verify_token") == VERIFY_TOKEN:
            return "Token de verificação inválido", 403
        return request.args.get("hub.challenge"), 200
    return "OK, o servidor está rodando.", 200

# --- 5. ROTA DE MENSAGEM DO WHATSAPP (POST) ---
@app.route('/webhook', methods=['POST'])
def receber_mensagem():
    """Recebe a mensagem, processa com Gemini e ENVIA a resposta para o WhatsApp."""
    data = request.get_json()

    # Log crucial
    print("Dados recebidos do WhatsApp:", json.dumps(data, indent=2)) 

    try:
        # Extrai o ID do remetente e o corpo da mensagem.
        message_data = data['entry'][0]['changes'][0]['value']['messages'][0]
        mensagem_cliente = message_data['text']['body']
        recipient_id = message_data['from'] # O número de telefone do cliente

        # 1. GERA A RESPOSTA COM A IA
        resposta_gemini = gerar_guia_de_preco(mensagem_cliente)
        
        # Log no terminal:
        print("\n--- RESPOSTA GERADA PELA IA ---")
        print(resposta_gemini)
        print("-----------------------------\n")
        
        # 2. ENVIA A RESPOSTA DE VOLTA PARA O CLIENTE
        enviar_mensagem_whatsapp(recipient_id, resposta_gemini)
        
    except (IndexError, TypeError, KeyError):
        # Ignora mensagens de status e outros tipos (webhooks da Meta)
        print("Mensagem ignorada (não é um texto do usuário ou estrutura inesperada).") 

    except Exception as e:
        print(f"Erro geral no processamento do Webhook POST: {e}")

    return jsonify({"status": "recebido"}), 200

if __name__ == '__main__':
    # Roda o servidor Flask na porta 5000.
    app.run(port=5000, debug=True)
