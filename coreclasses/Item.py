import json

from enums.items import ItemType

class InsufficientItemException(Exception):
    pass

class UntradeableItemException(Exception):
    pass

class InventoryFullException(Exception):
    pass

class NegativeNumberException(Exception):
    pass

class WrongItemTypeException(Exception):
    pass

# UntradeableItemTypes = {ItemType.MegaItem, ItemType.MegaItem.name}

class Item:
    def __init__(self,
                 name: str,
                 quantity: int,
                 untradeableQuantity = 0):
        self.name = name
        self.quantity = quantity
        self.untradeableQuantity = untradeableQuantity

    # This function will use some quantity of this item.
    # It preferentially chooses to use non-tradeable versions
    # of the item.
    def useItem(self, quantityUsed):
        if quantityUsed > self.quantity:
            raise InsufficientItemException("The player does not have enough of "
                                            f"{self.displayName} to use.")
        self.quantity -= quantityUsed
        self.untradeableQuantity -= quantityUsed
        self.untradeableQuantity = max(self.untradeableQuantity, 0)

    # This function will send some quantity of this item.
    # Non-tradeable instances of this item cannot be sent.
    def sendItem(self, quantitySent):
        if quantitySent > self.quantity:
            raise InsufficientItemException("The player does not have enough of "
                                            f"{self.displayName} to send.")
        if quantitySent > self.quantity - self.untradeableQuantity:
            raise UntradeableItemException("The player cannot send this many of "
                                           f"{self.displayName} as it would require "
                                           "them to trade an untradeable item.")
        self.quantity -= quantitySent

    # This function should only be used to top off limited-quantity
    # items like berries, seeds and herbs.
    def setQuantity(self, newQuantity):
        self.quantity = newQuantity

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["name"] = self.name
        jsonObj["quantity"] = self.quantity
        if self.untradeableQuantity > 0:
            jsonObj["untradeableQuantity"] = self.untradeableQuantity
        return jsonObj
    
    @classmethod
    def fromJson(cls, jsonObj: dict):
        name = jsonObj["name"]
        quantity = jsonObj["quantity"]
        untradeableQuantity = 0
        if "untradeableQuantity" in jsonObj:
            untradeableQuantity = jsonObj["untradeableQuantity"]
        return cls(name=name,
                   quantity=quantity,
                   untradeableQuantity=untradeableQuantity)

class ItemSpecs:
    def __init__(self,
                 name: str,
                 displayName: str,
                 types: list[ItemType],
                 max: int):
        self.name = name
        self.displayName = displayName
        self.types = types
        self.max = max

    @classmethod
    def fromJson(cls, jsonObj) -> 'ItemSpecs':
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        types = [ItemType[type] for type in jsonObj["types"]]
        max = jsonObj["max"]
        return cls(name=name,
                   displayName=displayName,
                   types=types,
                   max=max)

    def toJson(self) -> dict:
        return {
            "name": self.name,
            "displayName": self.displayName,
            "types": json.loads(json.dumps(self.types)),
            "max": self.max
        }


ItemCatalog: dict[str, ItemSpecs] = {}
ExplorerCatalog: dict[str, list[str]] = {}
