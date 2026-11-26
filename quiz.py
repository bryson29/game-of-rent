"""The question flow as a plain state machine (no Streamlit), so it can be tested.

Questions, in order:
  1. home county (or "home doesn't matter");
  2. distance, only if a home county was picked: "Do you want to live close to home?"  A lot = weight 6, a little = 3, no = not used;
  3. the kind of place (big city, mid-size city, small city or town, countryside, no preference);
  4. "How much does that matter?", only if a kind of place was picked: a lot = weight 6, a little = 3;
  5. trade-offs: either/or questions that rank the six data factors (finance salary, finance jobs, rent burden, job market,
     disaster risk, growth). The ranking uses merge insertion (Ford and Johnson, 1959), the method that needs the fewest
     comparisons: at most 10 questions for six factors. The first factor in the ranked list gets weight 6, then 5, ... 1,
     through fit_score.weights_from_order.

Distance and place size get their weight from their own questions, not from trade-offs.

The state is a plain dict. The trade-off answers are kept as a list of (winner, loser) pairs and the next question is
found by replaying the ranking method on the answers so far, so "Back" only has to restore the previous snapshot.
The order of the factors and the side of each card are random but fixed by the seed, so a run can be repeated.
"""
from __future__ import annotations

import copy
import functools
import json
import random
from pathlib import Path

import factors as F
import fit_score as fs

QUESTIONS_PATH = Path(__file__).resolve().parent / "assets" / "questions.json"
HOME, DISTANCE, PLACE, PLACE_WEIGHT, TRADE, DONE = "home", "distance", "place", "place_weight", "trade", "done"
A_LOT, A_LITTLE, NOT_USED = 6, 3, 0           # the weight of an answer to the distance and place-size questions
RANK_KEYS = list(F.DATA_KEYS)                 # the factors the trade-offs rank


