"""Message and modal components: buttons, selects, text inputs and the Components V2 layout.

Every component is a struct tagged by its `type`, so building one never needs the number and
decoding picks the right class. Messages and modals take different top-level components, and each
layout takes its own children; the `*Child` and `*Component` unions encode those rules, so an invalid
layout is a type error.

**Receiving.** Discord adds component types over time (radio groups and checkboxes are recent), and a
strictly typed union would make a whole message fail to decode the day a new one appears. Components
in received payloads are therefore kept as plain JSON values (`RawComponent`), which also survive the
cache's msgpack snapshots unchanged, and `parse_components` turns them into these types, with an
`UnknownComponent` for anything newer than this version of Shoal.

Discord: https://docs.discord.com/developers/components/reference
"""

from collections.abc import Sequence
from typing import Final, Protocol

import msgspec
from msgspec import UNSET, UnsetType

from shoal.core.codec import JSONObject, PayloadDecodeError, convert
from shoal.core.enums import DiscordIntEnum, DiscordStrEnum
from shoal.core.flags import BaseFlags, flag
from shoal.core.snowflake import Snowflake
from shoal.payloads.base import Payload
from shoal.payloads.channel import ChannelType
from shoal.payloads.emoji import PartialEmoji

ACTION_ROW_MAX_BUTTONS: Final = 5
"""Buttons and overflow menus that fit in one action row together; a select fills a row on its own.

Discord: https://docs.discord.com/developers/components/reference#action-row
"""

BUTTON_LABEL_MAX_LENGTH: Final = 80
"""Characters in a button's label.

Discord: https://docs.discord.com/developers/components/reference#button-button-structure
"""

BUTTON_URL_MAX_LENGTH: Final = 512
"""Characters in a link button's URL.

Discord: https://docs.discord.com/developers/components/reference#button-button-structure
"""

CHECKBOX_GROUP_MAX_OPTIONS: Final = 10
"""Options in a checkbox group (at least one), and the most its `min_values` and `max_values` can be.

Discord: https://docs.discord.com/developers/components/reference#checkbox-group-structure
"""

COLLAPSIBLE_ITEM_DESCRIPTION_MAX_LENGTH: Final = 100
"""Characters in a collapsible item's description (at least one).

Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-item-structure
"""

COLLAPSIBLE_ITEM_LABEL_MAX_LENGTH: Final = 100
"""Characters in a collapsible item's label (at least one).

Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-item-structure
"""

COLLAPSIBLE_MAX_ITEMS: Final = 10
"""Items in a collapsible (at least one).

Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-structure
"""

COMPONENT_CUSTOM_ID_MAX_LENGTH: Final = 100
"""Characters in a component's `custom_id` (at least one).

Discord: https://docs.discord.com/developers/components/reference#anatomy-of-a-component-custom-id
"""

CONTAINER_ACCENT_COLOR_MAX: Final = 0xFFFFFF
"""The largest accent colour a container takes, as RGB.

Discord: https://docs.discord.com/developers/components/reference#container-container-structure
"""

FILE_UPLOAD_MAX_FILES: Final = 10
"""Files a file upload accepts at most, and the most its `min_values` and `max_values` can be.

Discord: https://docs.discord.com/developers/components/reference#file-upload-file-upload-structure
"""

FILE_UPLOAD_MAX_FILE_TYPES: Final = 10
"""File types a file upload can filter for.

Discord: https://docs.discord.com/developers/components/reference#file-upload-file-upload-structure
"""

GROUP_OPTION_TEXT_MAX_LENGTH: Final = 100
"""Characters in a radio group or checkbox group option's label, value and description.

Discord: https://docs.discord.com/developers/components/reference#radio-group-option-structure
"""

LABEL_DESCRIPTION_MAX_LENGTH: Final = 100
"""Characters in a modal label's description.

Discord: https://docs.discord.com/developers/components/reference#label-label-structure
"""

LABEL_MAX_LENGTH: Final = 45
"""Characters in a modal label's text.

Discord: https://docs.discord.com/developers/components/reference#label-label-structure
"""

LEGACY_MESSAGE_MAX_ACTION_ROWS: Final = 5
"""Action rows a message without `is_components_v2` can have.

Discord: https://docs.discord.com/developers/components/reference#legacy-message-component-behavior
"""

