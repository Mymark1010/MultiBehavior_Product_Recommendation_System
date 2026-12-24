"""Shop rules of the Streamlit app, identical to those of ``demo/web/app.js`` (display only: the models set the order)."""
from __future__ import annotations

import pandas as pd

LIST_SIZE = 20
HISTORY_SIZE = 15
MAX_STEPS = 200  # same limit as POST /api/live
# Departments without a page of their own: items without categoryid, and departments with fewer than 100 items.
HIDDEN_DEPTS = {17, 18, 19, 20, 21, 25}
MIN_DEPT_ITEMS = 100


def visible_departments(departments: list) -> list:
    return [d for d in departments if d["id"] not in HIDDEN_DEPTS and d["n_items"] >= MIN_DEPT_ITEMS]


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


def rec_lists(result: dict, groups: list) -> tuple[list, list]:
    """Item ids of the two recommendation boxes.

    Box 1 = strong reranker without the items bought and not added again; box 2 = next reranker without the items of
    the session or of box 1, completed with Popularity. An empty session has one box: Popularity.
    """
    lists = {k: [x["itemid"] for x in v] for k, v in result["lists"].items()}
    if result.get("empty"):
        return lists["popularity"][:LIST_SIZE], []
    state = prefix_state(groups)
    strong = [i for i in lists["strong/behavior_features"]
              if not (i in state and state[i]["buy"] and not state[i]["cart"])]
    taken = set(strong) | set(state)
    following = [i for i in pd.unique(pd.Series(lists["next/behavior_features"] + lists["popularity"], dtype="int64"))
                 if i not in taken]
    return strong, [int(i) for i in following[:LIST_SIZE]]
