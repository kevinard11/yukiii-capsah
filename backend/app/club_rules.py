CLUB_ACTIONS = {
    "club_create",
    "club_request",
    "club_approve",
    "club_reject",
    "club_delete",
}


def reserved(first, members, capacity, uid):
    return bool(
        first
        and first not in members
        and uid != first
        and uid not in members
        and len(members) == capacity - 1
    )
