import logging
import smtplib

logger = logging.getLogger(__name__)


class NotificationService:
    """Envia notificações por e-mail. Sem SMTP configurado, apenas registra no log."""

    def __init__(self, smtp_host, smtp_port, smtp_user, smtp_password):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password

    @property
    def is_configured(self):
        return bool(self.smtp_host and self.smtp_user)

    def send_email(self, to, subject, body):
        if not self.is_configured:
            logger.info('SMTP não configurado; e-mail para %s não enviado (%s)', to, subject)
            return False
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.smtp_user, to, f'Subject: {subject}\n\n{body}')
            logger.info('E-mail enviado para %s', to)
            return True
        except (smtplib.SMTPException, OSError):
            logger.exception('Erro ao enviar e-mail para %s', to)
            return False

    def notify_task_assigned(self, user, task):
        subject = f'Nova task atribuída: {task.title}'
        body = (
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f'Prioridade: {task.priority}\nStatus: {task.status}'
        )
        return self.send_email(user.email, subject, body)
