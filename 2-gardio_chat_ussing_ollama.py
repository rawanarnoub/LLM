import gradio as gr
import requests


# Function to communicate with Ollama
def chat_with_model(history, new_message):
    # Construct plain text prompt from history
    prompt = "You are a helpful assistant.\n"
    for user_msg, assistant_msg in history:
        prompt += f"User: {user_msg}\nAssistant: {assistant_msg}\n"
    prompt += f"User: {new_message}\nAssistant:"

    # Send to Ollama's local API
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "phi:latest",
            "prompt": prompt,
            "stream": False
        }
    )

    assistant_message = response.json()["response"]
    history.append((new_message, assistant_message.strip()))
    return history, ""


def gradio_chat_app():
    with gr.Blocks() as app:
        gr.Markdown("# Ollama Phi Model Chat Interface")
        gr.Markdown("Chat with the Phi model in a conversational format.")

        chatbot = gr.Chatbot(label="Chat Interface")
        user_input = gr.Textbox(label="Your Message", placeholder="Type something...", lines=1)
        send_button = gr.Button("Send")

        def clear_chat():
            return [], ""

        clear_button = gr.Button("Clear Chat")

        send_button.click(
            fn=chat_with_model,
            inputs=[chatbot, user_input],
            outputs=[chatbot, user_input]
        )
        clear_button.click(
            fn=clear_chat,
            inputs=[],
            outputs=[chatbot, user_input]
        )

    return app


if __name__ == "__main__":
    app = gradio_chat_app()
    app.launch()
