"""Shop rules of the Streamlit app (display only: the models set the order, the rules drop and explain items)."""
from __future__ import annotations

HISTORY_SIZE = 15
MAX_STEPS = 200  # same limit as POST /api/live
BOX_SIZE = 20  # cards of a box (K of the project)
# Departments without a page of their own: items without categoryid, and departments with fewer than 100 items.
HIDDEN_DEPTS = {17, 18, 19, 20, 21, 25}
MIN_DEPT_ITEMS = 100

TRENDING = "Đang thịnh hành"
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
def pick(ranked, skip, size: int = BOX_SIZE) -> list:
    """First ``size`` items of a ranked list, without ``skip``."""
    return [i for i in ranked if i not in skip][:size]


def reason(itemid: int, fallback: set, result: dict, state: dict) -> str:
    """The one reason shown on a card, taken from where the item really comes from."""
    if itemid in fallback:
        return TRENDING
    if itemid in state:
        return SEEN
    return SAME_CATEGORY if itemid in result["same_category"] else FROM_MODEL


def boxes(result: dict, groups: list, current: int | None = None) -> dict:
    """Recommendation boxes: name -> list of ``(itemid, reason)``. No item is in two boxes.

    ``strong`` (reranker strong) leaves out the open item, the cart and the items bought and not added again;
    ``next`` (reranker next) leaves out the whole session.
    The rules apply to the full ranked list, so a box stays full. An empty session has one box: ``popularity``.
    """
    ids = lambda task: [x["itemid"] for x in result["pool"][task]]
    if result.get("empty"):
        return {"popularity": [(i, TRENDING) for i in pick(ids("popularity"), ())]}
    state = prefix_state(groups)
    done = {i for i, s in state.items() if s["cart"] or s["buy"]} | {current}
    fallback = {t: {x["itemid"] for x in result["pool"][t] if x["fallback"]} for t in ("strong", "next")}
    strong = pick(ids("strong"), done)
    following = pick(ids("next"), done | set(state) | set(strong))
    return {"strong": [(i, reason(i, fallback["strong"], result, state)) for i in strong],
            "next": [(i, reason(i, fallback["next"], result, state)) for i in following]}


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
