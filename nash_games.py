import random
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional

Payoff = Tuple[int, int]
Matrix = List[List[Payoff]]

@dataclass
class NashInstance:
    instance_id: str
    rows: int
    cols: int
    matrix: Matrix
    row_labels: List[str]
    col_labels: List[str]

def generate_instance(seed: Optional[int] = None) -> Dict:
    """
    Generează o instanță de joc în formă normală (matrice).
    Joc de sumă non-zero (general), similar cu Dilema Prizonierului sau Bătălia Sexelor.
    """
    if seed is not None:
        random.seed(seed)
    
    rows = random.choice([2, 2, 3])
    cols = rows
    
    r_labels = [f"R{i+1}" for i in range(rows)]
    c_labels = [f"C{j+1}" for j in range(cols)]
    
    matrix = []
    for _ in range(rows):
        row_data = []
        for _ in range(cols):
            p_a = random.randint(-5, 10)
            p_b = random.randint(-5, 10)
            row_data.append((p_a, p_b))
        matrix.append(row_data)

    inst = NashInstance(
        instance_id=f"NASH-{rows}x{cols}-{random.randint(1000,9999)}",
        rows=rows,
        cols=cols,
        matrix=matrix,
        row_labels=r_labels,
        col_labels=c_labels
    )

    qtext = build_question_text(inst)
    return {"question_text": qtext, "instance": inst}

def build_question_text(inst: NashInstance) -> str:
    header = "      " + "   ".join([f"{lbl:^7}" for lbl in inst.col_labels])
    lines = [header]
    lines.append("    " + "-" * (len(header)-4))
    
    for i, row in enumerate(inst.matrix):
        cells = [f"({p[0]},{p[1]})" for p in row]
        row_str = f"{inst.row_labels[i]:<4} | " + "   ".join([f"{c:^7}" for c in cells])
        lines.append(row_str)

    matrix_str = "\n".join(lines)
    
    return (
        f"Joc în Formă Normală (Matriceală) [{inst.rows}x{inst.cols}]:\n"
        f"Jucătorul 1 (Linii) vs Jucătorul 2 (Coloane).\n"
        f"Valorile sunt (Payoff J1, Payoff J2).\n\n"
        f"{matrix_str}\n\n"
        "Întrebare: Există vreun Echilibru Nash Pur? Care este acesta?\n"
        "Format răspuns: scrie perechile de indici (linie, coloană) pornind de la 0.\n"
        "Exemplu: '0 1' pentru (R1, C2). Dacă sunt mai multe, scrie-le pe linii noi.\n"
        "Dacă nu există, scrie 'NONE'."
    )

def solve_nash_pure(inst: NashInstance) -> List[Tuple[int, int]]:
    """
    Găsește toate echilibrele Nash pure.
    
    Pentru fiecare celulă (r, c), verificăm:
    1. Poate J1 să obțină un payoff mai bun schimbând rândul? (când J2 rămâne pe c)
    2. Poate J2 să obțină un payoff mai bun schimbând coloana? (când J1 rămâne pe r)
    3. Dacă AMBII nu au cum să îmbunătățească → Echilibru Nash!
    """
    equilibria = []
    
    for r in range(inst.rows):
        for c in range(inst.cols):
            payoff_j1_actual = inst.matrix[r][c][0]
            payoff_j2_actual = inst.matrix[r][c][1]
            
            j1_nu_vrea_sa_devieze = True
            for alt_r in range(inst.rows):
                if inst.matrix[alt_r][c][0] > payoff_j1_actual:
                    j1_nu_vrea_sa_devieze = False
                    break
            
            j2_nu_vrea_sa_devieze = True
            for alt_c in range(inst.cols):
                if inst.matrix[r][alt_c][1] > payoff_j2_actual:
                    j2_nu_vrea_sa_devieze = False
                    break
            
            if j1_nu_vrea_sa_devieze and j2_nu_vrea_sa_devieze:
                equilibria.append((r, c))
                
    return sorted(equilibria)

def solve_for_instance(inst: NashInstance) -> Dict:
    solutions = solve_nash_pure(inst)
    if not solutions:
        return {"answer": "Nu există echilibru Nash pur (NONE)."}
    
    sol_text = ", ".join([f"(R{r+1}, C{c+1})" for r, c in solutions])
    return {"answer": f"Echilibre identificate: {sol_text}"}

def parse_user_input(text: str) -> List[Tuple[int, int]]:
    """
    Transformă inputul utilizatorului în listă de tupluri (row, col).
    Acceptă: "0 1", "(0,1)", "0, 1" sau textul "NONE".
    """
    text = text.strip().upper()
    if "NONE" in text or "NU" in text:
        return []
    
    found = []
    normalized = "".join([c if c.isdigit() else " " for c in text])
    numbers = [int(x) for x in normalized.split()]
    
    for i in range(0, len(numbers) - 1, 2):
        found.append((numbers[i], numbers[i+1]))
        
    return sorted(list(set(found)))

def verify_nash(user_text: str, inst: NashInstance) -> Dict:
    correct_solutions = solve_nash_pure(inst)
    user_solutions = parse_user_input(user_text)
    
    feedback = []
    score = 0.0
    
    if not correct_solutions:
        if not user_solutions and ("NONE" in user_text.upper() or "NU" in user_text.upper()):
            return {"is_valid": True, "score": 1.0, "feedback": ["Corect! Jocul nu are echilibru Nash pur."]}
        else:
            return {"is_valid": False, "score": 0.0, "feedback": ["Greșit. Jocul nu are echilibru, trebuia să răspunzi NONE."]}

    if not user_solutions and correct_solutions:
        return {"is_valid": False, "score": 0.0, "feedback": ["Nu ai introdus nicio coordonată, dar există soluții."]}

    correct_set = set(correct_solutions)
    user_set = set(user_solutions)
    
    found_correctly = user_set.intersection(correct_set)
    found_wrongly = user_set.difference(correct_set)
    missed = correct_set.difference(user_set)
    
    if len(missed) == 0 and len(found_wrongly) == 0:
        return {"is_valid": True, "score": 1.0, "feedback": ["Excelent! Ai identificat toate echilibrele corect."]}
    
    total_items = len(correct_set)
    score = len(found_correctly) / total_items
    
    if found_wrongly:
        score -= 0.2 * len(found_wrongly)
        for r, c in found_wrongly:
            feedback.append(f"Celulele ({r},{c}) NU sunt echilibre Nash.")
            
    score = max(0.0, score)
    
    if missed:
        feedback.append(f"Ai ratat {len(missed)} echilibre.")
        
    return {"is_valid": False, "score": score, "feedback": feedback}