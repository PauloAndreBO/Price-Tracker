"""Script temporário: envia uma mensagem de teste ao Telegram."""

from src.notifications.telegram import NotificationError, send_message

try:
    send_message("✅ Price Tracker: mensagem de teste. Se você leu isso, o bot funciona!")
    print("Mensagem enviada. Confira o Telegram.")
except NotificationError as erro:
    print(f"Erro: {erro}")