MEDIA_DESCRIPTION_MAX_LENGTH: Final = 1024
"""Characters in a thumbnail's or a media gallery item's alt text.

Discord: https://docs.discord.com/developers/components/reference#thumbnail-thumbnail-structure
"""

MEDIA_GALLERY_MAX_ITEMS: Final = 10
"""Images or videos in a media gallery (at least one).

Discord: https://docs.discord.com/developers/components/reference#media-gallery-media-gallery-structure
"""

MENU_ACTION_ITEM_DESCRIPTION_MAX_LENGTH: Final = 100
"""Characters in a menu action item's description (at least one).

Discord: https://docs.discord.com/developers/components/reference#menu-action-item-menu-action-item-structure
"""

MENU_ACTION_ITEM_LABEL_MAX_LENGTH: Final = 80
"""Characters in a menu action item's label (at least one).

Discord: https://docs.discord.com/developers/components/reference#menu-action-item-menu-action-item-structure
"""

MENU_ACTION_ITEM_URL_MAX_LENGTH: Final = 512
"""Characters in a link menu action item's URL.

Discord: https://docs.discord.com/developers/components/reference#menu-action-item-menu-action-item-structure
"""

MESSAGE_MAX_COMPONENTS: Final = 40
"""Components a Components V2 message holds, counting those inside others.

Discord: https://docs.discord.com/developers/components/reference
"""

OVERFLOW_MENU_GROUP_LABEL_MAX_LENGTH: Final = 80
"""Characters in an overflow menu group's label (at least one).

Discord: https://docs.discord.com/developers/components/reference#overflow-menu-overflow-menu-group-structure
"""

OVERFLOW_MENU_MAX_ITEMS: Final = 8
"""Menu action items across all of an overflow menu's groups, and groups in it (at least one of each).

Discord: https://docs.discord.com/developers/components/reference#overflow-menu-overflow-menu-structure
"""

RADIO_GROUP_MAX_OPTIONS: Final = 10
"""Options in a radio group.

Discord: https://docs.discord.com/developers/components/reference#radio-group-structure
"""

RADIO_GROUP_MIN_OPTIONS: Final = 2
"""Options a radio group needs.

Discord: https://docs.discord.com/developers/components/reference#radio-group-structure
"""

SECTION_MAX_COMPONENTS: Final = 3
"""Text displays in a section (at least one).

Discord: https://docs.discord.com/developers/components/reference#section-section-structure
"""

SELECT_MAX_OPTIONS: Final = 25
"""Options in a string select, and the most choices any select allows (`max_values`).

Discord: https://docs.discord.com/developers/components/reference#string-select-string-select-structure
"""

SELECT_OPTION_TEXT_MAX_LENGTH: Final = 100
"""Characters in a select option's label, value and description.

Discord: https://docs.discord.com/developers/components/reference#string-select-select-option-structure
"""

SELECT_PLACEHOLDER_MAX_LENGTH: Final = 150
"""Characters in a select's placeholder.

Discord: https://docs.discord.com/developers/components/reference#string-select-string-select-structure
"""

TEXT_DISPLAY_MAX_LENGTH: Final = 4000
"""Characters across every text display in a message or modal, so also in any one of them.

Discord: https://docs.discord.com/developers/components/reference#text-display
"""

TEXT_INPUT_MAX_LENGTH: Final = 4000
"""Characters a text input can hold, and the most its `min_length` and `max_length` can be.

Discord: https://docs.discord.com/developers/components/reference#text-input-text-input-structure
"""

TEXT_INPUT_PLACEHOLDER_MAX_LENGTH: Final = 100
"""Characters in a text input's placeholder.

Discord: https://docs.discord.com/developers/components/reference#text-input-text-input-structure
"""


class ComponentType(DiscordIntEnum):
    """What a component is.

    Discord: https://docs.discord.com/developers/components/reference#component-object-component-types
    """

    ACTION_ROW = 1
    BUTTON = 2
    STRING_SELECT = 3
    TEXT_INPUT = 4
    USER_SELECT = 5
    ROLE_SELECT = 6
    MENTIONABLE_SELECT = 7
    CHANNEL_SELECT = 8
    SECTION = 9
    TEXT_DISPLAY = 10
    THUMBNAIL = 11
    MEDIA_GALLERY = 12
    FILE = 13
    SEPARATOR = 14
    CONTAINER = 17
    LABEL = 18
    FILE_UPLOAD = 19
    RADIO_GROUP = 21
    CHECKBOX_GROUP = 22
    CHECKBOX = 23
    COLLAPSIBLE = 24
    OVERFLOW_MENU = 25
    MENU_ACTION_ITEM = 26
    COLOR_PICKER = 28


