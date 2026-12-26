# Liquid Video Analyst

Interface local em Streamlit para enviar um vídeo de CFTV, extrair até quatro quadros representativos e consultar a API Liquid AI System One.

## Limitação importante

O endpoint System One usado aqui **não recebe um arquivo de vídeo diretamente**. O app extrai até quatro imagens estáticas do vídeo e envia essas imagens no campo `images`. Portanto, movimentos entre os quadros podem não ser capturados. Para análise temporal confiável, use um modelo com entrada nativa de vídeo ou aumente a amostragem com um modelo/API que aceite mais imagens.

O app é um protótipo de triagem. Uma pontuação ou categoria não comprova furto, intenção ou ausência de pagamento. Sempre confira o vídeo completo e o contexto operacional antes de qualquer decisão.

## Requisitos

- Python 3.10+
- Chave da API Liquid AI
- Acesso à internet para chamar a API

## Instalação

```bash
git clone https://github.com/JPEDROPS092/vlms-in-video.git
cd vlms-in-video

python -m venv .venv
source .venv/bin/activate  # Linux
# Windows: .venv\\Scripts\\activate

pip install -r requirements.txt
cp .env.example .env
```

Edite `.env` e coloque sua chave:

```env
LIQUID_API_KEY=sua_chave_real
LIQUID_MODEL=d1.1
LIQUID_API_URL=https://api.liquid.ai/decisions/v1/systemone
```

Nunca publique o arquivo `.env`. Ele já está no `.gitignore`.

## Executar

```bash
streamlit run app.py
```

Abra o endereço local mostrado pelo Streamlit (normalmente `http://localhost:8501`).

## Modelo e compatibilidade

O projeto usa `d1.1` como valor inicial porque esse foi o modelo do exemplo. A disponibilidade e as modalidades aceitas podem mudar. Se a API rejeitar imagens para esse modelo, confira o catálogo e escolha um modelo Liquid que declare suporte a imagens; altere `LIQUID_MODEL` no `.env`.

## Segurança e privacidade

O vídeo é processado localmente para extrair quadros; somente os quadros amostrados são enviados à API Liquid AI. Não versione chaves, credenciais ou vídeos de clientes.