def load_questions(path=None) -> dict:
    return json.loads((path or QUESTIONS_PATH).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ the ranking method (merge insertion)
class NeedAnswer(Exception):
    """Raised when the ranking needs the answer to one more either/or question: .pair = (factor, factor)."""

    def __init__(self, pair):
        super().__init__(pair)
        self.pair = pair


def _jacobsthal(k: int) -> int:
    return (2 ** (k + 1) + (-1) ** k) // 3          # 1, 3, 5, 11, 21, ...


def _merge_insertion(items: list, less) -> list:
    """Sort `items` from smallest to largest with the fewest comparisons (Ford and Johnson). `less(a, b)` may raise NeedAnswer."""
    n = len(items)
    if n <= 1:
        return list(items)
    pairs = []
    for i in range(0, n - 1, 2):
        a, b = items[i], items[i + 1]
        pairs.append((a, b) if less(a, b) else (b, a))           # (smaller, larger)
    straggler = items[-1] if n % 2 else None
    partner = {large: small for small, large in pairs}
    larges = _merge_insertion([large for _, large in pairs], less)
    chain = [partner[larges[0]]] + larges                          # the smaller partner of the smallest large is below everything
    m = len(larges)
    waiting = {i: partner[larges[i - 1]] for i in range(2, m + 1)}  # b_i waits to be inserted below its own large a_i
    count = m
    if straggler is not None:
        count += 1
        waiting[count] = straggler
    done_upto, k = 1, 2
    while done_upto < count:
        top = min(_jacobsthal(k), count)
        for i in range(top, done_upto, -1):
            x = waiting[i]
            hi = chain.index(larges[i - 1]) if i <= m else len(chain)
            lo = 0
            while lo < hi:
                mid = (lo + hi) // 2
                if less(x, chain[mid]):
                    hi = mid
                else:
                    lo = mid + 1
            chain.insert(lo, x)
        done_upto, k = top, k + 1
    return chain


def _answers_map(answers: list) -> dict:
    return {frozenset((w, l)): w for w, l in answers}


def rank_by_answers(items: list, answers: list) -> list:
    """The factors from most to least important, or raises NeedAnswer(pair) for the next question."""
    known = _answers_map(answers)

    def less(a, b):                                   # "a is less important than b"
        key = frozenset((a, b))
        if key not in known:
            raise NeedAnswer((a, b))
        return known[key] == b

    return list(reversed(_merge_insertion(list(items), less)))


@functools.lru_cache(maxsize=None)
def _worst_remaining(items: tuple, answers: tuple) -> int:
    """The most trade-off questions still to come, over every way the visitor could answer."""
    try:
        rank_by_answers(list(items), list(answers))
        return 0
    except NeedAnswer as need:
        a, b = need.pair
        return 1 + max(_worst_remaining(items, answers + ((a, b),)), _worst_remaining(items, answers + ((b, a),)))


def comparisons_worst(n: int) -> int:
    """The most questions merge insertion needs to rank n factors (n = 6 gives 10)."""
    keys = [f"f{i}" for i in range(n)]
    return _worst_remaining(tuple(keys), ())


def comparison_stats(n: int = 6) -> tuple:
    """(most, average, fewest) questions merge insertion asks over every one of the n! orders the visitor's preferences could have."""
    import itertools
    keys = [f"f{i}" for i in range(n)]
    counts = []
    for perm in itertools.permutations(range(n)):
        truth = dict(zip(keys, perm))                    # a higher number = more important
        answers = []
        while True:
            try:
                rank_by_answers(keys, answers)
                break
            except NeedAnswer as need:
                a, b = need.pair
                answers.append((a, b) if truth[a] > truth[b] else (b, a))
        counts.append(len(answers))
    return max(counts), sum(counts) / len(counts), min(counts)


def card_appearances(n_versions: int, n_runs: int = 720, seed0: int = 1) -> dict:
    """How often one factor's card is on screen in a quiz, when the visitor's preferences are each of the 720 possible orders:
    the most times any factor appeared, and the share of quizzes where some factor appeared more often than it has texts
    (so a text had to repeat). Used for the report and the checks."""
    import itertools
    most, repeats, runs = 0, 0, 0
    for perm in itertools.islice(itertools.permutations(range(len(RANK_KEYS))), n_runs):
        s = new_state(seed0 + runs)
        truth = dict(zip(s["items"], perm))
        s["stage"] = TRADE
        while s["stage"] == TRADE:
            p = current_pair(s)
            answer_trade(s, p["left"] if truth[p["left"]] > truth[p["right"]] else p["right"])
        times = {k: sum(1 for w, l in s["answers"] if k in (w, l)) for k in RANK_KEYS}
        most = max(most, max(times.values()))
        repeats += max(times.values()) > n_versions
        runs += 1
    return {"most_appearances": most, "share_with_repeat": repeats / runs, "runs": runs}


# ------------------------------------------------------------------ the state
def new_state(seed: int) -> dict:
    keys = list(RANK_KEYS)
    random.Random(f"order-{int(seed)}").shuffle(keys)
    return {"stage": HOME, "seed": int(seed), "home_geoid": None, "distance_weight": NOT_USED, "place_pref": None, "place_weight": NOT_USED,
            "items": keys, "answers": [], "order": [], "asked": 0}


def snapshot(state: dict) -> dict:
    return copy.deepcopy(state)


def factors_in_use(state: dict) -> list:
    """The six data factors, plus distance if it matters to the visitor, plus place size if they have a preference that matters."""
    keys = list(F.DATA_KEYS)
    if state["home_geoid"] and state["distance_weight"] > 0:
        keys.append(F.DISTANCE_KEY)
    if state["place_pref"] in (1, 2, 3, 4) and state["place_weight"] > 0:
        keys.append(F.PLACE_KEY)
    return keys


def answer_home(state: dict, geoid) -> dict:
    assert state["stage"] == HOME
    state["home_geoid"] = geoid or None
    state["distance_weight"] = NOT_USED
    state["asked"] += 1
    state["stage"] = DISTANCE if geoid else PLACE
    return state


def answer_distance(state: dict, weight: int) -> dict:
    """weight: 6 (it matters a lot), 3 (it would be nice) or 0 (no)."""
    assert state["stage"] == DISTANCE and weight in (A_LOT, A_LITTLE, NOT_USED)
    state["distance_weight"] = int(weight)
    state["asked"] += 1
    state["stage"] = PLACE
    return state


def answer_place(state: dict, pref: int) -> dict:
    """pref: 1 big city, 2 mid-size, 3 small city or town, 4 countryside, 0 no preference."""
    assert state["stage"] == PLACE and pref in (0, 1, 2, 3, 4)
    state["place_pref"] = int(pref)
    state["place_weight"] = NOT_USED
    state["asked"] += 1
    state["stage"] = PLACE_WEIGHT if pref else TRADE
    _advance(state)
    return state


def answer_place_weight(state: dict, weight: int) -> dict:
    """weight: 6 (a lot) or 3 (a little)."""
    assert state["stage"] == PLACE_WEIGHT and weight in (A_LOT, A_LITTLE)
    state["place_weight"] = int(weight)
    state["asked"] += 1
    state["stage"] = TRADE
    _advance(state)
    return state


def _advance(state: dict) -> None:
    """In the trade-off stage: finish if the ranking needs no more answers."""
    if state["stage"] != TRADE:
        return
    try:
        state["order"] = rank_by_answers(state["items"], state["answers"])
        state["stage"] = DONE
    except NeedAnswer:
        pass


def current_pair(state: dict) -> dict:
    """The either/or question now on screen: the two factors and which one is on the left. Also `n_before`, how many
    earlier questions showed each of the two factors (used to pick a different card text each time)."""
    assert state["stage"] == TRADE
    try:
        rank_by_answers(state["items"], state["answers"])
    except NeedAnswer as need:
        a, b = need.pair
    else:
        raise AssertionError("no question is waiting")
    flip = random.Random(f"side-{state['seed']}-{'|'.join(sorted([a, b]))}").random() < 0.5
    left, right = (b, a) if flip else (a, b)
    first, second = sorted([a, b], key=F.ALL_KEYS.index)
    shown = lambda k: sum(1 for w, l in state["answers"] if k in (w, l))
    return {"left": left, "right": right, "pair_key": f"{first}|{second}", "appearance": {a: shown(a), b: shown(b)}}


def answer_trade(state: dict, preferred: str) -> dict:
    """preferred: the factor key of the card the visitor chose (one of the two on screen). The preferred factor is the more important one."""
    pair = current_pair(state)
    assert preferred in (pair["left"], pair["right"])
    other = pair["right"] if preferred == pair["left"] else pair["left"]
    state["answers"].append((preferred, other))
    state["asked"] += 1
    _advance(state)
    return state


def done(state: dict) -> bool:
    return state["stage"] == DONE


def remaining_questions(state: dict) -> int:
    """The most questions still to come, counting the one on screen (the exact count depends on the answers)."""
    t_worst = _worst_remaining(tuple(state["items"]), tuple(map(tuple, state["answers"])))
    s = state["stage"]
    if s == HOME:
        return 1 + 1 + 1 + 1 + t_worst
    if s == DISTANCE:
        return 1 + 1 + 1 + t_worst
    if s == PLACE:
        return 1 + 1 + t_worst
    if s == PLACE_WEIGHT:
        return 1 + t_worst
    return t_worst


def progress(state: dict) -> tuple:
    """(number of the question now on screen, the most questions the quiz can have) for 'Question 4 of at most 13'."""
    n_now = state["asked"] + 1
    return n_now, state["asked"] + remaining_questions(state)


def weights_from_state(state: dict) -> dict:
    """Every factor key -> weight: rank weights (6, 5, ..., 1) for the six ranked factors, the weight of the distance and place-size
    answers (6, 3 or 0), and 0 for a factor not in use. Uses fit_score.weights_from_order, as the rest of the site does."""
    assert state["stage"] == DONE
    w = {k: 0 for k in F.ALL_KEYS}
    w.update(dict(fs.weights_from_order(state["order"])))
    if state["home_geoid"]:
        w[F.DISTANCE_KEY] = state["distance_weight"]
    if state["place_pref"] in (1, 2, 3, 4):
        w[F.PLACE_KEY] = state["place_weight"]
    return w


# ------------------------------------------------------------------ card texts
def _deck(seed: int, key: str, cycle: int, n: int, avoid=None) -> list:
    order = list(range(n))
    random.Random(f"deck-{seed}-{key}-{cycle}").shuffle(order)
    if avoid is not None and n > 1 and order[0] == avoid:         # never the same text twice in a row, even across a reshuffle
        order[0], order[1] = order[1], order[0]
    return order


def version_index(seed: int, key: str, appearance: int, n: int) -> int:
    """Which of the n texts of a factor to show the `appearance`-th time (0, 1, 2, ...) this factor is on screen in one quiz.
    A random order of the n texts is used up before any text repeats; after that a new random order starts."""
    cycle, pos = divmod(appearance, n)
    avoid = _deck(seed, key, cycle - 1, n)[-1] if cycle else None
    return _deck(seed, key, cycle, n, avoid)[pos]


def card_text(q: dict, state: dict, key: str, pair: dict) -> str:
    """The scenario text of one factor's card for the question on screen. A pair may override the texts with card_a / card_b
    (a = the factor listed first in the pair key); otherwise the next unused version of the factor's texts is used."""
    over = q["pairs"][pair["pair_key"]].get("card_a" if key == pair["pair_key"].split("|")[0] else "card_b")
    if over:
        return over
    versions = q["cards"][key]["versions"]
    return versions[version_index(state["seed"], key, pair["appearance"][key], len(versions))]