class ButtonStyle(DiscordIntEnum):
    """How a button looks, and what it needs: `custom_id`, `url` or `sku_id`.

    Discord: https://docs.discord.com/developers/components/reference#button-button-styles
    """

    PRIMARY = 1
    SECONDARY = 2
    SUCCESS = 3
    DANGER = 4
    LINK = 5
    """Opens `url`; sends no interaction."""
    PREMIUM = 6
    """Buys `sku_id`; sends no interaction."""


class TextInputStyle(DiscordIntEnum):
    """Single-line or multi-line text input.

    Discord: https://docs.discord.com/developers/components/reference#text-input-text-input-styles
    """

    SHORT = 1
    PARAGRAPH = 2


class MenuActionItemStyle(DiscordIntEnum):
    """How an overflow menu's action looks, and what it needs: `custom_id`, or `url` for `LINK`.

    Discord: https://docs.discord.com/developers/components/reference#menu-action-item-menu-action-item-styles
    """

    DEFAULT = 1
    DANGER = 2
    """An action with irreversible consequences."""
    LINK = 3
    """Opens `url`; sends no interaction."""


class SeparatorSpacing(DiscordIntEnum):
    """How much padding a separator adds.

    Discord: https://docs.discord.com/developers/components/reference#separator-separator-structure
    """

    SMALL = 1
    LARGE = 2


class ThumbnailSize(DiscordIntEnum):
    """How big a thumbnail shows. Thumbnails are square.

    A responsive size switches to a smaller one when the message has less room, as on mobile.

    Discord: https://docs.discord.com/developers/components/reference#thumbnail-thumbnail-sizes
    """

    LARGE_RESPONSIVE = 0
    """Discord's default."""
    LARGE = 1
    MEDIUM_RESPONSIVE = 2
    MEDIUM = 3
    SMALL = 4


class SelectDefaultValueType(DiscordStrEnum):
    """What a select menu's default value refers to.

    Discord: https://docs.discord.com/developers/components/reference#user-select-select-default-value-structure
    """

    CHANNEL = "channel"
    ROLE = "role"
    USER = "user"


class UnfurledMediaItemFlags(BaseFlags):
    """Facts Discord adds about a media item.

    Discord: https://docs.discord.com/developers/components/reference#unfurled-media-item-unfurled-media-item-flags
    """

    __slots__ = ()

    is_animated = flag(0)


class ContentScanMetadataFlags(BaseFlags):
    """What Discord's content scanning flagged a media item as.

    Discord: https://docs.discord.com/developers/components/reference#unfurled-media-item-content-scan-metadata-flags
    """

    __slots__ = ()

    is_explicit_content = flag(0)
    is_gore_content = flag(1)
    is_self_harm_content = flag(2)


class ContentScanMetadata(Payload):
    """The result of Discord's content scanning of a media item.

    Scanning can finish after the message is sent, so this may only arrive in a later Message Update.

    Discord: https://docs.discord.com/developers/components/reference#unfurled-media-item-content-scan-metadata-structure
    """

    flags: ContentScanMetadataFlags


class UnfurledMediaItem(Payload):
    """An image, video or file: a URL, or `attachment://<filename>` for a file sent with the message.

    Only `url` is sent; Discord fills in the rest when it returns the component.

    Discord: https://docs.discord.com/developers/components/reference#unfurled-media-item-unfurled-media-item-structure
    """

    url: str
    proxy_url: str | UnsetType = UNSET
    height: int | UnsetType | None = UNSET
    width: int | UnsetType | None = UNSET
    placeholder: str | UnsetType = UNSET
    """A thumbhash of the image, for showing while it loads."""
    placeholder_version: int | UnsetType = UNSET
    content_type: str | UnsetType = UNSET
    flags: UnfurledMediaItemFlags | UnsetType = UNSET
    content_scan_metadata: ContentScanMetadata | UnsetType = UNSET
    """Set once Discord has scanned the media."""
    attachment_id: Snowflake | UnsetType = UNSET


class SelectOption(Payload):
    """One option of a string select.

    Discord: https://docs.discord.com/developers/components/reference#string-select-select-option-structure
    """

    label: str
    value: str
    description: str | UnsetType = UNSET
    emoji: PartialEmoji | UnsetType = UNSET
    default: bool | UnsetType = UNSET


