"""
🤖 Module Agent pour la Formation Anti-Phishing
Gestion des plans d'exécution avec support des étapes tool=None (raisonnement interne)

Auteur: Projet GenAI
Date: Février 2026
"""

import json
import uuid
import os
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path

# Tentative d'import de Gemini
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

# ============================================================================
# ÉNUMÉRATIONS ET DATA CLASSES
# ============================================================================

class StepStatus(Enum):
    """Statut d'une étape d'exécution."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"  # Pour les étapes None/raisonnement


@dataclass
class AgentStep:
    """Représente une étape du plan d'exécution."""
    step_id: int
    name: str
    tool: Optional[str]  # None = raisonnement interne (pas d'appel d'outil)
    description: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    status: StepStatus = StepStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    def is_reasoning_step(self) -> bool:
        """Vérifie si c'est une étape de raisonnement (sans outil)."""
        return self.tool is None or self.tool.lower() == "none"
    
    def to_dict(self) -> Dict:
        """Convertit en dictionnaire pour JSON."""
        d = asdict(self)
        d["status"] = self.status.value
        return d


@dataclass
class AgentPlan:
    """Plan d'exécution complet de l'agent."""
    plan_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    goal: str = ""
    steps: List[AgentStep] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "created"  # created, running, completed, failed
    context: Dict[str, Any] = field(default_factory=dict)  # Variables partagées entre étapes
    
    def to_dict(self) -> Dict:
        """Convertit en dictionnaire pour JSON."""
        return {
            "plan_id": self.plan_id,
            "goal": self.goal,
            "steps": [s.to_dict() for s in self.steps],
            "created_at": self.created_at,
            "status": self.status,
            "context": self.context
        }


# ============================================================================
# REGISTRE DES OUTILS (MOCK)
# ============================================================================

