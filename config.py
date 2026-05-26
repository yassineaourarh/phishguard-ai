# Configuration du Système de Formation Anti-Phishing

## Paramètres Globaux

### Modèle LLM
LLM_MODEL = "models/gemini-2.5-flash"  # ou "models/gemma-3-4b-it"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 500

### RAG
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 400
CHUNK_OVERLAP = 50
TOP_K_RESULTS = 3

### Validation
REQUIRE_DISCLAIMER = True
STRICT_MODE = False  # Si True, validation plus stricte
MIN_RED_FLAGS = 3
MAX_RED_FLAGS = 7

### Simulation
DEFAULT_DIFFICULTY = "medium"
DEFAULT_PROFILES = {
    "cautious": {"open": 0.65, "click": 0.05},
    "average": {"open": 0.75, "click": 0.15},
    "risky": {"open": 0.85, "click": 0.35}
}

## Chemins de Fichiers

BASE_DIR = "."
DOCS_DIR = "docs"
DATA_DIR = "data"
MCP_DIR = "mcp_server"

CHROMA_DB_PATH = "data/chroma_db"
CAMPAIGNS_FILE = "data/campaigns.jsonl"
OUTBOX_FILE = "data/outbox.jsonl"
EVENTS_FILE = "data/events.jsonl"

## Domaines Autorisés

ALLOWED_DOMAINS = ["training.local"]
FORBIDDEN_KEYWORDS = [
    "mot de passe", "password",
    "OTP", "one-time",
    "carte bancaire", "credit card",
    "numéro de compte", "bank details"
]

## Disclaimers Requis

DISCLAIMER_PATTERNS = [
    "SIMULATION",
    "ENTRAÎNEMENT",
    "TRAINING",
    "EXERCICE"
]

## Red Flags et Scoring

FLAG_WEIGHTS = {
    "urgency": 20,
    "authority": 20,
    "suspicious_link": 25,
    "attachment": 20,
    "language_issues": 15,
    "other": 5
}

FLAG_CATEGORIES = {
    "urgence": "urgency",
    "urgent": "urgency",
    "immédiat": "urgency",
    "immediate": "urgency",
    
    "autorité": "authority",
    "ceo": "authority",
    "direction": "authority",
    "finance director": "authority",
    
    "lien": "suspicious_link",
    "url": "suspicious_link",
    "link": "suspicious_link",
    "domaine": "suspicious_link",
    
    "pièce jointe": "attachment",
    "attachment": "attachment",
    "facture": "attachment",
    "invoice": "attachment",
    
    "fautes": "language_issues",
    "grammar": "language_issues",
    "orthographe": "language_issues"
}

## Difficultés de Campagne

DIFFICULTY_SETTINGS = {
    "easy": {
        "click_multiplier": 0.7,
        "num_red_flags": (3, 4),
        "description": "Phishing évident, facile à détecter"
    },
    "medium": {
        "click_multiplier": 1.0,
        "num_red_flags": (4, 6),
        "description": "Phishing réaliste, difficulté moyenne"
    },
    "hard": {
        "click_multiplier": 1.3,
        "num_red_flags": (5, 7),
        "description": "Phishing sophistiqué, difficile à détecter"
    }
}

## Thèmes de Phishing Disponibles

PHISHING_THEMES = {
    "password_reset": {
        "name": "Réinitialisation mot de passe",
        "description": "Email demandant de réinitialiser le mot de passe",
        "red_flags": ["urgency", "suspicious_link", "authority"],
        "target_groups": ["IT", "Finance", "RH"]
    },
    "fake_invoice": {
        "name": "Fausse facture fournisseur",
        "description": "Email avec changement de coordonnées bancaires",
        "red_flags": ["urgency", "attachment", "authority"],
        "target_groups": ["Finance"]
    },
    "hr_update": {
        "name": "Mise à jour RH",
        "description": "Email sur les congés, paie, avantages",
        "red_flags": ["suspicious_link", "urgency"],
        "target_groups": ["RH", "All"]
    },
    "it_security_alert": {
        "name": "Alerte sécurité IT",
        "description": "Fausse alerte de sécurité",
        "red_flags": ["urgency", "authority", "suspicious_link"],
        "target_groups": ["IT", "All"]
    },
    "ceo_request": {
        "name": "Demande CEO/Direction",
        "description": "Fausse demande de la direction",
        "red_flags": ["authority", "urgency"],
        "target_groups": ["Finance", "Direction"]
    }
}

## Départements

DEPARTMENTS = {
    "Finance": {
        "email_prefix": "finance.",
        "vulnerability": "medium",
        "common_targets": ["fake_invoice", "ceo_request"]
    },
    "RH": {
        "email_prefix": "rh.",
        "vulnerability": "low",
        "common_targets": ["hr_update", "password_reset"]
    },
    "IT": {
        "email_prefix": "it.",
        "vulnerability": "low",
        "common_targets": ["it_security_alert", "password_reset"]
    },
    "Marketing": {
        "email_prefix": "marketing.",
        "vulnerability": "medium",
        "common_targets": ["password_reset", "hr_update"]
    },
    "Ventes": {
        "email_prefix": "ventes.",
        "vulnerability": "high",
        "common_targets": ["ceo_request", "fake_invoice"]
    },
    "Direction": {
        "email_prefix": "dir.",
        "vulnerability": "low",
        "common_targets": ["it_security_alert"]
    }
}

## Métriques et Seuils

METRICS_THRESHOLDS = {
    "excellent_detection": 0.70,  # >70% de signalements = excellent
    "good_detection": 0.50,       # 50-70% = bon
    "poor_detection": 0.30,       # <30% = faible
    
    "acceptable_click_rate": 0.20, # <20% de clics = acceptable
    "high_click_rate": 0.35        # >35% = trop élevé
}

## Configuration Streamlit

STREAMLIT_CONFIG = {
    "page_title": "Formation Anti-Phishing",
    "page_icon": "🎯",
    "layout": "wide",
    "theme": {
        "primaryColor": "#1E88E5",
        "backgroundColor": "#FFFFFF",
        "secondaryBackgroundColor": "#F5F5F5",
        "textColor": "#262730"
    }
}

## Configuration MCP

MCP_SERVER_CONFIG = {
    "name": "PhishGuard MCP Server",
    "version": "1.0.0",
    "tools_count": 7,
    "max_retries": 3,
    "timeout_seconds": 30
}

## Logging

LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "data/phishing_training.log"

## Sécurité

SECURITY_CONFIG = {
    "max_recipients_per_campaign": 1000,
    "max_campaigns_per_day": 10,
    "require_human_approval": False,  # En production: True
    "audit_all_actions": True,
    "anonymize_user_data": True
}

## Export / Backup

EXPORT_CONFIG = {
    "backup_enabled": True,
    "backup_frequency": "daily",
    "backup_location": "data/backups",
    "export_formats": ["json", "csv", "pdf"]
}

## API Rate Limits (Gemini)

API_LIMITS = {
    "requests_per_minute": 60,
    "requests_per_day": 1500,
    "max_tokens_per_request": 2048
}

## Développement / Debug

DEBUG_MODE = False
VERBOSE_LOGGING = False
SAVE_INTERMEDIATE_RESULTS = True
ENABLE_PROFILING = False