class SelectDefaultValue(Payload):
    """A user, role or channel a select menu starts with selected.

    Discord: https://docs.discord.com/developers/components/reference#user-select-select-default-value-structure
    """

    id: Snowflake
    type: SelectDefaultValueType


class MediaGalleryItem(Payload):
    """One image or video in a media gallery.

    Discord: https://docs.discord.com/developers/components/reference#media-gallery-media-gallery-item-structure
    """

    media: UnfurledMediaItem
    description: str | UnsetType | None = UNSET
    """Alt text, up to 1024 characters."""
    spoiler: bool | UnsetType = UNSET


class RadioGroupOption(Payload):
    """One choice of a radio group.

    Discord: https://docs.discord.com/developers/components/reference#radio-group-option-structure
    """

    value: str
    label: str
    description: str | UnsetType = UNSET
    default: bool | UnsetType = UNSET


class CheckboxGroupOption(Payload):
    """One checkbox of a checkbox group.

    Discord: https://docs.discord.com/developers/components/reference#checkbox-group-option-structure
    """

    value: str
    label: str
    description: str | UnsetType = UNSET
    default: bool | UnsetType = UNSET


class Button(Payload, tag=2, tag_field="type"):
    """A button. Interactive styles need `custom_id`, `LINK` needs `url`, `PREMIUM` needs `sku_id`.

    Discord: https://docs.discord.com/developers/components/reference#button
    """

    id: int | UnsetType = UNSET
    style: ButtonStyle
    label: str | UnsetType = UNSET
    """Up to 80 characters."""
    emoji: PartialEmoji | UnsetType = UNSET
    custom_id: str | UnsetType = UNSET
    sku_id: Snowflake | UnsetType = UNSET
    url: str | UnsetType = UNSET
    disabled: bool | UnsetType = UNSET


class StringSelect(Payload, tag=3, tag_field="type"):
    """A select menu with options the app defines.

    Discord: https://docs.discord.com/developers/components/reference#string-select
    """

    id: int | UnsetType = UNSET
    custom_id: str
    options: list[SelectOption]
    """At most 25."""
    placeholder: str | UnsetType = UNSET
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Modals only; ignored in messages."""
    disabled: bool | UnsetType = UNSET
    """Messages only; an error in modals."""


class TextInput(Payload, tag=4, tag_field="type"):
    """A text field in a modal. Put it in a `Label`; text inputs in action rows are deprecated.

    Discord: https://docs.discord.com/developers/components/reference#text-input
    """

    id: int | UnsetType = UNSET
    custom_id: str
    style: TextInputStyle
    min_length: int | UnsetType = UNSET
    max_length: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Defaults to `True`."""
    value: str | UnsetType = UNSET
    """Pre-filled text."""
    placeholder: str | UnsetType = UNSET


class UserSelect(Payload, tag=5, tag_field="type"):
    """A select menu of users.

    Discord: https://docs.discord.com/developers/components/reference#user-select
    """

    id: int | UnsetType = UNSET
    custom_id: str
    placeholder: str | UnsetType = UNSET
    default_values: list[SelectDefaultValue] | UnsetType = UNSET
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Modals only; ignored in messages."""
    disabled: bool | UnsetType = UNSET
    """Messages only; an error in modals."""


class RoleSelect(Payload, tag=6, tag_field="type"):
    """A select menu of roles.

    Discord: https://docs.discord.com/developers/components/reference#role-select
    """

    id: int | UnsetType = UNSET
    custom_id: str
    placeholder: str | UnsetType = UNSET
    default_values: list[SelectDefaultValue] | UnsetType = UNSET
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Modals only; ignored in messages."""
    disabled: bool | UnsetType = UNSET
    """Messages only; an error in modals."""


class MentionableSelect(Payload, tag=7, tag_field="type"):
    """A select menu of users and roles.

    Discord: https://docs.discord.com/developers/components/reference#mentionable-select
    """

    id: int | UnsetType = UNSET
    custom_id: str
    placeholder: str | UnsetType = UNSET
    default_values: list[SelectDefaultValue] | UnsetType = UNSET
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Modals only; ignored in messages."""
    disabled: bool | UnsetType = UNSET
    """Messages only; an error in modals."""


class ChannelSelect(Payload, tag=8, tag_field="type"):
    """A select menu of channels.

    Discord: https://docs.discord.com/developers/components/reference#channel-select
    """

    id: int | UnsetType = UNSET
    custom_id: str
    channel_types: list[ChannelType] | UnsetType = UNSET
    placeholder: str | UnsetType = UNSET
    default_values: list[SelectDefaultValue] | UnsetType = UNSET
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Modals only; ignored in messages."""
    disabled: bool | UnsetType = UNSET
    """Messages only; an error in modals."""


