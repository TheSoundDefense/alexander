import re

from interactions import (BaseSelectMenu, CheckboxComponent, CheckboxGroupComponent, CheckboxGroupOption, LabelComponent,
                          Modal, ModalContext, modal_callback as ipy_modal_callback, ParagraphText, RadioGroupComponent,
                          RadioGroupOption, ShortText)

from utils.cache import lock_handler
from utils.command import general_exception_handler
from utils.hooks import hook_handler


class ModalBuilderException(Exception):
    pass

DELIMITER = "_EZM_"

NO_VALUE = "EZMNONE"


class RadioGroupBuilder():
    """A class for easily building a radio group."""
    def __init__(self, id: str, required: bool = True):
        self.id = id
        self.required = required
        self.options = []

    def addOption(self,
                  name: str,
                  value: str,
                  description: str | None = None,
                  default: bool = False):
        newOption = RadioGroupOption(label=name,
                                     value=value,
                                     description=description,
                                     default=default)
        self.options.append(newOption)
        return self

    def build(self):
        if len(self.options) == 0:
            raise ModalBuilderException("Radio group requires at least one option.")
        if len(self.options) > 25:
            raise ModalBuilderException("Radio group must have at most 25 options.")
        return RadioGroupComponent(*self.options,
                                   custom_id=self.id,
                                   required=self.required)


class CheckboxGroupBuilder():
    """A class for easily building a checkbox group."""
    def __init__(self,
                 id: str,
                 min_values: int = 1,
                 max_values: int | None = None,
                 required: bool = True):
        self.id = id
        self.min_values = min_values
        self.max_values = max_values
        self.required = required
        self.checkboxes = []

    def addCheckbox(self,
                    name: str,
                    value: str,
                    description: str | None = None,
                    default: bool = False):
        checkbox = CheckboxGroupOption(label=name,
                                       value=value,
                                       description=description,
                                       default=default)
        self.checkboxes.append(checkbox)
        return self

    def build(self):
        if self.min_values <= 0:
            raise ModalBuilderException("Checkbox group min_values must be at "
                                        "least 1. If the user can select zero "
                                        "options, instead of using 0 for "
                                        "min_values, set required to False.")
        if self.min_values > len(self.checkboxes):
            raise ModalBuilderException("Checkbox group min_values is larger "
                                        "than the number of checkboxes.")
        if len(self.checkboxes) == 0:
            raise ModalBuilderException("Checkbox group must have at least "
                                        "one checkbox.")
        if len(self.checkboxes) > 25:
            raise ModalBuilderException("Checkbox group must have at most 25 "
                                        "checkboxes.")
        return CheckboxGroupComponent(*self.checkboxes,
                                      custom_id=self.id,
                                      min_values=self.min_values,
                                      max_values=self.max_values,
                                      required=self.required)


class ModalBuilder():
    """A class for easily building a modal."""
    def __init__(self, id: str, title: str, *args: str):
        filteredArgs = [a if a else NO_VALUE for a in args]
        if len(args) == 0:
            filteredArgs = [NO_VALUE]
        argString = DELIMITER.join(filteredArgs)
        self.id = f"{id}_{argString}"
        self.title = title
        self.components = []

    def addShortText(self, label: str, id: str, placeholder: str = "", value: str = "", required: bool = True) -> 'ModalBuilder':
        validationRegex = re.compile(r"^\w+$")
        if not validationRegex.match(id):
            raise ModalBuilderException(f"Easy modal text ID {id} contains invalid characters.")
        shortText = ShortText(
            label=label,
            custom_id=id,
            placeholder=placeholder,
            value=value,
            required=required
        )
        self.components.append(shortText)
        return self

    def addParagraphText(self, label: str, id: str, placeholder: str = "", value: str = "", required: bool = True) -> 'ModalBuilder':
        validationRegex = re.compile(r"^\w+$")
        if not validationRegex.match(id):
            raise ModalBuilderException(f"Easy modal text ID {id} contains invalid characters.")
        paragraphText = ParagraphText(
            label=label,
            custom_id=id,
            placeholder=placeholder,
            value=value,
            required=required
        )
        self.components.append(paragraphText)
        return self

    def addDropdown(self,
                    label: str,
                    dropdown: BaseSelectMenu,
                    description: str | None = None,
                    required: bool = True):
        # The ID of the dropdown needs to be adjusted if it's in a modal.
        dropdown.required = required
        label = LabelComponent(label=label,
                               description=description,
                               component=dropdown)
        self.components.append(label)
        return self

    def addRadioGroup(self,
                      label: str,
                      radioGroup: RadioGroupComponent,
                      description: str | None = None,
                      required: bool = True):
        radioGroup.required = required
        labelComponent = LabelComponent(label=label,
                                        description=description,
                                        component=radioGroup)
        self.components.append(labelComponent)
        return self

    def addCheckbox(self,
                    id: str,
                    label: str,
                    description: str | None = None,
                    default: bool = False):
        checkbox = CheckboxComponent(custom_id=id,
                                     default=default)
        labelComponent = LabelComponent(label=label,
                                        description=description,
                                        component=checkbox)
        self.components.append(labelComponent)
        return self

    def addCheckboxGroup(self,
                         label: str,
                         checkboxGroup: CheckboxGroupComponent,
                         description: str | None = None,
                         required: bool = True):
        checkboxGroup.required = required
        labelComponent = LabelComponent(label=label,
                                        description=description,
                                        component=checkboxGroup)
        self.components.append(labelComponent)
        return self

    def build(self) -> Modal:
        if len(self.components) == 0:
            raise ModalBuilderException("Modals must have at least one interactive component.")
        if len(self.components) > 25:
            raise ModalBuilderException("Modals must have at most 25 interactive components.")
        easyModal = Modal(*self.components, title=self.title, custom_id=self.id)
        return easyModal

def modal_callback(modalId: str):
    def easy_modal_decorator(callbackFn):
        modalRegex = re.compile(fr"^{modalId}_(\w+)$")

        @ipy_modal_callback(modalRegex)
        @general_exception_handler
        @lock_handler
        @hook_handler
        async def wrapper(ctx: ModalContext, **responses):
            match = modalRegex.match(ctx.custom_id)
            if not match:
                await ctx.send("Invalid selection.",components=[])
                return
            matchString = match.group(1)
            matches = (matchString.split(DELIMITER)
                       if matchString != NO_VALUE
                       else [])
            
            await callbackFn(ctx, *matches, responses)
        return wrapper
    return easy_modal_decorator
