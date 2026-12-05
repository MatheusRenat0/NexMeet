import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

log = logging.getLogger("uvicorn.error")


def configurado() -> bool:
    return bool(settings.smtp_host)


def enviar(destino: str, assunto: str, texto: str) -> bool:
    """Retorna False em caso de falha: quem chama decide se tenta de novo (RNF-08)."""
    mensagem = EmailMessage()
    mensagem["From"], mensagem["To"], mensagem["Subject"] = settings.smtp_remetente, destino, assunto
    mensagem.set_content(texto)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(mensagem)
        return True
    except (OSError, smtplib.SMTPException) as erro:
        log.warning("Falha ao enviar e-mail: %s", type(erro).__name__)
        return False