class TextDisplay(Payload, tag=10, tag_field="type"):
    """Markdown text, like a message's content.

    Discord: https://docs.discord.com/developers/components/reference#text-display
    """

    id: int | UnsetType = UNSET
    content: str


class Thumbnail(Payload, tag=11, tag_field="type"):
    """A small image, only usable as a section's accessory.

    Discord: https://docs.discord.com/developers/components/reference#thumbnail
    """

    id: int | UnsetType = UNSET
    media: UnfurledMediaItem
    description: str | UnsetType | None = UNSET
    """Alt text, up to 1024 characters."""
    spoiler: bool | UnsetType = UNSET
    size: ThumbnailSize | UnsetType = UNSET
    """Defaults to `ThumbnailSize.LARGE_RESPONSIVE`."""


class MediaGallery(Payload, tag=12, tag_field="type"):
    """One to ten images or videos in a grid.

    Discord: https://docs.discord.com/developers/components/reference#media-gallery
    """

    id: int | UnsetType = UNSET
    items: list[MediaGalleryItem]


class FileComponent(Payload, tag=13, tag_field="type"):
    """An attached file shown in the message. Discord calls it "File".

    `file.url` must be an `attachment://<filename>` reference. `name` and `size` are filled in by
    Discord when it returns the component; values sent are ignored.

    Discord: https://docs.discord.com/developers/components/reference#file
    """

    id: int | UnsetType = UNSET
    file: UnfurledMediaItem
    spoiler: bool | UnsetType = UNSET
    name: str | UnsetType = UNSET
    size: int | UnsetType = UNSET


class Separator(Payload, tag=14, tag_field="type"):
    """Vertical space between components, with or without a line.

    Discord: https://docs.discord.com/developers/components/reference#separator
    """

    id: int | UnsetType = UNSET
    divider: bool | UnsetType = UNSET
    """Defaults to `True`."""
    spacing: SeparatorSpacing | UnsetType = UNSET


class FileUpload(Payload, tag=19, tag_field="type"):
    """Lets the user upload files in a modal.

    Discord: https://docs.discord.com/developers/components/reference#file-upload
    """

    id: int | UnsetType = UNSET
    custom_id: str
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    """At most 10."""
    required: bool | UnsetType = UNSET
    file_types: list[str] | UnsetType = UNSET
    """`image`, `video`, `audio`, or dot-prefixed extensions."""


class RadioGroup(Payload, tag=21, tag_field="type"):
    """A single choice between two to ten options, in a modal.

    Discord: https://docs.discord.com/developers/components/reference#radio-group
    """

    id: int | UnsetType = UNSET
    custom_id: str
    options: list[RadioGroupOption]
    required: bool | UnsetType = UNSET
    """Defaults to `True`."""


class CheckboxGroup(Payload, tag=22, tag_field="type"):
    """Several checkboxes, in a modal.

    Discord: https://docs.discord.com/developers/components/reference#checkbox-group
    """

    id: int | UnsetType = UNSET
    custom_id: str
    options: list[CheckboxGroupOption]
    min_values: int | UnsetType = UNSET
    max_values: int | UnsetType = UNSET
    required: bool | UnsetType = UNSET
    """Defaults to `True`."""


class Checkbox(Payload, tag=23, tag_field="type"):
    """A single yes-or-no checkbox, in a modal.

    Discord: https://docs.discord.com/developers/components/reference#checkbox
    """

    id: int | UnsetType = UNSET
    custom_id: str
    default: bool | UnsetType = UNSET


