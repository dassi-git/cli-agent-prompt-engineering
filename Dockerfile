# השתמש בתמונה רשמית של Python
FROM python:3.13-slim

# הגדרת תיקיית העבודה בתוך הקונטיינר
WORKDIR /app

# העתקת קבצי הדרישות תחילה (לניצול זיכרון המטמון של Docker)
COPY requirements.txt .

# התקנת התלויות
# התקנת התלויות עם הגדרת שרתים מהימנים לעקיפת בעיית ה-SSL
RUN pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
# העתקת שאר קבצי הפרויקט (main.py, prompts.py וכו')
COPY . .

# חשיפת הפורט עליו רץ Gradio (ברירת המחדל היא 7860)
EXPOSE 7860

# הגדרת משתנה סביבה כדי ש-Gradio יקבל חיבורים חיצוניים
ENV GRADIO_SERVER_NAME="0.0.0.0"

# הפקודה להרצת האפליקציה
CMD ["python", "main.py"]