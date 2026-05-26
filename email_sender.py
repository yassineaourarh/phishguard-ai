"""
📧 Module d'Envoi d'Emails Sécurisé pour Formation Anti-Phishing
Supporte SMTP et API providers (SendGrid, Mailgun)

Auteur: Projet GenAI
Date: Février 2026
"""

import smtplib
import ssl
import json
import os
import uuid
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, List, Literal
from dataclasses import dataclass, asdict
from urllib.parse import urlparse

# ============================================================================
# CONFIGURATION PAR DÉFAUT
# ============================================================================

# Domaines autorisés dans les liens des emails
ALLOWED_LINK_DOMAINS = ["training.local", "phishing-training.local", "security-awareness.local", "localhost"]

# Allowlist des adresses email autorisées à recevoir des simulations (en mode strict)
EMAIL_ALLOWLIST_FILE = "data/email_allowlist.json"

# Fichiers de stockage
OUTBOX_FILE = "data/email_outbox.jsonl"
ERROR_LOG_FILE = "data/email_errors.jsonl"

# Disclaimers obligatoires
MANDATORY_DISCLAIMERS = [
    "SIMULATION",
    "FORMATION",
    "TRAINING",
    "EXERCICE",
    "ENTRAÎNEMENT"
]

# Footer ajouté automatiquement
AUTO_FOOTER = """
<br><hr style="border: 1px dashed #FF6B6B; margin: 20px 0;">
<div style="background-color: #FFF3CD; padding: 15px; border-radius: 5px; border: 2px solid #FFD60A;">
    <p style="margin: 0; color: #856404; font-size: 12px;">
        <strong>⚠️ CECI EST UN EMAIL DE SIMULATION ANTI-PHISHING</strong><br>
        Cet email fait partie d'un exercice pédagogique de cybersécurité.<br>
        Si vous recevez cet email, vous participez à une formation organisée par votre entreprise.<br>
        Ne communiquez <u>jamais</u> vos identifiants réels.
    </p>
</div>
"""


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class EmailConfig:
    """Configuration du serveur email."""
    provider: Literal["smtp", "sendgrid", "mailgun"] = "smtp"
    
    # SMTP settings
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    
    # SendGrid settings
    sendgrid_api_key: str = ""
    
    # Mailgun settings
    mailgun_api_key: str = ""
    mailgun_domain: str = ""
    
    # From address
    from_email: str = "security-training@training.local"
    from_name: str = "Équipe Sécurité IT (Formation)"


@dataclass
class EmailMessage:
    """Structure d'un email à envoyer."""
    to: str
    subject: str
    html_body: str
    campaign_id: str
    message_id: str = ""
    from_email: str = ""
    from_name: str = ""
    
    def __post_init__(self):
        if not self.message_id:
            self.message_id = str(uuid.uuid4())


@dataclass
class SendResult:
    """Résultat d'un envoi d'email."""
    success: bool
    message_id: str
    recipient: str
    campaign_id: str
    timestamp: str
    error: Optional[str] = None
    provider: str = "unknown"


# ============================================================================
# VALIDATIONS DE SÉCURITÉ
# ============================================================================

