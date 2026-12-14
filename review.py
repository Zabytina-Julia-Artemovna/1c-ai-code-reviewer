import requests
import json
import smtplib
from email.mime.text import MIMEText
from email.header import Header
import os
import sys
from dotenv import load_dotenv

load_dotenv()

if len(sys.argv) < 2:
    print("Использование: python review.py <путь_к_файлу_с_кодом_1С>")
    sys.exit(1)

with open(sys.argv[1], 'r', encoding='utf-8') as f:
    code_1c = f.read()

prompt = f"""Ты эксперт по 1С. Проанализируй этот код и найди все проблемы:

{code_1c}

Перечисли ошибки по пунктам. Обрати внимание на:
- Производительность (запросы в циклах)
- Проверки на пустые ссылки
- Отсутствие транзакций
- Стиль кода
"""
print("Отправляю код на проверку...")

result = None  # инициализация до try

try:
    response = requests.post(
        'http://localhost:11434/api/generate',
        json={
            'model': 'deepseek-coder:1.3b',
            'prompt': prompt,
            'stream': False,
            'options': {
                'temperature': 0,
                'seed': 42,
                'num_predict': 1024
            }
        },
        timeout=600
    )
    # Проверка HTTP-статуса
    if response.status_code != 200:
        error_body = response.json().get('error', response.text)
        print(f"Ошибка Ollama. Код: {response.status_code}. Тело: {error_body}")
    else:
        data = response.json()
        if 'response' in data:
            result = data['response']
        else:
            print(f"В ответе нет поля 'response'. Ответ: {response.text}")
except requests.exceptions.ConnectionError:
    print("Ошибка: Не удаётся подключиться к Ollama.")
    print("Проверь, что Ollama запущена (команда: ollama serve)")
except Exception as e:
    print(f"Произошла ошибка: {e}")


def send_email(report_text):
    sender = os.getenv("EMAIL_SENDER")
    password = os.getenv("EMAIL_PASSWORD")
    recipient = os.getenv("EMAIL_RECIPIENT")

    msg = MIMEText(report_text, 'plain', 'utf-8')
    msg['Subject'] = Header("Результат ИИ-ревью кода 1С", 'utf-8')
    msg['From'] = sender
    msg['To'] = recipient

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender, password)
            server.send_message(msg)
        print("Письмо отправлено!")
    except Exception as e:
        print(f"Ошибка отправки почты: {e}")


# Отправляем письмо только если result получен
if result:
    out_path = sys.argv[1].replace('.bsl', '_review.txt')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(result)
    print(f"Ревью сохранено в {out_path}")
    send_email(result)
else:
    print("Письмо не отправлено: результат ревью не получен.")