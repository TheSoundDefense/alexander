from coreclasses.Item import Item, ItemCatalog, ItemSpecs, TMSpecs, TMCatalog
from enums.items import ItemType
from utils.item_utils import addItem2List


class InsufficientMaterialsException(Exception):
    pass


class Craft:
    def __init__(self,
                 name: str,
                 ingredients: list[str],
                 lpCost: int,
                 minLabLevel: int,
                 move: str = None):
        self.name=name
        self.ingredients=ingredients
        self.lpCost=lpCost
        self.minLabLevel=minLabLevel
        self.move=move

    @property
    def product(self) -> Item:
        return Item(name=self.name, quantity=1)

    @property
    def displayName(self) -> str:
        if ItemType.TMCrafting in self.specs.types:
            return self.TMSpecs.displayName
        return self.product.displayName

    @property
    def itemizedIngredients(self) -> list[Item]:
        items = []
        for ingredient in self.ingredients:
            items = addItem2List(items, Item(name=ingredient, quantity=1))
        return items

    @property
    def specs(self) -> ItemSpecs:
        return ItemCatalog[self.name]

    @property
    def TMspecs(self) -> TMSpecs | None:
        if ItemType.TM in self.specs.types:
            return TMCatalog[self.move]
        return None

    def finalIngredients(self, mats_spent: list[Item], player,
                         moveKnown: bool | None = None, supportShardsPreferred: bool = False) -> list[Item]:
        # First, check if there's a partner who knows this move if the information isn't supplied
        if ItemType.TMCrafting in self.specs.types and moveKnown == None:
            for pokemon in player.battleParty:
                if self.move in pokemon.moves:
                    moveKnown = True
                    break
        mats = []
        for mat in self.itemizedIngredients:
            if ItemType.TypeShard in mat.types and self.TMspecs['support']:
                if moveKnown:
                    continue  # Shard not needed if a partner knows this move
                # Figure out how many support shards and type shards the player has left
                playerSptShards = player.getItem('support-shard')
                playerSptShards = playerSptShards.quantity if playerSptShards else 0
                matsSptShards = [item for item in mats_spent if item.name == 'support-shard']
                matsSptShards = matsSptShards[0].quantity if matsSptShards else 0
                SptShards = playerSptShards - matsSptShards
                playerTypeShards = player.getItem(mat.name)
                playerTypeShards = playerTypeShards.quantity if playerTypeShards else 0
                matsTypeShards = [item for item in mats_spent if item.name == mat.name]
                matsTypeShards = matsTypeShards[0].quantity if matsTypeShards else 0
                TypeShards = playerTypeShards - matsTypeShards
                # Do the aforementioned shard substitutions
                if supportShardsPreferred:
                    if SptShards <= 0:
                        if TypeShards <= 0:
                            raise InsufficientMaterialsException(f"You've run out of both Support Shards and "
                                                                 f"{mat.displayName}s and cannot craft "
                                                                 f"{self.displayName}.")
                        mats_spent = addItem2List(mats_spent, mat)
                        mats = addItem2List(mats, mat)
                    else:
                        mats_spent = (mats_spent, Item(name='support-shard', quantity=1))
                        mats = addItem2List(mats, Item(name='support-shard', quantity=1))
                else:
                    if TypeShards <= 0:
                        if SptShards <= 0:
                            raise InsufficientMaterialsException(f"You've run out of both {mat.displayName}s "
                                                                 f"and Support Shards and cannot craft "
                                                                 f"{self.displayName}.")
                        mats_spent = addItem2List(mats_spent, Item(name='support-shard', quantity=1))
                        mats = addItem2List(mats, Item(name='support-shard', quantity=1))
                    else:
                        mats_spent = addItem2List(mats_spent, mat)
                        mats = addItem2List(mats, mat)
            # For other, simpler crafts
            else:
                mats_spent = addItem2List(mats_spent, mat)
                mats = addItem2List(mats, mat)
        return mats

    @classmethod
    def fromJson(cls, jsonObj) -> 'Craft':
        name = jsonObj["name"]
        ingredients = jsonObj["ingredients"]
        lpCost = jsonObj["lpCost"]
        minLabLevel = jsonObj["minLabLevel"]
        move = None
        if 'move' in jsonObj:
            move = jsonObj["move"]
        return cls(name=name,
                   ingredients=ingredients,
                   lpCost=lpCost,
                   minLabLevel=minLabLevel,
                   move=move)

    @classmethod
    def load(cls, name: str) -> 'Craft':
        return CraftsCatalog[name]



CraftsCatalog: dict[str, Craft] = {}
