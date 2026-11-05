from dataclasses import dataclass
import json

from enums.items import ItemType, VoucherType
from enums.pokemon import EnergyType, MoveCategory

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

class NotACardException(Exception):
    pass

# UntradeableItemTypes = {ItemType.MegaItem, ItemType.MegaItem.name}

class Item:
    def __init__(self,
                 name: str,
                 quantity: int,
                 card: str = '',
                 untradeableQuantity = 0):
        self.name = name
        self.quantity = quantity
        self.card = card
        self.untradeableQuantity = untradeableQuantity

    @property
    def displayName(self) -> str:
        if self.name == 'trading-card':
            return self.card
        if ItemType.TM in self.types and self.quantity == self.untradeableQuantity:
            name = ItemCatalog[self.name].displayName
            name = name.replace('TM', 'untradeable TM')
            return name
        return ItemCatalog[self.name].displayName

    @property
    def types(self) -> list[ItemType]:
        return ItemCatalog[self.name].types

    @property
    def max(self) -> int:
        return ItemCatalog[self.name].max

    @property
    def lpCost(self) -> int:
        return ItemCatalog[self.name].lpCost

    @property
    def wildPointCost(self) -> int:
        return ItemCatalog[self.name].wildPointCost

    @property
    def code(self) -> str:
        if self.name != 'trading-card':
            raise NotACardException("Only trading cards have codes")
        return self.card.split(' | ')[1]

    @property
    def cardName(self) -> str:
        if self.name != 'trading-card':
            raise NotACardException("Only trading cards have cardNames")
        return self.card.split(' | ')[0]

    @property
    def cardImageURL(self) -> str:
        if self.name != 'trading-card':
            raise NotACardException("Only trading cards have cardImageURLs")
        return f"https://images.pokemoncard.io/images/{self.code.split('-')[0]}/{self.code}_hiresopt.jpg"

    @property
    def cardInfoURL(self) -> str:
        if self.name != 'trading-card':
            raise NotACardException("Only trading cards have cardInfoURLs")
        return f"https://pokemoncard.io/card/{self.card.lower().replace(' | ', '-').replace(' ', '-')}"

    def getInventoryString(self) -> str:
        return f"{self.displayName} ({self.quantity})"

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
        if self.card:
            jsonObj["card"] = self.card
        if self.untradeableQuantity > 0:
            jsonObj["untradeableQuantity"] = self.untradeableQuantity
        return jsonObj
    
    @classmethod
    def fromJson(cls, jsonObj: dict):
        name = jsonObj["name"]
        quantity = jsonObj["quantity"]
        card = ''
        if "card" in jsonObj:
            card = jsonObj["card"]
        untradeableQuantity = 0
        if "untradeableQuantity" in jsonObj:
            untradeableQuantity = jsonObj["untradeableQuantity"]
        return cls(name=name,
                   quantity=quantity,
                   card=card,
                   untradeableQuantity=untradeableQuantity)

class ItemSpecs:
    def __init__(self,
                 name: str,
                 displayName: str,
                 types: list[ItemType],
                 max: int = None,
                 lpCost: int = 0,
                 wildPointCost: int = 0):
        self.name = name
        self.displayName = displayName
        self.types = types
        self.max = max
        self.lpCost = lpCost
        self.wildPointCost = wildPointCost

    @classmethod
    def fromJson(cls, jsonObj) -> 'ItemSpecs':
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        types = [ItemType[type] for type in jsonObj["types"]]
        max = 0
        if "max" in jsonObj:
            max = jsonObj["max"]
        lpCost = 0
        if "lpCost" in jsonObj:
            lpCost = jsonObj["lpCost"]
        wildPointCost = 0
        if "wildPointCost" in jsonObj:
            wildPointCost = jsonObj["wildPointCost"]
        return cls(name=name,
                   displayName=displayName,
                   types=types,
                   max=max,
                   lpCost=lpCost,
                   wildPointCost=wildPointCost)

    def toJson(self) -> dict:
        jsonObj = {
            "name": self.name,
            "displayName": self.displayName,
            "types": json.loads(json.dumps(self.types))
        }
        if self.max:
            jsonObj["max"] = self.max
        if self.lpCost:
            jsonObj["lpCost"] = self.lpCost
        if self.wildPointCost:
            jsonObj["wildPointCost"] = self.wildPointCost
        return jsonObj


ItemCatalog: dict[str, ItemSpecs] = {}
ExplorerCatalog: dict[str, list[str]] = {}

@dataclass
class TMSpecs:
    name: str
    displayName: str
    tmNumber: int
    type: EnergyType
    category: MoveCategory
    power: int
    accuracy: int
    pp: int
    tier: int
    support: bool

    @classmethod
    def fromJson(cls, jsonObj) -> 'TMSpecs':
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        tmNumber = jsonObj["tmNumber"]
        type = EnergyType(jsonObj["type"])
        category = MoveCategory(jsonObj["category"])
        power = jsonObj["power"]
        accuracy = jsonObj["accuracy"]
        pp = jsonObj["pp"]
        tier = jsonObj["tier"]
        support = jsonObj["support"]
        return cls(name=name,
                   displayName=displayName,
                   tmNumber=tmNumber,
                   type=type,
                   category=category,
                   power=power,
                   accuracy=accuracy,
                   pp=pp,
                   tier=tier,
                   support=support)

