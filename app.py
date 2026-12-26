import os
import tempfile
from pathlib import Path

import cv2
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("LIQUID_API_URL", "https://api.liquid.ai/decisions/v1/systemone")
MODEL = os.getenv("LIQUID_MODEL", "d1.1")
API_KEY = os.getenv("LIQUID_API_KEY", "").strip()

st.set_page_config(page_title="Video Theft Analyst", page_icon="🎥", layout="wide")
st.title("Video Theft Analyst")
st.caption("Análise exploratória de vídeos de varejo usando Liquid AI Decisions.")

with st.sidebar:
    st.subheader("Configuração")
    st.write(f"Modelo: `{MODEL}`")
    st.write("API: Liquid AI System One")
    st.info("O vídeo não é enviado diretamente. O app extrai até 4 quadros e envia imagens à API.")
    if not API_KEY:
        st.error("Defina LIQUID_API_KEY no arquivo .env.")

st.warning(
    "A análise é apenas um sinal para revisão humana. Um comportamento incomum não prova furto; "
    "não use o resultado isoladamente para acusar, abordar ou penalizar alguém."
)

video = st.file_uploader("Envie um vídeo de câmera", type=["mp4", "mov", "avi", "mkv", "webm"])
context = st.text_area(
    "Contexto opcional",
    "Vídeo de uma câmera de segurança em uma loja. Analise possíveis comportamentos compatíveis "
    "com ocultação ou retirada não autorizada de mercadorias, sem presumir intenção criminosa."
)

def extract_frames(video_bytes: bytes, max_frames: int = 4):
    suffix = ".mp4"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(video_bytes)
        path = tmp.name
    cap = cv2.VideoCapture(path)
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        if total <= 0:
            raise ValueError("Não foi possível ler os quadros do vídeo.")
        indexes = sorted(set(round(i * (total - 1) / max(1, max_frames - 1)) for i in range(max_frames)))
        frames = []
        for idx in indexes:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok:
                continue
            h, w = frame.shape[:2]
            scale = min(1.0, 1024 / max(h, w))
            if scale < 1:
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
            ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
            if ok:
                frames.append((idx / fps if fps else float(idx), encoded.tobytes(), frame))
        return frames, total, fps
    finally:
        cap.release()
        Path(path).unlink(missing_ok=True)

def call_liquid(frames, prompt):
    import base64
    images = [
        "data:image/jpeg;base64," + base64.b64encode(item[1]).decode("ascii")
        for item in frames
    ]
    payload = {
        "model": MODEL,
        "state": {
            "context": prompt,
            "task": (
                "Inspect the supplied sampled video frames. Identify only visible, observable actions. "
                "Assess whether the frames contain behavior that may warrant human review for possible "
                "concealment, suspicious handling, or removal of merchandise. Do not infer identity, "
                "motive, guilt, or events not visible in the frames. State uncertainty and limitations."
            ),
            "frame_timestamps_seconds": [round(item[0], 2) for item in frames],
            "important_limit": "These are sparse still frames, not continuous video."
        },
        "images": images,
        "questions": {
            "possible_incident": {
                "type": "noul",
                "instructions": "Do the supplied frames show an observable action that warrants human review for possible unauthorized merchandise handling or concealment? Answer based only on visible evidence."
            },
            "behavior_category": {
                "type": "choice",
                "instructions": "Choose the best description of the visible behavior.",
                "criteria": {
                    "normal_shopping": "Ordinary browsing, selecting, carrying, or returning products is visible.",
                    "product_handling_unclear": "A product is handled, but the action or outcome is unclear.",
                    "possible_concealment": "A product appears to be placed into clothing, a personal bag, or another concealed location.",
                    "possible_unauthorized_removal": "A product appears to be taken away without a visible checkout step; the frames alone cannot establish whether payment occurred.",
                    "insufficient_visual_evidence": "The sampled frames do not provide enough visual information."
                }
            },
            "evidence_quality": {
                "type": "score",
                "instructions": "Rate how useful the sampled frames are for assessing the visible behavior.",
                "criteria": ["Unusable / obstructed", "Weak", "Moderate", "Strong"]
            }
        }
    }
    response = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=180,
    )
    if not response.ok:
        raise RuntimeError(f"Liquid API retornou HTTP {response.status_code}: {response.text[:1500]}")
    return response.json()

if video and st.button("Analisar vídeo", type="primary", disabled=not API_KEY):
    try:
        with st.spinner("Extraindo quadros e consultando a Liquid AI..."):
            frames, total, fps = extract_frames(video.getvalue())
            if not frames:
                st.error("Nenhum quadro pôde ser extraído.")
                st.stop()
            result = call_liquid(frames, context)
        st.success(f"Análise concluída. {len(frames)} quadros amostrados de {total} frames.")
        cols = st.columns(len(frames))
        for col, (timestamp, _, frame) in zip(cols, frames):
            col.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), caption=f"{timestamp:.2f}s", use_container_width=True)
        st.subheader("Resultado estruturado")
        answers = result.get("answers", {})
        for key, label in [
            ("possible_incident", "Sinal para revisão humana"),
            ("behavior_category", "Categoria observada"),
            ("evidence_quality", "Qualidade da evidência visual"),
        ]:
            st.markdown(f"**{label}**")
            st.json(answers.get(key, {"missing": "Campo não retornado"}))
        with st.expander("Resposta JSON completa"):
            st.json(result)
        st.download_button(
            "Baixar resultado JSON",
            data=__import__("json").dumps(result, ensure_ascii=False, indent=2),
            file_name="liquid_video_analysis.json",
            mime="application/json",
        )
    except Exception as exc:
        st.error(str(exc))

st.divider()
st.caption("Privacidade: o vídeo é processado localmente para extrair quadros; somente os quadros amostrados são enviados à API Liquid AI.")