class ToolRegistry:
    """Registre des outils disponibles pour l'agent."""
    
    def __init__(self, gemini_api_key: str = None):
        self._tools: Dict[str, Callable] = {}
        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self._register_default_tools()
    
    def _register_default_tools(self):
        """Enregistre les outils par défaut (mock ou réels)."""
        
        def mock_rag_search(query: str, k: int = 3) -> Dict:
            """Recherche RAG simulée."""
            return {
                "results": [
                    {"text": f"Résultat mock pour: {query}", "score": 0.95},
                    {"text": "Guidelines de sécurité...", "score": 0.88},
                ],
                "query": query,
                "k": k
            }
        
        def real_llm_generation(prompt: str, context: str = "") -> Dict:
            """Génération LLM avec Gemini RÉELLE."""
            if not HAS_GEMINI or not self.gemini_api_key:
                # Fallback au mock si pas de Gemini
                return {
                    "generated_text": f"Email généré basé sur: {prompt[:50]}...",
                    "tokens_used": 150
                }
            
            try:
                genai.configure(api_key=self.gemini_api_key)
                model = genai.GenerativeModel("gemini-2.5-flash")
                
                # Prompt pour générer un email de phishing de formation
                full_prompt = f"""
Vous êtes un expert en sécurité informatique créant des emails de formation anti-phishing.

Objectif: {prompt}

Créez un email de phishing réaliste pour une formation anti-phishing basé sur cet objectif.

L'email DOIT:
1. Avoir un sujet convaincant
2. Contenir au moins 3-5 "red flags" (indicateurs de phishing)
3. Inclure un lien vers "http://training.local/..." (domaine fictif sûr)
4. Terminer avec un disclaimer SIMULATION DE FORMATION
5. Utiliser les placeholders {{prenom}} et {{nom}} pour personnaliser l'email
   (ex: "Bonjour {{prenom}} {{nom}}," au lieu de "Bonjour,")

RÈGLES DE FORMAT STRICTES:
- Le corps est du HTML inline (avec des <div>, <p>, <a>, <strong>, etc.)
- N'utilise PAS de balises <html>, <head> ni <body> dans le corps.
- N'utilise PAS de blocs markdown (``` ou ```html).
- Délimite ta réponse EXACTEMENT avec ces balises personnalisées:

<email_subject>Sujet de l'email ici</email_subject>
<email_body>
Contenu HTML inline de l'email ici (pas de <html>/<body>)
</email_body>
"""
                
                response = model.generate_content(full_prompt)
                generated_text = response.text
                
                return {
                    "generated_text": generated_text,
                    "tokens_used": len(generated_text.split())
                }
            except Exception as e:
                return {
                    "generated_text": f"Erreur Gemini: {str(e)}. Fallback: Email généré basé sur: {prompt[:50]}...",
                    "tokens_used": 150,
                    "error": str(e)
                }
        
        def mock_validate_email(subject: str, body: str, red_flags: List[str]) -> Dict:
            """Validation d'email simulée."""
            return {
                "decision": "PASS",
                "risk_score": 65,
                "reasons": [],
                "canonical_flags": red_flags
            }
        
        def mock_create_campaign(objective: str, target_groups: List[str], difficulty: str) -> Dict:
            """Création de campagne simulée."""
            return {
                "campaign_id": f"camp_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "status": "created"
            }
        
        def mock_simulate_events(campaign_id: str, recipients: List[str]) -> Dict:
            """Simulation d'événements."""
            return {
                "events_generated": len(recipients) * 3,
                "campaign_id": campaign_id
            }
        
        def mock_get_metrics(campaign_id: str) -> Dict:
            """Récupération des métriques."""
            return {
                "campaign_id": campaign_id,
                "open_rate": 0.75,
                "click_rate": 0.18,
                "report_rate": 0.65
            }
        
        self._tools = {
            "rag_search": mock_rag_search,
            "llm_generation": real_llm_generation,  # RÉEL au lieu de mock
            "validate_email": mock_validate_email,
            "create_campaign": mock_create_campaign,
            "simulate_events": mock_simulate_events,
            "get_metrics": mock_get_metrics,
        }
    
    def register(self, name: str, func: Callable):
        """Enregistre un nouvel outil."""
        self._tools[name] = func
    
    def get(self, name: str) -> Optional[Callable]:
        """Récupère un outil par son nom."""
        return self._tools.get(name)
    
    def exists(self, name: str) -> bool:
        """Vérifie si un outil existe."""
        return name in self._tools
    
    def list_tools(self) -> List[str]:
        """Liste tous les outils disponibles."""
        return list(self._tools.keys())


# ============================================================================
# CLASSE AGENT PRINCIPAL
# ============================================================================

