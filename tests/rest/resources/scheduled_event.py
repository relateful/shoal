from datetime import UTC, datetime

from shoal.core.snowflake import Snowflake
from shoal.payloads import (
    CreateScheduledEventExceptionParams,
    CreateScheduledEventParams,
    EditScheduledEventExceptionParams,
    EditScheduledEventParams,
    GetScheduledEventUserCountsParams,
    ListScheduledEventExceptionUsersParams,
    ListScheduledEventUsersParams,
    RecurrenceRule,
    RecurrenceRuleFrequency,
    RecurrenceRuleWeekday,
    ScheduledEventEntityMetadata,
    ScheduledEventEntityType,
    ScheduledEventPrivacyLevel,
    ScheduledEventStatus,
)
from tests.support.json_payloads import MEMBER, SCHEDULED_EVENT, SCHEDULED_EVENT_EXCEPTION, USER
from tests.support.rest import EndpointCase, check_endpoint, endpoint_cases

EVENTS = "/guilds/2/scheduled-events"

EXCEPTION: dict[str, object] = {
    key: value for key, value in SCHEDULED_EVENT_EXCEPTION.items() if key != "guild_id"
}

CASES = [
    EndpointCase(
        name="list",
        call=lambda client: client.scheduled_events.list(2, with_user_count=True),
        method="GET",
        path=f"{EVENTS}?with_user_count=true",
        response=[SCHEDULED_EVENT],
    ),
    EndpointCase(
        name="create",
        call=lambda client: client.scheduled_events.create(
            2,
            CreateScheduledEventParams(
                entity_metadata=ScheduledEventEntityMetadata(location="Town hall"),
                name="Meetup",
                privacy_level=ScheduledEventPrivacyLevel.GUILD_ONLY,
                scheduled_start_time=datetime(2026, 2, 1, 18, tzinfo=UTC),
                scheduled_end_time=datetime(2026, 2, 1, 20, tzinfo=UTC),
                entity_type=ScheduledEventEntityType.EXTERNAL,
                recurrence_rule=RecurrenceRule(
                    start=datetime(2026, 2, 1, 18, tzinfo=UTC),
                    frequency=RecurrenceRuleFrequency.WEEKLY,
                    interval=1,
                    by_weekday=[RecurrenceRuleWeekday.SUNDAY],
                ),
            ),
            reason="community night",
        ),
        method="POST",
        path=EVENTS,
        body={
            "entity_metadata": {"location": "Town hall"},
            "name": "Meetup",
            "privacy_level": 2,
            "scheduled_start_time": "2026-02-01T18:00:00Z",
            "scheduled_end_time": "2026-02-01T20:00:00Z",
            "entity_type": 3,
            "recurrence_rule": {
                "start": "2026-02-01T18:00:00Z",
                "frequency": 2,
                "interval": 1,
                "by_weekday": [6],
            },
        },
        response=SCHEDULED_EVENT,
        reason="community night",
    ),
    EndpointCase(
        name="get",
        call=lambda client: client.scheduled_events.get(2, 40),
        method="GET",
        path=f"{EVENTS}/40",
        response=SCHEDULED_EVENT,
    ),
    EndpointCase(
        name="start",
        call=lambda client: client.scheduled_events.edit(
            2, 40, EditScheduledEventParams(status=ScheduledEventStatus.ACTIVE, recurrence_rule=None)
        ),
        method="PATCH",
        path=f"{EVENTS}/40",
        body={"status": 2, "recurrence_rule": None},
        response=SCHEDULED_EVENT,
    ),
    EndpointCase(
        name="delete",
        call=lambda client: client.scheduled_events.delete(2, 40),
        method="DELETE",
        path=f"{EVENTS}/40",
    ),
    EndpointCase(
        name="users",
        call=lambda client: client.scheduled_events.list_users(
            2, 40, ListScheduledEventUsersParams(with_member=True, after=Snowflake(1))
        ),
        method="GET",
        path=f"{EVENTS}/40/users?with_member=true&after=1",
        response=[{"guild_scheduled_event_id": "40", "user": USER, "member": MEMBER}],
    ),
    EndpointCase(
        name="user counts",
        call=lambda client: client.scheduled_events.get_user_counts(
            2,
            40,
            GetScheduledEventUserCountsParams(
                guild_scheduled_event_exception_ids=[
                    Snowflake(1446863752396800000),
                    Snowflake(1449400467456000000),
                ]
            ),
        ),
        method="GET",
        path=(
            f"{EVENTS}/40/users/counts?guild_scheduled_event_exception_ids=1446863752396800000"
            "&guild_scheduled_event_exception_ids=1449400467456000000"
        ),
        response={
            "guild_scheduled_event_count": 122,
            "guild_scheduled_event_exception_counts": {"1446863752396800000": 6, "1449400467456000000": 7},
        },
    ),
    EndpointCase(
        name="create exception",
        call=lambda client: client.scheduled_events.create_exception(
            2,
            40,
            CreateScheduledEventExceptionParams(
                original_scheduled_start_time=datetime(2026, 2, 8, 18, tzinfo=UTC),
                scheduled_start_time=datetime(2026, 2, 8, 19, tzinfo=UTC),
            ),
            reason="later this week",
        ),
        method="POST",
        path=f"{EVENTS}/40/exceptions",
        body={
            "original_scheduled_start_time": "2026-02-08T18:00:00Z",
            "scheduled_start_time": "2026-02-08T19:00:00Z",
        },
        response=EXCEPTION,
        reason="later this week",
    ),
    EndpointCase(
        name="edit exception",
        call=lambda client: client.scheduled_events.edit_exception(
            2, 40, 1446863752396800000, EditScheduledEventExceptionParams(is_canceled=True), reason="off"
        ),
        method="PATCH",
        path=f"{EVENTS}/40/exceptions/1446863752396800000",
        body={"is_canceled": True},
        response=EXCEPTION | {"is_canceled": True},
        reason="off",
    ),
    EndpointCase(
        name="delete exception",
        call=lambda client: client.scheduled_events.delete_exception(
            2, 40, 1446863752396800000, reason="back on"
        ),
        method="DELETE",
        path=f"{EVENTS}/40/exceptions/1446863752396800000",
        reason="back on",
    ),
    EndpointCase(
        name="exception users",
        call=lambda client: client.scheduled_events.list_exception_users(
            2, 40, 1446863752396800000, ListScheduledEventExceptionUsersParams(limit=10)
        ),
        method="GET",
        path=f"{EVENTS}/40/1446863752396800000/users?limit=10",
        response=[
            {
                "guild_scheduled_event_id": "40",
                "user": USER,
                "guild_scheduled_event_exception_id": "1446863752396800000",
            }
        ],
    ),
]


@endpoint_cases(CASES)
async def test_scheduled_event_endpoints(case: EndpointCase) -> None:
    await check_endpoint(case)
