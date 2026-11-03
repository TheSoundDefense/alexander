from typing import Any


def matchFound(list1, list2) -> bool:
    if len(list1) > 1 and len(list2) > 1:
        if not set(list1).isdisjoint(set(list2)):
            return True
    else:
        if any(item in list2 for item in list1):
            return True
    return False


def updateDictofLists(dict1: dict[Any, list], dict2: dict[Any, list]) -> dict[Any, list]:
    for k, v in dict2.items():
        if k not in dict1:
            dict1[k] = v
        else:
            for i in v:
                if i not in dict1[k]:
                    dict1[k].append(i)
    return dict1
