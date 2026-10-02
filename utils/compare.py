def matchFound(list1, list2) -> bool:
    if len(list1) > 1 and len(list2) > 1:
        if not set(list1).isdisjoint(set(list2)):
            return True
    else:
        if any(item in list2 for item in list1):
            return True
    return False