class EmailSecurityValidator:
    """Validateur de sécurité pour les emails de simulation."""
    
    def __init__(
        self,
        allowed_domains: List[str] = None,
        allowlist_file: str = None,
        strict_mode: bool = False
    ):
        self.allowed_domains = allowed_domains or ALLOWED_LINK_DOMAINS
        self.allowlist_file = Path(allowlist_file or EMAIL_ALLOWLIST_FILE)
        self.strict_mode = strict_mode
        self._allowlist_cache = None
    
    def _load_allowlist(self) -> List[str]:
        """Charge la liste blanche des adresses autorisées."""
        if self._allowlist_cache is not None:
            return self._allowlist_cache
        
        if self.allowlist_file.exists():
            with open(self.allowlist_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._allowlist_cache = data.get("emails", [])
        else:
            self._allowlist_cache = []
        
        return self._allowlist_cache
    
    def add_to_allowlist(self, emails: List[str]) -> None:
        """Ajoute des emails à la liste blanche."""
        current = self._load_allowlist()
        updated = list(set(current + emails))
        
        self.allowlist_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.allowlist_file, "w", encoding="utf-8") as f:
            json.dump({"emails": updated, "updated_at": datetime.now().isoformat()}, f, indent=2)
        
        self._allowlist_cache = updated
    
    def validate_recipient(self, email: str) -> tuple[bool, str]:
        """
        Valide si un destinataire peut recevoir un email de simulation.
        Returns: (is_valid, reason)
        """
        # Format email basique
        email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_regex, email):
            return False, f"Format email invalide: {email}"
        
        # Mode strict: vérifier allowlist
        if self.strict_mode:
            allowlist = self._load_allowlist()
            if email.lower() not in [e.lower() for e in allowlist]:
                return False, f"Email non autorisé (strict mode): {email}"
        
        return True, "OK"
    
    def validate_content(self, subject: str, body: str) -> tuple[bool, List[str]]:
        """
        Valide le contenu d'un email (liens, disclaimers, etc.)
        Returns: (is_valid, list_of_issues)
        """
        issues = []
        
        # 1. Vérifier présence du disclaimer
        combined = f"{subject} {body}".upper()
        has_disclaimer = any(d in combined for d in MANDATORY_DISCLAIMERS)
        if not has_disclaimer:
            issues.append("Disclaimer obligatoire manquant (SIMULATION/TRAINING/EXERCICE)")
        
        # 2. Vérifier les liens
        url_pattern = r'https?://[^\s<>"\']+|href=["\']([^"\']+)'
        urls = re.findall(url_pattern, body, re.IGNORECASE)
        
        for url_match in urls:
            url = url_match if isinstance(url_match, str) else url_match[0]
            if not url:
                continue
            
            try:
                parsed = urlparse(url)
                domain = parsed.netloc.lower()
                
                # Enlever le port si présent
                if ":" in domain:
                    domain = domain.split(":")[0]
                
                if domain and domain not in self.allowed_domains:
                    issues.append(f"Domaine non autorisé: {domain} (autorisés: {self.allowed_domains})")
            except Exception:
                pass
        
        # 3. Vérifier absence de demandes de credentials dangereuses
        dangerous_patterns = [
            r"votre\s+mot\s+de\s+passe\s+actuel",
            r"enter\s+your\s+current\s+password",
            r"numéro\s+de\s+carte",
            r"credit\s+card\s+number",
            r"code\s+cvv",
            r"numéro\s+de\s+sécurité\s+sociale"
        ]
        
        body_lower = body.lower()
        for pattern in dangerous_patterns:
            if re.search(pattern, body_lower, re.IGNORECASE):
                issues.append(f"Contenu dangereux détecté (pattern: {pattern})")
        
        return len(issues) == 0, issues
    
    def validate_email(self, email: EmailMessage) -> tuple[bool, List[str]]:
        """Validation complète d'un email."""
        all_issues = []
        
        # Valider destinataire
        valid_recipient, reason = self.validate_recipient(email.to)
        if not valid_recipient:
            all_issues.append(reason)
        
        # Valider contenu
        valid_content, content_issues = self.validate_content(email.subject, email.html_body)
        all_issues.extend(content_issues)
        
        return len(all_issues) == 0, all_issues


# ============================================================================
# CLASSE PRINCIPALE D'ENVOI
# ============================================================================

