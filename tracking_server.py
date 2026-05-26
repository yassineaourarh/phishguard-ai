"""
📊 Serveur de Tracking pour campagnes anti-phishing
Enregistre : ouvertures, clics sur liens, signalements

Auteur: Projet GenAI
Date: Février 2026
"""

import json
import uuid
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# ============================================================================
# STOCKAGE DES ÉVÉNEMENTS DE TRACKING
# ============================================================================

TRACKING_DIR = Path("data")
TRACKING_EVENTS_FILE = TRACKING_DIR / "tracking_events.jsonl"
TRACKING_LINKS_FILE = TRACKING_DIR / "tracking_links.json"

# Pixel transparent 1x1 PNG (base64 décodé)
TRANSPARENT_PIXEL = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
    b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
    b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01'
    b'\r\n\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
)


def _ensure_dir():
    """Crée le dossier data/ si nécessaire."""
    TRACKING_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================================
# GESTION DES TRACKING IDs
# ============================================================================

def generate_tracking_id(campaign_id: str, recipient_email: str) -> str:
    """Génère un ID de tracking unique pour un destinataire dans une campagne."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{campaign_id}:{recipient_email}"))


def save_tracking_link(
    tracking_id: str,
    campaign_id: str,
    recipient_email: str,
    recipient_name: str = ""
):
    """Enregistre le mapping tracking_id -> info destinataire."""
    _ensure_dir()
    
    links = {}
    if TRACKING_LINKS_FILE.exists():
        with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
            links = json.load(f)
    
    links[tracking_id] = {
        "campaign_id": campaign_id,
        "email": recipient_email,
        "name": recipient_name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    with open(TRACKING_LINKS_FILE, "w", encoding="utf-8") as f:
        json.dump(links, f, ensure_ascii=False, indent=2)


def get_tracking_info(tracking_id: str) -> Optional[Dict]:
    """Récupère les infos d'un tracking ID."""
    if not TRACKING_LINKS_FILE.exists():
        return None
    
    with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
        links = json.load(f)
    
    return links.get(tracking_id)


# ============================================================================
# ENREGISTREMENT DES ÉVÉNEMENTS
# ============================================================================

