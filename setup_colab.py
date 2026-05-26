"""
Script de Configuration Automatique pour Google Colab
Projet: Système de Formation Anti-Phishing avec RAG Agentique et MCP
"""

import os
import sys
from pathlib import Path
import subprocess

def print_step(step_num, total, message):
    """Affiche une étape de progression"""
    print(f"\n{'='*60}")
    print(f"📋 Étape {step_num}/{total}: {message}")
    print(f"{'='*60}\n")

def install_dependencies():
    """Installe toutes les dépendances nécessaires"""
    print_step(1, 6, "Installation des dépendances")
    
    packages = [
        "chromadb",
        "sentence-transformers",
        "pydantic",
        "tiktoken",
        "google-generativeai",
        "streamlit",
        "plotly",
        "pyngrok"
    ]
    
    for package in packages:
        print(f"📦 Installation de {package}...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", package], 
                      check=True)
    
    print("✅ Toutes les dépendances sont installées!")

def create_directory_structure():
    """Crée l'arborescence de dossiers"""
    print_step(2, 6, "Création de l'arborescence")
    
    base_dir = Path("/content/phishing_training")
    dirs = {
        "base": base_dir,
        "docs": base_dir / "docs",
        "data": base_dir / "data",
        "mcp_server": base_dir / "mcp_server"
    }
    
    for name, path in dirs.items():
        path.mkdir(parents=True, exist_ok=True)
        print(f"✅ {name}: {path}")
    
    return dirs

def create_knowledge_base(docs_dir):
    """Crée les documents de la base de connaissances"""
    print_step(3, 6, "Création de la base de connaissances")
    
    documents = {
        "security_guidelines.md": """# Security Guidelines (Mock Internal)

## Core rules
- Never ask for passwords, OTP codes, or payment details by email.
- Do not request employees to install unknown software or run commands.
- Avoid urgent pressure tactics; security communications should be calm and explicit.
- Verify links: hover to check the real domain, prefer official portals.
- Report suspicious emails to the security team using the official process.

## Safe training links (simulation)
- Only use links in the `training.local` domain during simulations.
- No real external domains and no real credential collection.
""",
        
        "phishing_signals.md": """# Phishing Signals (Patterns + Examples)

## Common red flags
- Urgency: "immediate action required", "account will be closed today"
- Authority pressure: "CEO request", "Finance director demands..."
- Unusual sender domain: lookalike domains (e.g., micr0soft.com)
- Suspicious links: shortened URLs, mismatched anchor text, weird subdomains
- Attachments: unexpected invoice/ZIP/HTML attachments
- Language issues: strange wording, inconsistent tone, grammar mistakes

## Examples (training)
- "Your mailbox storage is full, click here to upgrade now."
- "We detected fraud. Confirm your identity within 1 hour."
- "Updated supplier bank details attached. Process payment urgently."
""",
        
        "training_policy.md": """# Training Policy (Ethics & Compliance)

## Purpose
This system is designed for **security awareness training** only.

## Strict constraints
- Simulation only: no real phishing, no real credential harvesting.
- Mandatory disclaimer in the email body: clearly marked as training.
- Use only safe links in the `training.local` domain.
- Tracking is **simulated** or **aggregated**; no individual surveillance.
- Outputs must be educational: explain red flags and correct behavior.

## Human oversight
- A human reviewer must approve campaign content in real organizations.
""",
        
        "company_tone.md": """# Company Tone (Email Style Guide)

## Tone
- Professional, neutral, helpful.
- Clear subject lines, short paragraphs, no threats.

## Structure
- Greeting (Hi/Bonjour)
- Context (why you contact them)
- Action (what to do, with a safe training link)
- Reminder: this is a training simulation
- Signature (IT Security / Awareness Team)

## Forbidden style
- Aggressive pressure, insults, shaming.
- Requests for passwords/OTP/payment data.
"""
    }
    
    for filename, content in documents.items():
        file_path = docs_dir / filename
        file_path.write_text(content, encoding="utf-8")
        print(f"✅ {filename}")
    
    print(f"\n✅ {len(documents)} documents créés!")

def setup_api_key():
    """Configure la clé API Gemini"""
    print_step(4, 6, "Configuration de la clé API Gemini")
    
    try:
        # Essayer de récupérer depuis Colab secrets
        from google.colab import userdata
        api_key = userdata.get("GEMINI_API_KEY")
        os.environ["GEMINI_API_KEY"] = api_key
        print("✅ Clé API récupérée depuis Colab secrets!")
    except Exception:
        # Demander à l'utilisateur
        import getpass
        api_key = getpass.getpass("🔑 Entrez votre GEMINI_API_KEY: ")
        os.environ["GEMINI_API_KEY"] = api_key
        
        # Sauvegarder pour les futures sessions
        try:
            from google.colab import userdata
            userdata.set("GEMINI_API_KEY", api_key)
            print("✅ Clé API sauvegardée dans Colab secrets!")
        except Exception:
            print("✅ Clé API configurée pour cette session!")