TMCatalog: dict[str, TMSpecs] = {}

class Voucher (Item):
    def __init__(self, 
                name: str,
                quantity: int,
                untradeableQuantity = 0,
                redeemablePool: list = None,
                reward: list = None,
                card: str = ''):
        self.name = name
        self.quantity = quantity
        self.untradeableQuantity = untradeableQuantity
        self.redeemablePool = redeemablePool
        self.reward = reward if reward else []
        self.card = card

    def toRemove(self) -> list[Item]:
        pass

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["redeemablePool"] = {prize: [item.toJson() for item in items] for prize, items in self.redeemablePool.items()}
        jsonObj["reward"] = [item.toJson() for item in self.reward]
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        voucherType = VoucherType(jsonObj["name"])
        if voucherType == VoucherType.Bike:
            return BikeVoucher.fromJson(jsonObj)
        if voucherType == VoucherType.CompetitiveItem:
            return CompetitiveItemVoucher.fromJson(jsonObj)
        return NotImplemented

class BikeVoucher (Voucher):
    def __init__(self,
                 name = 'bike-voucher',
                 quantity = 1,
                 untradeableQuantity = 1,
                 redeemablePool: dict = {"Mach Bike": [Item(name='mach-bike', quantity=1)], "Acro Bike": [Item(name='acro-bike', quantity=1)]},
                 reward: list = None,
                 card: str = ''):
        self.name = name
        self.quantity = quantity
        self.untradeableQuantity = untradeableQuantity
        self.redeemablePool = redeemablePool
        self.reward = reward if reward else []
        self.card = card

    def toRemove(self) -> list[Item]:
        removedItems = []
        removedItems.append(Item(name='bike-voucher', quantity=1))
        removedItems.append(Item(name='bike', quantity=1))
        return removedItems
    
    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        quantity = jsonObj["quantity"]
        card = ''
        if "card" in jsonObj:
            card = jsonObj["card"]
        untradeableQuantity = 0
        if "untradeableQuantity" in jsonObj:
            untradeableQuantity = jsonObj["untradeableQuantity"]
        
        redeemablePool = {prize: [Item.fromJson(item) for item in items] for prize, items in jsonObj["redeemablePool"].items()}
        reward = [Item.fromJson(item) for item in jsonObj["reward"]]
        return cls(name=name,
            quantity=quantity,
            card=card,
            untradeableQuantity=untradeableQuantity,
            redeemablePool=redeemablePool,
            reward=reward)

competitiveItemDictionary = {"Air Balloon": [Item(name='air-balloon', quantity=1, untradeableQuantity=1)],
                             "Power Herb": [Item(name='power-herb', quantity=1, untradeableQuantity=1)],
                             "Covert Cloak": [Item(name='covert-cloak', quantity=1, untradeableQuantity=1)],
                             "Throat Spray": [Item(name='throat-spray', quantity=1, untradeableQuantity=1)],
                             "Eviolite": [Item(name='eviolite', quantity=1, untradeableQuantity=1)],
                             "Loaded Dice": [Item(name='loaded-dice', quantity=1, untradeableQuantity=1)],
                             "Weakness Policy": [Item(name='weakness-policy', quantity=1, untradeableQuantity=1)],
                             "Choice Scarf": [Item(name='choice-scarf', quantity=1, untradeableQuantity=1)],
                             "Black Sludge": [Item(name='black-sludge', quantity=1, untradeableQuantity=1)],
                             "Rocky Helmet": [Item(name='rocky-helmet', quantity=1, untradeableQuantity=1)],
                             "Safety Goggles": [Item(name='safety-goggles', quantity=1, untradeableQuantity=1)],}

class CompetitiveItemVoucher (Voucher):
    def __init__(self,
                 name = 'competitive-item-voucher',
                 quantity = 1,
                 untradeableQuantity = 1,
                 redeemablePool: dict = competitiveItemDictionary,  #Dictionary that matches strings and creates an item object,
                 reward: list = None,
                 card: str = ''):
        self.name = name
        self.quantity = quantity
        self.untradeableQuantity = untradeableQuantity
        self.redeemablePool = redeemablePool
        self.reward = reward if reward else []
        self.card = card

    def toRemove(self) -> list[Item]:
        removedItems = []
        removedItems.append(Item(name='competitive-item-voucher', quantity=1))
        return removedItems

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        quantity = jsonObj["quantity"]
        card = ''
        if "card" in jsonObj:
            card = jsonObj["card"]
        untradeableQuantity = 0
        if "untradeableQuantity" in jsonObj:
            untradeableQuantity = jsonObj["untradeableQuantity"]
        
        redeemablePool = {prize: [Item.fromJson(item) for item in items] for prize, items in jsonObj["redeemablePool"].items()}
        reward = [Item.fromJson(item) for item in jsonObj["reward"]]
        return cls(name=name,
            quantity=quantity,
            card=card,
            untradeableQuantity=untradeableQuantity,
            redeemablePool=redeemablePool,
            reward=reward)

        

    