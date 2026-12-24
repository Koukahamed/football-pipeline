"""Generate a preview first; SMTP is invoked only without --preview-only."""
import argparse
import os
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr
from product import dataset, email_content, favorites_email_content, favorite_records, match_date, OUT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview-only', action='store_true')
    parser.add_argument('--favorites-only', action='store_true')
    args = parser.parse_args()
    data = dataset()
    html, plain = favorites_email_content(data) if args.favorites_only else email_content(data)
    OUT.mkdir(parents=True, exist_ok=True)
    preview_name = 'email_favorites_preview.html' if args.favorites_only else 'email_preview.html'
    (OUT / preview_name).write_text(html, encoding='utf-8')
    if args.preview_only:
        print('Email preview generated; nothing sent.')
        return
    if args.favorites_only:
        has_content = bool(favorite_records(data))
    else:
        has_content = any(
            str(match_date(match).date()) == data['today']
            and match.get('status') in ('SCHEDULED', 'TIMED', 'IN_PLAY', 'PAUSED', 'FINISHED')
            for league in data['leagues'].values()
            for match in league['matches']
        )
    if not has_content:
        print('Email skipped: no eligible favorites today.' if args.favorites_only
              else 'Email skipped: no matches today.')
        return
    required = ['SMTP_HOST', 'SMTP_USER', 'SMTP_PASS', 'EMAIL_TO']
    if any(not os.environ.get(key) for key in required):
        raise SystemExit('Missing required SMTP configuration')
    recipients = [value.strip() for value in os.environ['EMAIL_TO'].split(',') if value.strip()]
    sender = os.environ.get('EMAIL_FROM') or os.environ['SMTP_USER']
    msg = EmailMessage()
    msg['Subject'] = (f"⚽ Football Daily — Favoris ≥ 70 % — {data['today']}" if args.favorites_only
                      else f"⚽ Football Daily — {data['today']} : résultats et matchs du jour")
    msg['From'] = sender
    msg['To'] = ', '.join(recipients)
    msg.set_content(plain)
    msg.add_alternative(html, subtype='html')
    with smtplib.SMTP(os.environ['SMTP_HOST'], int(os.environ.get('SMTP_PORT') or '587'), timeout=30) as server:
        server.starttls()
        server.login(os.environ['SMTP_USER'], os.environ['SMTP_PASS'])
        server.send_message(msg, from_addr=parseaddr(sender)[1], to_addrs=recipients)
    print('Email sent successfully.')


if __name__ == '__main__':
    main()

