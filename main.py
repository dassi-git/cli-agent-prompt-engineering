import os
import gradio as gr
from openai import OpenAI
import httpx
import subprocess  # ספרייה להרצת פקודות מערכת
from dotenv import load_dotenv
from prompts import SYSTEM_PROMPT_V5 

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    http_client=httpx.Client(verify=False)
)

def translate_to_cli(user_prompt):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_V5},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0 
        )
        command = response.choices[0].message.content.strip()
        
        # הרצת הפקודה וקבלת הפלט שלה
        terminal_output = execute_command(command)
        
        return command, terminal_output
    except Exception as e:
        return f"שגיאה טכנית: {str(e)}", ""

def execute_command(command):
    # מניעת הרצה אם המודל חסם את הפעולה
    if command.lower() == "blocked":
        return "הפעולה חסומה מטעמי בטיחות במערכת."
    
    try:
        # הרצת הפקודה בתוך סביבת ה-Docker (הקונטיינר)
        result = subprocess.check_output(command, shell=True, stderr=subprocess.STDOUT, text=True)
        return result if result else "הפקודה בוצעה בהצלחה (אין פלט להצגה)."
    except subprocess.CalledProcessError as e:
        return f"שגיאה בהרצה: {e.output}"
    except Exception as e:
        return f"שגיאה בלתי צפויה: {str(e)}"

# ממשק Gradio מעודכן
with gr.Blocks(title="CLI Agent Project") as demo:
    gr.Markdown("## 🤖 CLI Agent - Docker Sandbox Mode")
    
    with gr.Row():
        user_input = gr.Textbox(label="הוראה בשפה טבעית", placeholder="לדוגמה: תראה לי את הקבצים בתיקייה...")
        generated_cmd = gr.Textbox(label="פקודת CLI שנוצרה")
    
    # הוספת תיבה גדולה לפלט של הטרמינל
    terminal_output = gr.Textbox(label="פלט הטרמינל (בתוך הקונטיינר)", lines=10, interactive=False)
    
    submit_btn = gr.Button("המרה וביצוע פקודה", variant="primary")
    
    # עדכון הלחיצה כך שתחזיר שני ערכים: את הפקודה ואת הפלט
    submit_btn.click(
        fn=translate_to_cli, 
        inputs=user_input, 
        outputs=[generated_cmd, terminal_output]
    )

if __name__ == "__main__":
    # שימי לב: הוספת server_name="0.0.0.0" מאפשרת ל-Docker לחשוף את הממשק החוצה
    demo.launch(server_name="0.0.0.0", server_port=7860)