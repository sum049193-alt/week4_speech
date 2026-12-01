"""Gradio app for Google transcription and a Groq voice assistant."""

import logging
import os

import gradio as gr
import speech_recognition as sr
from groq import APIError, Groq


LOGGER = logging.getLogger(__name__)
LANGUAGES = [
    ("English (US)", "en-US"),
    ("English (UK)", "en-GB"),
    ("Chinese (Mandarin, Simplified)", "zh-CN"),
    ("Chinese (Mandarin, Singapore)", "zh-SG"),
    ("Malay", "ms-MY"),
    ("Tamil", "ta-IN"),
    ("Hindi", "hi-IN"),
]


def transcribe(audio_path: str | None, language: str) -> str:
    if not audio_path:
        return "Please record or upload an audio file."

    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 30
    try:
        with sr.AudioFile(audio_path) as source:
            audio = recognizer.record(source)
    except (ValueError, OSError, EOFError):
        return "Could not read the audio. Try recording again or uploading a WAV file."

    if not audio.frame_data:
        return "The audio is empty. Please record or upload another file."

    try:
        return recognizer.recognize_google(
            audio, language=language, endpoint="https://www.google.com/speech-api/v2/recognize"
        )
    except sr.UnknownValueError:
        return "Could not understand the audio."
    except (sr.RequestError, TimeoutError) as exc:
        LOGGER.warning("Google speech recognition failed: %s", type(exc).__name__)
        return "Could not reach Google speech recognition. Please try again."
    except OSError as exc:
        LOGGER.warning("Could not encode audio: %s", type(exc).__name__)
        return "Could not encode the audio. Check that FLAC is available on the server."


def ask_groq(question: str | None) -> str:
    question = (question or "").strip()
    if not question or question.startswith("Error:"):
        return "Please try speaking again or type your question."

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return "Set GROQ_API_KEY on the server to enable the voice assistant."

    try:
        with Groq(api_key=api_key, timeout=30.0, max_retries=1) as client:
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "system",
                        "content": "Reply briefly in plain text suitable for speaking.",
                    },
                    {"role": "user", "content": question},
                ],
            )
    except APIError as exc:
        LOGGER.warning("Groq request failed: %s", type(exc).__name__)
        return "Groq could not answer. Check the API key or try again later."

    return (response.choices[0].message.content or "").strip() or "No response received."


LISTEN_JS = """
() => new Promise((resolve) => {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
        resolve(["Error: This browser cannot recognize speech. Please type your question."]);
        return;
    }

    window.speechSynthesis?.cancel();
    const recognition = new Recognition();
    recognition.lang = "en-SG";
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.onresult = (event) => resolve([event.results[0][0].transcript]);
    recognition.onerror = (event) => resolve(["Error: " + event.error]);
    recognition.onend = () => resolve([""]);

    try {
        recognition.start();
    } catch (error) {
        resolve(["Error: " + error.message]);
    }
})
"""

SPEAK_JS = """
(text) => {
    if (!text || !window.speechSynthesis || !window.SpeechSynthesisUtterance) {
        return [];
    }
    window.speechSynthesis.cancel();
    const speech = new window.SpeechSynthesisUtterance(text);
    speech.lang = "en-SG";
    speech.rate = 1.0;
    window.speechSynthesis.speak(speech);
    return [];
}
"""

CLEAR_JS = """
() => {
    window.speechSynthesis?.cancel();
    return ["", ""];
}
"""


with gr.Blocks(title="Speech to Text & Groq Voice Assistant", delete_cache=(3600, 3600)) as demo:
    gr.Markdown("# Speech to Text & Groq Voice Assistant")

    with gr.Tab("Speech to Text"):
        gr.Markdown("Record or upload audio, choose its language, and click **Transcribe**.")
        audio_input = gr.Audio(
            sources=["microphone", "upload"], type="filepath", format="wav", label="Audio"
        )
        language_input = gr.Dropdown(choices=LANGUAGES, value="en-US", label="Language")
        transcribe_button = gr.Button("Transcribe", variant="primary")
        transcript = gr.Textbox(label="Transcript", lines=6, interactive=False)
        transcribe_button.click(transcribe, [audio_input, language_input], transcript)

    with gr.Tab("Groq Voice Assistant"):
        gr.Markdown("Speak in English or type a question. Your browser reads the answer aloud.")
        question = gr.Textbox(label="Recognised text or typed question", lines=3, interactive=True)
        answer = gr.Textbox(label="Groq AI response", lines=5, interactive=False)
        with gr.Row():
            listen = gr.Button("Start Speaking", variant="primary")
            send = gr.Button("Send")
            replay = gr.Button("Replay Answer")
            clear = gr.Button("Clear Text")

        voice_request = listen.click(fn=None, outputs=question, js=LISTEN_JS).then(
            ask_groq, inputs=question, outputs=answer
        )
        typed_request = gr.on([send.click, question.submit], ask_groq, question, answer)
        for request in (voice_request, typed_request):
            request.success(fn=None, inputs=answer, js=SPEAK_JS)

        replay.click(fn=None, inputs=answer, js=SPEAK_JS)
        clear.click(fn=None, outputs=[question, answer], js=CLEAR_JS)


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
        share=False,
    )
