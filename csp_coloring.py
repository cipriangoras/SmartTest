# csp_coloring.py
import random
import copy
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple

# Culori disponibile pentru probleme (Domeniul)
COLORS = ['R', 'G', 'B']  # Roșu, Verde, Albastru

@dataclass
class CSPInstance:
    instance_id: str
    n_nodes: int
    edges: List[Tuple[int, int]]  # Lista de adiacență ca perechi (u, v)
    domains: Dict[int, List[str]] # Domeniul curent pentru fiecare variabilă
    partial_assignment: Dict[int, str] # Ce a fost deja asignat (ex: {0: 'R'})
    
    @property
    def adjacency(self) -> Dict[int, List[int]]:
        """Construiește dicționarul de adiacență din lista de muchii."""
        adj = {i: [] for i in range(self.n_nodes)}
        for u, v in self.edges:
            adj[u].append(v)
            adj[v].append(u)
        return adj

# -------------------------
# 1) GENERARE ÎNTREBARE
# -------------------------

def generate_instance(seed: Optional[int] = None) -> Dict:
    """
    Generează o problemă de colorare a hărții (CSP).
    Creează un graf, asigură că este valid (3-colorabil) și oferă o asignare parțială.
    """
    if seed is not None:
        random.seed(seed)
    
    # Parametri: graf mic pentru a putea fi rezolvat manual (4-6 noduri)
    n = random.randint(4, 6)
    nodes = list(range(n))
    
    # Generăm un graf aleator care să fie sigur 3-colorabil
    # (Metoda simplă: asignăm culori random, apoi tragem muchii doar între culori diferite)
    temp_colors = {i: random.choice(COLORS) for i in nodes}
    possible_edges = []
    for i in range(n):
        for j in range(i + 1, n):
            if temp_colors[i] != temp_colors[j]:
                possible_edges.append((i, j))
    
    # Selectăm un subset de muchii pentru a nu fi graful prea dens, dar nici deconectat
    random.shuffle(possible_edges)
    num_edges = random.randint(n, len(possible_edges))
    final_edges = possible_edges[:num_edges]
    final_edges.sort()

    # Creăm o asignare parțială (1 sau 2 noduri deja fixate)
    # Asta forțează utilizatorul să continue un drum specific în arborele de căutare
    num_fixed = random.randint(1, 2)
    fixed_nodes = random.sample(nodes, num_fixed)
    partial_assignment = {node: temp_colors[node] for node in fixed_nodes}
    
    # Domeniile inițiale: toate culorile, mai puțin restricțiile evidente din start
    # (Simulăm starea inițială înainte de Forward Checking-ul utilizatorului)
    domains = {i: list(COLORS) for i in nodes}

    inst = CSPInstance(
        instance_id=f"CSP-{n}n-{random.randint(1000,9999)}",
        n_nodes=n,
        edges=final_edges,
        domains=domains,
        partial_assignment=partial_assignment
    )

    qtext = build_question_text(inst)
    # Serializăm obiectul pentru a fi salvat/trimis
    return {"question_text": qtext, "instance": inst}

def build_question_text(inst: CSPInstance) -> str:
    # Formatăm textul frumos pentru CLI
    adj_str = []
    adj = inst.adjacency
    for i in range(inst.n_nodes):
        neighbors = sorted(adj[i])
        adj_str.append(f"  Nod {i}: vecini {neighbors}")
    
    assign_str = ", ".join([f"{k}={v}" for k, v in inst.partial_assignment.items()])
    
    return (
        f"CSP - Colorarea Hărții: {inst.n_nodes} noduri, 3 culori {COLORS}.\n"
        f"Graful (Listă de adiacență):\n" + "\n".join(adj_str) + "\n\n"
        f"Asignare PARȚIALĂ dată: {{{assign_str}}}\n"
        "Cerință: Aplică algoritmul Backtracking cu Forward Checking.\n"
        "Scrie asignarea FINALĂ completă pentru toate nodurile (ex: 0=R, 1=G, ...).\n"
        "Trebuie să fie o soluție validă care include asignarea parțială dată."
    )

# -------------------------
# 2) SOLVER (Backtracking + Forward Checking)
# -------------------------

def solve_csp_logic(inst: CSPInstance) -> Optional[Dict[int, str]]:
    """
    Rezolvă CSP pornind de la asignarea parțială.
    Implementează Backtracking cu Forward Checking.
    """
    # 1. Inițializare domenii pe baza asignării parțiale (Forward Checking inițial)
    current_domains = copy.deepcopy(inst.domains)
    assignment = copy.deepcopy(inst.partial_assignment)
    adj = inst.adjacency

    # Propagăm constrângerile din asignarea parțială
    for node, color in assignment.items():
        # Fixăm domeniul nodului asignat la o singură valoare
        current_domains[node] = [color]
        # Eliminăm culoarea din vecini
        valid = forward_check(node, color, current_domains, adj)
        if not valid:
            return None # Asignarea parțială dată e imposibilă (nu ar trebui să se întâmple la generare corectă)

    # 2. Start recursivitate
    return backtrack(assignment, current_domains, adj, inst.n_nodes)