class MenuActionItem(Payload, tag=26, tag_field="type"):
    """One action in an overflow menu: sends an interaction with `custom_id`, or opens `url` (`LINK`).

    Discord: https://docs.discord.com/developers/components/reference#menu-action-item-menu-action-item-structure
    """

    id: int | UnsetType = UNSET
    custom_id: str | UnsetType = UNSET
    """Set on every style but `LINK`."""
    label: str
    style: MenuActionItemStyle | UnsetType = UNSET
    """Defaults to `MenuActionItemStyle.DEFAULT`."""
    description: str | UnsetType = UNSET
    url: str | UnsetType = UNSET
    """Set on `LINK` items only."""
    emoji: PartialEmoji | UnsetType = UNSET
    disabled: bool | UnsetType = UNSET


class OverflowMenuGroup(Payload):
    """A run of an overflow menu's actions, under an optional heading. It is not a component itself.

    Discord: https://docs.discord.com/developers/components/reference#overflow-menu-overflow-menu-group-structure
    """

    label: str | UnsetType = UNSET
    components: list[MenuActionItem]


class OverflowMenu(Payload, tag=25, tag_field="type"):
    """A "more" button opening a menu of actions, in groups. Needs `MessageFlags.is_components_v2`.

    It and each of its actions count towards a message's components.

    Discord: https://docs.discord.com/developers/components/reference#overflow-menu-overflow-menu-structure
    """

    id: int | UnsetType = UNSET
    groups: list[OverflowMenuGroup]


class ColorPicker(Payload, tag=28, tag_field="type"):
    """Lets the user pick a colour, in a modal; it goes in a `Label`. Transparency is not supported.

    Discord: https://docs.discord.com/developers/components/reference#color-picker-color-picker-structure
    """

    id: int | UnsetType = UNSET
    custom_id: str
    required: bool | UnsetType = UNSET
    """Defaults to `True`."""
    default: int | UnsetType = UNSET
    """The colour picked to begin with, as RGB from `0x000000` to `0xFFFFFF`."""


type ActionRowChild = (
    Button
    | StringSelect
    | UserSelect
    | RoleSelect
    | MentionableSelect
    | ChannelSelect
    | TextInput
    | OverflowMenu
)
"""What an action row holds: buttons and overflow menus, or one select. Text inputs only in legacy modals.

Discord: https://docs.discord.com/developers/components/reference#action-row-action-row-child-components
"""


class ActionRow(Payload, tag=1, tag_field="type"):
    """A row of up to five buttons, or a single select menu.

    Discord: https://docs.discord.com/developers/components/reference#action-row
    """

    id: int | UnsetType = UNSET
    components: list[ActionRowChild]


type SectionAccessory = Button | Thumbnail | OverflowMenu
"""What sits beside a section's text.

Discord: https://docs.discord.com/developers/components/reference#section-section-accessory-components
"""


class Section(Payload, tag=9, tag_field="type"):
    """One to three text displays with a button or thumbnail beside them.

    Discord: https://docs.discord.com/developers/components/reference#section
    """

    id: int | UnsetType = UNSET
    components: list[TextDisplay]
    accessory: SectionAccessory


type CollapsibleItemChild = ActionRow | TextDisplay | Section | MediaGallery | Separator | FileComponent
"""What a collapsible's item can hold.

Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-item-child-components
"""


class CollapsibleItem(Payload):
    """One entry of a collapsible: a label to click, and the components it shows or hides.

    It is not a component itself and does not count towards a message's components. Its label and
    description are plain text, without markdown.

    Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-item-structure
    """

    label: str
    description: str | UnsetType = UNSET
    expanded: bool | UnsetType = UNSET
    """Whether it starts open; Discord's default is closed."""
    components: list[CollapsibleItemChild]
    """At least one."""


class Collapsible(Payload, tag=24, tag_field="type"):
    """Entries that each show or hide their components when clicked. Needs `MessageFlags.is_components_v2`.

    Opening or closing an entry happens in the user's client only and sends no interaction.

    Discord: https://docs.discord.com/developers/components/reference#collapsible-collapsible-structure
    """

    id: int | UnsetType = UNSET
    items: list[CollapsibleItem]


type ContainerChild = (
    ActionRow | TextDisplay | Section | MediaGallery | Separator | FileComponent | Collapsible
)
"""What a container can hold.

Discord: https://docs.discord.com/developers/components/reference#container-container-child-components
"""


class Container(Payload, tag=17, tag_field="type"):
    """A visual box around other components, with an optional accent colour.

    Discord: https://docs.discord.com/developers/components/reference#container
    """

    id: int | UnsetType = UNSET
    components: list[ContainerChild]
    accent_color: int | UnsetType | None = UNSET
    """RGB from `0x000000` to `0xFFFFFF`."""
    spoiler: bool | UnsetType = UNSET


