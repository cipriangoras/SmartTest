# hanoi.py
from dataclasses import dataclass
from typing import List, Tuple, Dict, Literal, Optional
import math
import random
import functools

Move = Tuple[str, str]  # ex: ('A','C')

ItemType = Literal["min_moves", "full_sequence", "first_k_moves"]

PEG_LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass
class HanoiInstance:
    instance_id: str
    n_discs: int
    m_pegs: int
    pegs: List[str]              # ex: ['A','B','C'] sau ['A','B','C','D']
    src: str                     # sursa
    dst: str                     # destinația
    item_type: ItemType
    k: Optional[int] = None      # doar pentru "first_k_moves"


# -------------------------
# 1) GENERARE ÎNTREBARE
# -------------------------

def generate_instance(seed: Optional[int] = None) -> Dict:
    """
    Creează o instanță aleatoare + textul întrebării.
    Politică: 70% instanțe pe 3 tije, 30% pe 4 tije.
    Tip item: aleator dintre min_moves / full_sequence / first_k_moves.
    """
    rnd = random.Random(seed)
    m = 3 if rnd.random() < 0.7 else 4
    n = rnd.randint(3, 8 if m == 3 else 7)
    pegs = list(PEG_LABELS[:m])
    src, dst = pegs[0], pegs[1] if m == 3 else pegs[-1]

    item_type = rnd.choice(["min_moves", "full_sequence", "first_k_moves"])
    k = None
    if item_type == "first_k_moves":
        k = rnd.randint(5, 20)

    inst = HanoiInstance(
        instance_id=f"H-{m}p-{n}d-{rnd.randrange(10**6)}",
        n_discs=n, m_pegs=m, pegs=pegs, src=src, dst=dst,
        item_type=item_type, k=k
    )

    qtext = build_question_text(inst)
    return {"question_text": qtext, "instance": inst.__dict__}


def build_question_text(inst: HanoiInstance) -> str:
    header = f"Turnurile din Hanoi: {inst.n_discs} discuri, {inst.m_pegs} tije ({''.join(inst.pegs)}), sursă={inst.src}, destinație={inst.dst}."
    if inst.item_type == "min_moves":
        return header + " Întrebare: Care este numărul minim de mutări?"
    if inst.item_type == "full_sequence":
        return header + " Întrebare: Dă o secvență VALIDĂ de mutări care mută toate discurile de pe sursă pe destinație în număr minim de pași."
    return header + f" Întrebare: Dă PRIMELE {inst.k} mutări valide (ca perechi, ex. A C)."


# -------------------------
# 2) SOLVER
# -------------------------

def min_moves(n: int, m: int) -> int:
    """Mutări minime: 3 tije => 2^n - 1; 4 tije => Frame–Stewart (DP)."""
    if m == 3:
        return (1 << n) - 1
    # DP pentru m >= 4 (folosim doar m=4 aici)
    @functools.lru_cache(maxsize=None)
    def dp(x: int) -> int:
        if x == 0:
            return 0
        # Frame–Stewart: min_k 2*dp(k) + 2^(x-k) - 1
        best = math.inf
        for k in range(1, x):
            cand = 2 * dp(k) + ((1 << (x - k)) - 1)
            if cand < best:
                best = cand
        return best if best < math.inf else (1 << x) - 1  # fallback
    return dp(n)


def solve_sequence(n: int, m: int, src: str, dst: str, pegs: List[str]) -> List[Move]:
    """Generează secvența optimă de mutări."""
    if m == 3:
        aux = [p for p in pegs if p not in (src, dst)][0]
        out: List[Move] = []
        _hanoi3(n, src, aux, dst, out)
        return out
    else:
        others = [p for p in pegs if p not in (src, dst)]
        out: List[Move] = []
        _hanoi4_frame_stewart(n, src, dst, others, out)
        return out


def _hanoi3(n: int, src: str, aux: str, dst: str, out: List[Move]):
    if n == 0:
        return
    _hanoi3(n - 1, src, dst, aux, out)
    out.append((src, dst))
    _hanoi3(n - 1, aux, src, dst, out)


def _best_k_for_4(n: int) -> int:
    """k optim pentru Frame–Stewart la m=4 (heuristic+DP mic)."""
    # mică căutare pe k 1..n-1
    best = (None, math.inf)
    for k in range(1, n):
        cand = 2 * ((1 << k) - 1) + ((1 << (n - k)) - 1)  # upper bound rapid
        if cand < best[1]:
            best = (k, cand)
    return best[0] or 1


