# main.py
import sys
import json
from typing import Dict

# Importăm modulele de logică specifice
import hanoi
import csp_coloring
import nash_games  # <--- MODULE NOU ADĂUGAT
import alpha_beta  # <--- IMPORT NOU

def get_multiline_input(prompt: str) -> str:
    print(prompt)
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            break
        lines.append(line)
    return "\n".join(lines)

def show_feedback(result: Dict, inst, solver_func):
    print("\n=== Rezultat Evaluare ===")
    print(f"Valid: {result['is_valid']}")
    print(f"Scor: {result['score'] * 100:.1f}%")
    if result['feedback']:
        print("Feedback:")
        for line in result['feedback']:
            print(f" - {line}")
    
    opt = input("\nVrei să vezi soluția corectă generată de agent? (y/n): ").lower().strip()
    if opt == 'y':
        gold = solver_func(inst)
        print(f"\nSoluție de referință: {gold['answer']}")

def handle_hanoi():
    print("\n--- Generare Problemă Căutare (Turnurile Hanoi) ---")
    data = hanoi.generate_instance()
    print("\n" + data["question_text"])
    
    inst = hanoi.HanoiInstance(**data["instance"])
    
    if inst.item_type == "min_moves":
        raw = input("\nRăspunsul tău (număr întreg): ").strip()
        try:
            val = int(raw)
            result = hanoi.verify_min_moves(val, inst.n_discs, inst.m_pegs)
        except ValueError:
            print("Trebuie un număr întreg.")
            return
    else:
        raw = get_multiline_input("\nIntrodu secvența de mutări (ex: A C). Linie goală pentru stop:")
        moves = []
        for line in raw.splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                moves.append((parts[0].upper(), parts[1].upper()))
        
        if inst.item_type == "first_k_moves":
            if len(moves) > inst.k: moves = moves[:inst.k]
            result = hanoi.verify_moves_sequence(moves, inst.n_discs, inst.m_pegs, inst.pegs, inst.src, inst.dst, require_full=False)
        else:
            result = hanoi.verify_moves_sequence(moves, inst.n_discs, inst.m_pegs, inst.pegs, inst.src, inst.dst, require_full=True)

    show_feedback(result, inst, hanoi.solve_for_instance)

def handle_csp():
    print("\n--- Generare Problemă CSP (Colorarea Hărții) ---")
    data = csp_coloring.generate_instance()
    inst = data["instance"]
    print("\n" + data["question_text"])

    raw = get_multiline_input("\nRăspunsul tău (ex: 0=R, 1=G...). Linie goală pentru stop:")
    user_ans = csp_coloring.parse_csp_answer(raw)
    
    result = csp_coloring.verify_csp(user_ans, inst)
    show_feedback(result, inst, csp_coloring.solve_for_instance)

# --- Funcție nouă pentru Game Theory ---
def handle_nash():
    print("\n--- Generare Problemă Teoria Jocurilor (Nash Equilibrium) ---")
    data = nash_games.generate_instance()
    # Reconstrucție nu e strict necesară dacă folosim obiectul returnat direct in memorie,
    # dar pentru consistență cu pattern-ul:
    inst = data["instance"] 
    print("\n" + data["question_text"])

    raw = input("\nRăspunsul tău (ex: '0 0' pt R1,C1 sau 'NONE'): ").strip()
    
    result = nash_games.verify_nash(raw, inst)
    show_feedback(result, inst, nash_games.solve_for_instance)

def handle_alpha_beta():
    print("\n--- Generare Problemă Alpha-Beta Pruning ---")
    data = alpha_beta.generate_instance()
    inst = data["instance"]
    
    print("\n" + data["question_text"])
    
    raw = input("\nRăspunsul tău (ex: '8, 5' -> valoare 8, 5 frunze vizitate): ").strip()
    result = alpha_beta.verify_alpha_beta(raw, inst)
    show_feedback(result, inst, alpha_beta.solve_for_instance)

def main():
    print("=== Proiect SmarTest - Livrabil 3 ===")
    print("Tipuri de probleme disponibile:")
    print("1. Probleme de Căutare (Generalized Hanoi)")
    print("2. Probleme de Satisfacere a Constrângerilor (CSP - Graph Coloring)")
    print("3. Teoria Jocurilor (Echilibru Nash)")
    print("4. Teoria Jocurilor (Alpha-Beta Pruning)") # <--- OPȚIUNE NOUĂ
    
    choice = input("\nAlege tipul problemei (1-4): ").strip()
    
    if choice == "1":
        handle_hanoi()
    elif choice == "2":
        handle_csp()
    elif choice == "3":
        handle_nash()
    elif choice == "4":
        handle_alpha_beta()
    else:
        print("Opțiune invalidă.")

if __name__ == "__main__":
    main()