type LabelChild = (
    TextInput
    | StringSelect
    | UserSelect
    | RoleSelect
    | MentionableSelect
    | ChannelSelect
    | FileUpload
    | RadioGroup
    | CheckboxGroup
    | Checkbox
    | ColorPicker
)
"""What a label can describe.

Discord: https://docs.discord.com/developers/components/reference#label-label-child-components
"""


class Label(Payload, tag=18, tag_field="type"):
    """A title and description for one modal input.

    Discord: https://docs.discord.com/developers/components/reference#label
    """

    id: int | UnsetType = UNSET
    label: str
    """Up to 45 characters."""
    description: str | UnsetType = UNSET
    component: LabelChild


type MessageComponent = (
    ActionRow | Section | TextDisplay | MediaGallery | FileComponent | Separator | Container | Collapsible
)
"""A top-level component of a message. Every type but `ActionRow` needs `MessageFlags.is_components_v2`.

Discord: https://docs.discord.com/developers/components/reference#component-object-component-types
"""

type ModalComponent = Label | TextDisplay | ActionRow
"""A top-level component of a modal. Action rows with text inputs are deprecated; use labels.

Discord: https://docs.discord.com/developers/components/reference#component-object-component-types
"""

type Component = (
    ActionRow
    | Button
    | StringSelect
    | TextInput
    | UserSelect
    | RoleSelect
    | MentionableSelect
    | ChannelSelect
    | Section
    | TextDisplay
    | Thumbnail
    | MediaGallery
    | FileComponent
    | Separator
    | Container
    | Label
    | FileUpload
    | RadioGroup
    | CheckboxGroup
    | Checkbox
    | Collapsible
    | OverflowMenu
    | MenuActionItem
    | ColorPicker
)
"""Any component this version of Shoal knows.

Discord: https://docs.discord.com/developers/components/reference#component-object-component-types
"""


class SubmittedTextInput(Payload, tag=4, tag_field="type"):
    """What the user typed into a text input.

    Discord: https://docs.discord.com/developers/components/reference#text-input-text-input-interaction-response-structure
    """

    id: int
    custom_id: str
    value: str


class SubmittedStringSelect(Payload, tag=3, tag_field="type"):
    """The options picked in a string select, by value.

    Discord: https://docs.discord.com/developers/components/reference#string-select-string-select-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[str]


class SubmittedUserSelect(Payload, tag=5, tag_field="type"):
    """The users picked; their objects are in the interaction's resolved data.

    Discord: https://docs.discord.com/developers/components/reference#user-select-user-select-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[Snowflake]


class SubmittedRoleSelect(Payload, tag=6, tag_field="type"):
    """The roles picked; their objects are in the interaction's resolved data.

    Discord: https://docs.discord.com/developers/components/reference#role-select-role-select-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[Snowflake]


class SubmittedMentionableSelect(Payload, tag=7, tag_field="type"):
    """The users and roles picked; their objects are in the interaction's resolved data.

    Discord: https://docs.discord.com/developers/components/reference#mentionable-select-mentionable-select-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[Snowflake]


class SubmittedChannelSelect(Payload, tag=8, tag_field="type"):
    """The channels picked; their objects are in the interaction's resolved data.

    Discord: https://docs.discord.com/developers/components/reference#channel-select-channel-select-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[Snowflake]


class SubmittedTextDisplay(Payload, tag=10, tag_field="type"):
    """A text display that was part of the modal; it carries no value.

    Discord: https://docs.discord.com/developers/components/reference#text-display-text-display-interaction-response-structure
    """

    id: int


class SubmittedFileUpload(Payload, tag=19, tag_field="type"):
    """The files uploaded; their attachments are in the interaction's resolved data.

    Discord: https://docs.discord.com/developers/components/reference#file-upload-file-upload-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[Snowflake]


class SubmittedRadioGroup(Payload, tag=21, tag_field="type"):
    """The option picked in a radio group, or `None` if none was.

    Discord: https://docs.discord.com/developers/components/reference#radio-group-interaction-response-structure
    """

    id: int
    custom_id: str
    value: str | None


class SubmittedCheckboxGroup(Payload, tag=22, tag_field="type"):
    """The options checked in a checkbox group, by value; empty if none were.

    Discord: https://docs.discord.com/developers/components/reference#checkbox-group-interaction-response-structure
    """

    id: int
    custom_id: str
    values: list[str]


