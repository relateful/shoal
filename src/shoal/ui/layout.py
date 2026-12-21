"""Sections, containers and collapsibles: the layout components of a Components V2 message.

    class Profile(ui.Container):
        about = ui.Section("## Ada", "Joined in 2015", accessory=ui.Thumbnail(avatar_url))
        row = ui.ActionRow()

        @row.button(label="Wave")
        async def wave(self, interaction: Interaction, button: ui.Button) -> None:
            await interaction.response.send_message("👋")

    class Card(ui.LayoutView):
        profile = Profile(accent_colour=0x5865F2)

A `Collapsible` holds entries that each show or hide their components when clicked:

    class Help(ui.LayoutView):
        faq = ui.Collapsible(
            ui.CollapsibleItem("How do I start?", "Run `/setup`.", expanded=True),
            ui.CollapsibleItem("Is it free?", "Yes."),
        )

Discord: https://docs.discord.com/developers/components/reference#container
"""

from typing import ClassVar, Self, override

from msgspec import UNSET

from shoal.models.base import unset_if_none
from shoal.payloads.components import (
    COLLAPSIBLE_ITEM_DESCRIPTION_MAX_LENGTH,
    COLLAPSIBLE_ITEM_LABEL_MAX_LENGTH,
    COLLAPSIBLE_MAX_ITEMS,
    CONTAINER_ACCENT_COLOR_MAX,
    SECTION_MAX_COMPONENTS,
)
from shoal.payloads.components import Collapsible as CollapsiblePayload
from shoal.payloads.components import CollapsibleItem as CollapsibleItemPayload
from shoal.payloads.components import Container as ContainerPayload
from shoal.payloads.components import Section as SectionPayload
from shoal.ui.action_row import ActionRow
from shoal.ui.button import Button
from shoal.ui.content import File, MediaGallery, Separator, TextDisplay, Thumbnail
from shoal.ui.item import Item, check_count, check_length, instantiate, item_templates

type Accessory = Button | Thumbnail
"""What sits beside a section's text."""


class Section(Item):
    """One to three text displays with a button or a thumbnail beside them.

    Discord: https://docs.discord.com/developers/components/reference#section
    """

    __slots__ = ("_accessory", "_texts")

    is_v2: ClassVar[bool] = True

    def __init__(self, *children: TextDisplay | str, accessory: Accessory, id: int | None = None) -> None:
        """A section of `children` (text displays, or strings for them) beside `accessory`.

        Raises:
            TypeError: The accessory is not a button or a thumbnail, or a child is not text.
        """
        super().__init__(id=id)
        self._texts: list[TextDisplay] = []
        self._accessory: Accessory = _accessory(accessory)
        self.adopt(accessory)
        for child in children:
            self.add_item(child)

    @property
    @override
    def children(self) -> list[Item]:
        """The text displays, then the accessory."""
        return [*self._texts, self._accessory]

    @property
    def texts(self) -> list[TextDisplay]:
        """The text displays, in order."""
        return list(self._texts)

    @property
    def accessory(self) -> Accessory:
        """The button or thumbnail beside the text."""
        return self._accessory

    @accessory.setter
    def accessory(self, value: Accessory) -> None:
        self.release(self._accessory)
        self._accessory = _accessory(value)
        self.adopt(value)

    def add_item(self, item: TextDisplay | str) -> Self:
        """Add a text display (or a string for one).

        Raises:
            TypeError: `item` is not a text display or a string.
        """
        text = TextDisplay(item) if isinstance(item, str) else _text(item)
        self._texts.append(text)
        self.adopt(text)
        return self

    def remove_item(self, item: TextDisplay) -> Self:
        """Remove a text display (nothing happens if it is not in the section)."""
        if item in self._texts:
            self._texts.remove(item)
            self.release(item)
        return self

    @override
    def validate(self) -> None:
        super().validate()
        check_count(self, "text displays", len(self._texts), 1, SECTION_MAX_COMPONENTS)

    @override
    def to_component(self) -> SectionPayload:
        """The section as Discord takes it."""
        return SectionPayload(
            id=unset_if_none(self.id),
            components=[text.to_component() for text in self._texts],
            accessory=self._accessory.to_component(),
        )

    @override
    def __repr__(self) -> str:
        return f"<Section texts={len(self._texts)} accessory={self._accessory!r}>"


type CollapsibleChild = ActionRow | TextDisplay | Section | MediaGallery | Separator | File
"""What a collapsible's entry holds."""


