from flask import Flask, render_template, send_from_directory
import requests
import json
import re
from datetime import datetime

app = Flask(__name__, static_folder='static', static_url_path='/static')

@app.route('/templates/<path:filename>')
def send_templates(filename):
    return send_from_directory('templates', filename)

SUPERSCRIPT_MAP = {
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    'a': 'ᵃ', 'b': 'ᵇ', 'c': 'ᶜ', 'd': 'ᵈ'
}

def to_superscript(num_str):
    return ''.join(SUPERSCRIPT_MAP.get(ch, ch) for ch in num_str)

def clean_text(texto):
    if not texto:
        return ""
    # Clean soft hyphens and quote artifacts
    texto = texto.replace('\xad', '')
    texto = texto.replace('“', '“').replace('”', '”')
    return texto

def formatar_versiculos(texto):
    if not texto:
        return ""
    
    texto = clean_text(texto)
    
    def repl(m):
        prefix = m.group(1) or ""
        if prefix == ".":
            prefix = ""
        num = m.group(2)
        sup = to_superscript(num)
        return f'{prefix}<span class="versiculo">{sup}</span>'

    # Matches numbers at start of verse or text, preceding words
    pattern = r'([\.\s|^]|^)(\d{1,3}[a-d]?(?=[A-ZÀ-Ú])|\d{1,3})(?=[a-zA-ZÀ-ÿ\“\"\'\s\.\,\-\–])'
    texto_fmt = re.sub(pattern, repl, texto)
    return texto_fmt

def buscar_liturgia_do_dia():
    url_api = "https://liturgia.up.railway.app/" 
    
    try:
        resposta = requests.get(url_api, timeout=10)
        if resposta.status_code == 200:
            # Use resposta.json() directly so standard UTF-8 is decoded for Portuguese accents
            dados = resposta.json()
            
            # --- PROCESSAMENTO SEGURO DOS TEXTOS ---
            if 'primeiraLeitura' in dados and isinstance(dados['primeiraLeitura'], dict):
                dados['primeiraLeitura']['texto'] = formatar_versiculos(dados['primeiraLeitura'].get('texto', ''))
            
            if 'salmo' in dados and isinstance(dados['salmo'], dict):
                dados['salmo']['texto'] = formatar_versiculos(dados['salmo'].get('texto', ''))
                dados['salmo']['refrao'] = formatar_versiculos(dados['salmo'].get('refrao', ''))

            if 'segundaLeitura' in dados and isinstance(dados['segundaLeitura'], dict):
                dados['segundaLeitura']['texto'] = formatar_versiculos(dados['segundaLeitura'].get('texto', ''))
            
            if 'evangelho' in dados and isinstance(dados['evangelho'], dict):
                dados['evangelho']['texto'] = formatar_versiculos(dados['evangelho'].get('texto', ''))
            # ----------------------------------------
                
            return dados
        return None
    except requests.exceptions.RequestException:
        return None

@app.route('/')
def index():
    dados_liturgia = buscar_liturgia_do_dia()
    
    agora = datetime.now()
    dias_semana = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
    meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
    
    data_formatada = agora.strftime('%d/%m/%Y')
    data_extenso = f"{dias_semana[agora.weekday()]}, {agora.day} de {meses[agora.month - 1]} de {agora.year}"
    
    return render_template('index.html', liturgia=dados_liturgia, data=data_formatada, data_extenso=data_extenso)

if __name__ == '__main__':
    app.run(debug=True)