def forward_check(assigned_node: int, assigned_color: str, domains: Dict[int, List[str]], adj: Dict[int, List[int]]) -> bool:
    """
    Elimină 'assigned_color' din domeniile vecinilor lui 'assigned_node'.
    Returnează False dacă un domeniu devine gol.
    """
    for neighbor in adj[assigned_node]:
        if assigned_color in domains[neighbor]:
            domains[neighbor].remove(assigned_color)
            if not domains[neighbor]: # Domeniu gol -> Fail
                return False
    return True

def backtrack(assignment: Dict[int, str], domains: Dict[int, List[str]], adj: Dict[int, List[int]], n_nodes: int) -> Optional[Dict[int, str]]:
    # 1. Condiția de oprire: am asignat toate variabilele?
    if len(assignment) == n_nodes:
        return assignment
    
    # 2. Select variable (MRV sau simplu - aici folosim simplu: primul neasignat)
    # (Pentru examen e mai ușor de urmărit ordinea numerică 0, 1, 2...)
    unassigned = [i for i in range(n_nodes) if i not in assignment]
    var = unassigned[0] 

    # 3. Încearcă valori din domeniu
    # Copiem domeniul curent ca să iterăm, dar modificările se fac pe copii în recursivitate
    for color in domains[var]:
        # Verificare consistență locală (deși FC ar trebui să fi curățat deja, e good practice)
        is_consistent = True
        for neighbor in adj[var]:
            if neighbor in assignment and assignment[neighbor] == color:
                is_consistent = False
                break
        
        if is_consistent:
            # Adăugăm la asignare
            new_assignment = assignment.copy()
            new_assignment[var] = color
            
            # Forward Checking: facem o copie a domeniilor pentru pasul următor
            new_domains = copy.deepcopy(domains)
            new_domains[var] = [color] # Nodul curent e fixat
            
            if forward_check(var, color, new_domains, adj):
                # Apel recursiv
                result = backtrack(new_assignment, new_domains, adj, n_nodes)
                if result is not None:
                    return result
            
            # Dacă ajungem aici, ramura a eșuat (backtracking implicit prin renunțarea la new_assignment)

    return None

def solve_for_instance(inst: CSPInstance) -> Dict:
    # Wrapper pentru interfața comună
    solution = solve_csp_logic(inst)
    if solution:
        # Formatăm răspunsul ca string frumos
        sol_list = [f"{k}={v}" for k, v in sorted(solution.items())]
        return {"answer": ", ".join(sol_list)}
    return {"answer": "Nu există soluție (imposibil)."}

# -------------------------
# 3) VERIFICARE RĂSPUNS UTILIZATOR
# -------------------------

def parse_csp_answer(text: str) -> Dict[int, str]:
    """
    Parsare flexibilă:
    Acceptă: "0=R, 1=G" sau "0 R, 1 G" sau linii separate.
    """
    text = text.replace(",", " ").replace("=", " ").upper()
    parts = text.split()
    result = {}
    
    i = 0
    while i < len(parts) - 1:
        try:
            node_idx = int(parts[i])
            color = parts[i+1]
            if color not in COLORS:
                # Poate utilizatorul a scris invers R 0 (putin probabil, dar ignoram)
                pass
            else:
                result[node_idx] = color
            i += 2
        except ValueError:
            i += 1
    return result

def verify_csp(user_ans_dict: Dict[int, str], inst: CSPInstance) -> Dict:
    feedback = []
    is_valid = True
    score = 1.0

    # 1. Verificăm dacă toate nodurile sunt asignate
    if len(user_ans_dict) != inst.n_nodes:
        feedback.append(f"Ai asignat doar {len(user_ans_dict)} din {inst.n_nodes} noduri.")
        is_valid = False
        score = 0.5
    
    # 2. Verificăm respectarea asignării parțiale
    for node, color in inst.partial_assignment.items():
        if node not in user_ans_dict:
            feedback.append(f"Lipsește nodul fixat {node} (trebuia să fie {color}).")
            is_valid = False
            score = 0.0
        elif user_ans_dict[node] != color:
            feedback.append(f"Ai schimbat asignarea parțială: Nodul {node} trebuia să fie {color}, nu {user_ans_dict[node]}.")
            is_valid = False
            score = 0.0

    # 3. Verificăm constrângerile grafului (vecini diferiți)
    adj = inst.adjacency
    for u, color_u in user_ans_dict.items():
        if u >= inst.n_nodes: continue # nod invalid
        for v in adj[u]:
            if v in user_ans_dict:
                if user_ans_dict[v] == color_u:
                    feedback.append(f"Conflict: Nodurile vecine {u} și {v} au ambele culoarea {color_u}.")
                    is_valid = False
                    score = 0.0

    if is_valid:
        feedback.append("Soluție corectă! Toate constrângerile sunt respectate.")

    return {
        "is_valid": is_valid,
        "score": score,
        "feedback": feedback
    }