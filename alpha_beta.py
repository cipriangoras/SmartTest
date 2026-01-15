import random
import math
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple

INF = float('inf')

@dataclass
class GameNode:
    id: str
    is_max: bool
    children: List['GameNode'] = field(default_factory=list)
    value: Optional[int] = None  

@dataclass
class AlphaBetaInstance:
    instance_id: str
    tree_root: GameNode
    depth: int
    branching_factor: int


def generate_instance(seed: Optional[int] = None) -> Dict:
    if seed is not None:
        random.seed(seed)
    
    depth = random.randint(2, 3)
    branching = random.randint(2, 3) 
    
    # Construim arborele recursiv
    # Rădăcina este de obicei MAX (standard în probleme) 
    root = _build_tree_recursive("Root", depth, True, branching)
    
    inst = AlphaBetaInstance(
        instance_id=f"AB-{depth}d-{random.randint(1000,9999)}",
        tree_root=root,
        depth=depth,
        branching_factor=branching
    )

    qtext = build_question_text(inst)
    
    return {"question_text": qtext, "instance": inst}

def _build_tree_recursive(name: str, current_depth: int, is_max: bool, branching: int) -> GameNode:
    node = GameNode(id=name, is_max=is_max)
    
    if current_depth == 0:
        node.value = random.randint(1, 20)
        return node
    
    num_children = random.randint(2, branching)
    
    for i in range(num_children):
        child_name = f"{name}-{i+1}"
        child_node = _build_tree_recursive(child_name, current_depth - 1, not is_max, branching)
        node.children.append(child_node)
        
    return node

def build_question_text(inst: AlphaBetaInstance) -> str:
    lines = []
    lines.append(f"Arbore de joc (Adâncime {inst.depth}). Rădăcina este MAX.")
    lines.append("Structura (Nivel | Tip Nod | ID | Valoare):")
    
    def traverse(node: GameNode, level: int):
        indent = "    " * level
        type_str = "MAX" if node.is_max else "MIN"
        val_str = f"Valoare: {node.value}" if node.value is not None else ""
        
        icon = "▲" if node.is_max else "▼"
        lines.append(f"{indent}{icon} [{type_str}] {node.id} {val_str}")
        
        for child in node.children:
            traverse(child, level + 1)

    traverse(inst.tree_root, 0)
    
    return "\n".join(lines) + (
        "\n\nÎntrebare: Aplicând algoritmul Minimax cu Alpha-Beta Pruning (stânga->dreapta):\n"
        "1. Care este valoarea finală la rădăcină?\n"
        "2. Câte noduri FRUNZĂ au fost vizitate (evaluate)?\n"
        "Răspuns format: 'valoare, frunze' (ex: 5, 7)"
    )

def solve_alpha_beta_logic(inst: AlphaBetaInstance) -> Dict[str, int]:
    stats = {"leaves_visited": 0}
    
    root_val = _alphabeta(inst.tree_root, -INF, INF, stats)
    
    return {"root_value": root_val, "leaves_visited": stats["leaves_visited"]}

def _alphabeta(node: GameNode, alpha: float, beta: float, stats: Dict) -> int:
    if not node.children:
        stats["leaves_visited"] += 1
        return node.value

    if node.is_max:
        value = -INF
        for child in node.children:
            value = max(value, _alphabeta(child, alpha, beta, stats))
            alpha = max(alpha, value)
            if value >= beta:
                break
        return value
    else:
        value = INF
        for child in node.children:
            value = min(value, _alphabeta(child, alpha, beta, stats))
            beta = min(beta, value)
            if value <= alpha:
                break
        return value

def solve_for_instance(inst: AlphaBetaInstance) -> Dict:
    res = solve_alpha_beta_logic(inst)
    return {"answer": f"Valoare Rădăcină: {res['root_value']}, Frunze Vizitate: {res['leaves_visited']}"}

def verify_alpha_beta(user_input: str, inst: AlphaBetaInstance) -> Dict:
    gold = solve_alpha_beta_logic(inst)
    
    normalized = user_input.replace(",", " ").replace("=", " ")
    parts = [s for s in normalized.split() if s.lstrip("-").isdigit()]
    
    feedback = []
    score = 0.0
    is_valid = False

    if len(parts) < 2:
        return {
            "is_valid": False, 
            "score": 0.0, 
            "feedback": ["Format invalid. Te rog introdu două numere: valoarea și numărul de frunze."]
        }
    
    try:
        u_val = int(parts[0])
        u_leaves = int(parts[1])
        
        val_ok = (u_val == gold["root_value"])
        leaves_ok = (u_leaves == gold["leaves_visited"])
        
        if val_ok and leaves_ok:
            score = 1.0
            is_valid = True
            feedback.append("Corect! Atât valoarea cât și tăierile au fost calculate perfect.")
        else:
            if val_ok:
                score += 0.5
                feedback.append("Valoarea rădăcinii este corectă.")
            else:
                feedback.append(f"Valoarea rădăcinii este greșită (Tu: {u_val}, Corect: {gold['root_value']}).")
                
            if leaves_ok:
                score += 0.5
                feedback.append("Numărul de frunze vizitate este corect.")
            else:
                feedback.append(f"Numărul de frunze vizitate este greșit (Tu: {u_leaves}, Corect: {gold['leaves_visited']}). Verifică ordinea și condițiile de pruning (alpha >= beta).")
                
    except ValueError:
        feedback.append("Eroare la parsarea numerelor.")

    return {
        "is_valid": is_valid,
        "score": score,
        "feedback": feedback
    }