def verify_installation():
    """Vérifie que tout est correctement installé"""
    print_step(5, 6, "Vérification de l'installation")
    
    checks = {
        "ChromaDB": "chromadb",
        "Sentence Transformers": "sentence_transformers",
        "Google GenAI": "google.generativeai",
        "Streamlit": "streamlit",
        "Plotly": "plotly"
    }
    
    all_ok = True
    for name, module in checks.items():
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - Installation échouée!")
            all_ok = False
    
    if all_ok:
        print("\n✅ Toutes les vérifications sont passées!")
    else:
        print("\n❌ Certaines vérifications ont échoué. Réexécutez le script.")
    
    return all_ok

def print_summary(dirs):
    """Affiche un résumé de la configuration"""
    print_step(6, 6, "Résumé de la configuration")
    
    print("""
╔══════════════════════════════════════════════════════════════╗
║          ✅ CONFIGURATION TERMINÉE AVEC SUCCÈS!              ║
╚══════════════════════════════════════════════════════════════╝

📁 Structure des dossiers:
""")
    
    for name, path in dirs.items():
        print(f"   {name}: {path}")
    
    print("""
🚀 Prochaines étapes:

1. Lancer Streamlit en arrière-plan:
   
   !nohup streamlit run streamlit_app.py --server.port 8501 --server.headless true > streamlit.log 2>&1 &
   
2. Créer un tunnel public avec ngrok:
   
   from pyngrok import ngrok
   ngrok.kill()  # Arrêter les anciens tunnels
   public_url = ngrok.connect(8501)
   print(f"🌐 Application disponible sur: {public_url}")

3. Accéder à l'application:
   - Cliquez sur le lien affiché
   - Configurez vos paramètres dans l'onglet ⚙️ Configuration
   - Créez votre première campagne !

📖 Documentation:
   - README.md: Guide complet du projet
   - GUIDE_COLAB.md: Guide détaillé pour Colab
   - QUICKSTART.md: Démarrage rapide
   
💡 Conseils Colab:
   - Activez le mode dry-run pour les emails
   - Sauvegardez sur Google Drive régulièrement
   - Les sessions expirent après 12h d'inactivité

🎓 Modules disponibles:
   - streamlit_app.py: Interface utilisateur
   - agent.py: Agent autonome avec gestion tool=None
   - email_sender.py: Envoi d'emails sécurisé (SMTP/SendGrid/Mailgun)
   - config.py: Configuration centralisée

🎉 Bon apprentissage anti-phishing!
""")


def initialize_app_config(data_dir):
    """Initialise la configuration de l'application"""
    print("🔧 Initialisation de la configuration...")
    
    config_file = data_dir / "app_config.json"
    
    default_config = {
        "campaign_name": "Campagne Demo Colab",
        "objective": "Formation anti-phishing sur Google Colab",
        "difficulty": "medium",
        "target_groups": ["IT", "Finance"],
        "theme": "Réinitialisation mot de passe",
        "include_attachment": False,
        "urgency_level": 3,
        "num_red_flags": 5,
        "llm_model": "models/gemini-2.5-flash",
        "temperature": 0.7,
        "max_tokens": 500,
        "chunk_size": 400,
        "overlap": 50,
        "k_results": 3,
        "enable_strict_mode": False,
        "require_disclaimer": True,
        "email_provider": "smtp",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "email_dry_run": True,
        "_created_at": "colab_setup"
    }
    
    import json
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(default_config, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Configuration créée: {config_file}")
    return config_file

def main():
    """Fonction principale d'installation"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║      🎯 Système de Formation Anti-Phishing                  ║
║         RAG Agentique avec MCP                              ║
║                                                              ║
║      Configuration Automatique pour Google Colab           ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    try:
        # Étape 1: Installation
        install_dependencies()
        
        # Étape 2: Création des dossiers
        dirs = create_directory_structure()
        
        # Étape 3: Base de connaissances
        create_knowledge_base(dirs["docs"])
        
        # Étape 4: Clé API
        setup_api_key()
        
        # Étape 5: Initialiser la configuration de l'application
        initialize_app_config(dirs["data"])
        
        # Étape 6: Vérification
        if verify_installation():
            # Étape 7: Résumé
            print_summary(dirs)
            
            # Changer le répertoire de travail
            os.chdir(dirs["base"])
            print(f"\n✅ Répertoire de travail: {os.getcwd()}")
            
            return True
        else:
            return False
            
    except Exception as e:
        print(f"\n❌ Erreur lors de l'installation: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
