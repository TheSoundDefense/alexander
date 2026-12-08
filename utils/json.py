from enum import IntEnum, StrEnum
import inspect
import types
from typing import get_args, get_origin, get_type_hints, Literal, Union as UnionType

class JSONWriteableException(Exception):
    pass

class TypeSortEnum(IntEnum):
    # Do not change this enum unless you know exactly
    # what you are doing!
    TypeSortLiteral = 1
    TypeSortIntEnum = 2
    TypeSortStrEnum = 3
    TypeSortStr = 4
    TypeSortBool = 5
    TypeSortInt = 6
    TypeSortCollection = 7

def typeSortKey(type_hint) -> TypeSortEnum:
    if get_origin(type_hint) == Literal:
        return TypeSortEnum.TypeSortLiteral
    if issubclass(type_hint, IntEnum):
        return TypeSortEnum.TypeSortIntEnum
    if issubclass(type_hint, StrEnum):
        return TypeSortEnum.TypeSortStrEnum
    if type_hint == str:
        return TypeSortEnum.TypeSortStr
    if type_hint == bool:
        return TypeSortEnum.TypeSortBool
    if type_hint == int:
        return TypeSortEnum.TypeSortInt
    if type_hint in [list, dict, set, tuple]:
        return TypeSortEnum.TypeSortCollection
    raise JSONWriteableException(f"Unknown type hint: {type_hint}")

def getJsonCollection(elem, elemType):
    if elemType == dict:
        return {getJsonData(k): getJsonData(v)
                for k, v in elem.items()}
    if elemType in [list, tuple]:
        return [getJsonData(i) for i in elem]
    if elemType == set:
        return {getJsonData(i) for i in elem}
    raise JSONWriteableException(f"Unwriteable collection type: {elemType}")

def getJsonData(elem):
    elemType = type(elem)
    # Is it a basic data type?
    if elemType in [int, str, bool]:
        return elem
    # Is it a collection type?
    if elemType in [list, dict, set, tuple]:
        return getJsonCollection(elem, elemType)
    # Is it an enum type?
    if issubclass(elemType, IntEnum) or issubclass(elemType, StrEnum):
        return elem.value
    # Is it JSONWriteable?
    if issubclass(elemType, JSONWriteable):
        return elem.toJson()
    raise JSONWriteableException(f"Unwriteable type: {elemType}")

def getStructuredCollectionData(key, elem, type_hint):
    collection_type = get_origin(type_hint)
    hint_args = get_args(type_hint)
    if collection_type == UnionType:
        sorted_hint_args = sorted(hint_args, key=typeSortKey)
        for hint_arg in sorted_hint_args:
            try:
                return getStructuredData(key, elem, hint_arg)
            except JSONWriteableException:
                continue
        raise JSONWriteableException(f"Union element {key} does not match any "
                                      "possible union types.")
    if collection_type == dict:
        if len(hint_args) < 2:
            raise JSONWriteableException(f"Dict element {key} is missing a type "
                                         "annotation for key, value, or both.")
        if len(hint_args) > 2:
            raise JSONWriteableException(f"Dict element {key} has too many type "
                                         "annotations.")
        key_type, value_type = hint_args
        return {getStructuredData(key, k, key_type):
                getStructuredData(key, v, value_type)
                for k, v in elem.items()}
    if collection_type == list:
        if len(hint_args) < 1:
            raise JSONWriteableException(f"List element {key} is missing a type "
                                         "annotation for the internal type.")
        if len(hint_args) > 1:
            raise JSONWriteableException(f"List element {key} has too many type "
                                         "annotations.")
        list_type = hint_args[0]
        return [getStructuredData(key, i, list_type)
                for i in elem]
    if collection_type == set:
        if len(hint_args) < 1:
            raise JSONWriteableException(f"Set element {key} is missing a type "
                                         "annotation for the internal type.")
        if len(hint_args) > 1:
            raise JSONWriteableException(f"Set element {key} has too many type "
                                         "annotations.")
        set_type = hint_args[0]
        return {getStructuredData(key, i, set_type)
                for i in elem}
    if collection_type == tuple:
        if len(elem) != len(hint_args):
            raise JSONWriteableException(f"Tuple element {key} has a mismatch "
                                         "between the number of elements "
                                         f"({len(elem)}) and the number of "
                                         f"type hints ({len(hint_args)}).")
        return tuple(getStructuredData(key, item, hint_args[i])
                                       for i, item in enumerate(elem))
    raise JSONWriteableException(f"Unknown collection type for {key}: "
                                 f"{collection_type}")

def getStructuredData(key, elem, type_hint):
    # Is it a literal?
    if get_origin(type_hint) == Literal:
        literalVal = get_args(type_hint)[0]
        if elem == literalVal:
            return elem
        raise JSONWriteableException(f"Literal mismatch: {elem} and {literalVal}")
    # Is it a basic data type?
    if type_hint in [int, str, bool]:
        # Ensure that the type and the type hint actually match.
        # When evaluating a Union type, they may not.
        if type(elem) == type_hint:
            return type_hint(elem)
    # Is it a collection type?
    if type(type_hint) == types.GenericAlias:
        return getStructuredCollectionData(key, elem, type_hint)
    # Is it a union type?
    if type(type_hint) == UnionType:
        return getStructuredCollectionData(key, elem, type_hint)
    # Is it an enum?
    if issubclass(type_hint, IntEnum) or issubclass(type_hint, StrEnum):
        return type_hint(elem)
    # Is it JSONWriteable?
    if issubclass(type_hint, JSONWriteable):
        return type_hint.fromJson(elem)
    raise JSONWriteableException(f"Unknown type for {key}: {type_hint}")

def getDefault(par: inspect.Parameter):
    if par.default == []:
        raise JSONWriteableException("Illegal default argument: []. Use a "
                                     "default argument of None and convert "
                                     "it to [] in the constructor.")
    if par.default == {}:
        raise JSONWriteableException(r"Illegal default argument: {}. Use a "
                                     "default argument of None and convert "
                                     r"it to {} in the constructor.")
    return par.default

class JSONWriteable():
    def toJson(self) -> dict:
        # Create the base object.
        jsonObj = {}
        # Obtain all attributes.
        attributes = vars(self)
        # Inspect the __init__ function to get default values.
        signature = inspect.signature(self.__class__.__init__)
        # For each attribute, only store it in the jsonObj
        # if its value differs from its default.
        for key, value in attributes.items():
            if key in signature.parameters:
                param = signature.parameters[key]
                # If the value is equal to the default, skip it.
                if value == param.default or value == getDefault(param):
                    continue
            jsonObj[key] = getJsonData(value)
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        kwargs = {}
        signature = inspect.signature(cls.__init__)
        hints = get_type_hints(cls.__init__)
        for key, param in signature.parameters.items():
            if key == "self":
                continue
            # Ensure that all __init__ parameters have type annotations.
            if param.annotation == inspect._empty:
                raise JSONWriteableException(f"__init__ parameter '{key}' "
                                             f"in class {cls.__name__} "
                                             "has no type hint.")
            # Look for this item in the jsonObj.
            if key in jsonObj:
                # Convert the value to the appropriate type.
                data = getStructuredData(key, jsonObj[key], hints[key])
                kwargs[key] = data
            else:
                # Get the default value.
                defaultValue = getDefault(param)
                if defaultValue == inspect._empty:
                    raise JSONWriteableException(f"Required parameter '{key}' "
                                                 "not found when parsing "
                                                 "JSON object.")
                kwargs[key] = defaultValue
        return cls(**kwargs)
