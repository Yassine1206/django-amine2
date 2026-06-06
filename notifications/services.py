"""Service couche pour créer et envoyer des notifications.

Usage :

    from notifications.services import notify

    notify(
        event=Notification.Event.ALERT_CREATED,
        recipient_user=user,
        title="Nouvelle alerte",
        message="Score 78 — risque critique",
        link="/education/alertes/12/",
    )
"""
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from notifications.models import Notification


def notify(
    *,
    event: str,
    title: str,
    message: str = "",
    link: str = "",
    recipient_user=None,
    recipient_email: str = "",
    payload: dict | None = None,
    also_email: bool = False,
):
    """Crée une notification in-app, et éventuellement déclenche un email.

    - Si `recipient_user` est fourni → notification in-app.
    - Si `recipient_email` est fourni → notification email (canal = EMAIL).
    - Si les deux, ou `also_email=True`, on envoie aussi un email à l'utilisateur.
    """
    if not recipient_user and not recipient_email:
        raise ValueError("Une notification doit avoir un destinataire (user OU email).")

    notif = Notification.objects.create(
        recipient_user=recipient_user,
        recipient_email=recipient_email or "",
        channel=Notification.Channel.IN_APP if recipient_user else Notification.Channel.EMAIL,
        event=event,
        title=title,
        message=message,
        link=link,
        payload=payload or {},
    )

    # Envoi email si demandé
    target_email = recipient_email or (recipient_user.email if recipient_user else None)
    if (also_email or not recipient_user) and target_email:
        _send_email(target_email, title, message, link, notif)

    return notif


def _send_email(to_email, title, message, link, notif):
    try:
        body_lines = [message or "", ""]
        if link:
            body_lines.append(f"Lien : {link}")
        send_mail(
            subject=f"[{getattr(settings, 'SITE_NAME', 'Concept Central')}] {title}",
            message="\n".join(body_lines),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@ecole.tn"),
            recipient_list=[to_email],
            fail_silently=True,
        )
        notif.sent_via_email_at = timezone.now()
        notif.save(update_fields=["sent_via_email_at"])
    except Exception:
        # On ne casse jamais le flux applicatif sur un email
        pass


def mark_all_read(user):
    return Notification.objects.filter(
        recipient_user=user, read_at__isnull=True
    ).update(read_at=timezone.now())


def unread_count(user):
    if not user.is_authenticated:
        return 0
    return Notification.objects.filter(
        recipient_user=user, read_at__isnull=True
    ).count()
