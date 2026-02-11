import streamlit as st
import requests
import re
from datetime import datetime

# --- Configuração da Página ---
st.set_page_config(page_title="Validador & Exclusão Intercom", page_icon="🛡️")

st.title("🛡️ Gerenciador Seguro do Intercom")
st.markdown("Busque a conversa, valide o conteúdo e exclua apenas se tiver certeza.")

# --- Funções Auxiliares ---
def extrair_id(input_text):
    match = re.search(r'(\d{15,})', input_text)
    if match:
        return match.group(1)
    return None

def formatar_data(timestamp):
    if timestamp:
        return datetime.fromtimestamp(int(timestamp)).strftime('%d/%m/%Y às %H:%M')
    return "Data desconhecida"

# --- Interface Principal ---
input_usuario = st.text_input("Cole o ID ou Link da Conversa:", placeholder="Ex: https://app.intercom.com/...")

# Inicializa estado da sessão se não existir
if 'conversa_validada' not in st.session_state:
    st.session_state['conversa_validada'] = None

if input_usuario:
    conversation_id = extrair_id(input_usuario)
    
    if conversation_id:
        # --- ETAPA 1: BUSCAR E VALIDAR ---
        if st.button("🔍 Buscar Conversa para Validação", type="secondary"):
            
            try:
                token = st.secrets["INTERCOM_TOKEN"]
            except:
                st.error("Erro: Token não configurado no secrets.toml")
                st.stop()

            url = f"https://api.intercom.io/conversations/{conversation_id}"
            headers = {
                "Authorization": f"Bearer {token}",
                "Intercom-Version": "Unstable",
                "Accept": "application/json"
            }
            
            with st.spinner('Consultando Intercom...'):
                response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                dados = response.json()
                
                # Salva no estado para permitir a exclusão
                st.session_state['conversa_validada'] = {
                    'id': dados.get('id'),
                    'titulo': dados.get('source', {}).get('subject') or "(Sem Assunto)",
                    'corpo': dados.get('source', {}).get('body', ''),
                    'autor': dados.get('source', {}).get('author', {}).get('name') or "Desconhecido",
                    'data': dados.get('created_at')
                }
            elif response.status_code == 404:
                st.warning("Conversa não encontrada. Verifique o ID.")
                st.session_state['conversa_validada'] = None
            else:
                st.error(f"Erro na busca: {response.status_code}")
                st.session_state['conversa_validada'] = None

    # --- ETAPA 2: EXIBIÇÃO E EXCLUSÃO ---
    # Só mostra isso se a busca anterior tiver dado certo
    if st.session_state['conversa_validada'] and st.session_state['conversa_validada']['id'] == conversation_id:
        
        dados_conv = st.session_state['conversa_validada']
        
        st.divider()
        st.subheader("📋 Validação de Conteúdo")
        
        col1, col2 = st.columns(2)
        with col1:
            st.caption("Autor da Mensagem")
            st.write(f"**{dados_conv['autor']}**")
        with col2:
            st.caption("Data de Criação")
            st.write(f"**{formatar_data(dados_conv['data'])}**")

        with st.expander("📄 Ver conteúdo da mensagem", expanded=True):
            # Renderiza o HTML da mensagem para você ler
            st.markdown(dados_conv['corpo'], unsafe_allow_html=True)

        st.warning("⚠️ Atenção: Ao clicar abaixo, esta conversa deixará de existir permanentemente.")
        
        # O botão de deletar agora vive dentro dessa condicional
        if st.button("🗑️ CONFIRMAR EXCLUSÃO PERMANENTE", type="primary"):
            
            # Re-autenticação rápida para a ação de delete
            token = st.secrets["INTERCOM_TOKEN"]
            url_delete = f"https://api.intercom.io/conversations/{conversation_id}"
            headers_delete = {
                "Authorization": f"Bearer {token}",
                "Intercom-Version": "Unstable",
                "Accept": "application/json"
            }
            
            response_del = requests.delete(url_delete, headers=headers_delete)
            
            if response_del.status_code == 200:
                st.success("✅ Conversa deletada com sucesso!")
                st.session_state['conversa_validada'] = None # Limpa a tela
                st.balloons()
            else:
                st.error(f"Erro ao deletar: {response_del.text}")

    elif conversation_id:
        st.info("👆 Clique em 'Buscar' para ver o conteúdo antes de deletar.")