def _hanoi4_frame_stewart(n: int, src: str, dst: str, spare: List[str], out: List[Move]):
    """Implementare recursivă Frame–Stewart pentru 4 tije."""
    if n == 0:
        return
    if n == 1:
        out.append((src, dst))
        return
    k = _best_k_for_4(n)
    s1, s2 = spare  # două tije auxiliare
    # 1) mută k discuri pe s1 folosind toate cele 4 tije (recursiv)
    _hanoi4_frame_stewart(n=k, src=src, dst=s1, spare=[dst, s2], out=out)
    # 2) mută n-k discuri pe dst folosind schema pe 3 tije (src -> dst, s2 ca aux)
    _hanoi3(n - k, src, s2, dst, out)
    # 3) mută k discuri de pe s1 la dst folosind toate cele 4 tije
    _hanoi4_frame_stewart(n=k, src=s1, dst=dst, spare=[src, s2], out=out)


# -------------------------
# 3) VERIFICARE + SCOR
# -------------------------

def verify_min_moves(answer: int, n: int, m: int) -> Dict:
    correct_value = min_moves(n, m)
    correct = (answer == correct_value)
    return {
        "is_valid": correct,
        "score": 1.0 if correct else 0.0,
        "feedback": [] if correct else [f"Număr minim corect: {correct_value}."]
    }


def verify_moves_sequence(moves: List[Move], n: int, m: int, pegs: List[str], src: str, dst: str,
                          require_full: bool = True) -> Dict:
    def clamp01(x: float) -> float:
        return 0.0 if x < 0 else (1.0 if x > 1 else x)

    stacks: Dict[str, List[int]] = {p: [] for p in pegs}
    stacks[src] = list(range(n, 0, -1))
    done = 0
    feedback: List[str] = []
    illegal_at: Optional[int] = None

    for i, (a, b) in enumerate(moves, start=1):
        if a not in stacks or b not in stacks:
            illegal_at = i; feedback.append(f"Mutarea {i}: tijă invalidă: {a}->{b}"); break
        if not stacks[a]:
            illegal_at = i; feedback.append(f"Mutarea {i}: sursa {a} e goală."); break
        d = stacks[a][-1]
        if stacks[b] and stacks[b][-1] < d:
            illegal_at = i; feedback.append(f"Mutarea {i}: nu poți pune discul {d} peste {stacks[b][-1]} pe {b}."); break
        stacks[a].pop()
        stacks[b].append(d)
        done += 1

    min_needed = min_moves(n, m)

    if require_full:
        is_solved = (stacks[dst] == list(range(n, 0, -1)))
        is_minimal = (done == min_needed)
        if illegal_at is None and is_solved and is_minimal:
            score = 1.0
            ok = True
        elif illegal_at is None and is_solved and not is_minimal:
            feedback.append("Numărul de mutări nu este minim.")
            score = 0.9
            ok = False
        else:
            if illegal_at is None and not is_solved:
                feedback.append("Secvența nu duce toate discurile pe destinație.")
            # progres ca prefix corect, plafonat la 0.9
            progress = done / max(1, min_needed)
            score = min(0.9, progress)
            ok = False
        return {"is_valid": ok, "score": clamp01(score), "feedback": feedback}

    # first_k_moves: evaluăm doar prefixul dat, fără cerință de minimalitate
    ok = (illegal_at is None)
    progress = done / max(1, len(moves))  # ∈ [0,1]
    return {"is_valid": ok, "score": clamp01(progress), "feedback": feedback}


# -------------------------
# 4) PIPE „GENERATE → SOLVE”
# -------------------------

def solve_for_instance(inst: HanoiInstance) -> Dict:
    if inst.item_type == "min_moves":
        return {"answer": min_moves(inst.n_discs, inst.m_pegs)}
    elif inst.item_type == "full_sequence":
        seq = solve_sequence(inst.n_discs, inst.m_pegs, inst.src, inst.dst, inst.pegs)
        return {"answer": seq}
    else:  # first_k_moves
        full = solve_sequence(inst.n_discs, inst.m_pegs, inst.src, inst.dst, inst.pegs)
        return {"answer": full[:inst.k]}
