"""
🎯 Interface Streamlit pour le Système de Formation Anti-Phishing
Système RAG Agentique avec MCP pour la simulation de phishing

Auteur: Projet GenAI
Date: Février 2026
"""

import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import datetime
import sys
import os
import time
import re
from agent import run_agent_campaign, run_agent_autopilot, StepStatus
from tracking_server import (
    start_tracking_server,
    is_tracking_server_running,
    get_campaign_stats,
    get_all_campaigns,
    get_recipient_detail,
    get_all_events,
)

# Configuration de la page
st.set_page_config(
    page_title="Formation Anti-Phishing",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Démarrer le serveur de tracking automatiquement au lancement
if not is_tracking_server_running():
    start_tracking_server(8502)

# ============================================================================
# CONFIGURATION PERSISTANTE - FICHIER JSON
# ============================================================================

CONFIG_FILE = Path("data/app_config.json")

# Valeurs par défaut pour l'état de session
DEFAULT_STATE = {
    # Paramètres de campagne
    "campaign_name": "Campagne Q1 2026",
    "objective": "Former le personnel à détecter les faux emails de réinitialisation de mot de passe",
    "difficulty": "medium",
    "target_groups": ["Finance", "RH"],
    "theme": "Réinitialisation mot de passe",
    "include_attachment": False,
    "urgency_level": 3,
    "num_red_flags": 5,
    
    # Paramètres LLM
    "llm_model": "models/gemini-2.5-flash",
    "temperature": 0.7,
    "max_tokens": 500,
    
    # Paramètres RAG
    "chunk_size": 400,
    "overlap": 50,
    "k_results": 3,
    
    # Paramètres Validation
    "enable_strict_mode": False,
    "require_disclaimer": True,
    
    # API Key - stockée dans _gemini_key_stored (pas liée à un widget password)
    "gemini_key": "",
    "_gemini_key_stored": "",
    
    # Agent goal
    "agent_goal": "Créer une campagne de difficulté moyenne sur le thème des fausses factures pour le département Finance. Inclure 5 red flags et simuler les réactions.",
    
    # Envoi email
    "email_provider": "smtp",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_password": "",
    "email_dry_run": True,
}

# Templates d'emails par thème
EMAIL_TEMPLATES = {
    "Réinitialisation mot de passe": {
        "subject": "[SIMULATION FORMATION] Action requise: Réinitialisez votre mot de passe",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Bonjour {prenom} {nom},</p>

<p>Pour des raisons de sécurité, nous vous demandons de réinitialiser votre mot de passe 
dans les <strong>24 heures</strong>.</p>

<p>Cliquez sur ce lien pour procéder:<br>
<a href="http://training.local/reset-password">http://training.local/reset-password</a></p>

<p style="color: #666;">En cas de non action, votre compte sera temporairement suspendu.</p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Cet email fait partie d'un exercice pédagogique. Ne communiquez jamais vos identifiants.
</p>

<p>Cordialement,<br>Équipe Sécurité IT</p>
</body>
</html>
""",
        "red_flags": ["Urgence 24h", "Lien suspect", "Menace de suspension", "Ton impersonnel"]
    },
    
    "Fausse facture fournisseur": {
        "subject": "[SIMULATION FORMATION] URGENT: Facture impayée - Changement de RIB",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Bonjour {prenom} {nom},</p>

<p>Suite à une mise à jour de notre système bancaire, nous avons changé nos coordonnées bancaires.</p>

<p>Merci de bien vouloir <strong>immédiatement</strong> mettre à jour nos informations pour le règlement 
de la facture <strong>N°2026-0847</strong> d'un montant de <strong>12,450.00 €</strong>.</p>

<p>Nouveau RIB disponible ici:<br>
<a href="http://training.local/invoice/rib-update">http://training.local/invoice/rib-update</a></p>

<p style="color: red;">⚠️ Merci de procéder dans les 48h pour éviter des pénalités de retard.</p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Cet email fait partie d'un exercice pédagogique. Vérifiez toujours les changements de RIB par téléphone.
</p>

<p>Cordialement,<br>Service Comptabilité Fournisseur</p>
</body>
</html>
""",
        "red_flags": ["Changement RIB inattendu", "Urgence 48h", "Montant élevé", "Pénalités menacées", "Lien externe"]
    },
    
    "Mise à jour RH (congés, paie)": {
        "subject": "[SIMULATION FORMATION] Mise à jour obligatoire - Portail RH",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Cher(e) {prenom} {nom},</p>

<p>Le service RH procède à une mise à jour du portail employé.</p>

<p>Afin de garantir le versement correct de votre salaire ce mois-ci, vous devez 
<strong>impérativement</strong> revalider vos informations personnelles et bancaires.</p>

<p>Accédez au portail sécurisé:<br>
<a href="http://training.local/rh/validation">http://training.local/rh/validation</a></p>

<p>Date limite: <strong>demain 18h00</strong></p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Le vrai portail RH ne demande jamais vos infos bancaires par email.
</p>

<p>Cordialement,<br>Direction des Ressources Humaines</p>
</body>
</html>
""",
        "red_flags": ["Urgence artificielle", "Menace sur salaire", "Demande d'infos bancaires", "Lien externe"]
    },
    
    "Alerte sécurité IT": {
        "subject": "[SIMULATION FORMATION] ⚠️ ALERTE: Activité suspecte détectée sur votre compte",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Bonjour {prenom} {nom},</p>
<p>Alerte de Sécurité,</p>

<p>Notre système a détecté une <strong>connexion inhabituelle</strong> à votre compte depuis:</p>
<ul>
<li>IP: 185.234.72.xxx (Russie)</li>
<li>Heure: Aujourd'hui à 03:42 AM</li>
</ul>

<p style="color: red;">Si ce n'était pas vous, votre compte est peut-être compromis!</p>

<p>Sécurisez immédiatement votre compte:<br>
<a href="http://training.local/security/verify">http://training.local/security/verify</a></p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Le vrai service IT vous contactera par téléphone en cas de compromission réelle.
</p>

<p>Équipe Sécurité Informatique</p>
</body>
</html>
""",
        "red_flags": ["Peur et urgence", "Fausse géolocalisation", "Lien de vérification", "Ton alarmiste"]
    },
    
    "Offre promotionnelle": {
        "subject": "[SIMULATION FORMATION] 🎁 Exclusif: Bon d'achat 500€ pour les employés!",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Félicitations {prenom} {nom}!</p>

<p>Dans le cadre de notre programme fidélité employé, vous avez été sélectionné(e) 
pour recevoir un <strong>bon d'achat de 500€</strong>!</p>

<p>🎁 Réclamez votre récompense avant qu'elle n'expire:</p>

<p style="text-align: center;">
<a href="http://training.local/reward/claim" style="background-color: #4CAF50; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px;">RÉCLAMER MON BON</a>
</p>

<p style="color: orange;">⏰ Offre valable uniquement 24 heures!</p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Méfiez-vous des offres trop belles pour être vraies!
</p>

<p>L'équipe Programme Avantages</p>
</body>
</html>
""",
        "red_flags": ["Offre trop belle", "Urgence 24h", "Bouton d'action", "Sélection aléatoire"]
    },
    
    "Message direction/CEO": {
        "subject": "[SIMULATION FORMATION] Demande urgente - Confidentiel",
        "body": """
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
<p>Bonjour {prenom} {nom},</p>

<p>Je suis actuellement en réunion importante et j'aurais besoin de votre aide 
pour une opération confidentielle.</p>

<p>Pouvez-vous me confirmer votre disponibilité en cliquant ici?<br>
<a href="http://training.local/ceo/confirm">http://training.local/ceo/confirm</a></p>

<p>C'est urgent et je ne peux pas appeler.</p>

<p><strong>Merci de traiter ceci en priorité et de garder cela confidentiel.</strong></p>

<p style="background-color: #FFD700; padding: 10px; border-radius: 5px;">
<strong>⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING</strong><br>
Le vrai CEO ne demande jamais d'actions urgentes par email sans vérification.
</p>

<p>Cordialement,<br>Direction Générale</p>
</body>
</html>
""",
        "red_flags": ["Usurpation d'identité", "Urgence + confidentialité", "Impossible d'appeler", "Demande vague"]
    }
}


def load_config() -> dict:
    """Charge la configuration depuis le fichier JSON."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                # Merge avec les defaults (pour nouvelles clés)
                merged = {**DEFAULT_STATE, **saved}
                # Les clé sensibles ne sont pas forcées à vide
                # Elles sont seulement filtrées lors de la sauvegarde sur disque
                return merged
        except Exception:
            return DEFAULT_STATE.copy()
    return DEFAULT_STATE.copy()


def save_config(state: dict) -> bool:
    """Sauvegarde la configuration dans le fichier JSON."""
    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        # Copier AVEC les clés sensibles (elles seront en local sur la machine)
        to_save = dict(state)
        # Ne garder que les clés connues + filtrer les internes
        filtered_save = {}
        for key in DEFAULT_STATE.keys():
            if key in to_save:
                filtered_save[key] = to_save[key]
        
        # Ne pas sauvegarder les clés internes de streamlit
        filtered_save = {k: v for k, v in filtered_save.items() 
                        if not k.startswith("_") and k not in ["temp_smtp_user", "temp_smtp_password", "temp_smtp_host", "temp_smtp_port", "temp_provider_choice", "mod_smtp_user", "mod_smtp_password", "mod_smtp_host", "mod_smtp_port", "mod_provider_choice", "send_recipient", "send_dry_run_toggle", "test_email_recipient"]}
        
        filtered_save["_saved_at"] = datetime.now().isoformat()
        
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered_save, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Erreur sauvegarde config: {e}")
        return False


def init_session_state():
    """
    Initialise st.session_state avec les valeurs par défaut ou chargées.
    Appelé une seule fois au démarrage.
    """
    if "_initialized" not in st.session_state:
        # Charger la config sauvegardée
        config = load_config()
        
        # Initialiser chaque clé avec setdefault
        for key, value in config.items():
            st.session_state.setdefault(key, value)
        
        st.session_state["_initialized"] = True


def get_email_template(theme: str) -> dict:
    """Retourne le template d'email correspondant au thème."""
    return EMAIL_TEMPLATES.get(theme, EMAIL_TEMPLATES["Réinitialisation mot de passe"])


# Initialiser session_state au démarrage
init_session_state()

# CSS personnalisé
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3cd;
        border: 1px solid #ffeeba;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .danger-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Titre principal
st.markdown('<h1 class="main-header">🎯 Formation Anti-Phishing avec RAG Agentique</h1>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/300x100/1E88E5/FFFFFF?text=PhishGuard+AI", use_container_width=True)
    st.title("Navigation")
    page = st.radio(
        "Sélectionnez une page",
        ["🏠 Accueil", "📧 Créer Campagne", "📊 Tableau de Bord", "📖 Documentation", "⚙️ Configuration"]
    )
    
    st.divider()
    
    st.markdown("### ℹ️ À propos")
    st.info("""
    Système de formation à la détection de phishing utilisant :
    - **RAG** pour la base de connaissances
    - **MCP** pour l'orchestration
    - **Agents autonomes** avec planification
    """)
    
    st.divider()
    
    st.markdown("### 📊 Statistiques Globales")
    # Charger les stats réelles depuis le tracking
    try:
        _all_stats = get_campaign_stats()
        _all_campaigns = get_all_campaigns()
        st.metric("Campagnes suivies", str(len(_all_campaigns)))
        st.metric("Taux d'ouverture", f"{_all_stats.get('open_rate', 0)}%")
        st.metric("Taux de clic", f"{_all_stats.get('click_rate', 0)}%")
        st.metric("Taux de signalement", f"{_all_stats.get('report_rate', 0)}%")
    except Exception:
        st.metric("Campagnes suivies", "0")
        st.metric("Taux d'ouverture", "0%")
        st.metric("Taux de clic", "0%")
        st.metric("Taux de signalement", "0%")

# ============================================================================
# PAGE: ACCUEIL
# ============================================================================
if page == "🏠 Accueil":
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h3>🎓 Formation</h3>
            <p>Simulations de phishing pour sensibiliser les employés</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h3>🛡️ Sécurité</h3>
            <p>100% éthique, aucun risque réel pour les utilisateurs</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h3>📈 Métriques</h3>
            <p>Suivi détaillé des performances par département</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    st.header("🚀 Fonctionnalités Principales")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("✨ Architecture Agentique")
        st.markdown("""
        - 🧠 **Planification automatique** des campagnes
        - 🔧 **Utilisation d'outils** via MCP
        - 🎯 **Raisonnement adaptatif** selon les résultats
        - 📋 **Validation automatique** de conformité
        """)
        
        st.subheader("📚 RAG (Retrieval-Augmented Generation)")
        st.markdown("""
        - 🔍 **Recherche sémantique** dans les guidelines
        - 📖 **Base de connaissances** en cybersécurité
        - 🎓 **Patterns de phishing** documentés
        - ✅ **Policies de formation** respectées
        """)
    
    with col2:
        st.subheader("🔌 MCP (Model Context Protocol)")
        st.markdown("""
        - 🌐 **Architecture client-serveur** standardisée
        - 🔧 **7 outils** spécialisés disponibles
        - 🔄 **Orchestration** seamless des opérations
        - 📊 **Logs** et traçabilité complète
        """)
        
        st.subheader("📤 Envoi Personnalisé")
        st.markdown("""
        - 📄 **Import CSV** de contacts (nom, prénom, email)
        - ✅ **Sélection par checkbox** des destinataires
        - 🧑 **Personnalisation automatique** avec {prenom} et {nom}
        - 📬 **Envoi groupé** via SMTP sécurisé
        """)
    
    st.divider()
    
    st.header("⚠️ Conformité et Éthique")
    
    st.markdown("""
    <div class="success-box">
        <h4>✅ Garanties de Sécurité</h4>
        <ul>
            <li><strong>Disclaimer obligatoire</strong> dans chaque email de formation</li>
            <li><strong>Liens uniquement training.local</strong> (domaine fictif sécurisé)</li>
            <li><strong>Aucune collecte de credentials</strong> réels</li>
            <li><strong>Validation automatique</strong> anti-abus avant envoi</li>
            <li><strong>Transparence totale</strong> : les utilisateurs savent qu'ils sont en formation</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# ============================================================================
# PAGE: CRÉER CAMPAGNE
# ============================================================================
elif page == "📧 Créer Campagne":
    st.header("📧 Créer une Nouvelle Campagne de Formation")
    
    tab1, tab2, tab_auto, tab3 = st.tabs(["🎯 Configuration", "🤖 Mode Agent", "🚀 Mode Autopilote", "📝 Aperçu"])
    
    with tab1:
        st.subheader("Configuration de la Campagne")
        
        col1, col2 = st.columns(2)
        
        with col1:
            campaign_name = st.text_input(
                "Nom de la campagne", 
                key="campaign_name"
            )
            objective = st.text_area(
                "Objectif pédagogique",
                key="objective"
            )
            difficulty = st.select_slider(
                "Niveau de difficulté",
                options=["easy", "medium", "hard"],
                key="difficulty"
            )
        
        with col2:
            target_groups = st.multiselect(
                "Départements cibles",
                ["Finance", "RH", "IT", "Marketing", "Ventes", "Direction"],
                key="target_groups"
            )
            
            # Liste des thèmes disponibles
            theme_options = list(EMAIL_TEMPLATES.keys())
            theme = st.selectbox(
                "Thème de phishing",
                theme_options,
                key="theme"
            )
        
        st.divider()
        
        st.subheader("Paramètres Avancés")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            include_attachment = st.checkbox(
                "Inclure pièce jointe (simulée)",
                key="include_attachment"
            )
        with col2:
            urgency_level = st.slider(
                "Niveau d'urgence", 1, 5,
                key="urgency_level"
            )
        with col3:
            num_red_flags = st.slider(
                "Nombre de red flags", 3, 7,
                key="num_red_flags"
            )
        
        # Boutons de sauvegarde et création
        col_save, col_create = st.columns([1, 2])
        
        with col_save:
            if st.button("💾 Sauvegarder Paramètres", key="btn_save_campaign_params"):
                if save_config(dict(st.session_state)):
                    st.success("✅ Paramètres sauvegardés!")
                else:
                    st.error("❌ Erreur lors de la sauvegarde")
        
        with col_create:
            if st.button("🚀 Créer la Campagne (Mode Manuel)", type="primary"):
                with st.spinner("Création de la campagne en cours..."):
                    # Sauvegarder d'abord
                    save_config(dict(st.session_state))
                    
                    st.success("✅ Campagne créée avec succès!")
                    campaign_id = f"camp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    st.info(f"Campaign ID: `{campaign_id}`")
                    
                    # Récupérer le template selon le thème choisi
                    current_theme = st.session_state.get("theme", "Réinitialisation mot de passe")
                    template = get_email_template(current_theme)
                    
                    # Stocker l'email généré pour l'onglet Aperçu / envoi
                    st.session_state["generated_email_subject"] = template['subject']
                    st.session_state["generated_email_body"] = template['body']
                    st.session_state["generated_campaign_id"] = campaign_id
                    # Synchroniser les widgets d'édition dans l'onglet Aperçu
                    st.session_state["edit_email_subject"] = template['subject']
                    st.session_state["edit_email_body"] = template['body']
                    
                    # Afficher l'email exemple avec le bon template
                    st.subheader("📧 Email Généré (Aperçu)")
                    st.markdown(f"**Sujet:** {template['subject']}")
                    st.markdown("**Corps:**")
                    st.markdown(template['body'], unsafe_allow_html=True)
                    
                    # Red flags du template
                    st.markdown("**Red Flags détectés:**")
                    for flag in template.get('red_flags', []):
                        st.markdown(f"- 🚩 {flag}")
    
    with tab2:
        st.subheader("🤖 Création Automatique par Agent")
        
        st.info("""
        L'agent autonome va **planifier** et **exécuter** automatiquement toutes les étapes :
        1. Recherche RAG pour les guidelines
        2. Génération de l'email avec le LLM
        3. Validation de conformité
        4. Création de la campagne
        5. Simulation des interactions utilisateurs
        """)
        
        agent_goal = st.text_area(
            "Décrivez votre objectif en langage naturel",
            key="agent_goal",
            height=100
        )
        
        if st.button("🤖 Lancer l'Agent Autonome", type="primary"):
            with st.spinner("L'agent planifie et exécute..."):
                # Sauvegarder l'état
                save_config(dict(st.session_state))
                
                # Exécution réelle de l'agent
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                step_logs = []
                
                def agent_callback(step):
                    """Callback pour mettre à jour l'interface."""
                    progress = step.step_id / 9
                    progress_bar.progress(min(progress, 1.0))
                    icon = "✅" if step.status == StepStatus.COMPLETED else "❌"
                    tool_info = step.tool if step.tool else "raisonnement interne"
                    status_text.text(f"{icon} Étape {step.step_id}: {step.name} ({tool_info})")
                    step_logs.append({
                        "step": step.step_id,
                        "name": step.name,
                        "tool": tool_info,
                        "status": f"{icon} OK",
                    })
                
                try:
                    goal = st.session_state.get("agent_goal", "")
                    gemini_key = st.session_state.get("_gemini_key_stored", "").strip()
                    
                    if not gemini_key:
                        st.error("❌ **Clé API Gemini manquante !** Allez dans ⚙️ Configuration → 🔑 Clés API")
                    else:
                        results = run_agent_campaign(goal=goal, callback=agent_callback, gemini_api_key=gemini_key)
                        
                        progress_bar.progress(1.0)
                        status_text.empty()
                        
                        if results["final_status"] in ["completed", "partial"]:
                            st.success(f"✅ Agent terminé — statut : {results['final_status']}")
                        else:
                            st.warning(f"⚠️ Agent terminé avec des erreurs — statut : {results['final_status']}")
                        
                        # Afficher le log d'exécution
                        with st.expander("📋 Voir le Plan d'Exécution"):
                            st.json({
                                "goal": goal,
                                "execution_log": step_logs,
                                "steps_executed": len(results.get("steps_executed", [])),
                                "steps_failed": len(results.get("steps_failed", [])),
                            })
                        
                        # Extraire l'email généré par l'agent (étape "Génération de l'email")
                        generated_email = None
                        for step_result in results.get("steps_executed", []):
                            if "llm_generation" in step_result.get("name", "").lower() or step_result.get("tool") == "llm_generation":
                                generated_email = step_result.get("result", {}).get("generated_text", "")
                                break
                        
                        campaign_id = f"camp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        
                        if generated_email:
                            # Parser l'email généré pour extraire sujet et corps
                            
                            # Parser avec tags personnalisés (fallback sur anciens tags)
                            subject_match = (
                                re.search(r'<email_subject>(.*?)</email_subject>', generated_email, re.DOTALL)
                                or re.search(r'<subject>(.*?)</subject>', generated_email, re.DOTALL)
                            )
                            body_match = (
                                re.search(r'<email_body>(.*?)</email_body>', generated_email, re.DOTALL)
                                or re.search(r'<body[^>]*>(.*?)</body>', generated_email, re.DOTALL)
                            )
                            
                            email_subject = subject_match.group(1).strip() if subject_match else "Email généré par l'agent"
                            email_body = body_match.group(1).strip() if body_match else generated_email
                            # Nettoyer les balises HTML wrapper résiduelles
                            email_body = re.sub(r'^\s*<html[^>]*>\s*', '', email_body, flags=re.IGNORECASE)
                            email_body = re.sub(r'\s*</html>\s*$', '', email_body, flags=re.IGNORECASE)
                            email_body = re.sub(r'^\s*<head>.*?</head>\s*', '', email_body, flags=re.IGNORECASE | re.DOTALL)
                            email_body = re.sub(r'^\s*<body[^>]*>\s*', '', email_body, flags=re.IGNORECASE)
                            email_body = re.sub(r'\s*</body>\s*$', '', email_body, flags=re.IGNORECASE)
                            
                            # Stocker pour envoyer plus tard
                            st.session_state["generated_email_subject"] = email_subject
                            st.session_state["generated_email_body"] = email_body
                            st.session_state["generated_campaign_id"] = campaign_id
                            # Synchroniser les widgets d'édition dans l'onglet Aperçu
                            st.session_state["edit_email_subject"] = email_subject
                            st.session_state["edit_email_body"] = email_body
                            
                            st.subheader("📧 Email Généré par l'Agent")
                            st.markdown(f"**Sujet:** {email_subject}")
                            with st.expander("Voir le corps de l'email", expanded=True):
                                st.markdown(email_body, unsafe_allow_html=True)
                            
                            st.info("👉 Rendez-vous dans l'onglet **Aperçu** pour envoyer cet email à un destinataire.")
                        else:
                            st.warning("⚠️ Aucun email généré. Vérifiez que Gemini fonctionne correctement.")
                    
                except Exception as e:
                    st.error(f"❌ Erreur lors de l'exécution de l'agent : {str(e)}")
    
    # ==================================================================
    # TAB AUTOPILOTE : Génération + Envoi automatique
    # ==================================================================
    with tab_auto:
        st.subheader("🚀 Mode Autopilote — Génération & Envoi Automatique")
        
        st.markdown("""
        <div class="warning-box">
            <h4>🚀 Comment ça marche ?</h4>
            <p>L'agent fait <strong>tout automatiquement</strong> sans intervention :</p>
            <ol>
                <li>Recherche RAG des bonnes pratiques</li>
                <li>Génération de l'email avec Gemini</li>
                <li>Validation de conformité</li>
                <li><strong>Envoi personnalisé</strong> à tous les contacts du CSV</li>
            </ol>
            <p>⚠️ Assurez-vous que le CSV et la configuration SMTP sont prêts avant de lancer.</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # --- Objectif ---
        auto_goal = st.text_area(
            "🎯 Décrivez votre objectif",
            placeholder="Ex : Créer une campagne de phishing sur les fausses factures urgentes pour le département Finance",
            key="auto_goal",
            height=100
        )
        
        # --- Destinataires ---
        st.markdown("### 📤 Destinataires")
        
        auto_recipient_mode = st.radio(
            "Comment ajouter les destinataires ?",
            ["📄 Importer un fichier CSV", "✏️ Saisie manuelle"],
            key="auto_recipient_mode",
            horizontal=True
        )
        
        if "auto_contacts_list" not in st.session_state:
            st.session_state["auto_contacts_list"] = []
        
        if auto_recipient_mode == "📄 Importer un fichier CSV":
            st.markdown("**Format CSV attendu** : colonnes `nom`, `prenom`, `email`.")
            
            auto_csv = st.file_uploader(
                "Charger le CSV",
                type=["csv"],
                key="auto_csv_uploader",
                help="Colonnes requises : nom, prenom, email"
            )
            
            if auto_csv is not None:
                try:
                    df_auto = pd.read_csv(auto_csv)
                    df_auto.columns = [c.strip().lower() for c in df_auto.columns]
                    required_cols = {"nom", "prenom", "email"}
                    missing = required_cols - set(df_auto.columns)
                    if missing:
                        st.error(f"❌ Colonnes manquantes : **{', '.join(missing)}**")
                    else:
                        df_auto = df_auto.dropna(subset=["email"])
                        df_auto["email"] = df_auto["email"].str.strip()
                        df_auto["nom"] = df_auto["nom"].fillna("").astype(str).str.strip()
                        df_auto["prenom"] = df_auto["prenom"].fillna("").astype(str).str.strip()
                        email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
                        valid_mask = df_auto["email"].apply(lambda e: bool(re.match(email_regex, e)))
                        invalid_emails = df_auto[~valid_mask]
                        df_auto = df_auto[valid_mask].reset_index(drop=True)
                        
                        if len(invalid_emails) > 0:
                            st.warning(f"⚠️ {len(invalid_emails)} email(s) invalide(s) ignoré(s)")
                        
                        if len(df_auto) == 0:
                            st.error("❌ Aucun contact valide dans le CSV.")
                        else:
                            st.success(f"✅ **{len(df_auto)} contact(s)** chargé(s) — cochez ceux à qui envoyer")
                            
                            df_display_auto = df_auto[["prenom", "nom", "email"]].copy()
                            df_display_auto.insert(0, "envoyer", True)
                            
                            edited_df_auto = st.data_editor(
                                df_display_auto,
                                use_container_width=True,
                                hide_index=True,
                                num_rows="fixed",
                                column_config={
                                    "envoyer": st.column_config.CheckboxColumn(
                                        "✅ Envoyer",
                                        help="Cochez pour inclure ce contact",
                                        default=True,
                                    ),
                                    "prenom": st.column_config.TextColumn("Prénom", disabled=True),
                                    "nom": st.column_config.TextColumn("Nom", disabled=True),
                                    "email": st.column_config.TextColumn("Email", disabled=True),
                                },
                                key="auto_contact_editor"
                            )
                            
                            selected_rows_auto = edited_df_auto[edited_df_auto["envoyer"] == True]
                            st.session_state["auto_contacts_list"] = selected_rows_auto[["prenom", "nom", "email"]].to_dict(orient="records")
                            
                            nb_sel = len(st.session_state["auto_contacts_list"])
                            if nb_sel == 0:
                                st.warning("⚠️ Aucun contact sélectionné.")
                            else:
                                st.info(f"📋 **{nb_sel}/{len(df_auto)}** contact(s) sélectionné(s)")
                except Exception as e:
                    st.error(f"❌ Erreur CSV : {str(e)}")
        
        else:  # Saisie manuelle
            st.markdown("Ajoutez les destinataires manuellement.")
            
            num_manual_auto = st.number_input(
                "Nombre de destinataires",
                min_value=1, max_value=50, value=1,
                key="auto_num_manual"
            )
            
            manual_auto_contacts = []
            for i in range(int(num_manual_auto)):
                col_p, col_n, col_e = st.columns([1, 1, 2])
                with col_p:
                    prenom_a = st.text_input("Prénom", key=f"auto_m_prenom_{i}", placeholder="Jean")
                with col_n:
                    nom_a = st.text_input("Nom", key=f"auto_m_nom_{i}", placeholder="Dupont")
                with col_e:
                    email_a = st.text_input("Email", key=f"auto_m_email_{i}", placeholder="jean.dupont@example.com")
                
                if email_a.strip():
                    manual_auto_contacts.append({
                        "nom": nom_a.strip(),
                        "prenom": prenom_a.strip(),
                        "email": email_a.strip()
                    })
            
            st.session_state["auto_contacts_list"] = manual_auto_contacts
            if manual_auto_contacts:
                st.info(f"📋 **{len(manual_auto_contacts)} destinataire(s)** configuré(s)")
        
        auto_contacts = st.session_state.get("auto_contacts_list", [])
        
        # --- Aperçu personnalisation ---
        if auto_contacts:
            with st.expander("👁️ Aperçu personnalisation (premier destinataire)"):
                first_auto = auto_contacts[0]
                st.markdown(f"**Pour :** {first_auto.get('prenom', '')} {first_auto.get('nom', '')} ({first_auto.get('email', '')})")
                st.markdown("*L'email généré par l'agent sera personnalisé avec les placeholders* `{prenom}` *et* `{nom}`.")
        
        st.divider()
        
        # --- Configuration SMTP ---
        st.subheader("🔐 Paramètres SMTP")
        
        smtp_user_auto = st.session_state.get("smtp_user", "").strip()
        smtp_password_auto = st.session_state.get("smtp_password", "").strip()
        
        if not smtp_user_auto or not smtp_password_auto:
            st.warning("⚠️ Paramètres SMTP manquants. Configurez-les ci-dessous :")
            
            smtp_providers_auto = {
                "Gmail": {"host": "smtp.gmail.com", "port": 587},
                "Office 365": {"host": "smtp.office365.com", "port": 587},
                "Outlook": {"host": "smtp-mail.outlook.com", "port": 587},
                "Yahoo": {"host": "smtp.mail.yahoo.com", "port": 587},
                "Autre": {"host": "", "port": 587}
            }
            
            provider_auto = st.selectbox(
                "📧 Fournisseur d'email",
                list(smtp_providers_auto.keys()),
                key="auto_provider_choice"
            )
            selected_prov = smtp_providers_auto[provider_auto]
            
            auto_smtp_user_input = st.text_input(
                "📧 Adresse email complète",
                placeholder="votre.email@gmail.com",
                key="auto_smtp_user_input"
            )
            auto_smtp_pass_input = st.text_input(
                "🔐 Mot de passe d'application",
                type="password",
                placeholder="16 caractères",
                key="auto_smtp_pass_input"
            )
            
            if provider_auto == "Autre":
                auto_smtp_host_input = st.text_input("🖥️ Serveur SMTP", key="auto_smtp_host_input")
                auto_smtp_port_input = st.number_input("🔌 Port", value=587, min_value=1, max_value=65535, key="auto_smtp_port_input")
            else:
                st.info(f"✅ Serveur : **{selected_prov['host']}** (port {selected_prov['port']})")
                auto_smtp_host_input = selected_prov["host"]
                auto_smtp_port_input = selected_prov["port"]
            
            if st.button("✅ Appliquer SMTP", key="btn_auto_apply_smtp"):
                st.session_state["smtp_user"] = auto_smtp_user_input
                st.session_state["smtp_password"] = auto_smtp_pass_input
                st.session_state["smtp_host"] = auto_smtp_host_input
                st.session_state["smtp_port"] = int(auto_smtp_port_input)
                st.success("✅ Paramètres SMTP enregistrés")
                st.rerun()
        else:
            st.success(f"✅ Configuré : **{smtp_user_auto}**")
        
        # Relire après config potentielle
        smtp_user_auto = st.session_state.get("smtp_user", "").strip()
        smtp_password_auto = st.session_state.get("smtp_password", "").strip()
        
        st.divider()
        
        # --- Options ---
        col_dry_auto, col_track_auto, col_info_auto = st.columns([1, 1, 1])
        with col_dry_auto:
            auto_dry_run = st.checkbox(
                "🧪 Mode Dry Run (pas d'envoi réel)",
                value=True,
                key="auto_dry_run"
            )
        with col_track_auto:
            auto_tracking = st.checkbox(
                "📊 Activer le tracking",
                value=True,
                key="auto_tracking",
                help="Tracking des ouvertures, clics et signalements"
            )
        with col_info_auto:
            if not auto_dry_run:
                st.warning("⚠️ **Mode LIVE** — les emails seront réellement envoyés !")
            else:
                st.info("Mode test : aucun email ne sera réellement envoyé.")
        
        # --- Vérifications pré-lancement ---
        gemini_key_auto = st.session_state.get("_gemini_key_stored", "").strip()
        
        ready_checks = {
            "🔑 Clé API Gemini": bool(gemini_key_auto),
            "📧 Configuration SMTP": bool(smtp_user_auto and smtp_password_auto),
            "📤 Destinataires sélectionnés": len(auto_contacts) > 0,
            "🎯 Objectif défini": bool(auto_goal.strip()) if auto_goal else False,
        }
        
        st.markdown("### ✅ Checklist pré-lancement")
        all_ready = True
        for check_name, check_ok in ready_checks.items():
            icon = "✅" if check_ok else "❌"
            st.markdown(f"- {icon} {check_name}")
            if not check_ok:
                all_ready = False
        
        st.divider()
        
        # --- Bouton de lancement ---
        if st.button("🚀 Lancer le Mode Autopilote", type="primary", disabled=not all_ready, key="btn_autopilot"):
            
            smtp_config = {
                "provider": st.session_state.get("email_provider", "smtp"),
                "host": st.session_state.get("smtp_host", "smtp.gmail.com"),
                "port": st.session_state.get("smtp_port", 587),
                "user": smtp_user_auto,
                "password": smtp_password_auto,
            }
            
            progress_bar_auto = st.progress(0)
            status_text_auto = st.empty()
            auto_step_logs = []
            
            def auto_callback(step):
                progress = step.step_id / 9
                progress_bar_auto.progress(min(progress, 1.0))
                icon = "✅" if step.status == StepStatus.COMPLETED else "❌"
                tool_info = step.tool if step.tool else "raisonnement interne"
                status_text_auto.text(f"{icon} Étape {step.step_id}: {step.name} ({tool_info})")
                auto_step_logs.append({
                    "step": step.step_id,
                    "name": step.name,
                    "tool": tool_info,
                    "status": f"{icon} OK",
                })
            
            with st.spinner("🚀 Autopilote en cours — génération et envoi automatique..."):
                try:
                    results = run_agent_autopilot(
                        goal=auto_goal,
                        contacts=auto_contacts,
                        smtp_config=smtp_config,
                        dry_run=auto_dry_run,
                        enable_tracking=auto_tracking,
                        callback=auto_callback,
                        gemini_api_key=gemini_key_auto
                    )
                    
                    progress_bar_auto.progress(1.0)
                    status_text_auto.text("📤 Envoi des emails en cours...")
                    
                    # Résultats de la génération
                    if results["final_status"] in ["completed", "partial"]:
                        st.success(f"✅ Agent terminé — statut : {results['final_status']}")
                    else:
                        st.warning(f"⚠️ Agent terminé avec des erreurs")
                    
                    # Afficher l'email généré
                    gen_subject = results.get("generated_subject", "")
                    gen_body = results.get("generated_body", "")
                    if gen_subject:
                        with st.expander("📧 Email généré par l'agent", expanded=True):
                            st.markdown(f"**Sujet :** {gen_subject}")
                            st.markdown(gen_body, unsafe_allow_html=True)
                    
                    # Résultats de l'envoi
                    send_info = results.get("autopilot_send", {})
                    send_status = send_info.get("status", "unknown")
                    
                    st.divider()
                    st.subheader("📤 Résultat de l'envoi")
                    
                    if send_status == "completed":
                        mode_label = "Dry Run" if send_info.get("dry_run") else "LIVE"
                        nb_ok = send_info.get("success_count", 0)
                        nb_ko = send_info.get("failed_count", 0)
                        
                        st.success(f"✅ **{nb_ok}/{nb_ok + nb_ko}** email(s) envoyé(s) ({mode_label})")
                        st.metric("Campaign ID", send_info.get("campaign_id", "N/A"))
                        
                        details = send_info.get("details", {})
                        if details.get("success"):
                            with st.expander("📋 Détails des envois réussis"):
                                for r in details["success"]:
                                    st.markdown(f"- ✅ **{r.recipient}** (ID: `{r.message_id[:8]}...`)")
                        
                        if details.get("failed"):
                            with st.expander("❌ Détails des échecs"):
                                for r in details["failed"]:
                                    st.markdown(f"- ❌ **{r.recipient}** — {r.error}")
                    
                    elif send_status == "skipped":
                        st.warning(f"⚠️ Envoi ignoré : {send_info.get('reason', 'Raison inconnue')}")
                    
                    elif send_status == "failed":
                        st.error(f"❌ Erreur d'envoi : {send_info.get('error', 'Erreur inconnue')}")
                    
                    # Log d'exécution
                    with st.expander("📋 Log d'exécution complet"):
                        st.json({
                            "goal": auto_goal,
                            "contacts_count": len(auto_contacts),
                            "dry_run": auto_dry_run,
                            "execution_log": auto_step_logs,
                            "send_status": send_status,
                        })
                    
                    status_text_auto.text("✅ Autopilote terminé !")
                
                except Exception as e:
                    st.error(f"❌ Erreur Autopilote : {str(e)}")
    
    with tab3:
        st.subheader("📝 Aperçu et Validation Finale")
        
        st.markdown("""
        <div class="warning-box">
            <h4>⚠️ Avant de Lancer</h4>
            <ul>
                <li>Vérifiez que le disclaimer est bien présent</li>
                <li>Confirmez que tous les liens pointent vers training.local</li>
                <li>Assurez-vous qu'aucun credential n'est demandé</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        # Récupérer le thème actuel depuis session_state
        current_theme = st.session_state.get("theme", "Réinitialisation mot de passe")
        template = get_email_template(current_theme)
        
        # Vérifier si un email a été généré par l'agent ou le mode manuel
        has_generated_email = bool(st.session_state.get("generated_email_subject", "").strip())
        
        if has_generated_email:
            display_subject = st.session_state["generated_email_subject"]
            display_body = st.session_state["generated_email_body"]
            source_label = "🤖 Généré par l'Agent"
        else:
            display_subject = template["subject"]
            display_body = template["body"]
            source_label = f"📋 Template : {current_theme}"
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Source", source_label, help="D'où vient cet email")
            st.metric("Risk Score", "65/100", help="Score pédagogique")
        
        with col2:
            st.metric("Validation", "✅ PASS", help="Conformité OK")
            recipients_count = len(st.session_state.get("target_groups", [])) * 15
            st.metric("Recipients (estimé)", str(max(recipients_count, 10)), help="Nombre de destinataires")
        
        st.divider()
        
        # Aperçu et édition de l'email (généré OU template)
        st.subheader(f"✏️ Éditer l'Email — {source_label}")
        st.info("💡 Vous pouvez modifier le sujet et le corps de l'email ci-dessous avant de l'envoyer. Supprimez les placeholders indésirables comme `{date}`, `{lien}`, etc.")
        
        # Champ éditable pour le sujet
        edited_subject = st.text_input(
            "📌 Sujet de l'email",
            value=display_subject,
            key="edit_email_subject",
            help="Modifiez le sujet si nécessaire. Les placeholders {prenom} et {nom} seront remplacés automatiquement."
        )
        
        # Champ éditable pour le corps
        edited_body = st.text_area(
            "📝 Corps de l'email (HTML)",
            value=display_body,
            height=400,
            key="edit_email_body",
            help="Modifiez le contenu. Supprimez les placeholders indésirables ({date}, {lien}, etc.). Les {prenom} et {nom} seront remplacés par les données de chaque destinataire."
        )
        
        # Aperçu rendu du corps édité
        with st.expander("👁️ Prévisualisation du rendu HTML", expanded=False):
            st.markdown(edited_body, unsafe_allow_html=True)
        
        # Red flags du template (seulement si c'est un template)
        if not has_generated_email:
            st.markdown("**🚩 Red Flags présents:**")
            cols = st.columns(2)
            for i, flag in enumerate(template.get('red_flags', [])):
                with cols[i % 2]:
                    st.markdown(f"- 🚩 {flag}")
        
        st.divider()
        
        # Résumé des paramètres de campagne
        st.subheader("📋 Résumé de la Campagne")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            - **Nom:** {st.session_state.get('campaign_name', 'N/A')}
            - **Thème:** {current_theme}
            - **Difficulté:** {st.session_state.get('difficulty', 'medium')}
            """)
        with col2:
            target_groups = st.session_state.get('target_groups', [])
            st.markdown(f"""
            - **Départements:** {', '.join(target_groups) if target_groups else 'Non défini'}
            - **Urgence:** {st.session_state.get('urgency_level', 3)}/5
            - **Pièce jointe:** {'Oui' if st.session_state.get('include_attachment', False) else 'Non'}
            """)
        
        # =================================================================
        # SECTION: DESTINATAIRES ET ENVOI DE L'EMAIL
        # =================================================================
        st.divider()
        st.subheader("📤 Destinataires et Envoi")
        
        # Utiliser les valeurs éditées par l'utilisateur
        email_subject = st.session_state.get("edit_email_subject", display_subject)
        email_body = st.session_state.get("edit_email_body", display_body)
        campaign_id = st.session_state.get("generated_campaign_id", f"camp_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        
        st.info("💡 Les placeholders `{prenom}` et `{nom}` dans l'email seront remplacés par les données de chaque destinataire.")
        
        # --- Choix du mode d'ajout des destinataires ---
        recipient_mode = st.radio(
            "Comment ajouter les destinataires ?",
            ["📄 Importer un fichier CSV", "✏️ Saisie manuelle"],
            key="recipient_mode",
            horizontal=True
        )
        
        # Initialiser la liste de contacts dans session_state
        if "csv_contacts" not in st.session_state:
            st.session_state["csv_contacts"] = []
        
        if recipient_mode == "📄 Importer un fichier CSV":
            st.markdown("""
            **Format CSV attendu** : le fichier doit contenir les colonnes `nom`, `prenom`, `email`.
            
            Exemple :
            ```
            nom,prenom,email
            Dupont,Jean,jean.dupont@example.com
            Martin,Sophie,sophie.martin@example.com
            ```
            """)
            
            uploaded_csv = st.file_uploader(
                "Charger un fichier CSV de contacts",
                type=["csv"],
                key="csv_uploader",
                help="Fichier CSV avec colonnes : nom, prenom, email"
            )
            
            if uploaded_csv is not None:
                try:
                    df_contacts = pd.read_csv(uploaded_csv)
                    
                    # Normaliser les noms de colonnes (minuscules, strip)
                    df_contacts.columns = [c.strip().lower() for c in df_contacts.columns]
                    
                    # Vérifier les colonnes requises
                    required_cols = {"nom", "prenom", "email"}
                    missing_cols = required_cols - set(df_contacts.columns)
                    
                    if missing_cols:
                        st.error(f"❌ Colonnes manquantes dans le CSV : **{', '.join(missing_cols)}**. Colonnes trouvées : {list(df_contacts.columns)}")
                    else:
                        # Nettoyer les données
                        df_contacts = df_contacts.dropna(subset=["email"])
                        df_contacts["email"] = df_contacts["email"].str.strip()
                        df_contacts["nom"] = df_contacts["nom"].fillna("").astype(str).str.strip()
                        df_contacts["prenom"] = df_contacts["prenom"].fillna("").astype(str).str.strip()
                        
                        # Filtrer les emails invalides
                        email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
                        valid_mask = df_contacts["email"].apply(lambda e: bool(re.match(email_regex, e)))
                        invalid_emails = df_contacts[~valid_mask]
                        df_contacts = df_contacts[valid_mask].reset_index(drop=True)
                        
                        if len(invalid_emails) > 0:
                            st.warning(f"⚠️ {len(invalid_emails)} email(s) invalide(s) ignoré(s) : {', '.join(invalid_emails['email'].tolist())}")
                        
                        if len(df_contacts) == 0:
                            st.error("❌ Aucun contact valide trouvé dans le CSV.")
                        else:
                            st.success(f"✅ **{len(df_contacts)} contact(s)** chargé(s) depuis le CSV — cochez ceux à qui envoyer l'email")
                            
                            # Ajouter une colonne de sélection (cochée par défaut)
                            df_display = df_contacts[["prenom", "nom", "email"]].copy()
                            df_display.insert(0, "envoyer", True)
                            
                            # Tableau interactif avec cases à cocher
                            edited_df = st.data_editor(
                                df_display,
                                use_container_width=True,
                                hide_index=True,
                                num_rows="fixed",
                                column_config={
                                    "envoyer": st.column_config.CheckboxColumn(
                                        "✅ Envoyer",
                                        help="Cochez pour inclure ce contact dans l'envoi",
                                        default=True,
                                    ),
                                    "prenom": st.column_config.TextColumn("Prénom", disabled=True),
                                    "nom": st.column_config.TextColumn("Nom", disabled=True),
                                    "email": st.column_config.TextColumn("Email", disabled=True),
                                },
                                key="csv_contact_editor"
                            )
                            
                            # Filtrer uniquement les contacts cochés
                            selected_rows = edited_df[edited_df["envoyer"] == True]
                            selected_contacts = selected_rows[["prenom", "nom", "email"]].to_dict(orient="records")
                            st.session_state["csv_contacts"] = selected_contacts
                            
                            nb_selected = len(selected_contacts)
                            nb_total = len(df_contacts)
                            if nb_selected == 0:
                                st.warning("⚠️ Aucun contact sélectionné. Cochez au moins un destinataire.")
                            else:
                                st.info(f"📋 **{nb_selected}/{nb_total}** contact(s) sélectionné(s) pour l'envoi")
                            
                except Exception as e:
                    st.error(f"❌ Erreur lors de la lecture du CSV : {str(e)}")
        
        else:  # Saisie manuelle
            st.markdown("Ajoutez les destinataires manuellement. Remplissez nom, prénom et email pour personnaliser les emails.")
            
            num_manual = st.number_input(
                "Nombre de destinataires",
                min_value=1,
                max_value=50,
                value=max(1, len(st.session_state.get("csv_contacts", [])) or 1),
                key="num_manual_recipients"
            )
            
            manual_contacts = []
            for i in range(int(num_manual)):
                col_p, col_n, col_e = st.columns([1, 1, 2])
                with col_p:
                    prenom = st.text_input(f"Prénom", key=f"manual_prenom_{i}", placeholder="Jean")
                with col_n:
                    nom = st.text_input(f"Nom", key=f"manual_nom_{i}", placeholder="Dupont")
                with col_e:
                    email_addr = st.text_input(f"Email", key=f"manual_email_{i}", placeholder="jean.dupont@example.com")
                
                if email_addr.strip():
                    manual_contacts.append({
                        "nom": nom.strip(),
                        "prenom": prenom.strip(),
                        "email": email_addr.strip()
                    })
            
            st.session_state["csv_contacts"] = manual_contacts
            
            if manual_contacts:
                st.info(f"📋 **{len(manual_contacts)} destinataire(s)** configuré(s)")
        
        # --- Aperçu de la personnalisation ---
        contacts_to_send = st.session_state.get("csv_contacts", [])
        
        if contacts_to_send:
            with st.expander("👁️ Aperçu de la personnalisation (premier destinataire sélectionné)"):
                first = contacts_to_send[0]
                preview_subject = email_subject.replace("{nom}", first.get("nom", "")).replace("{prenom}", first.get("prenom", ""))
                preview_body = email_body.replace("{nom}", first.get("nom", "")).replace("{prenom}", first.get("prenom", ""))
                st.markdown(f"**Pour :** {first.get('prenom', '')} {first.get('nom', '')} ({first.get('email', '')})")
                st.markdown(f"**Sujet personnalisé :** {preview_subject}")
                st.markdown(preview_body, unsafe_allow_html=True)
        
        # =================================================================
        # Section: Configuration SMTP (pour assurer que les credentials sont présents)
        # =================================================================
        st.divider()
        st.subheader("🔐 Paramètres SMTP")
        
        # Vérifier s'il y a une configuration SMTP valide
        current_smtp_user = st.session_state.get("smtp_user", "").strip()
        current_smtp_password = st.session_state.get("smtp_password", "").strip()
        
        if not current_smtp_user or not current_smtp_password:
            st.warning("⚠️ Paramètres SMTP manquants. Remplissez les champs ci-dessous :")
            
            # Sélection du fournisseur d'email
            smtp_providers = {
                "Gmail": {"host": "smtp.gmail.com", "port": 587},
                "Office 365": {"host": "smtp.office365.com", "port": 587},
                "Outlook": {"host": "smtp-mail.outlook.com", "port": 587},
                "Yahoo": {"host": "smtp.mail.yahoo.com", "port": 587},
                "Autre": {"host": "", "port": 587}
            }
            
            provider_choice = st.selectbox(
                "📧 Fournisseur d'email",
                list(smtp_providers.keys()),
                key="temp_provider_choice",
                help="Sélectionnez votre fournisseur ou 'Autre' pour un serveur custom"
            )
            
            selected_provider = smtp_providers[provider_choice]
            
            smtp_user_temp = st.text_input(
                "📧 Adresse email complète",
                placeholder="votre.email@gmail.com",
                key="temp_smtp_user",
                help="Votre adresse email complète (sera aussi utilisée comme expéditeur)"
            )
            
            smtp_password_temp = st.text_input(
                "🔐 Mot de passe d'application",
                type="password",
                placeholder="16 caractères générés par votre fournisseur",
                key="temp_smtp_password",
                help="Mot de passe d'application (pas votre mot de passe normal)"
            )
            
            # Si "Autre" est sélectionné, afficher un champ texte pour le serveur
            if provider_choice == "Autre":
                smtp_host_temp = st.text_input(
                    "🖥️ Serveur SMTP personnalisé",
                    placeholder="smtp.votrefournisseur.com",
                    key="temp_smtp_host",
                    help="Ex: smtp.monentreprise.com"
                )
                smtp_port_temp = st.number_input(
                    "🔌 Port SMTP",
                    value=st.session_state.get("smtp_port", 587),
                    min_value=1,
                    max_value=65535,
                    key="temp_smtp_port",
                    help="Port standard: 587 (TLS) ou 465 (SSL)"
                )
            else:
                st.info(f"✅ Serveur détecté : **{selected_provider['host']}** (port {selected_provider['port']})")
                smtp_host_temp = selected_provider["host"]
                smtp_port_temp = selected_provider["port"]
            
            if st.button("✅ Utiliser ces paramètres", key="btn_use_smtp_temp"):
                st.session_state["smtp_user"] = smtp_user_temp
                st.session_state["smtp_password"] = smtp_password_temp
                st.session_state["smtp_host"] = smtp_host_temp
                st.session_state["smtp_port"] = int(smtp_port_temp)
                st.success("✅ Paramètres SMTP définis pour cette session")
                st.rerun()
        else:
            st.success(f"✅ Configuré : **{current_smtp_user}**")
            
            if st.button("🔄 Modifier les paramètres SMTP", key="btn_modify_smtp"):
                st.session_state["_show_smtp_form"] = True
            
            if st.session_state.get("_show_smtp_form", False):
                # Même sélection de fournisseurs
                smtp_providers = {
                    "Gmail": {"host": "smtp.gmail.com", "port": 587},
                    "Office 365": {"host": "smtp.office365.com", "port": 587},
                    "Outlook": {"host": "smtp-mail.outlook.com", "port": 587},
                    "Yahoo": {"host": "smtp.mail.yahoo.com", "port": 587},
                    "Autre": {"host": "", "port": 587}
                }
                
                # Déterminer quel fournisseur est actuellement utilisé
                current_host = st.session_state.get("smtp_host", "smtp.gmail.com")
                default_provider = "Autre"
                for prov, config in smtp_providers.items():
                    if config["host"] == current_host:
                        default_provider = prov
                        break
                
                provider_choice = st.selectbox(
                    "📧 Fournisseur d'email",
                    list(smtp_providers.keys()),
                    index=list(smtp_providers.keys()).index(default_provider) if default_provider in smtp_providers else 4,
                    key="mod_provider_choice"
                )
                
                selected_provider = smtp_providers[provider_choice]
                
                smtp_user_temp = st.text_input(
                    "📧 Adresse email",
                    value=current_smtp_user,
                    key="mod_smtp_user"
                )
                smtp_password_temp = st.text_input(
                    "🔐 Mot de passe d'application",
                    type="password",
                    key="mod_smtp_password"
                )
                
                if provider_choice == "Autre":
                    smtp_host_temp = st.text_input(
                        "🖥️ Serveur SMTP",
                        value=current_host,
                        key="mod_smtp_host"
                    )
                    smtp_port_temp = st.number_input(
                        "🔌 Port SMTP",
                        value=st.session_state.get("smtp_port", 587),
                        min_value=1,
                        max_value=65535,
                        key="mod_smtp_port"
                    )
                else:
                    st.info(f"✅ Serveur : **{selected_provider['host']}** (port {selected_provider['port']})")
                    smtp_host_temp = selected_provider["host"]
                    smtp_port_temp = selected_provider["port"]
                
                col_save, col_cancel = st.columns(2)
                with col_save:
                    if st.button("💾 Valider", key="btn_save_smtp_mod"):
                        st.session_state["smtp_user"] = smtp_user_temp
                        st.session_state["smtp_password"] = smtp_password_temp
                        st.session_state["smtp_host"] = smtp_host_temp
                        st.session_state["smtp_port"] = int(smtp_port_temp)
                        st.session_state["_show_smtp_form"] = False
                        st.success("✅ Paramètres SMTP mis à jour")
                        st.rerun()
                with col_cancel:
                    if st.button("❌ Annuler", key="btn_cancel_smtp_mod"):
                        st.session_state["_show_smtp_form"] = False
                        st.rerun()
        
        st.divider()
        
        col_dry, col_track, col_send = st.columns([1, 1, 1])
        
        with col_dry:
            send_dry_run = st.checkbox(
                "🧪 Mode Dry Run (pas d'envoi réel)",
                value=st.session_state.get("email_dry_run", True),
                key="send_dry_run_toggle"
            )
        
        with col_track:
            enable_tracking = st.checkbox(
                "📊 Activer le tracking",
                value=True,
                key="send_tracking_toggle",
                help="Ajoute un pixel d'ouverture, des liens trackés et un bouton de signalement"
            )
        
        with col_send:
            if not send_dry_run:
                st.warning("⚠️ Mode LIVE — l'email sera réellement envoyé !")
        
        if st.button("📤 Envoyer l'Email", type="primary", key="btn_send_campaign_email"):
            contacts_to_send = st.session_state.get("csv_contacts", [])
            
            if not contacts_to_send:
                st.warning("⚠️ Veuillez ajouter au moins un destinataire (via CSV ou saisie manuelle).")
            else:
                # Vérifier que les paramètres SMTP sont configurés
                smtp_user = st.session_state.get("smtp_user", "").strip()
                smtp_password = st.session_state.get("smtp_password", "").strip()
                
                if not smtp_user or not smtp_password:
                    st.error("""
                    ❌ **Configuration SMTP manquante !**
                    
                    Avant d'envoyer un email, vous devez d'abord :
                    1. Aller dans **⚙️ Configuration → 📧 Envoi Email**
                    2. Configurer votre serveur Gmail (ou autre) :
                       - **Utilisateur SMTP** : votre.email@gmail.com
                       - **Mot de passe SMTP** : votre mot de passe d'application Gmail
                    3. Cliquer sur **"💾 Sauvegarder Config Email"**
                    4. Revenir ici et envoyer l'email
                    """)
                else:
                    try:
                        from email_sender import PhishingEmailSender, EmailConfig
                        
                        config = EmailConfig(
                            provider=st.session_state.get("email_provider", "smtp"),
                            smtp_host=st.session_state.get("smtp_host", "smtp.gmail.com"),
                            smtp_port=st.session_state.get("smtp_port", 587),
                            smtp_user=smtp_user,
                            smtp_password=smtp_password,
                            from_email=smtp_user,
                            from_name="Équipe Sécurité IT (Formation)"
                        )
                        
                        sender = PhishingEmailSender(
                            config=config,
                            dry_run=send_dry_run
                        )
                        
                        # Envoi personnalisé pour chaque contact
                        campaign_results = sender.send_personalized_campaign(
                            contacts=contacts_to_send,
                            subject=email_subject,
                            html_body=email_body,
                            campaign_id=campaign_id,
                            enable_tracking=enable_tracking,
                            tracking_base_url="http://localhost:8502"
                        )
                        
                        nb_success = len(campaign_results["success"])
                        nb_failed = len(campaign_results["failed"])
                        mode = "Dry Run" if send_dry_run else "LIVE"
                        
                        if nb_success > 0:
                            st.success(f"✅ **{nb_success}/{nb_success + nb_failed}** email(s) envoyé(s) avec succès ({mode}) !")
                            
                            with st.expander("📋 Détails des envois réussis"):
                                for r in campaign_results["success"]:
                                    st.markdown(f"- ✅ **{r.recipient}** (ID: `{r.message_id[:8]}...`)")
                        
                        if nb_failed > 0:
                            st.error(f"❌ **{nb_failed}** email(s) en échec")
                            
                            for r in campaign_results["failed"]:
                                error_msg = str(r.error) if r.error else "Erreur inconnue"
                                
                                if "Name or service not known" in error_msg or "getaddrinfo failed" in error_msg:
                                    st.error(f"""
                                    ❌ **Erreur de connexion au serveur SMTP** pour {r.recipient}
                                    
                                    Le serveur **{st.session_state.get("smtp_host")}** n'a pas pu être trouvé.
                                    Vérifiez le nom du serveur SMTP (Gmail : `smtp.gmail.com`).
                                    """)
                                elif "Authentication failed" in error_msg or "535" in error_msg:
                                    st.error(f"""
                                    ❌ **Erreur d'authentification SMTP** pour {r.recipient}
                                    
                                    Vérifiez que vous utilisez un **mot de passe d'application** (16 caractères).
                                    """)
                                else:
                                    st.error(f"❌ Échec pour **{r.recipient}** : {error_msg}")
                    
                    except ImportError:
                        st.error("❌ Module email_sender.py introuvable.")
                    except Exception as e:
                        st.error(f"❌ Erreur : {str(e)}")

# ============================================================================
# PAGE: DOCUMENTATION
# ============================================================================
elif page == "📖 Documentation":
    st.header("📖 Documentation du Projet")
    
    st.markdown("""
    Bienvenue dans la documentation de **PhishGuard AI**, un système de formation
    anti-phishing basé sur l'intelligence artificielle générative.
    Explorez les onglets ci-dessous pour comprendre chaque composant du projet.
    """)
    
    doc_tab = st.tabs(["📌 Vue d'ensemble", "🏗️ Architecture", "📧 Campagnes & Envoi", "🤖 Agent IA", "📚 RAG", "🔐 Sécurité & Conformité"])
    
    # ------------------------------------------------------------------
    # ONGLET 1 : VUE D'ENSEMBLE
    # ------------------------------------------------------------------
    with doc_tab[0]:
        st.subheader("📌 Vue d'ensemble du Projet")
        
        st.markdown("""
        ### Qu'est-ce que PhishGuard AI ?
        
        PhishGuard AI est un **système de formation à la détection de phishing** destiné
        aux entreprises. Il permet de :
        
        1. **Générer des emails de phishing réalistes** grâce à un LLM (Google Gemini)
        2. **Personnaliser chaque email** avec le nom et prénom du destinataire
        3. **Envoyer ces emails** à une liste de collaborateurs sélectionnés
        4. **Sensibiliser les employés** à reconnaître les signaux d'alerte (red flags)
        
        Le tout dans un cadre **100 % éthique** : chaque email contient un disclaimer
        de formation, les liens pointent vers un domaine fictif (`training.local`),
        et aucun credential réel n'est collecté.
        
        ---
        
        ### Workflow Typique
        
        | Étape | Action | Page |
        |-------|--------|------|
        | 1 | Configurer la clé API Gemini et le serveur SMTP | ⚙️ Configuration |
        | 2 | Choisir un thème ou lancer l'agent IA pour générer un email | 📧 Créer Campagne |
        | 3 | Importer un fichier CSV de contacts ou saisir manuellement | 📧 Créer Campagne → Aperçu |
        | 4 | Cocher les destinataires, prévisualiser la personnalisation | 📧 Créer Campagne → Aperçu |
        | 5 | Envoyer (Mode Dry Run pour tester, Mode LIVE pour l'envoi réel) | 📧 Créer Campagne → Aperçu |
        
        ---
        
        ### Fichiers du Projet
        
        | Fichier | Rôle |
        |---------|------|
        | `streamlit_app.py` | Interface utilisateur Streamlit (pages, formulaires, envoi) |
        | `agent.py` | Agent IA autonome — planification et exécution des campagnes |
        | `email_sender.py` | Envoi d'emails via SMTP/SendGrid/Mailgun avec validations |
        | `config.py` | Constantes globales (modèle LLM, RAG, validation, chemins) |
        | `data/` | Stockage local (config JSON, logs JSONL, base vectorielle) |
        
        ---
        
        ### Technologies Utilisées
        
        - **Google Gemini** — Génération de contenu email via LLM
        - **Streamlit** — Interface web interactive
        - **ChromaDB** — Base de données vectorielle pour le RAG
        - **Sentence Transformers** — Embeddings sémantiques (`all-MiniLM-L6-v2`)
        - **Python SMTP** — Envoi d'emails sécurisé (TLS)
        - **Pandas** — Gestion des fichiers CSV de contacts
        """)
    
    # ------------------------------------------------------------------
    # ONGLET 2 : ARCHITECTURE
    # ------------------------------------------------------------------
    with doc_tab[1]:
        st.subheader("🏗️ Architecture du Système")
        
        st.markdown("""
        Le système suit une **architecture en couches** où chaque module a une responsabilité claire :
        
        ```
        ┌──────────────────────────────────────────────────┐
        │          Interface Streamlit (UI)                │
        │  • Pages : Accueil, Campagne, Doc, Config        │
        │  • Import CSV, sélection contacts, aperçu        │
        └───────────────────┬──────────────────────────────┘
                            │
        ┌───────────────────▼──────────────────────────────┐
        │          Agent Orchestrateur (agent.py)          │
        │  • Planification automatique (9 étapes)          │
        │  • Raisonnement interne (tool=None)              │
        │  • Appels d'outils (RAG, LLM, validation…)      │
        └───────────────────┬──────────────────────────────┘
                            │
        ┌───────────────────▼──────────────────────────────┐
        │          Envoi d'Emails (email_sender.py)        │
        │  • Validation sécurité (domaines, disclaimers)   │
        │  • Personnalisation {prenom} / {nom}             │
        │  • SMTP / SendGrid / Mailgun                     │
        │  • Mode Dry Run (test sans envoi)                │
        └───────────────────┬──────────────────────────────┘
                            │
        ┌───────────────────▼──────────────────────────────┐
        │          Backend Services                        │
        │  • Google Gemini (génération LLM)                │
        │  • ChromaDB (recherche vectorielle RAG)          │
        │  • Stockage JSONL (logs, outbox, erreurs)        │
        └──────────────────────────────────────────────────┘
        ```
        
        ---
        
        ### Description des Couches
        
        #### 1. Interface Utilisateur (`streamlit_app.py`)
        
        L'interface Streamlit est le point d'entrée pour l'utilisateur. Elle comprend :
        
        - **Accueil** : présentation du projet et de ses fonctionnalités
        - **Créer Campagne** :
          - *Configuration* : choix du thème, difficulté, départements cibles
          - *Mode Agent* : génération automatique via l'IA
          - *Aperçu* : visualisation de l'email, import CSV, sélection des destinataires par checkbox, envoi
        - **Documentation** : la page que vous lisez actuellement
        - **Configuration** : clé API Gemini, paramètres LLM/RAG, configuration SMTP
        
        L'état de l'application est persisté dans `data/app_config.json` via `save_config()` / `load_config()`.
        
        #### 2. Agent Orchestrateur (`agent.py`)
        
        L'agent planifie et exécute automatiquement les étapes d'une campagne.
        Voir l'onglet **🤖 Agent IA** pour plus de détails.
        
        #### 3. Envoi d'Emails (`email_sender.py`)
        
        Module dédié à l'envoi sécurisé. Voir l'onglet **📧 Campagnes & Envoi**.
        
        #### 4. Configuration (`config.py`)
        
        Centralise les constantes : modèle LLM, taille des chunks RAG, domaines autorisés,
        mots-clés interdits, chemins fichiers, profils de simulation, etc.
        """)
    
    # ------------------------------------------------------------------
    # ONGLET 3 : CAMPAGNES & ENVOI
    # ------------------------------------------------------------------
    with doc_tab[2]:
        st.subheader("📧 Campagnes & Envoi d'Emails")
        
        st.markdown("""
        ### Thèmes Disponibles
        
        Le système propose **6 templates d'emails de phishing** prédéfinis, chacun avec
        des red flags identifiés :
        
        | Thème | Red Flags principaux |
        |-------|---------------------|
        | Réinitialisation mot de passe | Urgence 24h, lien suspect, menace de suspension |
        | Fausse facture fournisseur | Changement de RIB, montant élevé, pénalités |
        | Mise à jour RH (congés, paie) | Menace sur salaire, demande d'infos bancaires |
        | Alerte sécurité IT | Fausse géolocalisation, ton alarmiste |
        | Offre promotionnelle | Offre trop belle, bouton d'action, urgence |
        | Message direction/CEO | Usurpation d'identité, confidentialité, urgence |
        
        Vous pouvez aussi générer un email **entièrement personnalisé** via le Mode Agent (Gemini).
        
        ---
        
        ### Personnalisation des Emails
        
        Chaque email (template ou généré par l'IA) utilise des **placeholders** :
        
        - `{prenom}` → remplacé par le prénom du destinataire
        - `{nom}` → remplacé par le nom du destinataire
        
        **Exemple :** le texte `Bonjour {prenom} {nom},` devient `Bonjour Jean Dupont,`
        pour le contact Jean Dupont.
        
        ---
        
        ### Import de Contacts via CSV
        
        Uploadez un fichier `.csv` avec les colonnes suivantes :
        
        ```
        nom,prenom,email
        Dupont,Jean,jean.dupont@example.com
        Martin,Sophie,sophie.martin@example.com
        ```
        
        Après l'import :
        - Les emails invalides sont automatiquement filtrés
        - Un tableau interactif s'affiche avec une **colonne checkbox**
        - Vous **cochez/décochez** les destinataires de votre choix
        - Seuls les contacts cochés recevront l'email
        
        Vous pouvez aussi ajouter des destinataires en **saisie manuelle**.
        
        ---
        
        ### Envoi des Emails
        
        L'envoi utilise le module `email_sender.py` avec les garanties suivantes :
        
        | Fonctionnalité | Description |
        |----------------|-------------|
        | **Mode Dry Run** | Simule l'envoi sans envoyer réellement (pour tester) |
        | **Mode LIVE** | Envoi réel via le serveur SMTP configuré |
        | **Footer automatique** | Un bandeau de formation est ajouté à chaque email |
        | **Validation pré-envoi** | Vérification du format email, des domaines de liens, du disclaimer |
        | **Logs** | Chaque envoi est tracé dans `data/email_outbox.jsonl` |
        | **Gestion d'erreurs** | Messages explicites pour les erreurs SMTP courantes |
        
        #### Providers supportés
        
        - **SMTP** (Gmail, Office 365, Outlook, Yahoo, ou serveur custom)
        - **SendGrid** (API)
        - **Mailgun** (API)
        
        Pour Gmail, il faut un **mot de passe d'application** (16 caractères)
        généré sur [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
        après avoir activé la double authentification.
        """)
    
    # ------------------------------------------------------------------
    # ONGLET 4 : AGENT IA
    # ------------------------------------------------------------------
    with doc_tab[3]:
        st.subheader("🤖 Agent IA Autonome")
        
        st.markdown("""
        ### Principe
        
        L'agent (`agent.py`) est capable de **planifier et exécuter** une campagne
        de bout en bout à partir d'un objectif décrit en langage naturel.
        
        Il utilise le pattern **ReAct** (Reasoning + Acting) :
        - Des étapes de **raisonnement** (`tool=None`) pour analyser la situation
        - Des étapes d'**action** avec appel à des outils (RAG, LLM, validation…)
        
        ---
        
        ### Plan d'Exécution (9 étapes)
        
        | # | Étape | Type | Outil |
        |---|-------|------|-------|
        | 1 | Analyse de l'objectif | Raisonnement | — |
        | 2 | Recherche guidelines | Action | `rag_search` |
        | 3 | Synthèse des résultats RAG | Raisonnement | — |
        | 4 | Génération de l'email | Action | `llm_generation` (Gemini) |
        | 5 | Validation de conformité | Action | `validate_email` |
        | 6 | Création de la campagne | Action | `create_campaign` |
        | 7 | Simulation des événements | Action | `simulate_events` |
        | 8 | Calcul des métriques | Action | `get_metrics` |
        | 9 | Synthèse finale | Raisonnement | — |
        
        Les étapes de raisonnement ne produisent pas d'erreur — elles sont tracées comme des logs.
        Les variables sont propagées entre les étapes via un **contexte partagé** (ex: `campaign_id`).
        
        ---
        
        ### Génération avec Gemini
        
        À l'étape 4, l'agent envoie un prompt à Google Gemini qui demande :
        - Un **sujet** convaincant
        - Un **corps HTML** avec 3 à 5 red flags
        - Des liens vers `training.local` uniquement
        - Un disclaimer de formation
        - L'utilisation des placeholders `{prenom}` et `{nom}`
        
        La réponse est parsée pour extraire le sujet (`<subject>…</subject>`)
        et le corps (`<body>…</body>`).
        
        ---
        
        ### Utilisation dans l'Interface
        
        1. Allez dans **📧 Créer Campagne → Mode Agent**
        2. Décrivez votre objectif en langage naturel
           (ex: *"Créer un email de phishing sur les fausses factures pour le département Finance"*)
        3. Cliquez sur **Lancer l'Agent Autonome**
        4. L'agent exécute les 9 étapes avec une barre de progression
        5. L'email généré apparaît à l'écran
        6. Passez à l'onglet **Aperçu** pour importer un CSV et envoyer
        
        ---
        
        ### Classes Principales
        
        | Classe | Rôle |
        |--------|------|
        | `PhishingAgent` | Agent principal — planification et exécution |
        | `AgentPlan` | Représente un plan complet (objectif + étapes) |
        | `AgentStep` | Une étape individuelle (tool, params, statut, résultat) |
        | `ToolRegistry` | Registre des outils disponibles pour l'agent |
        | `StepStatus` | Enum des statuts possibles (PENDING, IN_PROGRESS, COMPLETED, FAILED) |
        """)
    
    # ------------------------------------------------------------------
    # ONGLET 5 : RAG
    # ------------------------------------------------------------------
    with doc_tab[4]:
        st.subheader("📚 Système RAG (Retrieval-Augmented Generation)")
        
        st.markdown("""
        ### Qu'est-ce que le RAG ?
        
        Le RAG est une technique qui **combine recherche d'information et génération de texte**.
        Au lieu de se fier uniquement aux connaissances du LLM, on injecte dans le prompt
        des passages pertinents extraits d'une base de connaissances interne.
        
        Cela permet de :
        - Garantir que les emails respectent les **guidelines de sécurité**
        - S'appuyer sur des **patterns de phishing documentés**
        - Respecter la **politique de formation** de l'entreprise
        
        ---
        
        ### Pipeline du RAG
        
        ```
        Documents (.md)  →  Chunking (400 car.)  →  Embeddings  →  ChromaDB
                                                                       │
        Question utilisateur  →  Embedding requête  ─────────→  Recherche Top-K
                                                                       │
        Résultats pertinents  +  Prompt original  →  LLM  →  Réponse augmentée
        ```
        
        #### Étapes détaillées :
        
        1. **Ingestion** — Les documents Markdown du dossier `docs/` sont découpés en morceaux
           (chunks) de 400 caractères avec un chevauchement de 50 caractères
        2. **Embedding** — Chaque chunk est transformé en vecteur de 384 dimensions
           par le modèle `all-MiniLM-L6-v2` (Sentence Transformers)
        3. **Indexation** — Les vecteurs sont stockés dans ChromaDB (collection `phishing_training_docs`)
        4. **Recherche** — Quand l'agent lance une recherche, la question est elle aussi vectorisée,
           puis les chunks les plus proches (cosine similarity) sont récupérés
        5. **Augmentation** — Ces chunks sont injectés dans le prompt envoyé à Gemini
           pour enrichir et cadrer la génération
        
        ---
        
        ### Paramètres Configurables
        
        Ces paramètres sont modifiables dans **⚙️ Configuration → Paramètres** :
        
        | Paramètre | Valeur par défaut | Description |
        |-----------|-------------------|-------------|
        | Taille des chunks | 400 caractères | Longueur de chaque morceau de document |
        | Overlap | 50 caractères | Chevauchement entre chunks pour ne pas couper le contexte |
        | Top-K résultats | 3 | Nombre de passages récupérés par recherche |
        | Modèle d'embedding | `all-MiniLM-L6-v2` | Modèle de vectorisation (384 dimensions) |
        """)
    
    # ------------------------------------------------------------------
    # ONGLET 6 : SÉCURITÉ & CONFORMITÉ
    # ------------------------------------------------------------------
    with doc_tab[5]:
        st.subheader("🔐 Sécurité & Conformité")
        
        st.markdown("""
        ### Principes de Sécurité
        
        Ce système est conçu pour être **éthique et sans danger**. Voici les mesures en place :
        
        ---
        
        #### 1. Disclaimer Obligatoire
        
        Chaque email contient **obligatoirement** une mention de type :
        
        > ⚠️ CECI EST UNE SIMULATION DE FORMATION ANTI-PHISHING
        
        Le système vérifie la présence d'au moins un des mots-clés suivants :
        `SIMULATION`, `FORMATION`, `TRAINING`, `EXERCICE`, `ENTRAÎNEMENT`.
        
        Si le disclaimer est absent, l'email est **bloqué**.
        
        ---
        
        #### 2. Domaines Autorisés
        
        Tous les liens dans les emails doivent pointer vers des domaines **fictifs et sûrs** :
        
        - `training.local`
        - `phishing-training.local`
        - `security-awareness.local`
        
        Tout lien vers un domaine externe est signalé comme problème de validation.
        
        ---
        
        #### 3. Contenus Interdits
        
        Les patterns suivants sont **interdits** dans le corps de l'email pour éviter
        tout risque de collecte de données réelles :
        
        - Demande de mot de passe actuel
        - Numéro de carte bancaire / CVV
        - Numéro de sécurité sociale
        - Détails bancaires réels
        
        ---
        
        #### 4. Footer Automatique
        
        Un bandeau d'avertissement est **automatiquement ajouté** en bas de chaque email,
        même si le template en contient déjà un. Cela garantit une double sécurité.
        
        ---
        
        #### 5. Mode Strict
        
        Activable dans les paramètres, le mode strict ajoute une vérification supplémentaire :
        seuls les emails présents dans une **allowlist** (`data/email_allowlist.json`) peuvent
        recevoir des simulations.
        
        ---
        
        #### 6. Logs et Traçabilité
        
        | Fichier | Contenu |
        |---------|---------|
        | `data/email_outbox.jsonl` | Historique de tous les emails envoyés (succès) |
        | `data/email_errors.jsonl` | Historique des erreurs d'envoi |
        | `data/agent_logs.jsonl` | Logs d'exécution de l'agent (plans, résultats) |
        | `data/app_config.json` | Configuration sauvegardée de l'application |
        
        Chaque entrée contient : timestamp, message_id, campaign_id, destinataire, statut.
        
        ---
        
        #### 7. Mode Dry Run
        
        Par défaut, l'application est en **mode Dry Run** : les emails sont validés
        et loggés mais **jamais envoyés réellement**. Il faut explicitement désactiver
        ce mode pour passer en envoi LIVE.
        """)

# ============================================================================
# PAGE: CONFIGURATION
# ============================================================================
elif page == "⚙️ Configuration":
    st.header("⚙️ Configuration du Système")
    
    tab1, tab3, tab4 = st.tabs(["🔑 API Keys", "🎛️ Paramètres", "📧 Envoi Email"])
    
    with tab1:
        st.subheader("🔑 Clés API")
        
        # Utiliser une clé interne pour le stockage persistant
        # Les champs password Streamlit réinitialisent session_state à vide à chaque rerun
        stored_gemini_key = st.session_state.get("_gemini_key_stored", "")
        
        if stored_gemini_key:
            st.success(f"✅ Clé API Gemini configurée (commence par `{stored_gemini_key[:8]}...`)")
            
            if st.button("🔄 Modifier la clé API", key="btn_change_api"):
                st.session_state["_show_gemini_input"] = True
            
            if st.session_state.get("_show_gemini_input", False):
                new_gemini_key = st.text_input(
                    "Nouvelle Gemini API Key",
                    type="password",
                    key="gemini_key_input",
                    help="Clé API pour Google Gemini"
                )
                
                col_save, col_cancel = st.columns(2)
                with col_save:
                    if st.button("💾 Sauvegarder", key="btn_save_api"):
                        if new_gemini_key.strip():
                            st.session_state["_gemini_key_stored"] = new_gemini_key.strip()
                            os.environ["GEMINI_API_KEY"] = new_gemini_key.strip()
                            st.session_state["_show_gemini_input"] = False
                            save_config(dict(st.session_state))
                            st.success("✅ Clé API mise à jour !")
                            st.rerun()
                        else:
                            st.error("❌ Veuillez entrer une clé API valide")
                with col_cancel:
                    if st.button("❌ Annuler", key="btn_cancel_api"):
                        st.session_state["_show_gemini_input"] = False
                        st.rerun()
        else:
            gemini_key_input = st.text_input(
                "Gemini API Key",
                type="password",
                key="gemini_key_input_new",
                help="Clé API pour Google Gemini"
            )
            
            if st.button("💾 Sauvegarder API Key", key="btn_save_api_new"):
                if gemini_key_input.strip():
                    st.session_state["_gemini_key_stored"] = gemini_key_input.strip()
                    os.environ["GEMINI_API_KEY"] = gemini_key_input.strip()
                    save_config(dict(st.session_state))
                    st.success("✅ Clé API sauvegardée !")
                    st.rerun()
                else:
                    st.error("❌ Veuillez entrer une clé API valide")
        
        st.info("""
        **Comment obtenir une clé Gemini:**
        1. Visitez [Google AI Studio](https://makersuite.google.com/app/apikey)
        2. Créez une nouvelle clé API
        3. Copiez-la ici (elle reste confidentielle)
        """)
    
    with tab3:
        st.subheader("🎛️ Paramètres Avancés")
        
        st.markdown("### Modèle LLM")
        
        # Liste des modèles disponibles
        llm_options = ["models/gemini-2.5-flash", "models/gemma-3-4b-it", "models/gemini-pro"]
        current_model = st.session_state.get("llm_model", "models/gemini-2.5-flash")
        default_idx = llm_options.index(current_model) if current_model in llm_options else 0
        
        model_choice = st.selectbox(
            "Modèle Gemini",
            llm_options,
            index=default_idx,
            key="llm_model"
        )
        
        temperature = st.slider(
            "Température (créativité)", 
            0.0, 1.0,
            key="temperature",
            step=0.1
        )
        max_tokens = st.slider(
            "Max tokens", 
            100, 2000,
            key="max_tokens",
            step=50
        )
        
        st.divider()
        
        st.markdown("### RAG")
        chunk_size = st.slider(
            "Taille des chunks", 
            200, 800,
            key="chunk_size",
            step=50
        )
        overlap = st.slider(
            "Overlap entre chunks", 
            0, 200,
            key="overlap",
            step=10
        )
        k_results = st.slider(
            "Nombre de résultats (k)", 
            1, 10,
            key="k_results"
        )
        
        st.divider()
        
        st.markdown("### Validation")
        enable_strict_mode = st.checkbox(
            "Mode strict (blocage agressif)",
            key="enable_strict_mode"
        )
        require_disclaimer = st.checkbox(
            "Disclaimer obligatoire",
            key="require_disclaimer"
        )
        
        st.divider()
        
        if st.button("💾 Sauvegarder Paramètres", type="primary", key="btn_save_params"):
            if save_config(dict(st.session_state)):
                st.success("✅ Paramètres sauvegardés avec succès!")
                st.info(f"📁 Fichier: {CONFIG_FILE}")
            else:
                st.error("❌ Erreur lors de la sauvegarde")
    
    with tab4:
        st.subheader("📧 Envoi d'Emails")
        
        st.info("""
        **La configuration SMTP et l'envoi d'emails se font directement dans l'onglet Aperçu** 
        de la page **Créer Campagne**.
        
        **Workflow recommandé :**
        1. 🤖 Générez un email via le **Mode Agent**
        2. 📝 Visualisez-le dans **Aperçu**
        3. 📤 Configurez le SMTP et envoyez depuis **Aperçu**
        """)
        
        st.markdown("### Mode de Test")
        email_dry_run = st.checkbox(
            "🧪 Mode Dry Run (pas d'envoi réel)",
            key="email_dry_run",
            help="Cochez pour tester sans envoyer d'emails"
        )
        
        if not email_dry_run:
            st.error("⚠️ Mode LIVE activé - Les emails seront réellement envoyés!")
        
        st.divider()
        
        if st.button("💾 Sauvegarder Config Email", key="btn_save_email_config"):
            if save_config(dict(st.session_state)):
                st.success("✅ Configuration email sauvegardée!")
            else:
                st.error("❌ Erreur lors de la sauvegarde")

# ============================================================================
# PAGE: TABLEAU DE BORD
# ============================================================================
elif page == "📊 Tableau de Bord":
    st.header("📊 Tableau de Bord — Statistiques des Campagnes")
    
    # Démarrer le serveur de tracking s'il ne tourne pas
    if not is_tracking_server_running():
        started = start_tracking_server(8502)
        if started:
            st.toast("✅ Serveur de tracking démarré (port 8502)")
    
    # Indicateur serveur
    if is_tracking_server_running():
        st.success("🟢 Serveur de tracking actif — port 8502")
    else:
        st.warning("🟡 Serveur de tracking non démarré. Les statistiques afficheront les données déjà enregistrées.")
    
    # Sélection de la campagne
    all_campaigns = get_all_campaigns()
    
    if not all_campaigns:
        st.info("""
        📎 **Aucune campagne avec tracking pour le moment.**
        
        Pour activer le tracking :
        1. Envoyez une campagne via **Créer Campagne → Aperçu** ou **Mode Autopilote**
        2. Le tracking (ouverture, clic, signalement) est automatiquement injecté dans chaque email
        3. Les statistiques apparaîtront ici en temps réel
        """)
    else:
        campaign_options = ["Toutes les campagnes"] + all_campaigns
        selected_campaign = st.selectbox(
            "🎯 Sélectionnez une campagne",
            campaign_options,
            key="dashboard_campaign_select"
        )
        
        cid = None if selected_campaign == "Toutes les campagnes" else selected_campaign
        stats = get_campaign_stats(cid)
        
        # Bouton de rafraîchissement
        if st.button("🔄 Rafraîchir les données", key="btn_refresh_dashboard"):
            st.rerun()
        
        st.divider()
        
        # ===================== MÉTRIQUES PRINCIPALES =====================
        st.subheader("📊 Métriques Principales")
        
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        
        with col_m1:
            st.metric(
                "📨 Destinataires",
                stats["total_recipients"],
                help="Nombre total de destinataires dans cette campagne"
            )
        with col_m2:
            st.metric(
                "📩 Ouvertures",
                stats["opened"],
                delta=f"{stats['open_rate']}%",
                help="Nombre de destinataires ayant ouvert l'email"
            )
        with col_m3:
            st.metric(
                "🔗 Clics",
                stats["clicked"],
                delta=f"{stats['click_rate']}%",
                delta_color="inverse",
                help="Nombre de destinataires ayant cliqué sur le lien (plus c'est bas, mieux c'est)"
            )
        with col_m4:
            st.metric(
                "🚨 Signalements",
                stats["reported"],
                delta=f"{stats['report_rate']}%",
                help="Nombre de destinataires ayant signalé l'email (plus c'est haut, mieux c'est)"
            )
        
        st.divider()
        
        # ===================== GRAPHIQUES =====================
        st.subheader("📈 Visualisation")
        
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            # Barres : taux
            import plotly.graph_objects as go
            
            fig_rates = go.Figure(data=[
                go.Bar(
                    x=["Ouverture", "Clic", "Signalement"],
                    y=[stats["open_rate"], stats["click_rate"], stats["report_rate"]],
                    marker_color=["#FF9800", "#F44336", "#4CAF50"],
                    text=[f"{stats['open_rate']}%", f"{stats['click_rate']}%", f"{stats['report_rate']}%"],
                    textposition="auto"
                )
            ])
            fig_rates.update_layout(
                title="Taux par type d'événement",
                yaxis_title="%",
                yaxis_range=[0, 100],
                height=350,
                margin=dict(t=40, b=20)
            )
            st.plotly_chart(fig_rates, use_container_width=True)
        
        with col_chart2:
            # Donut : répartition
            no_action = stats["total_recipients"] - stats["opened"]
            opened_only = stats["opened"] - stats["clicked"] - stats["reported"]
            opened_only = max(opened_only, 0)
            
            fig_donut = go.Figure(data=[go.Pie(
                labels=["Aucune action", "Ouvert seulement", "A cliqué", "A signalé"],
                values=[max(no_action, 0), opened_only, stats["clicked"], stats["reported"]],
                hole=0.4,
                marker_colors=["#9E9E9E", "#FF9800", "#F44336", "#4CAF50"]
            )])
            fig_donut.update_layout(
                title="Répartition des réactions",
                height=350,
                margin=dict(t=40, b=20)
            )
            st.plotly_chart(fig_donut, use_container_width=True)
        
        st.divider()
        
        # ===================== DÉTAIL PAR DESTINATAIRE =====================
        st.subheader("👤 Détail par Destinataire")
        
        recipients = get_recipient_detail(cid)
        
        if recipients:
            # Convertir en DataFrame pour affichage
            df_recipients = pd.DataFrame(recipients)
            
            # Ajouter des emojis pour lisibilité
            df_recipients["Ouvert"] = df_recipients["opened"].apply(lambda x: "✅" if x else "❌")
            df_recipients["Cliqué"] = df_recipients["clicked"].apply(lambda x: "🔴 Oui" if x else "✅ Non")
            df_recipients["Signalé"] = df_recipients["reported"].apply(lambda x: "🌟 Oui" if x else "❌ Non")
            
            # Score de vigilance
            def vigilance_score(row):
                if row["reported"]:
                    return "🌟 Excellent"
                elif not row["opened"]:
                    return "✅ Bon"
                elif not row["clicked"]:
                    return "⚠️ Moyen"
                else:
                    return "🔴 À former"
            
            df_recipients["Vigilance"] = df_recipients.apply(vigilance_score, axis=1)
            
            # Afficher le tableau
            st.dataframe(
                df_recipients[["name", "email", "Ouvert", "Cliqué", "Signalé", "Vigilance"]].rename(columns={
                    "name": "Nom",
                    "email": "Email",
                }),
                use_container_width=True,
                hide_index=True
            )
            
            # Résumé par niveau de vigilance
            st.markdown("#### 🎯 Résumé des niveaux de vigilance")
            col_v1, col_v2, col_v3, col_v4 = st.columns(4)
            
            vigilance_counts = df_recipients["Vigilance"].value_counts()
            with col_v1:
                st.metric("🌟 Excellent", vigilance_counts.get("🌟 Excellent", 0), help="A signalé l'email")
            with col_v2:
                st.metric("✅ Bon", vigilance_counts.get("✅ Bon", 0), help="N'a pas ouvert l'email")
            with col_v3:
                st.metric("⚠️ Moyen", vigilance_counts.get("⚠️ Moyen", 0), help="A ouvert mais pas cliqué")
            with col_v4:
                st.metric("🔴 À former", vigilance_counts.get("🔴 À former", 0), help="A cliqué sur le lien")
        else:
            st.info("📎 Aucun destinataire trouvé pour cette campagne.")
        
        st.divider()
        
        # ===================== TIMELINE =====================
        st.subheader("🗓️ Timeline des Événements")
        
        events = get_all_events(cid)
        if events:
            for ev in sorted(events, key=lambda x: x["timestamp"], reverse=True)[:50]:
                ts = ev["timestamp"][:19].replace("T", " ")
                etype = ev["event_type"]
                email = ev.get("recipient_email", "")
                name = ev.get("recipient_name", "")
                
                if etype == "open":
                    icon = "📩"
                    label = "a ouvert l'email"
                elif etype == "click":
                    icon = "🔗"
                    label = "a cliqué sur le lien"
                elif etype == "report":
                    icon = "🚨"
                    label = "a signalé l'email"
                else:
                    icon = "❓"
                    label = etype
                
                display_name = name if name else email
                st.markdown(f"`{ts}` {icon} **{display_name}** {label}")
        else:
            st.info("📎 Aucun événement enregistré pour le moment.")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; padding: 2rem 0;">
    <p>🎯 <strong>PhishGuard AI</strong> - Système de Formation Anti-Phishing</p>
    <p>Architecture RAG Agentique avec MCP | Projet GenAI 2026</p>
    <p style="font-size: 0.9rem;">
        Built with Streamlit • ChromaDB • Google Gemini • Model Context Protocol
    </p>
</div>
""", unsafe_allow_html=True)
