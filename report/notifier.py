from typing import List, Dict
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests

logger = logging.getLogger(__name__)


class ReportNotifier:
    def __init__(self):
        from config.settings import settings
        self.settings = settings

    def send_dingtalk(self, webhook: str, message: str) -> bool:
        if not webhook:
            webhook = self.settings.DINGTALK_WEBHOOK

        if not webhook:
            return False

        try:
            resp = requests.post(webhook, json={'msgtype': 'text', 'text': {'content': message}})
            return resp.status_code == 200
        except Exception as e:
            logger.error(f"DingTalk send error: {e}")
            return False

    def send_email(self, subject: str, content: str, to_emails: List[str] = None) -> bool:
        if to_emails is None:
            to_emails = self.settings.EMAIL_TO

        if not to_emails:
            return False

        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.settings.EMAIL_FROM
            msg['To'] = ', '.join(to_emails)

            msg.attach(MIMEText(content, 'html', 'utf-8'))

            server = smtplib.SMTP(self.settings.EMAIL_SMTP, 25)
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            logger.error(f"Email send error: {e}")
            return False

    def notify(self, report: str, method: str = 'dingtalk') -> bool:
        if method == 'dingtalk':
            return self.send_dingtalk('', report[:2000])
        elif method == 'email':
            return self.send_email('每日选股报告', report)
        else:
            logger.warning(f"Unknown notify method: {method}")
            return False


report_notifier = ReportNotifier()
