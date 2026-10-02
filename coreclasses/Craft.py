from coreclasses.Item import Item, ItemCatalog, ItemSpecs
from utils.item_utils import addItem2List


class Craft:
    def __init__(self,
                 name: str,
                 ingredients: list[str],
                 lpCost: int,
                 minLabLevel: int):
        self.name=name
        self.ingredients=ingredients
        self.lpCost=lpCost
        self.minLabLevel=minLabLevel

    @property
    def specs(self) -> ItemSpecs:
        return ItemCatalog[self.name]

    @property
    def product(self) -> Item:
        return Item(name=self.name, quantity=1)

    @property
    def displayName(self) -> str:
        return self.product.displayName

    @property
    def itemizedIngredients(self) -> list[Item]:
        items = []
        for ingredient in self.ingredients:
            addItem2List(items, Item(name=ingredient, quantity=1))
        return items

    @classmethod
    def fromJson(cls, jsonObj) -> 'Craft':
        name = jsonObj["name"]
        ingredients = [Item.fromJson(i) for i in jsonObj["ingredients"]]
        lpCost = jsonObj["lpCost"]
        minLabLevel = jsonObj["minLabLevel"]
        return cls(name=name,
                   ingredients=ingredients,
                   lpCost=lpCost,
                   minLabLevel=minLabLevel)

    @classmethod
    def load(cls, name: str) -> 'Craft':
        return CraftsCatalog[name]



CraftsCatalog: dict[str, Craft] = {}
