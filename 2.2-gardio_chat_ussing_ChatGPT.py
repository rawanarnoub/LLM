import gradio as gr
import openai

# Set your OpenAI API key here
openai.api_key = ""
  

#  Function to communicate with OpenAI GPT
def chat_with_model(history, new_message):
    messages = [{"role": "system", "content": "You are a helpful assistant."}]
    for user_msg, assistant_msg in history:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": assistant_msg})
    messages.append({"role": "user", "content": new_message})

    response = openai.ChatCompletion.create(
        model="gpt-4o",  
        messages=messages,
        temperature=0.3
    )

    assistant_message = response.choices[0].message["content"]
    history.append((new_message, assistant_message.strip()))
    return history, ""

#  Gradio UI
def gradio_chat_app():
    with gr.Blocks() as app:
        gr.Markdown("# 💬 GPT Chat Interface (OpenAI)")
        gr.Markdown("Chat with GPT-4o model in a conversational forma.")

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

# Run the app
if __name__ == "__main__":
    app = gradio_chat_app()
    app.launch()