class PhishingEmailSender:
    """
    Classe principale pour l'envoi d'emails de simulation anti-phishing.
    Supporte SMTP et API providers.
    """
    
    def __init__(
        self,
        config: EmailConfig = None,
        validator: EmailSecurityValidator = None,
        auto_add_footer: bool = True,
        dry_run: bool = False
    ):
        self.config = config or EmailConfig()
        self.validator = validator or EmailSecurityValidator()
        self.auto_add_footer = auto_add_footer
        self.dry_run = dry_run  # Mode test: log sans envoyer
        
        # Fichiers de stockage
        self.outbox_path = Path(OUTBOX_FILE)
        self.error_path = Path(ERROR_LOG_FILE)
        
        # Créer les dossiers si nécessaire
        self.outbox_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _add_footer(self, html_body: str) -> str:
        """Ajoute le footer de sécurité automatiquement."""
        if AUTO_FOOTER.strip() not in html_body:
            # Insérer avant </body> si présent, sinon à la fin
            if "</body>" in html_body.lower():
                html_body = re.sub(
                    r"(</body>)", 
                    f"{AUTO_FOOTER}\\1", 
                    html_body, 
                    flags=re.IGNORECASE
                )
            else:
                html_body += AUTO_FOOTER
        return html_body
    
    def _log_outbox(self, result: SendResult) -> None:
        """Log l'email envoyé dans l'outbox."""
        with open(self.outbox_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(result), ensure_ascii=False) + "\n")
    
    def _log_error(self, result: SendResult) -> None:
        """Log l'erreur d'envoi."""
        with open(self.error_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(result), ensure_ascii=False) + "\n")
    
    def _send_smtp(self, email: EmailMessage) -> SendResult:
        """Envoie via SMTP."""
        cfg = self.config
        timestamp = datetime.now(timezone.utc).isoformat()
        
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = email.subject
            msg["From"] = f"{email.from_name or cfg.from_name} <{email.from_email or cfg.from_email}>"
            msg["To"] = email.to
            msg["X-Campaign-ID"] = email.campaign_id
            msg["X-Message-ID"] = email.message_id
            
            # Corps HTML
            html_part = MIMEText(email.html_body, "html", "utf-8")
            msg.attach(html_part)
            
            # Connexion et envoi
            context = ssl.create_default_context()
            
            with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port) as server:
                if cfg.smtp_use_tls:
                    server.starttls(context=context)
                
                if cfg.smtp_user and cfg.smtp_password:
                    server.login(cfg.smtp_user, cfg.smtp_password)
                
                server.send_message(msg)
            
            return SendResult(
                success=True,
                message_id=email.message_id,
                recipient=email.to,
                campaign_id=email.campaign_id,
                timestamp=timestamp,
                provider="smtp"
            )
        
        except Exception as e:
            return SendResult(
                success=False,
                message_id=email.message_id,
                recipient=email.to,
                campaign_id=email.campaign_id,
                timestamp=timestamp,
                error=str(e),
                provider="smtp"
            )
    
    def _send_sendgrid(self, email: EmailMessage) -> SendResult:
        """Envoie via SendGrid API."""
        timestamp = datetime.now(timezone.utc).isoformat()
        
        try:
            import requests
            
            cfg = self.config
            
            payload = {
                "personalizations": [{"to": [{"email": email.to}]}],
                "from": {"email": cfg.from_email, "name": cfg.from_name},
                "subject": email.subject,
                "content": [{"type": "text/html", "value": email.html_body}],
                "custom_args": {
                    "campaign_id": email.campaign_id,
                    "message_id": email.message_id
                }
            }
            
            response = requests.post(
                "https://api.sendgrid.com/v3/mail/send",
                headers={
                    "Authorization": f"Bearer {cfg.sendgrid_api_key}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=30
            )
            
            if response.status_code in [200, 201, 202]:
                return SendResult(
                    success=True,
                    message_id=email.message_id,
                    recipient=email.to,
                    campaign_id=email.campaign_id,
                    timestamp=timestamp,
                    provider="sendgrid"
                )
            else:
                return SendResult(
                    success=False,
                    message_id=email.message_id,
                    recipient=email.to,
                    campaign_id=email.campaign_id,
                    timestamp=timestamp,
                    error=f"HTTP {response.status_code}: {response.text}",
                    provider="sendgrid"
                )
        
        except Exception as e:
            return SendResult(
                success=False,
                message_id=email.message_id,
                recipient=email.to,
                campaign_id=email.campaign_id,
                timestamp=timestamp,
                error=str(e),
                provider="sendgrid"
            )
    
    def _send_mailgun(self, email: EmailMessage) -> SendResult:
        """Envoie via Mailgun API."""
        timestamp = datetime.now(timezone.utc).isoformat()
        
        try:
            import requests
            
            cfg = self.config
            
            response = requests.post(
                f"https://api.mailgun.net/v3/{cfg.mailgun_domain}/messages",
                auth=("api", cfg.mailgun_api_key),
                data={
                    "from": f"{cfg.from_name} <{cfg.from_email}>",
                    "to": email.to,
                    "subject": email.subject,
                    "html": email.html_body,
                    "v:campaign_id": email.campaign_id,
                    "v:message_id": email.message_id
                },
                timeout=30
            )
            
            if response.status_code == 200:
                return SendResult(
                    success=True,
                    message_id=email.message_id,
                    recipient=email.to,
                    campaign_id=email.campaign_id,
                    timestamp=timestamp,
                    provider="mailgun"
                )
            else:
                return SendResult(
                    success=False,
                    message_id=email.message_id,
                    recipient=email.to,
                    campaign_id=email.campaign_id,
                    timestamp=timestamp,
                    error=f"HTTP {response.status_code}: {response.text}",
                    provider="mailgun"
                )
        
        except Exception as e:
            return SendResult(
                success=False,
                message_id=email.message_id,
                recipient=email.to,
                campaign_id=email.campaign_id,
                timestamp=timestamp,
                error=str(e),
                provider="mailgun"
            )
    
    def send_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        campaign_id: str,
        skip_validation: bool = False
    ) -> SendResult:
        """
        Envoie un email de simulation.
        
        Args:
            to: Adresse email du destinataire
            subject: Sujet de l'email
            html_body: Corps HTML de l'email
            campaign_id: ID de la campagne associée
            skip_validation: Si True, bypass les validations (dangereux!)
        
        Returns:
            SendResult avec le statut de l'envoi
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Créer l'objet email
        email = EmailMessage(
            to=to,
            subject=subject,
            html_body=html_body,
            campaign_id=campaign_id
        )
        
        # Ajouter le footer si activé
        if self.auto_add_footer:
            email.html_body = self._add_footer(email.html_body)
        
        # Validation de sécurité
        if not skip_validation:
            is_valid, issues = self.validator.validate_email(email)
            if not is_valid:
                result = SendResult(
                    success=False,
                    message_id=email.message_id,
                    recipient=to,
                    campaign_id=campaign_id,
                    timestamp=timestamp,
                    error=f"Validation failed: {'; '.join(issues)}",
                    provider="validation"
                )
                self._log_error(result)
                return result
        
        # Mode dry-run: log seulement
        if self.dry_run:
            result = SendResult(
                success=True,
                message_id=email.message_id,
                recipient=to,
                campaign_id=campaign_id,
                timestamp=timestamp,
                provider="dry_run"
            )
            self._log_outbox(result)
            return result
        
        # Envoi selon le provider
        provider = self.config.provider
        
        if provider == "smtp":
            result = self._send_smtp(email)
        elif provider == "sendgrid":
            result = self._send_sendgrid(email)
        elif provider == "mailgun":
            result = self._send_mailgun(email)
        else:
            result = SendResult(
                success=False,
                message_id=email.message_id,
                recipient=to,
                campaign_id=campaign_id,
                timestamp=timestamp,
                error=f"Provider inconnu: {provider}",
                provider="unknown"
            )
        
        # Log le résultat
        if result.success:
            self._log_outbox(result)
        else:
            self._log_error(result)
        
        return result
    
    def send_campaign(
        self,
        recipients: List[str],
        subject: str,
        html_body: str,
        campaign_id: str
    ) -> Dict[str, List[SendResult]]:
        """
        Envoie un email à plusieurs destinataires.
        
        Returns:
            {
                "success": [SendResult, ...],
                "failed": [SendResult, ...]
            }
        """
        results = {"success": [], "failed": []}
        
        for recipient in recipients:
            result = self.send_email(
                to=recipient,
                subject=subject,
                html_body=html_body,
                campaign_id=campaign_id
            )
            
            if result.success:
                results["success"].append(result)
            else:
                results["failed"].append(result)
        
        return results

    def send_personalized_campaign(
        self,
        contacts: List[Dict[str, str]],
        subject: str,
        html_body: str,
        campaign_id: str,
        enable_tracking: bool = True,
        tracking_base_url: str = "http://localhost:8502"
    ) -> Dict[str, List[SendResult]]:
        """
        Envoie des emails personnalisés à une liste de contacts.
        
        Chaque contact est un dict avec au minimum 'email' et optionnellement
        'nom', 'prenom' et toute autre clé utilisable comme placeholder.
        Les placeholders {nom}, {prenom}, {email} dans le sujet et le corps
        sont remplacés par les valeurs du contact.
        
        Si enable_tracking=True, injecte un pixel d'ouverture, des liens trackés
        et un bouton de signalement dans chaque email.
        
        Args:
            contacts: Liste de dicts [{"nom": "Dupont", "prenom": "Jean", "email": "j@ex.com"}, ...]
            subject: Sujet avec placeholders optionnels ({nom}, {prenom}, etc.)
            html_body: Corps HTML avec placeholders optionnels
            campaign_id: ID de la campagne
            enable_tracking: Activer le tracking (ouverture, clic, signalement)
            tracking_base_url: URL de base du serveur de tracking
        
        Returns:
            {"success": [SendResult, ...], "failed": [SendResult, ...]}
        """
        # Import conditionnel du tracking
        if enable_tracking:
            try:
                from tracking_server import (
                    generate_tracking_id,
                    save_tracking_link,
                    inject_tracking_into_email,
                )
                tracking_available = True
            except ImportError:
                tracking_available = False
        else:
            tracking_available = False

        results = {"success": [], "failed": []}

        for contact in contacts:
            # Construire les valeurs de remplacement
            replacements = {
                "nom": contact.get("nom", ""),
                "prenom": contact.get("prenom", ""),
                "email": contact.get("email", ""),
            }
            # Ajouter toutes les clés supplémentaires du contact
            for key, value in contact.items():
                if key not in replacements:
                    replacements[key] = str(value)

            # Remplacer les placeholders dans le sujet et le corps
            personalized_subject = subject
            personalized_body = html_body
            for key, value in replacements.items():
                personalized_subject = personalized_subject.replace(f"{{{key}}}", value)
                personalized_body = personalized_body.replace(f"{{{key}}}", value)

            # Valider AVANT l'injection du tracking (les URLs tracking ne
            # font pas partie du contenu pédagogique et ne doivent pas être
            # vérifiées par le validateur de domaines).
            pre_tracking_email = EmailMessage(
                to=contact["email"],
                subject=personalized_subject,
                html_body=personalized_body,
                campaign_id=campaign_id
            )
            is_valid, issues = self.validator.validate_email(pre_tracking_email)
            if not is_valid:
                result = SendResult(
                    success=False,
                    message_id=pre_tracking_email.message_id,
                    recipient=contact["email"],
                    campaign_id=campaign_id,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    error=f"Validation failed: {'; '.join(issues)}",
                    provider="validation"
                )
                results["failed"].append(result)
                continue

            # Injecter le tracking si activé (après validation)
            if tracking_available:
                tid = generate_tracking_id(campaign_id, contact["email"])
                recipient_name = f"{contact.get('prenom', '')} {contact.get('nom', '')}".strip()
                save_tracking_link(tid, campaign_id, contact["email"], recipient_name)
                personalized_body = inject_tracking_into_email(
                    personalized_body, tid, tracking_base_url
                )

            result = self.send_email(
                to=contact["email"],
                subject=personalized_subject,
                html_body=personalized_body,
                campaign_id=campaign_id,
                skip_validation=True
            )

            if result.success:
                results["success"].append(result)
            else:
                results["failed"].append(result)

        return results
    
    def get_outbox(self, campaign_id: str = None) -> List[Dict]:
        """Récupère les emails envoyés (optionnellement filtrés par campagne)."""
        emails = []
        
        if self.outbox_path.exists():
            with open(self.outbox_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        record = json.loads(line)
                        if campaign_id is None or record.get("campaign_id") == campaign_id:
                            emails.append(record)
        
        return emails
    
    def get_errors(self, campaign_id: str = None) -> List[Dict]:
        """Récupère les erreurs d'envoi (optionnellement filtrées par campagne)."""
        errors = []
        
        if self.error_path.exists():
            with open(self.error_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        record = json.loads(line)
                        if campaign_id is None or record.get("campaign_id") == campaign_id:
                            errors.append(record)
        
        return errors


# ============================================================================
# FONCTION HELPER SIMPLE
# ============================================================================

def send_phishing_simulation_email(
    to: str,
    subject: str,
    html_body: str,
    campaign_id: str,
    smtp_host: str = None,
    smtp_port: int = 587,
    smtp_user: str = None,
    smtp_password: str = None,
    dry_run: bool = True
) -> SendResult:
    """
    Fonction helper simplifiée pour envoyer un email de simulation.
    Par défaut en mode dry_run (pas d'envoi réel).
    
    Exemple:
        result = send_phishing_simulation_email(
            to="test@company.com",
            subject="[SIMULATION] Urgent: Reset password",
            html_body="<p>Click here: <a href='http://training.local/reset'>Reset</a></p>",
            campaign_id="camp_12345",
            dry_run=True  # Change à False pour envoyer vraiment
        )
    """
    config = EmailConfig(
        provider="smtp",
        smtp_host=smtp_host or "smtp.gmail.com",
        smtp_port=smtp_port,
        smtp_user=smtp_user or "",
        smtp_password=smtp_password or ""
    )
    
    sender = PhishingEmailSender(config=config, dry_run=dry_run)
    return sender.send_email(to, subject, html_body, campaign_id)


# ============================================================================
# EXEMPLE D'UTILISATION
# ============================================================================

if __name__ == "__main__":
    # Exemple: mode test (dry_run)
    result = send_phishing_simulation_email(
        to="jean.dupont@example.com",
        subject="[SIMULATION FORMATION] Action requise: Vérifiez votre compte",
        html_body="""
        <html>
        <body>
        <p>Bonjour,</p>
        <p>Votre compte expire dans 24h. Cliquez ici pour le renouveler:</p>
        <p><a href="http://training.local/renew">http://training.local/renew</a></p>
        <p><strong>⚠️ CECI EST UNE SIMULATION DE FORMATION</strong></p>
        </body>
        </html>
        """,
        campaign_id="camp_test_001",
        dry_run=True  # Pas d'envoi réel
    )
    
    print(f"Résultat: {'✅ Succès' if result.success else '❌ Échec'}")
    print(f"Message ID: {result.message_id}")
    if result.error:
        print(f"Erreur: {result.error}")
