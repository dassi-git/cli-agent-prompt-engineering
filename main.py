import os
import platform
import gradio as gr
from openai import OpenAI
import httpx
import subprocess  # ספרייה להרצת פקודות מערכת
from dotenv import load_dotenv
from prompts import SYSTEM_PROMPT_V5 

load_dotenv()

# Skip TLS verification only when explicitly requested (e.g. behind an
# inspecting proxy). Off by default.
INSECURE_SSL = os.getenv("ALLOW_INSECURE_SSL") == "1"

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    http_client=httpx.Client(verify=not INSECURE_SSL)
)

# Tell the model which OS the commands will actually run on, so it does not
# emit Windows syntax inside the Linux container (or vice versa).
RUNTIME_OS = platform.system()
SYSTEM_PROMPT = (
    SYSTEM_PROMPT_V5
    + f"\nRUNTIME: Commands are executed on {RUNTIME_OS}. "
    "Use only syntax that works on this OS, ignoring any default stated above.\n"
)

COMMAND_TIMEOUT_SECONDS = 30

def translate_to_cli(user_prompt):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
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
    # המודל מחזיר "Blocked: Dangerous Operation" או "Error: ..." - לא מריצים אותם
    lowered = command.lower()
    if lowered.startswith("blocked"):
        return "הפעולה חסומה מטעמי בטיחות במערכת."
    if lowered.startswith("error"):
        return "לא הורצה פקודה."
    
    try:
        # הרצת הפקודה בתוך סביבת ה-Docker (הקונטיינר)
        result = subprocess.check_output(
            command, shell=True, stderr=subprocess.STDOUT, text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
        return result if result else "הפקודה בוצעה בהצלחה (אין פלט להצגה)."
    except subprocess.CalledProcessError as e:
        return f"שגיאה בהרצה: {e.output}"
    except subprocess.TimeoutExpired:
        return f"הפקודה הופסקה אחרי {COMMAND_TIMEOUT_SECONDS} שניות."
    except Exception as e:
        return f"שגיאה בלתי צפויה: {str(e)}"

# Hebrew instructions and labels mix in English terms (CLI, file names), and
# commands are English. Let every field take its direction from its own text,
# so Hebrew reads right-to-left and commands stay left-to-right.
BIDI_CSS = """
textarea, input, [data-testid="block-info"] { unicode-bidi: plaintext; text-align: start; }
"""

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
    demo.launch(server_name="0.0.0.0", server_port=7860, css=BIDI_CSS)