class CollapsibleItem:
    """One entry of a collapsible: a label to click, and the items it shows or hides.

    It is not a component: Discord numbers, counts and dispatches only the collapsible and what the
    entry holds. Its label and description are plain text, without markdown.

    Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-item-structure
    """

    __slots__ = ("_children", "_collapsible", "description", "expanded", "label")

    __shoal_template__: ClassVar[bool] = True
    """Copied per instance when declared on a view, container or modal class (see `item.TEMPLATE`)."""

    def __init__(
        self,
        label: str,
        *children: CollapsibleChild | str,
        description: str | None = None,
        expanded: bool = False,
    ) -> None:
        """An entry titled `label` (1 to 100 characters) holding `children` (strings become text displays).

        `description` (1 to 100 characters) shows under the label; `expanded` opens the entry to begin
        with.

        Raises:
            TypeError: A child cannot go in a collapsible.
        """
        self.label: str = label
        self.description: str | None = description
        self.expanded: bool = expanded
        self._children: list[CollapsibleChild] = []
        self._collapsible: Collapsible | None = None
        for child in children:
            self.add_item(child)

    @property
    def children(self) -> list[CollapsibleChild]:
        """The items it shows, in order."""
        return list(self._children)

    @property
    def collapsible(self) -> "Collapsible | None":
        """The collapsible holding the entry, if any."""
        return self._collapsible

    def add_item(self, item: CollapsibleChild | str) -> Self:
        """Add an item (or a string for a text display).

        Raises:
            TypeError: `item` cannot go in a collapsible.
        """
        child = TextDisplay(item) if isinstance(item, str) else _collapsible_child(item)
        self._children.append(child)
        if self._collapsible is not None:
            self._collapsible.adopt(child)
        return self

    def remove_item(self, item: CollapsibleChild) -> Self:
        """Remove an item (nothing happens if it is not in the entry)."""
        if item in self._children:
            self._children.remove(item)
            if self._collapsible is not None:
                self._collapsible.release(item)
        return self

    def clear_items(self) -> Self:
        """Remove every item."""
        for item in list(self._children):
            self.remove_item(item)
        return self

    def join(self, collapsible: "Collapsible | None") -> None:
        """Move the entry's items into `collapsible` (or out of every one); `Collapsible` calls it."""
        if self._collapsible is not None:
            for child in self._children:
                self._collapsible.release(child)
        self._collapsible = collapsible
        if collapsible is not None:
            for child in self._children:
                collapsible.adopt(child)

    def validate(self) -> None:
        """Refuse an entry outside Discord's limits.

        Raises:
            ValueError: The label or description is empty or too long, or the entry holds nothing.
        """
        _check_text(self, "label", self.label, COLLAPSIBLE_ITEM_LABEL_MAX_LENGTH)
        if self.description is not None:
            _check_text(self, "description", self.description, COLLAPSIBLE_ITEM_DESCRIPTION_MAX_LENGTH)
        if not self._children:
            msg = f"{self!r}: an entry needs at least one item"
            raise ValueError(msg)

    def to_payload(self) -> CollapsibleItemPayload:
        """The entry as Discord takes it."""
        return CollapsibleItemPayload(
            label=self.label,
            description=unset_if_none(self.description),
            expanded=self.expanded or UNSET,
            components=[child.to_component() for child in self._children],
        )

    @override
    def __repr__(self) -> str:
        return f"<CollapsibleItem label={self.label!r} items={len(self._children)}>"


class Collapsible(Item):
    """Entries that each show or hide their items when clicked, in a Components V2 message.

    It goes at the top of a message or in a container, never in another collapsible. Opening or
    closing an entry happens in the user's client only and sends no interaction.

    Discord: https://docs.discord.com/developers/components/reference#collapsible
    """

    __slots__ = ("_items",)

    is_v2: ClassVar[bool] = True

    def __init__(self, *items: CollapsibleItem, id: int | None = None) -> None:
        """A collapsible of `items`.

        Raises:
            TypeError: An item is not a `CollapsibleItem`, or is already in another collapsible.
        """
        super().__init__(id=id)
        self._items: list[CollapsibleItem] = []
        for item in items:
            self.add_item(item)

    @property
    def items(self) -> list[CollapsibleItem]:
        """The entries, in order."""
        return list(self._items)

    @property
    @override
    def children(self) -> list[Item]:
        """What every entry holds, entry by entry."""
        return [child for item in self._items for child in item.children]

    def add_item(self, item: CollapsibleItem) -> Self:
        """Add an entry.

        Raises:
            TypeError: `item` is not a `CollapsibleItem`, or is already in a collapsible.
        """
        item = _entry(item)
        if item.collapsible is not None:
            msg = f"{item!r} is already in {item.collapsible!r}"
            raise TypeError(msg)
        self._items.append(item)
        item.join(self)
        return self

    def remove_item(self, item: CollapsibleItem) -> Self:
        """Remove an entry (nothing happens if it is not in the collapsible)."""
        if item in self._items:
            self._items.remove(item)
            item.join(None)
        return self

    def clear_items(self) -> Self:
        """Remove every entry."""
        for item in list(self._items):
            self.remove_item(item)
        return self

    @override
    def validate(self) -> None:
        super().validate()
        check_count(self, "items", len(self._items), 1, COLLAPSIBLE_MAX_ITEMS)
        for item in self._items:
            item.validate()

    @override
    def to_component(self) -> CollapsiblePayload:
        """The collapsible as Discord takes it."""
        return CollapsiblePayload(
            id=unset_if_none(self.id), items=[item.to_payload() for item in self._items]
        )

    @override
    def __repr__(self) -> str:
        return f"<Collapsible items={len(self._items)}>"