def record_event(tracking_id: str, event_type: str, metadata: Dict = None):
    """
    Enregistre un événement de tracking.
    
    event_type: 'open', 'click', 'report'
    """
    _ensure_dir()
    
    info = get_tracking_info(tracking_id) or {}
    
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tracking_id": tracking_id,
        "event_type": event_type,
        "campaign_id": info.get("campaign_id", "unknown"),
        "recipient_email": info.get("email", "unknown"),
        "recipient_name": info.get("name", ""),
        "metadata": metadata or {}
    }
    
    with open(TRACKING_EVENTS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    
    return event


def get_all_events(campaign_id: str = None) -> List[Dict]:
    """Récupère tous les événements, optionnellement filtrés par campagne."""
    events = []
    
    if not TRACKING_EVENTS_FILE.exists():
        return events
    
    with open(TRACKING_EVENTS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                event = json.loads(line)
                if campaign_id is None or event.get("campaign_id") == campaign_id:
                    events.append(event)
    
    return events


def _compute_not_opened(campaign_id, opened_by: set) -> list:
    """Calcule la liste des destinataires n'ayant pas ouvert l'email."""
    try:
        if not TRACKING_LINKS_FILE.exists():
            return []
        with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
            links = json.load(f)
        all_emails = set(
            v["email"] for v in links.values()
            if (campaign_id is None or v.get("campaign_id") == campaign_id)
        )
        return list(all_emails - opened_by)
    except Exception:
        return []


def get_campaign_stats(campaign_id: str = None) -> Dict:
    """
    Calcule les statistiques d'une campagne.
    
    Returns:
        Dict avec les métriques clés
    """
    events = get_all_events(campaign_id)
    
    # Compter les destinataires uniques par type d'événement
    opened_by = set()
    clicked_by = set()
    reported_by = set()
    all_recipients = set()
    
    event_timeline = []
    
    for ev in events:
        email = ev.get("recipient_email", "unknown")
        all_recipients.add(email)
        
        if ev["event_type"] == "open":
            opened_by.add(email)
        elif ev["event_type"] == "click":
            clicked_by.add(email)
        elif ev["event_type"] == "report":
            reported_by.add(email)
        
        event_timeline.append({
            "timestamp": ev["timestamp"],
            "email": email,
            "name": ev.get("recipient_name", ""),
            "event": ev["event_type"],
        })
    
    # Charger le nombre total de destinataires depuis les tracking links
    total_recipients = 0
    if TRACKING_LINKS_FILE.exists():
        with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
            links = json.load(f)
            if campaign_id:
                total_recipients = sum(
                    1 for v in links.values()
                    if v.get("campaign_id") == campaign_id
                )
            else:
                total_recipients = len(links)
    
    total = max(total_recipients, len(all_recipients), 1)
    
    return {
        "total_recipients": total,
        "opened": len(opened_by),
        "clicked": len(clicked_by),
        "reported": len(reported_by),
        "open_rate": round(len(opened_by) / total * 100, 1),
        "click_rate": round(len(clicked_by) / total * 100, 1),
        "report_rate": round(len(reported_by) / total * 100, 1),
        "opened_list": list(opened_by),
        "clicked_list": list(clicked_by),
        "reported_list": list(reported_by),
        "not_opened_list": _compute_not_opened(campaign_id, opened_by),
        "timeline": sorted(event_timeline, key=lambda x: x["timestamp"]),
    }


def get_all_campaigns() -> List[str]:
    """Récupère la liste de tous les campaign_id connus."""
    campaigns = set()
    
    if TRACKING_LINKS_FILE.exists():
        with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
            links = json.load(f)
            for v in links.values():
                cid = v.get("campaign_id")
                if cid:
                    campaigns.add(cid)
    
    return sorted(campaigns, reverse=True)


def get_recipient_detail(campaign_id: str = None) -> List[Dict]:
    """
    Retourne le détail par destinataire : a ouvert ? a cliqué ? a signalé ?
    """
    events = get_all_events(campaign_id)
    
    # Construire un dict par email
    recipients = {}
    
    # D'abord, charger tous les destinataires depuis les tracking links
    if TRACKING_LINKS_FILE.exists():
        with open(TRACKING_LINKS_FILE, "r", encoding="utf-8") as f:
            links = json.load(f)
            for tid, info in links.items():
                if campaign_id and info.get("campaign_id") != campaign_id:
                    continue
                email = info.get("email", "")
                if email and email not in recipients:
                    recipients[email] = {
                        "email": email,
                        "name": info.get("name", ""),
                        "opened": False,
                        "clicked": False,
                        "reported": False,
                        "open_time": None,
                        "click_time": None,
                        "report_time": None,
                    }
    
    # Enrichir avec les événements
    for ev in events:
        email = ev.get("recipient_email", "")
        if email not in recipients:
            recipients[email] = {
                "email": email,
                "name": ev.get("recipient_name", ""),
                "opened": False,
                "clicked": False,
                "reported": False,
                "open_time": None,
                "click_time": None,
                "report_time": None,
            }
        
        r = recipients[email]
        ts = ev.get("timestamp", "")
        
        if ev["event_type"] == "open" and not r["opened"]:
            r["opened"] = True
            r["open_time"] = ts
        elif ev["event_type"] == "click" and not r["clicked"]:
            r["clicked"] = True
            r["click_time"] = ts
        elif ev["event_type"] == "report" and not r["reported"]:
            r["reported"] = True
            r["report_time"] = ts
    
    return list(recipients.values())


# ============================================================================
# INJECTION DU TRACKING DANS LE HTML DE L'EMAIL
# ============================================================================

def inject_tracking_into_email(
    html_body: str,
    tracking_id: str,
    tracking_base_url: str = "http://localhost:8502"
) -> str:
    """
    Injecte le pixel d'ouverture et le lien de signalement dans l'email.
    Remplace aussi les liens training.local par des liens trackés.

    Args:
        html_body: Corps HTML de l'email
        tracking_id: ID unique du destinataire
        tracking_base_url: URL du serveur de tracking

    Returns:
        HTML modifié avec tracking
    """
    import re

    # 1) Ajouter le pixel d'ouverture (image invisible)
    pixel_url = f"{tracking_base_url}/track/open/{tracking_id}"
    tracking_pixel = f'<img src="{pixel_url}" width="1" height="1" style="display:none" alt="" />'

    # 2) Remplacer les liens training.local par des liens trackés
    def replace_link(match):
        original_url = match.group(1)
        tracked_url = f"{tracking_base_url}/track/click/{tracking_id}"
        return f'href="{tracked_url}"'

    html_tracked = re.sub(
        r'href="(https?://training\.local[^"]*)"',
        replace_link,
        html_body,
        flags=re.IGNORECASE
    )

    # 3) Ajouter un bouton "Signaler ce mail" avant la fermeture du body/HTML
    report_url = f"{tracking_base_url}/track/report/{tracking_id}"
    report_button = f"""
    <div style="margin-top:20px; padding:15px; border-top:2px solid #4CAF50; text-align:center;">
        <p style="color:#666; font-size:12px;">Vous pensez que cet email est suspect ?</p>
        <a href="{report_url}" 
           style="display:inline-block; padding:10px 24px; background-color:#4CAF50; 
                  color:white; text-decoration:none; border-radius:5px; font-weight:bold;">
           🚨 Signaler comme phishing
        </a>
    </div>
    """

    # Insérer avant </body> ou </html> ou à la fin
    if "</body>" in html_tracked.lower():
        html_tracked = re.sub(
            r'(</body>)',
            report_button + tracking_pixel + r'\1',
            html_tracked,
            flags=re.IGNORECASE
        )
    elif "</html>" in html_tracked.lower():
        html_tracked = re.sub(
            r'(</html>)',
            report_button + tracking_pixel + r'\1',
            html_tracked,
            flags=re.IGNORECASE
        )
    else:
        html_tracked += report_button + tracking_pixel

    return html_tracked


# ============================================================================
# SERVEUR HTTP DE TRACKING
# ============================================================================

class TrackingHandler(BaseHTTPRequestHandler):
    """Handler HTTP pour enregistrer les événements de tracking."""

    def log_message(self, format, *args):
        """Supprime les logs HTTP par défaut."""
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")

        # Routes: /track/open/{id}, /track/click/{id}, /track/report/{id}
        if len(parts) == 3 and parts[0] == "track":
            event_type = parts[1]
            tracking_id = parts[2]

            if event_type in ("open", "click", "report"):
                record_event(tracking_id, event_type)

                if event_type == "open":
                    # Retourner le pixel transparent
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                    self.end_headers()
                    self.wfile.write(TRANSPARENT_PIXEL)

                elif event_type == "click":
                    # Rediriger vers une page de formation
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    info = get_tracking_info(tracking_id)
                    name = info.get("name", "Collaborateur") if info else "Collaborateur"
                    page_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Formation Anti-Phishing</title></head>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:50px auto;padding:20px;text-align:center;">
<h1>⚠️ Ceci était un test de phishing</h1>
<p style="font-size:18px;">Bonjour <strong>{name}</strong>,</p>
<p>Vous avez cliqué sur un lien dans un <strong>email de simulation de phishing</strong>.</p>
<p>Pas de panique ! Cet exercice fait partie de notre programme de <strong>formation à la cybersécurité</strong>.</p>
<div style="background:#fff3cd;padding:15px;border-radius:8px;margin:20px 0;">
<h3>🎓 Ce qu'il fallait repérer :</h3>
<ul style="text-align:left;">
<li>L'urgence artificielle dans le message</li>
<li>Le lien suspect (domaine inhabituel)</li>
<li>La demande d'action immédiate</li>
</ul>
</div>
<p style="color:#28a745;font-weight:bold;">✅ La prochaine fois, pensez à signaler l'email !</p>
</body></html>"""
                    self.wfile.write(page_html.encode("utf-8"))

                elif event_type == "report":
                    # Page de confirmation de signalement
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    info = get_tracking_info(tracking_id)
                    name = info.get("name", "Collaborateur") if info else "Collaborateur"
                    page_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Signalement reçu</title></head>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:50px auto;padding:20px;text-align:center;">
<h1>🎉 Bravo {name} !</h1>
<p style="font-size:18px;">Vous avez correctement <strong>signalé cet email de phishing</strong>.</p>
<div style="background:#d4edda;padding:15px;border-radius:8px;margin:20px 0;">
<h3>✅ Excellent réflexe !</h3>
<p>Signaler les emails suspects est la meilleure réaction face au phishing.</p>
</div>
<p>Cet exercice fait partie de notre programme de formation à la cybersécurité.</p>
<p style="color:#28a745;font-weight:bold;">Continuez comme ça ! 💪</p>
</body></html>"""
                    self.wfile.write(page_html.encode("utf-8"))
                return

        # Route par défaut
        self.send_response(404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<h1>404 - Not Found</h1>")


# Variable globale pour le serveur
_server_instance = None
_server_thread = None


def start_tracking_server(port: int = 8502) -> bool:
    """
    Lance le serveur de tracking en arrière-plan.
    
    Returns:
        True si démarré, False si déjà en cours
    """
    global _server_instance, _server_thread

    if _server_instance is not None:
        return False  # Déjà lancé

    try:
        _server_instance = HTTPServer(("0.0.0.0", port), TrackingHandler)
        _server_thread = threading.Thread(target=_server_instance.serve_forever, daemon=True)
        _server_thread.start()
        return True
    except OSError:
        # Port déjà utilisé
        return False


def stop_tracking_server():
    """Arrête le serveur de tracking."""
    global _server_instance, _server_thread

    if _server_instance:
        _server_instance.shutdown()
        _server_instance = None
        _server_thread = None


def is_tracking_server_running() -> bool:
    """Vérifie si le serveur de tracking tourne."""
    return _server_instance is not None


# ============================================================================
# USAGE AUTONOME
# ============================================================================

if __name__ == "__main__":
    print("📊 Démarrage du serveur de tracking sur le port 8502...")
    start_tracking_server(8502)
    print("✅ Serveur lancé : http://localhost:8502")
    print("   /track/open/{id}   → Pixel d'ouverture")
    print("   /track/click/{id}  → Clic sur lien")
    print("   /track/report/{id} → Signalement")
    print("\nAppuyez sur Ctrl+C pour arrêter.")
    
    try:
        _server_thread.join()
    except KeyboardInterrupt:
        stop_tracking_server()
        print("\n🛑 Serveur arrêté.")