class PhishingAgent:
    """
    Agent autonome pour la création de campagnes de formation anti-phishing.
    
    Gère les plans d'exécution avec support des étapes de raisonnement (tool=None).
    """
    
    def __init__(
        self,
        tool_registry: ToolRegistry = None,
        gemini_api_key: str = None,
        log_file: str = "data/agent_logs.jsonl"
    ):
        # Si pas de registry fourni, en créer une avec la clé API Gemini
        if tool_registry is None:
            tool_registry = ToolRegistry(gemini_api_key=gemini_api_key)
        
        self.tools = tool_registry
        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self.log_file = Path(log_file)
        self.current_plan: Optional[AgentPlan] = None
    
    def plan(self, goal: str) -> AgentPlan:
        """
        Génère un plan d'exécution pour atteindre un objectif.
        
        Les étapes avec tool=None sont des étapes de raisonnement interne
        qui seront traitées comme des logs (pas d'erreur "Outil inconnu").
        """
        
        # Plan type pour une campagne de phishing
        steps = [
            AgentStep(
                step_id=1,
                name="Analyse de l'objectif",
                tool=None,  # Raisonnement interne
                description="Comprendre et décomposer l'objectif en sous-tâches"
            ),
            AgentStep(
                step_id=2,
                name="Recherche guidelines",
                tool="rag_search",
                description="Rechercher les bonnes pratiques dans la base de connaissances",
                params={"query": goal, "k": 5}
            ),
            AgentStep(
                step_id=3,
                name="Synthèse des résultats RAG",
                tool=None,  # Raisonnement interne
                description="Analyser et synthétiser les résultats de la recherche"
            ),
            AgentStep(
                step_id=4,
                name="Génération de l'email",
                tool="llm_generation",
                description="Générer le contenu de l'email de phishing simulé",
                params={"prompt": goal}
            ),
            AgentStep(
                step_id=5,
                name="Validation de conformité",
                tool="validate_email",
                description="Vérifier que l'email respecte les règles de sécurité",
                params={"subject": "", "body": "", "red_flags": []}
            ),
            AgentStep(
                step_id=6,
                name="Création de la campagne",
                tool="create_campaign",
                description="Créer la campagne dans le système",
                params={"objective": goal, "target_groups": [], "difficulty": "medium"}
            ),
            AgentStep(
                step_id=7,
                name="Simulation des événements",
                tool="simulate_events",
                description="Simuler les interactions utilisateurs",
                params={"campaign_id": "", "recipients": []}
            ),
            AgentStep(
                step_id=8,
                name="Calcul des métriques",
                tool="get_metrics",
                description="Calculer les métriques de la campagne",
                params={"campaign_id": ""}
            ),
            AgentStep(
                step_id=9,
                name="Synthèse finale",
                tool=None,  # Raisonnement interne
                description="Résumer les résultats et recommandations"
            ),
        ]
        
        plan = AgentPlan(goal=goal, steps=steps)
        self.current_plan = plan
        
        return plan
    
    def execute_step(self, step: AgentStep, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exécute une étape du plan.
        
        IMPORTANT: Les étapes avec tool=None sont gérées comme du raisonnement
        interne (log-only) et ne génèrent PAS d'erreur "Outil inconnu".
        """
        
        step.status = StepStatus.IN_PROGRESS
        step.started_at = datetime.now(timezone.utc).isoformat()
        
        try:
            # CAS 1: Étape de raisonnement (tool=None)
            if step.is_reasoning_step():
                # Pas d'appel d'outil - c'est une étape de réflexion/log
                step.result = {
                    "type": "reasoning",
                    "message": f"Étape de raisonnement: {step.description}",
                    "context_used": list(context.keys())
                }
                step.status = StepStatus.COMPLETED
                
            # CAS 2: Étape avec outil
            else:
                tool_func = self.tools.get(step.tool)
                
                if tool_func is None:
                    # Outil non trouvé - c'est une vraie erreur
                    raise ValueError(f"Outil inconnu: {step.tool}")
                
                # Enrichir les params avec le contexte si nécessaire
                params = {**step.params}
                
                # Propager le campaign_id du contexte
                if "campaign_id" in context and "campaign_id" in params:
                    params["campaign_id"] = context["campaign_id"]
                
                # Appeler l'outil
                result = tool_func(**params)
                step.result = result
                
                # Mettre à jour le contexte si l'outil retourne des infos utiles
                if isinstance(result, dict):
                    if "campaign_id" in result:
                        context["campaign_id"] = result["campaign_id"]
                    if "generated_text" in result:
                        context["email_content"] = result["generated_text"]
                
                step.status = StepStatus.COMPLETED
            
        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            raise
        
        finally:
            step.completed_at = datetime.now(timezone.utc).isoformat()
        
        return step.result
    
    def execute_plan(
        self,
        plan: AgentPlan = None,
        stop_on_error: bool = False,
        callback: Callable[[AgentStep], None] = None
    ) -> Dict[str, Any]:
        """
        Exécute un plan complet.
        
        Args:
            plan: Le plan à exécuter (ou self.current_plan)
            stop_on_error: Si True, arrête au premier échec
            callback: Fonction appelée après chaque étape (pour UI)
        
        Returns:
            Dictionnaire avec les résultats d'exécution
        """
        
        plan = plan or self.current_plan
        if not plan:
            raise ValueError("Aucun plan à exécuter")
        
        plan.status = "running"
        context = plan.context
        
        results = {
            "plan_id": plan.plan_id,
            "goal": plan.goal,
            "steps_executed": [],
            "steps_failed": [],
            "steps_skipped": [],
            "final_status": "completed",
            "context": context
        }
        
        for step in plan.steps:
            try:
                step_result = self.execute_step(step, context)
                
                results["steps_executed"].append({
                    "step_id": step.step_id,
                    "name": step.name,
                    "tool": step.tool if step.tool else "None (raisonnement)",
                    "status": "completed",
                    "result": step_result
                })
                
            except Exception as e:
                results["steps_failed"].append({
                    "step_id": step.step_id,
                    "name": step.name,
                    "tool": step.tool,
                    "status": "failed",
                    "error": str(e)
                })
                
                if stop_on_error:
                    results["final_status"] = "failed"
                    plan.status = "failed"
                    break
            
            # Appeler le callback si fourni
            if callback:
                callback(step)
        
        # Finaliser
        if not results["steps_failed"]:
            results["final_status"] = "completed"
            plan.status = "completed"
        elif not stop_on_error:
            results["final_status"] = "partial"
            plan.status = "partial"
        
        # Logger le résultat
        self._log_execution(plan, results)
        
        return results
    
    def _log_execution(self, plan: AgentPlan, results: Dict[str, Any]):
        """Enregistre l'exécution dans le fichier de log."""
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            
            log_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "plan": plan.to_dict(),
                "results": results
            }
            
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
                
        except Exception as e:
            print(f"Erreur logging: {e}")