type ContainerItem = ActionRow | TextDisplay | Section | MediaGallery | Separator | File | Collapsible
"""What a container holds."""


class Container(Item):
    """A box around other components, with an optional accent colour.

    A subclass can declare its items as class attributes; each instance gets its own copies.

    Discord: https://docs.discord.com/developers/components/reference#container
    """

    __slots__ = ("_children", "accent_colour", "spoiler")

    is_v2: ClassVar[bool] = True

    __container_items__: ClassVar[list[tuple[str, object]]] = []

    @override
    def __init_subclass__(cls) -> None:
        """Remember the items declared on the class, base classes first."""
        super().__init_subclass__()
        cls.__container_items__ = item_templates(cls)

    def __init__(
        self,
        *children: ContainerItem,
        accent_colour: int | None = None,
        accent_color: int | None = None,
        spoiler: bool = False,
        id: int | None = None,
    ) -> None:
        """A container of the class's items, then `children`; `accent_color` is `accent_colour`.

        Raises:
            TypeError: An item declared on the class cannot go in a container.
        """
        super().__init__(id=id)
        self._children: list[ContainerItem] = []
        self.accent_colour: int | None = accent_colour if accent_colour is not None else accent_color
        self.spoiler: bool = spoiler
        for item in instantiate(self, type(self).__container_items__):
            self.add_item(_container_item(item))
        for child in children:
            self.add_item(child)

    @property
    def accent_color(self) -> int | None:
        """The same as `accent_colour`."""
        return self.accent_colour

    @accent_color.setter
    def accent_color(self, value: int | None) -> None:
        self.accent_colour = value

    @property
    @override
    def children(self) -> list[Item]:
        """The items, in order."""
        return list(self._children)

    def add_item(self, item: ContainerItem) -> Self:
        """Add an item.

        Raises:
            TypeError: `item` cannot go in a container.
        """
        item = _container_item(item)
        self._children.append(item)
        self.adopt(item)
        return self

    def remove_item(self, item: ContainerItem) -> Self:
        """Remove an item (nothing happens if it is not in the container)."""
        if item in self._children:
            self._children.remove(item)
            self.release(item)
        return self

    def clear_items(self) -> Self:
        """Remove every item."""
        for item in self._children:
            self.release(item)
        self._children.clear()
        return self

    @override
    def validate(self) -> None:
        super().validate()
        if self.accent_colour is not None and not 0 <= self.accent_colour <= CONTAINER_ACCENT_COLOR_MAX:
            msg = f"{self!r}: accent_colour must be from 0 to {CONTAINER_ACCENT_COLOR_MAX:#x}"
            raise ValueError(msg)

    @override
    def to_component(self) -> ContainerPayload:
        """The container as Discord takes it."""
        return ContainerPayload(
            id=unset_if_none(self.id),
            components=[child.to_component() for child in self._children],
            accent_color=unset_if_none(self.accent_colour),
            spoiler=self.spoiler or UNSET,
        )

    @override
    def __repr__(self) -> str:
        return f"<{type(self).__name__} items={len(self._children)}>"


def _accessory(item: Item) -> Accessory:
    if not isinstance(item, Button | Thumbnail):
        msg = f"a section's accessory is a button or a thumbnail, not {item!r}"
        raise TypeError(msg)
    return item


def _text(item: Item) -> TextDisplay:
    if not isinstance(item, TextDisplay):
        msg = f"a section holds text displays, not {item!r}"
        raise TypeError(msg)
    return item


def _container_item(item: Item) -> ContainerItem:
    """`item`, checked to be something a container holds.

    Raises:
        TypeError: It is not.
    """
    if not isinstance(
        item, ActionRow | TextDisplay | Section | MediaGallery | Separator | File | Collapsible
    ):
        msg = (
            "a container holds rows, text, sections, galleries, separators, files and collapsibles, "
            f"not {item!r}"
        )
        raise TypeError(msg)
    return item


def _collapsible_child(item: Item) -> CollapsibleChild:
    """`item`, checked to be something a collapsible's entry holds.

    Raises:
        TypeError: It is not.
    """
    if not isinstance(item, ActionRow | TextDisplay | Section | MediaGallery | Separator | File):
        msg = f"a collapsible holds rows, text, sections, galleries, separators and files, not {item!r}"
        raise TypeError(msg)
    return item


def _check_text(item: object, field: str, value: str, maximum: int) -> None:
    """Refuse `value` when it is empty or longer than `maximum` characters.

    Raises:
        ValueError: It is.
    """
    if not value:
        msg = f"{item!r}: {field} cannot be empty"
        raise ValueError(msg)
    check_length(item, field, value, maximum)


def _entry(item: object) -> CollapsibleItem:
    """`item`, checked to be a collapsible's entry.

    Raises:
        TypeError: It is not.
    """
    if not isinstance(item, CollapsibleItem):
        msg = f"a collapsible holds ui.CollapsibleItem entries, not {item!r}"
        raise TypeError(msg)
    return item