class SubmittedCheckbox(Payload, tag=23, tag_field="type"):
    """Whether a checkbox was checked.

    Discord: https://docs.discord.com/developers/components/reference#checkbox-interaction-response-structure
    """

    id: int
    custom_id: str
    value: bool


class SubmittedColorPicker(Payload, tag=28, tag_field="type"):
    """The colour picked, as RGB, or `None` if the picker is not required and none was.

    Discord: https://docs.discord.com/developers/components/reference#color-picker-color-picker-interaction-response-structure
    """

    id: int
    custom_id: str
    value: int | None


type SubmittedLabelChild = (
    SubmittedTextInput
    | SubmittedStringSelect
    | SubmittedUserSelect
    | SubmittedRoleSelect
    | SubmittedMentionableSelect
    | SubmittedChannelSelect
    | SubmittedFileUpload
    | SubmittedRadioGroup
    | SubmittedCheckboxGroup
    | SubmittedCheckbox
    | SubmittedColorPicker
)
"""The input inside a submitted label.

Discord: https://docs.discord.com/developers/components/reference#label-label-interaction-response-child-components
"""


class SubmittedLabel(Payload, tag=18, tag_field="type"):
    """A label from a submitted modal, holding the value of its input.

    Discord: https://docs.discord.com/developers/components/reference#label-label-interaction-response-structure
    """

    id: int
    component: SubmittedLabelChild


class SubmittedActionRow(Payload, tag=1, tag_field="type"):
    """An action row from a modal that used the deprecated text inputs in action rows.

    Discord: https://docs.discord.com/developers/components/reference#legacy-message-component-behavior
    """

    id: int | UnsetType = UNSET
    components: list[SubmittedTextInput]


type SubmittedComponent = SubmittedLabel | SubmittedTextDisplay | SubmittedActionRow
"""A top-level component of a submitted modal.

Discord: https://docs.discord.com/developers/interactions/receiving-and-responding#interaction-object-modal-submit-data-structure
"""


type RawComponent = JSONObject
"""A component as received: its JSON object, not yet checked against a component type."""


class _OneComponent(msgspec.Struct, gc=False):
    """Lets `convert` check one received component against the `Component` union."""

    component: Component


class UnknownComponent(Payload):
    """A received component Shoal cannot decode.

    That is a newer type, a known one containing a newer type, or a known one in a shape Shoal does
    not expect (such as a new required field). Received components never raise, so one odd component
    cannot stop a message or modal submission from being read.

    `data` is the component exactly as Discord sent it.

    Discord: https://docs.discord.com/developers/components/reference#component-object-component-types
    """

    type: int
    id: int | UnsetType = UNSET
    data: RawComponent


def parse_components(raw: Sequence[RawComponent]) -> list[Component | UnknownComponent]:
    """Decode received components, keeping any that cannot be decoded as `UnknownComponent`.

    A component is decoded with all of its children or not at all, so a container holding a newer
    component type comes back as one `UnknownComponent` with its full data.

    Raises:
        PayloadDecodeError: An entry is not a component at all (no integer `type`).
    """
    return [_parse_one(item, _OneComponent) for item in raw]


class _Wrapped[T](Protocol):
    __slots__ = ()

    @property
    def component(self) -> T: ...


def _parse_one[T](item: RawComponent, wrapper: type[_Wrapped[T]]) -> T | UnknownComponent:
    try:
        return convert({"component": item}, wrapper).component
    except PayloadDecodeError:
        kind = item.get("type")
        if not isinstance(kind, int) or isinstance(kind, bool):
            raise
        identifier = item.get("id")
        known_id = identifier if isinstance(identifier, int) and not isinstance(identifier, bool) else UNSET
        return UnknownComponent(type=kind, id=known_id, data=item)


class _OneSubmittedComponent(msgspec.Struct, gc=False):
    """Lets `convert` check one submitted component against the `SubmittedComponent` union."""

    component: SubmittedComponent


def parse_submitted_components(raw: Sequence[RawComponent]) -> list[SubmittedComponent | UnknownComponent]:
    """Decode a modal submission's components, keeping any that cannot be decoded as `UnknownComponent`.

    Raises:
        PayloadDecodeError: An entry is not a component at all (no integer `type`).
    """
    return [_parse_one(item, _OneSubmittedComponent) for item in raw]