# ============================================================================
# FONCTION HELPER POUR EXÉCUTION SIMPLE
# ============================================================================

def run_agent_campaign(
    goal: str,
    callback: Callable[[AgentStep], None] = None,
    gemini_api_key: str = None
) -> Dict[str, Any]:
    """
    Fonction helper pour exécuter une campagne via l'agent.
    
    Args:
        goal: L'objectif en langage naturel
        callback: Fonction optionnelle appelée après chaque étape
        gemini_api_key: Clé API Gemini (sinon utilise GEMINI_API_KEY env var)
    
    Returns:
        Résultats de l'exécution
    
    Exemple:
        results = run_agent_campaign(
            "Créer une campagne de phishing sur les fausses factures pour Finance",
            gemini_api_key="votre-clé-api"
        )
    """
    agent = PhishingAgent(gemini_api_key=gemini_api_key)
    plan = agent.plan(goal)
    return agent.execute_plan(plan, callback=callback)


def run_agent_autopilot(
    goal: str,
    contacts: List[Dict[str, str]],
    smtp_config: Dict[str, Any],
    dry_run: bool = True,
    enable_tracking: bool = True,
    callback: Callable[[AgentStep], None] = None,
    gemini_api_key: str = None
) -> Dict[str, Any]:
    """
    Mode Autopilote : l'agent génère l'email ET l'envoie automatiquement.

    Args:
        goal: Objectif en langage naturel
        contacts: Liste de dicts avec clés 'nom', 'prenom', 'email'
        smtp_config: Dict avec host, port, user, password
        dry_run: Si True, simule l'envoi sans envoyer réellement
        enable_tracking: Si True, injecte le tracking (pixel, liens, signalement)
        callback: Fonction appelée après chaque étape (pour UI)
        gemini_api_key: Clé API Gemini

    Returns:
        Dict avec les résultats (agent + envoi)
    """
    import re as _re

    # Étape 1 — Exécuter l'agent pour générer l'email
    agent_results = run_agent_campaign(
        goal=goal,
        callback=callback,
        gemini_api_key=gemini_api_key
    )

    # Extraire l'email généré
    generated_email = None
    for step_result in agent_results.get("steps_executed", []):
        if step_result.get("tool") == "llm_generation":
            generated_email = step_result.get("result", {}).get("generated_text", "")
            break

    if not generated_email:
        agent_results["autopilot_send"] = {
            "status": "skipped",
            "reason": "Aucun email généré par l'agent"
        }
        return agent_results

    # Parser sujet / corps avec les tags personnalisés (fallback sur anciens tags)
    subject_match = (
        _re.search(r'<email_subject>(.*?)</email_subject>', generated_email, _re.DOTALL)
        or _re.search(r'<subject>(.*?)</subject>', generated_email, _re.DOTALL)
    )
    body_match = (
        _re.search(r'<email_body>(.*?)</email_body>', generated_email, _re.DOTALL)
        or _re.search(r'<body[^>]*>(.*?)</body>', generated_email, _re.DOTALL)
    )

    email_subject = subject_match.group(1).strip() if subject_match else "Email de formation anti-phishing"
    email_body = body_match.group(1).strip() if body_match else generated_email
    # Nettoyer les balises HTML wrapper résiduelles
    email_body = _re.sub(r'^\s*<html[^>]*>\s*', '', email_body, flags=_re.IGNORECASE)
    email_body = _re.sub(r'\s*</html>\s*$', '', email_body, flags=_re.IGNORECASE)
    email_body = _re.sub(r'^\s*<head>.*?</head>\s*', '', email_body, flags=_re.IGNORECASE | _re.DOTALL)
    email_body = _re.sub(r'^\s*<body[^>]*>\s*', '', email_body, flags=_re.IGNORECASE)
    email_body = _re.sub(r'\s*</body>\s*$', '', email_body, flags=_re.IGNORECASE)

    # Stocker pour référence
    agent_results["generated_subject"] = email_subject
    agent_results["generated_body"] = email_body

    # Étape 2 — Envoyer automatiquement
    try:
        from email_sender import PhishingEmailSender, EmailConfig

        config = EmailConfig(
            provider=smtp_config.get("provider", "smtp"),
            smtp_host=smtp_config.get("host", "smtp.gmail.com"),
            smtp_port=smtp_config.get("port", 587),
            smtp_user=smtp_config["user"],
            smtp_password=smtp_config["password"],
            from_email=smtp_config["user"],
            from_name="Équipe Sécurité IT (Formation)"
        )

        sender = PhishingEmailSender(config=config, dry_run=dry_run)

        campaign_id = f"auto_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        send_results = sender.send_personalized_campaign(
            contacts=contacts,
            subject=email_subject,
            html_body=email_body,
            campaign_id=campaign_id,
            enable_tracking=enable_tracking
        )

        agent_results["autopilot_send"] = {
            "status": "completed",
            "campaign_id": campaign_id,
            "dry_run": dry_run,
            "success_count": len(send_results["success"]),
            "failed_count": len(send_results["failed"]),
            "details": send_results
        }
    except Exception as exc:
        agent_results["autopilot_send"] = {
            "status": "failed",
            "error": str(exc)
        }

    return agent_results


# ============================================================================
# EXEMPLE D'UTILISATION
# ============================================================================

if __name__ == "__main__":
    # Exemple d'exécution
    def progress_callback(step: AgentStep):
        status = "✅" if step.status == StepStatus.COMPLETED else "❌"
        tool_info = step.tool if step.tool else "raisonnement"
        print(f"  {status} Étape {step.step_id}: {step.name} (tool: {tool_info})")
    
    print("🤖 Démarrage de l'agent...")
    print("=" * 50)
    
    results = run_agent_campaign(
        goal="Créer une campagne de phishing sur les fausses factures pour le département Finance",
        callback=progress_callback
    )
    
    print("=" * 50)
    print(f"\n📊 Résultat: {results['final_status']}")
    print(f"   Étapes exécutées: {len(results['steps_executed'])}")
    print(f"   Étapes échouées: {len(results['steps_failed'])}")
    
    # Afficher les étapes de raisonnement
    reasoning_steps = [s for s in results['steps_executed'] 
                       if "raisonnement" in str(s.get('tool', ''))]
    print(f"   Étapes de raisonnement (tool=None): {len(reasoning_steps)}")
