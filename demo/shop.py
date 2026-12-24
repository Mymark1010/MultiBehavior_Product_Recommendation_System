"""Shop rules of the Streamlit app (display only: the models set the order, the rules drop, cap and explain items)."""
from __future__ import annotations

HISTORY_SIZE = 15
MAX_STEPS = 200  # same limit as POST /api/live
BOX_SIZE = 10  # cards of a recommendation box
COMPARE_SIZE = 20  # ranks compared when the last action is swapped (K of the project)
MAX_PER_TYPE = 3  # cards of one product type in a box; a leaf category has one type, so this also caps leaf categories
# Departments without a page of their own: items without categoryid, and departments with fewer than 100 items.
HIDDEN_DEPTS = {17, 18, 19, 20, 21, 25}
MIN_DEPT_ITEMS = 100

TRENDING = "Đang thịnh hành"
WITH_CART = "Hay được thêm giỏ cùng món trong giỏ"
SEEN = "Bạn đã xem trong phiên này"
SAME_CATEGORY = "Cùng loại với món bạn vừa xem"
FROM_MODEL = "Nhiều người xem tiếp sau món này"


def visible_departments(departments: list) -> list:
    return [d for d in departments if d["id"] not in HIDDEN_DEPTS and d["n_items"] >= MIN_DEPT_ITEMS]


# ---------------------------------------------------------------- session
def prefix_state(groups: list) -> dict:
    """State of every item of the session, read in time order: a purchase takes the item out of the cart and marks it
    bought; adding it again afterwards puts it back in the cart."""
    state = {}
    for group in groups:
        for itemid, event in group:
            s = state.setdefault(itemid, {"cart": False, "buy": False})
            if event == "addtocart":
                s["cart"] = True
            elif event == "transaction":
                s["buy"], s["cart"] = True, False
    return state


def cart_items(groups: list) -> list:
    return [i for i, s in prefix_state(groups).items() if s["cart"]]


def session_items(groups: list, current: int | None = None) -> list:
    """Items of the box "Trong giỏ / Bạn vừa xem": the cart, then the other items, latest first. The item of the open
    page is listed only when it is in the cart."""
    cart = cart_items(groups)
    latest = dict.fromkeys(i for group in reversed(groups) for i, _ in group)
    return (cart[::-1] + [i for i in latest if i not in cart and i != current])[:BOX_SIZE]


# ---------------------------------------------------------------- recommendation boxes
def pick(ranked, skip, type_of, size: int = BOX_SIZE) -> list:
    """First ``size`` items of a ranked list, without ``skip`` and with at most ``MAX_PER_TYPE`` items of a type."""
    out, count, skip = [], {}, set(skip)
    for i in ranked:
        kind = type_of(i)
        if i in skip or count.get(kind, 0) == MAX_PER_TYPE:
            continue
        out.append(i)
        skip.add(i)
        count[kind] = count.get(kind, 0) + 1
        if len(out) == size:
            break
    return out


def reason(itemid: int, fallback: set, result: dict, state: dict) -> str:
    """The one reason shown on a card, taken from where the item really comes from."""
    if itemid in fallback:
        return TRENDING
    if itemid in result["cocart"]:
        return WITH_CART
    if itemid in state:
        return SEEN
    return SAME_CATEGORY if itemid in result["same_category"] else FROM_MODEL


def boxes(result: dict, groups: list, type_of, current: int | None = None) -> dict:
    """Recommendation boxes: name -> list of ``(itemid, reason)``. No item is in two boxes.

    ``strong`` (reranker strong) leaves out the open item, the cart and the items bought and not added again;
    ``cocart`` (co-cart graph) is empty without a cart; ``next`` (reranker next) leaves out the whole session.
    The rules apply to the full ranked list, so a box stays full. An empty session has one box: ``popularity``.
    """
    ids = lambda task: [x["itemid"] for x in result["pool"][task]]
    if result.get("empty"):
        return {"popularity": [(i, TRENDING) for i in pick(ids("popularity"), (), type_of)]}
    state = prefix_state(groups)
    done = {i for i, s in state.items() if s["cart"] or s["buy"]} | {current}
    fallback = {t: {x["itemid"] for x in result["pool"][t] if x["fallback"]} for t in ("strong", "next")}
    strong = pick(ids("strong"), done, type_of)
    cocart = pick(result["cocart"], done | set(state) | set(strong), type_of)
    following = pick(ids("next"), done | set(state) | set(strong) | set(cocart), type_of)
    return {"strong": [(i, reason(i, fallback["strong"], result, state)) for i in strong],
            "cocart": [(i, WITH_CART) for i in cocart],
            "next": [(i, reason(i, fallback["next"], result, state)) for i in following]}


# ---------------------------------------------------------------- "what if the last action were another one"
SWAP = {"view": "addtocart", "addtocart": "view"}


def swap_last(groups: list) -> list | None:
    """Copy of the session whose last step has the other behavior (view <-> addtocart); None after a purchase."""
    if not groups or not all(e in SWAP for _, e in groups[-1]):
        return None
    return groups[:-1] + [[(i, SWAP[e]) for i, e in groups[-1]]]


def compare(before: list, after: list, size: int = COMPARE_SIZE) -> tuple[list, list]:
    """Marks of two ranked lists, cut at ``size``: ``(itemid, mark)`` with ▲ for an item that enters or moves up,
    ▼ for one that leaves or moves down, and an empty mark when nothing changes."""
    old, new = ({i: r for r, i in enumerate(x[:size])} for x in (before, after))
    left = [(i, "" if i in new else "▼ rời Top") for i in old]
    right = [(i, "▲ mới" if i not in old else f"▲ {old[i] - r}" if r < old[i] else f"▼ {r - old[i]}" if r > old[i] else "")
             for i, r in new.items()]
    return left, right


# ---------------------------------------------------------------- replay of a real session
def replay_step(ranked: list, group: list) -> dict:
    """Outcome of one replayed step: rank of every item of the next group (None: not in the list) and the hits."""
    ranks = {i: ranked.index(i) + 1 if i in ranked else None for i, _ in group}
    best = min((r for r in ranks.values() if r), default=None)
    return {"ranks": ranks, "hit10": best is not None and best <= 10, "hit20": best is not None and best <= 20}


# ---------------------------------------------------------------- photos
def rotate_photos(ids: list, photo_of, files_of) -> dict:
    """``itemid -> photo`` for the items that would show the same photo as the card before them."""
    changed, previous = {}, None
    for i in ids:
        name = photo_of(i)
        if name and name == previous:
            files = files_of(i)
            name = changed[i] = files[(files.index(name) + 1) % len(files)]
        previous = name
    return changed
